severity: major
model: claude-sonnet-5-6

我沒找到實作本身會當掉的問題。主要問題是兩條條款的測試守不住:下面兩種改壞,測試照樣全綠。

### F1 體檢傳錯根目錄時 S24 整段消失,測試照綠
severity: major

- **blocking**:是
- **檔案與函式**:`scripts/lumos` 的 `run_doctor`(S24 段);`scripts/test_lumos.py` 的 `t_skill_health_doctor_section`
- **失敗場景**:把 `_vault_repo_root(env)` 改成 `env.vault`。`_is_toolchain_repo(圖譜資料夾)` 恆為假,工具鏈 repo 的體檢從此不再印 S24,S1、S4 的提醒全部失效。
  - 測試裡那三個假函式是 `lambda root:`,不看收到什麼根目錄。
  - 「這個 repo 是乾淨的」那一步直接呼叫 `_doctor_skill_health_lines`,沒經過 `run_doctor`。
- **建議改法**:假函式記下收到的 `root`,斷言它等於 repo 根;或造一個帶 `skills/lumos-project-notes/SKILL.md` 和超標技能的假 repo,實跑 `doctor` 驗 `[S24]`。
引句:「_sk24, _big24 = _doctor_skill_health_lines(_vault_repo_root(env))」
依據: repro: 在複本上 `sed -i '' 's/_doctor_skill_health_lines(_vault_repo_root(env))/_doctor_skill_health_lines(env.vault)/' scripts/lumos`,跑 `-k skill_health`;改壞前後各跑 `python3.14 scripts/lumos doctor | grep -c '\[S24\]'`
```
root rc 0 ... 29 passed, 0 failed
before
1
mutant
0
```

### F2 章名提示只在第一輪派工印,或對錯章,測試照綠
severity: major

- **blocking**:是
- **檔案與函式**:`scripts/test_lumos.py` 的 `t_loop_next_names_chapter`;`scripts/lumos` 的 `cmd_loop_next`
- **失敗場景**:測試 docstring 寫明要抓「只有第一輪印」,但它只跑新編號的第一輪(`plant-canary`)。其他四種狀態只檢查字典的鍵和檔案存在,沒有跑過 `loop next`。
  - 改壞一:條件加上 `and n_next == 1 and phase == "plant-canary"`,14 項全過。之後 `gate-pending`、`converged`、第二輪派工都不再講章,違反 S6。
  - 改壞二:`gate-pending` 對到的章從 `record.md` 換成 `freeze.md`,14 項全過。
- **建議改法**:造帳讓 `loop next` 實際走到 `gate-pending`(至少再加第 2 輪),斷言印出的那一行;每個狀態該對哪一章,用寫死的預期值比。
引句:「應抓到的錯:章改名後這裡還印舊檔名;只有第一輪印。」
依據: repro: 在複本上做上述兩種替換,各跑 `env -u FORCE_COLOR python3.14 scripts/test_lumos.py -k loop_next_names`
```
chapter-r1only rc 0 ... 14 passed, 0 failed
chapter-wrong rc 0 ... 14 passed, 0 failed
```

### F3 同一段裡有兩個指令時,旗標算到第一個指令頭上
severity: minor

- **blocking**:否
- **檔案與函式**:`scripts/lumos` 的 `_skill_flag_mentions`
- **失敗場景**:第一個 `lumos` 匹配的 `[^`]*` 會吃到反引號或行尾,後面的第二個 `lumos` 不再被匹配。圍欄裡沒有反引號,最容易中。
  - 誤報:一支寫 `` `lumos guard kill --method <甲>` ``,另一支圍欄寫 `lumos guard kill x && lumos loop next y --method <乙>`。結果報 `guard kill` 的 `--method` 有兩種說法。
  - 誤報:`lumos impact x && git rebase --base <乙>`,git 的旗標算給 lumos。
  - 漏報:`lumos doctor; lumos guard kill --method <乙>` 對上另一支的 `<甲>`,回 `[]`。
  - 另一種漏報:位置參數被當成子指令,`lumos show node-a --depth <甲>` 和 `lumos show <節點> --depth <乙>` 分成兩個鍵,回 `[]`。
  - 目前手冊兩項檢查都是乾淨的,我沒看到現有內容踩到。
- **建議改法**:每段先在 `&&`、`;`、`|`(角括號外)和下一個 `lumos ` 處切開,再抓旗標。
引句:「parts += [(m[1], m[2]) for m in re.finditer(r"(?<![\w-])lumos ([a-z][\w-]*(?: [a-z][\w-]*)?)([^`]*)", ln)]」
依據: file: `scripts/lumos:5477`

