severity: major

## F1 反引號包住的明確標記,修補後被靜默丟掉

severity: major
blocking: 是
引句:「check("S2 反引號裡引述的標記寫法不算標記", rc == 0 and "對不到的明確標記" not in out, out[-400:])」
file: `scripts/lumos:54918`

- 輸入:`rN-intake.md` 寫 `- 機檢:path-boundary `邊界-sonnet#F1``(只有席位引用包反引號),或整段標記包反引號。
- 走到:`_fr_tags` 先用 `re.sub` 把反引號段整個拿掉,才比對 `_FR_TAG_RE`。
- 壞在:第一種只剩類別、沒有引用,正規式不中;第二種整行消失。這條發現不算進類別,也不列進「對不到的明確標記」,使用者看不出標記失效。
- 同一段的 `r.strip().strip("`")`(54923 行)本來要支援反引號包住的引用,現在走不到。
- 技能文件與計劃都用反引號呈現這個寫法,沒有任何一處講「包反引號不算」。
- 歸因:有證據的修復回歸。兩種寫法各跑一次 `stats`:修前 25a9945b 都是「可機械 1、未分類 0」,修後 800b65d5 都是「可機械 0、未分類 1」,沒有任何提示。

依據: repro: 臨時 repo 放一份席報告(F1)與上述 intake 行,修前、修後各跑 `python3.14 <副本>/scripts/lumos finding-rules stats --repo t`
```
== - `機檢:path-boundary 邊界-sonnet#F1`
before:   分類(看標題關鍵字與明確標記):可機械 1、要判斷 0、未分類 0
after:    分類(看標題關鍵字與明確標記):可機械 0、要判斷 0、未分類 1
== - 機檢:path-boundary `邊界-sonnet#F1`
before:   分類(看標題關鍵字與明確標記):可機械 1、要判斷 0、未分類 0
after:    分類(看標題關鍵字與明確標記):可機械 0、要判斷 0、未分類 1
```

## F2 標題與標記的輸出消毒沒有測試守著

severity: major
blocking: 是
引句:「外來文字(設定的理由、席報告標題、收貨紀錄的標記)印出時消毒:換行與控制碼不能偽造成另一段」
file: `scripts/lumos:55196`

- 改壞方式:把 `_fr_print_cand` 的「出處」那行和 `stats` 的「對不到的明確標記」那行(55114)從 `_fr_out` 換回 `print`。
- 結果:`-k finding_rules` 照樣 199 passed、0 failed。
- 壞在:帶 ESC 的席報告標題、收貨紀錄標記會原樣印到終端。這是修補宣稱要擋的錯。
- 測試實際只驗了設定的理由與 `check` 的 JSON 檔名,docstring 寫的另外兩項沒有斷言。
- 歸因:未判定。修前沒有這道消毒,也沒有這支測試;這是修補新增防護的覆蓋缺口。修後的現行程式本身有跳脫。

依據: repro: 改壞上述兩行後跑 `python3.14 scripts/test_lumos.py -k finding_rules`,再用帶 ESC 的標題跑三版 `candidates` 與 `stats`
```
199 passed, 0 failed
candidates 出處行(cat -v):before 原樣 ^[[8m;after \u001b[8m;改壞版原樣 ^[[8m
stats 標記行(cat -v):   before 原樣 ^[[8m;after \u001b[8m;改壞版原樣 ^[[8m
```

## F3 指令速查寫 check 的 rc 恆 0,實際會回 2

severity: minor
blocking: 否
引句:「check 只報不擋(rc 恆 0),三條規則:共用函式、JSON 形狀、路徑前綴」
file: `skills/lumos-project-notes/commands/06-代碼審與推送.md:8`

- 沒給目標,或 `--diff` 與路徑同給,現在都回 2 並印「擋下」。
- 同一批文件的 R19 寫 `check [--diff <merge-base>..HEAD] [檔…]`,看起來兩個都可省、可並用,照最寬的讀法打會被擋。
- 把它當「恆 0」接進腳本(例如 `set -e`)會中斷。
- 歸因:有證據的原有漏查。修前速查同一句已在;修前壞範圍也回 2(新測試在修前版跑出 rc 2「認不得範圍」)。修補又多加了回 2 的情形,這句沒跟著改。

依據: repro: `lumos finding-rules check`、`lumos finding-rules check --diff HEAD..HEAD a.py`
```
擋下:--diff 與路徑只能擇一(兩個都給時不知道要看哪個)
rc=2
擋下:沒給要檢查什麼;給路徑(...)或範圍(--diff <起點>..<終點>)
rc=2
```

## F4 計劃的 1,293/508 與同篇表格對不上

severity: minor
blocking: 否
引句:「這 9 類在 11,484 條席位發現裡合計 1,293 條次」
file: `docs/lumos-toolchain-knowledge/Projects/審查發現收成檢查規則_計劃.md:44`

- 〈量測〉(b) 的表已換成 fr-tax-2 的數字,9 個可機械類加總是 1,363 條次、551 條 major 以上。
- 〈為什麼〉仍寫 1,293 與 508,接手的人拿表核對會對不上。
- 歸因:有證據的修復回歸(文件)。用 `git show` 逐版加總表格:25a9945b 是 1293/508,與內文一致;800b65d5 是 1363/551,內文沒改。

依據: file: `docs/lumos-toolchain-knowledge/Projects/審查發現收成檢查規則_計劃.md:44`

## F5 C# 寫法說形狀不對會丟例外,null 不會

severity: minor
blocking: 否
引句:「形狀不對在邊界就丟 `JsonException`」
file: `skills/csharp-idioms/analyzer-recipe.md:164`

- 輸入 `"null"`:`JsonSerializer.Deserialize<R>` 回 null,不丟例外,之後取屬性才丟 `NullReferenceException`。`required` 也擋不住。
- R19 把 null 列為三種要擋的內容之一,照這句寫的人會以為反序列化成型別就夠了。
- 降 minor:開了 nullable 時編譯器會報 CS8602。
- 歸因:有證據的原有漏查。這句修前版本已在(兩版 `grep -c JsonException` 都是 1),dotnet 行為與本次修補無關。

依據: repro: dotnet 9 主控台專案,`var x = JsonSerializer.Deserialize<R>("null"); Console.WriteLine(x.Name);`
```
warning CS8602: 可能 null 參考的取值
returned null=True
Unhandled exception. System.NullReferenceException
```

## F6 計劃指到 reference.md 裡不存在的小節

severity: minor
blocking: 否
引句:「鏡像段 `skills/lumos-design-loop/reference.md`〈rN-intake.md 收貨紀錄〉」
file: `docs/lumos-toolchain-knowledge/Projects/審查發現收成檢查規則_計劃.md:117`

- 在 `skills/lumos-design-loop/reference.md` 搜「rN-intake.md 收貨紀錄」是 0 筆,只有 `templates.md` 有這個標題。
- 實際那句被插在 reference.md〈一輪怎麼跑〉的第 4、5 步之間。
- 歸因:有證據的原有漏查(兩版 reference.md 都是 0 筆)。

依據: file: `skills/lumos-design-loop/reference.md:934`

## F7 指令總目錄的代碼審那列沒列 finding-rules

severity: minor
blocking: 否
引句:「是 112 個指令的總目錄:先看」
file: `skills/lumos-project-notes/commands/INDEX.md:39`

- reference.md 把總數改成 112,並叫人照 INDEX.md 找指令。
- `INDEX.md` 全檔搜 `finding-rules` 是 0 筆。照索引找的人看不到 06 子檔有這個指令。
- 歸因:有證據的原有漏查(兩版都是 0 筆)。

依據: file: `skills/lumos-project-notes/commands/INDEX.md:39`

## F8 新測試掛的條款號對不上,條款也沒綁它們

severity: minor
blocking: 否
引句:「經命令列跑:decide 的 --accept/--reject 不對調」
file: `scripts/test_lumos.py:227868`

- 計劃的 S10 是「三則真實發現的寫法」。新測試卻把 `--sarif` 寫檔、輸出消毒都標成 S10。
- 這次新增的行為(沒給目標回 2、輸出消毒、`--sarif`、stats 的沒抽到行數)沒有對應的驗收條款,預期值表也沒有。
- 新增的 7 支左右測試不在任何條款的 `[test:]` 裡。接手的人照條款找不到守它們的測試。
- 歸因:未判定(這些測試是修補新增的,修前沒有可比的案例)。

依據: file: `scripts/test_lumos.py:228018`

## F9 finding_seats 那條踩坑綁的測試碰不到審查帳

severity: minor
blocking: 否
引句:「PITFALL:審查帳的 finding_seats 鍵是編排者合併後的組編號」
file: `docs/lumos-toolchain-knowledge/Systems/審查發現收成規則.md:17`

- 它綁 `[test:t_finding_rules_read_findings]`。那支測試只驗席報告抽取,沒寫任何審查帳或 `finding_seats`。
- 有人日後用尾端數字把帳上處置接回席報告發現,這支測試不會紅。
- 歸因:未判定(本席未在修前版本另做對照)。

依據: file: `scripts/test_lumos.py:227485`

## F10 拒絕不可機械的類別後,--all 也看不到

severity: minor
blocking: 否
引句:「被拒的不列(`--all` 才列」
file: `scripts/lumos:55130`

- 輸入:`decide stale-text --reject …` 回「✓ 記下了」,接著 `candidates --all`。
- 走到:`if not mech or not r or r["loops"] < min_loops: continue` 排在拒絕判斷之前。
- 壞在:輸出只有「沒有新的規則候選」,沒有「已拒」段,看不到剛記的拒絕與理由。迴圈數低於門檻的類別也一樣。
- 歸因:未判定(沒在修前版跑同一案例)。

依據: file: `scripts/lumos:55130`

## 逐條判定

**pitfalls manifest**
- `open(` 資源題(manifest 的 54802 行,即 `_fr_read_head`):誤報,用的是 `with open`。
- 併發類(鎖、交易):範圍外,誤報。

**證據包**
- E23e44a927fc6(`scripts/lumos:54837`,資源):誤報,同一處 `with open`。
- 秘密掃描是 `not_checked`(off),不能當成「掃過沒事」。

**固定席**(本席只從自己的包與相關程式判,沒跑它們各自綁的合約測試)

| 節點 | 判定與理由 |
|---|---|
| lumos-cli-read | 不影響:沒動 `search` 的 superseded 濾網。 |
| guard-kill | 不影響:沒動 `guard kill` 的結束碼與 `--json`。 |
| design-loop | 不影響處置閘第五步;本次只在流程文件加一句標記寫法與 SEE 連結。 |
| bound-tests-gate | 不影響:沒動 `code-loop check`。 |
| lumos-cli-lifecycle | 不影響:沒動 re-inject 的 sentinel 邏輯。 |
| 測試假綠形態 | 有關聯:F2、F9 是「改壞了照綠」的情形,但不違反該節點那條還原翻紅合約的機制本身。 |
| pitfalls-code-loop、loop-convergence-recording | 不影響判定邏輯。 |
| 只列名的節點 | 未逐篇讀。 |

**新增殘留那一題**
- `359309ad..800b65d5` 沒改 `governance/residual-index.json`。
- `docs/.governance-log.jsonl` 新增的 33 行裡搜不到 residual。
- 所以我沒找到新增殘留,也就沒有「換編號重問」或「第二個代理是否另一人」可核對。機器那段寫的「推送新增了殘留」我沒找到對應資料。

**其他核對過、相符的**
- 29 類、三條規則 id、112 個頂層命令(ARCHITECTURE.md 兩處)。
- 在副本上 `check scripts/lumos` 是 72 處(34、35、3),與驗證紀錄一致;候選 18 類也一致。
- Issue 說 `_rg_hunks` 沒帶 `--no-textconv`,屬實。
- `stats` 現在的可機械/要判斷/未分類是 1563/2116/8004,計劃寫 1553/2112/8018;卷證持續增加,我不列為發現。

## 三問

**① 原問題的修復效果有何行為證據**

把修後的 `test_lumos.py` 放到修前版跑 `-k finding_rules`,得 167 passed、31 failed;修後同一指令 199 passed、0 failed。下列同一案例修前紅、修後綠:
- 檔名帶空白、`diff.noprefix`、textconv 記號檔。
- 英文詞界。
- `--sarif .` 的 traceback。
- 沒給目標卻印「沒有命中」。
- 分步補分隔符。
- 理由與 JSON 的控制字元。
- 修補根因只算讀得懂的紀錄。

大函式效能那支在修前超過 180 秒逾時,修後約 1 秒。

**② 正常、錯誤與相鄰路徑是否仍成立**
- 上列測試涵蓋的路徑在修後通過。
- 相鄰路徑有兩處兩版對照顯示變差:反引號標記(F1)與計劃內文數字(F4)。
- 其他沒做兩版對照的路徑,我判未判定,不保證整體無回歸。

**③ 新發現的同一案例修前、修後各是什麼**

| 發現 | 修前 | 修後 |
|---|---|---|
| F1 | 標記算進類別 | 靜默丟掉 |
| F2 | 原樣印 ESC | 有跳脫,但沒測試守 |
| F3 | 同一句已在,壞範圍回 2 | 又多了回 2 的情形 |
| F4 | 一致(1293/508) | 不一致(表是 1363/551) |
| F5、F6、F7 | 已存在 | 仍在 |
| F8、F9、F10 | 未判定 | 仍在 |

實驗目錄 `/tmp/lumos-seat-work/code-審查發現收成檢查規則/整合-sonnet56` 已刪;repo 內沒有改任何檔。

最高等級是 major。
