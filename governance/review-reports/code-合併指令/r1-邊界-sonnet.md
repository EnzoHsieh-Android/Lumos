severity: major

審查結果:三條發現,兩條 major 會擋,一條 minor。重現用的是新測試檔裡現成的小專案和假 `gh`,在我自己的臨時目錄跑,跑完已刪掉那一層。

### B1 流程檔某一步的指令開頭有空行,後面的關卡會整批不跑,指令照樣合
severity: major
blocking: 是
引句:「out.append(ln if ln.strip() else " " * body + EMPTY)」
file: `scripts/merge_pr.py:86`
依據: repro: `python3.14 a.py`(用 `_MprWorld` 造小專案:分支帶 `BAD`,最後一道「跟上主線」本來會紅;在它前面加一步 `run: |`,下一行是空行,再下一行是 `true`)
```
rc= 0 merged= True
  過 範圍(0 秒)
  過 只提醒(0 秒)
  過 開頭空行(0 秒)
沒問題,正在合(這一步不能中斷)
合進去了:6c9754b73f2015909e9498cb35ad697b0e3f1e20
['actions/checkout@v4', '只在合併請求', 'actions/setup-python@v5', '範圍', '只提醒', '開頭空行']
真流程檔插一個空行後讀到: ['actions/checkout@v4', 'PR 事件補上本機 main', 'actions/setup-python', '自主迴圈測試']
原樣讀到步驟數: 12
```
敘述:
- **輸入**:區塊第一行是空行。這是合法的 YAML。
- **走到哪**:此時 `body` 還是 None,`body or _indent(ln)` 取到空行的縮排 0,輸出一行縮排 0 的 `"\0"`。
- **壞在哪**:共用的 `_ci_split_jobs` 只用 `strip()` 判空行,而 `\0` 不算空白。它把這行當成頂格的鍵,`jobs:` 區塊就此結束。
- **後果**:這一步之後的步驟和工作全部消失,沒有任何「判不出」。在真的流程檔「自主迴圈測試」那一步插一個空行,12 步只剩 4 步,圖譜體檢、code-loop、note-shape、drift、Anchor 都不跑。「多了工作就判不出」那道檢查也一起失效。
- **違反什麼**:「流程檔認不得就判不出」與 S4。
- **現況**:現在的 `ci.yml` 沒有這種寫法,要等有人改流程檔才會發作。
- **測試抓不到**:`t_merge_pr_reads_real_workflow` 的 ②c 只把空行放在區塊中間。① 只檢查幾道關卡的名字,只有空行插在它們之前才會紅;插在最後一道 `Anchor verify` 內不影響,那之後的步驟目前也沒有。

### B2 合併已送出後輸出管線斷掉,會印「判不出,沒有合」
severity: major
blocking: 是
引句:「except Exception as e:  # 工具自己壞掉也不能當成可以合」
file: `scripts/merge_pr.py:643`
依據: repro: `python3.14 b.py`(讓 `pr merge` 呼叫慢 2 秒;讀端看到「正在合」就關掉 stdout)
```
stderr 分開 rc= 120 merged= True stderr= 判不出,沒有合:工具出錯 BrokenPipeError: [Errno 32] Broken pipe
Exception ignored while flushing sys.stdout:
BrokenPipeError: [Errno 32] Broken pipe

2>&1 rc= 120 merged= True stderr= 
```
敘述:
- **輸入**:`merge_pr.py 438 | tee log`,在「這一步不能中斷」期間按 Ctrl-C。本程式忽略信號,但 `tee` 會死掉;`| head` 也一樣。
- **走到哪**:`do_merge` 合成功後,在 try 之外執行 `_say(f"合進去了:{done}…")`(`:551`),丟出 BrokenPipeError。
- **壞在哪**:`main` 的最後一個 except 接住它,印「判不出,沒有合」,但其實已經合了。
- **離開碼**:是 120,不在文件列的 0–3 裡。`2>&1` 時一個字都看不到,也不做合完的核對。
- **違反什麼**:程式自己寫的「送出之後不管哪裡壞,都不能說成沒合」。
- **同一形狀**:終端機被關掉也屬於這類(SIGHUP 被忽略,寫入出錯),這一種我沒有實跑。

### B3 衝突的中文檔名印成八進位跳脫字
severity: minor
blocking: 否
引句:「tree, *files = r.stdout.split("\n")」
file: `scripts/merge_pr.py:285`
依據: repro: `python3.14 c.py`(主線與分支都新增內容不同的 `筆記.md`)
```
擋下,沒有合:跟主線有衝突:"\347\255\206\350\250\230.md"。先把主線接進分支、解掉衝突,等檢查再綠
```
敘述:`_lens_git` 沒帶 `quote=True`(現成參數,會加 `core.quotePath=false`)。這個倉庫的筆記全是中文檔名,擋下訊息看不出是哪支檔。測試 ⑭ 只用了 `shared.txt`。

### pitfalls 命中與證據包
- 誤報: E2731d5a88ad1, Ea79c33f8e3c9, Ec0304f39a6e8 理由:三處 `open` 都在 `with` 裡。
- 誤報: E359a4dfc557b 理由:只是判斷是不是主執行緒,沒有共享狀態;併發類在本 repo 也屬範圍外。
- 誤報: Efd5da2dd1c6e, Ef346573f6e5f 理由:沒有事件迴圈,也沒有熱路徑。
- E876b46d7022a:不成立。`gh`、git、各步驟、工具查版本都有逾時,合併不重送。
- Eec3e726527a6:不成立。步驟日誌只讀尾端 64KB;`github-output` 整份讀,但內容很小。
- Ec13ee3166176:不成立。主指令沒有並行;重放腳本用有上限的執行緒池。

### 固定席節點
- **bound-tests-gate**:`pre-push` 只在既有提示區塊多印一行,合約綁測試的邏輯沒動。
- **測試假綠形態**:沒有拿掉任何既有的翻紅釘;覆蓋缺口見 B1。
- **授權與歸屬**:新指令有 SPDX 兩行。合約講的白名單與主程式,這份 diff 沒改。
- **anchor-integrity**:改了 `pre-push` 和測試檔,需要簽名;我沒有驗簽名狀態。
- **code-loop 守衛盲區、測試執行器、arch-alignment-lens、test-quality-handbook**:判定邏輯與執行器沒動,不影響。
- **其餘只列名的節點**:沒有逐篇打開。
- **殘留段**:派工詞沒有附「這次新增的殘留」段。

沒有跑 `test_lumos.py`,也沒有對真的合併請求跑指令。重放的 jsonl 只看了開頭,沒有逐筆核對。