### F4 等號寫法、一行多指令後續行,沒有測試守
severity: minor

- **blocking**:否
- **檔案與函式**:`_skill_flag_mentions` 與 `t_skill_health_flag_values`
- **失敗場景**:兩種改壞後 `-k skill_health` 都是 29 項全過:
  - `[ =]` 改成只認空白,`--f=<甲>` 從此漏掉。
  - 續行的 `parts[-1][0]` 改成 `parts[0][0]`,同一行兩個指令後接反斜線時,續行旗標掛錯指令。
  - 有轉紅的三種是:拿掉「跨兩支檔」條件、子指令只取一個詞、中日韓字元範圍縮成只含漢字。
- **建議改法**:S4 的樣本各加一個等號寫法,和一個同行兩指令加續行的例子。
引句:「for flag, val in re.findall(r"(--[a-z][\w-]*)[ =]((?:<[^<>]*>)(?:<[^<>]*>|[^\s<>\]])*)", rest):」
依據: file: `scripts/lumos:5480`

### F5 帶 BOM 的入口頁會把開頭欄位也算進估計量
severity: minor

- **blocking**:否
- **檔案與函式**:`scripts/lumos` 的 `_skill_entry_sizes`
- **失敗場景**:用 `utf-8` 讀,BOM 留在開頭,`startswith("---\n")` 為假。造一支 BOM 加 9,000 字 `description`、內文只有「短」的入口頁,得到 `tokens: 11950, over: True`;不帶 BOM 應接近 0。CRLF 沒有問題。
- **建議改法**:改用 `utf-8-sig`,同檔的其他讀檔處已經這樣做。
引句:「end = text.find("\n---\n", 4) if text.startswith("---\n") else -1」
依據: file: `scripts/lumos:5460`

### F6 停用節裡圍欄內的井號行會提早結束略過
severity: minor

- **blocking**:否
- **檔案與函式**:`scripts/lumos` 的 `_skill_flag_mentions`
- **失敗場景**:`## 歷史與停用` 之下的程式圍欄裡有一行 `## comment`,`old` 被重設為假。後面的舊寫法 `lumos a --f <old>` 會被拿來比,造成誤報,跟 S5 不符。
- **建議改法**:追蹤圍欄開合,圍欄內的 `## ` 不當標題。
引句:「if ln.startswith("## "):」
依據: file: `scripts/lumos:5472`

### 其他檢查結果
- **效能**:我造了幾份 60 萬到 100 萬字元的病態輸入(大量 `<`、巢狀、大量旗標、大量反斜線),最慢 0.1 秒,沒有災難性回溯。
- **壞檔**:非 UTF-8、叫 `*.md` 的資料夾、斷掉的符號連結,都會讓整個函式丟例外,體檢那一段會印「沒查完」,不影響其他段。這是照程式讀的結論,例外我只在函式層實跑到。
- **手冊改字**:差異多是佔位字統一。我用 `--help` 或程式確認了 `--refuted-set`(逗號串)、`perf-assume budget --results`、`guard scaffold --method`,沒看到改錯邊。其餘佔位字更名沒有逐一跑 `--help`。
- **筆記與程式**:超過 5,000 的上限列了九支,跟筆記一致;係數與 5,000 目標也一致。`lumos-cli-read` 寫的「入口頁最長約 2.6 萬 token」我對不出來源:用同一公式算 `64c5db1e8`,最大的是 `csharp-idioms` 約 3.57 萬,其次 `lumos-code-loop` 約 2.76 萬。量測時點不明,所以不列為發現。
- **唯讀 repo**:我沒有寫 `dab-check`。它的 `git status` 只有未追蹤的 `governance/review-reports/code-技能檔機械檢查/`,不是我建的。

### 實際改壞的八種
| 改壞內容 | 結果 |
|---|---|
| 體檢傳 `env.vault` 當根目錄 | 綠(F1) |
| 章名提示只在第一輪派工印 | 綠(F2) |
| `gate-pending` 對到錯的章 | 綠(F2) |
| 旗標不認等號 | 綠(F4) |
| 續行取第一個指令 | 綠(F4) |
| 拿掉「跨兩支檔」條件 | 紅 |
| 子指令只取一個詞 | 紅 |
| 中日韓字元範圍只留漢字 | 紅 |

### 暫存
我自己那一層 `/tmp/lumos-seat-work/code-技能檔機械檢查/正確性-sonnet` 已刪。跑紅測試留下的三個現場我沒刪,請編排者處理:
- `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-a10czsku`
- `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-e7ak17q9`
- `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-lod6usct`
