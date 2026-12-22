severity: major

## F1 同名第二次 json 指派讓第一次讀取漏報,`--diff` 整個不報
severity: major
blocking: 是
引句:「stop = apos[k][0] if k < len(apos) else None              # 同名的下一次 json 指派那一行為止」
file: `scripts/lumos:55569`
- 輸入:同一個函式裡,`if flag: d = json.loads(a)`、`else: d = json.loads(b)`,分支後面 `return d['k']`。範圍裡只改到第一個分支那行。
- 走法:第一個呼叫找到下一次 json 指派(else 那行)當停點。後面的 `d['k']` 在停點之後,所以 `uses` 是空的,這次呼叫不報。第二個呼叫有報,但它的行集合不含改到的那行。
- 結果:`--diff` 印「三條規則都沒有命中」,實際上改到的那行結果沒驗形狀就取值。
- 後備寫法同樣漏報:`d = json.loads(a)`、`if not d: d = json.loads(b)`、`return d['k']`。`try/except ValueError` 裡重讀也是同一形狀(這一種我沒單獨跑)。
- 函式的說明寫「不分支的簡化寫法只能寧可多報」,這裡反而少報。
- 歸因:有證據的修復回歸。兩版 `_fr_check_source` 跑同一段原始碼,另跑端到端 `check --diff`,結果如下。
依據: repro: 分別用 800b65d5 與 214c70c5 的 scripts/lumos 跑 `_fr_check_source` 與 `finding-rules check --diff HEAD~1..HEAD`(第二個提交把 `d = {}` 改成 `d = json.loads(a)`)
```
if-else  before [(5, [5, 8]), (7, [7, 8])] []
if-else  after  [(7, [7, 8])] []
fallback before [(4, [4, 7]), (6, [6, 7])] []
fallback after  [(6, [6, 7])] []
e2e before 0  審查常挑的寫法,這裡有 1 處 … x.py:5  fr/json-shape-unchecked
e2e after  0  三條規則都沒有命中(只看範圍裡改到的行)。
```

## F2 三點範圍右端以 - 開頭,仍然進到 git merge-base
severity: minor
blocking: 否
引句:「if any(part.strip().startswith("-") for part in rng.split("..")):」
file: `scripts/lumos:55812`
- 輸入:`--diff HEAD...--all` 或 `HEAD...--output=x.txt`。
- 走法:`split("..")` 得到 `['HEAD', '.--all']`,第二段以 `.` 開頭,檢查放行。接著 `_diff_range_ends` 執行 `git merge-base HEAD --all`。
- 結果:說明寫「任一段以 - 開頭的在拆範圍之前就擋」,右端實際沒擋到。最後由 `rev-parse` 擋下(rc 2),merge-base 沒有會寫檔的選項,所以目前沒有實害。
- 新測試只測了左端的三點寫法 `--output=x.txt...HEAD`。
- 歸因:未判定。讀修前程式,它只檢查整串開頭,應該同樣放行;修前版我沒實跑這個案例。
依據: repro: 攔截 `subprocess.run` 後呼叫 `_fr_range_ends(root, "HEAD...--all")`
```
HEAD...--all git 認不得範圍 'HEAD...--all' 的 '--all' [['merge-base', 'HEAD', '--all'], [..., 'rev-parse', '--verify', '--quiet', 'HEAD^{tree}'], [..., '--all^{tree}']]
```

## F3 原本認得的幾種標記寫法,現在無聲丟掉
severity: minor
blocking: 否
引句:「標記要自成一行;反引號只是格式,拿掉後照算」
file: `scripts/lumos:54947`
- 輸入:收貨紀錄寫 `- [ ] 機檢:…`、`**機檢:… …**`、`> 機檢:…`、`- **機檢:** …` 或 `• 機檢:…`。
- 走法:`_FR_TAG_RE.match` 不中就 `continue`,不會進「對不到的明確標記」清單。
- 結果:人以為標了,類別統計沒算到,也沒有任何提示。
- 歸因:有證據的修復回歸。修前用 `search`,修後用 `match`。
依據: repro: 兩版的樣式各對同一行比對
```
'- [ ] 機檢:perf 席-m#F1' before True after False
'**機檢:perf 席-m#F1**' before True after False
'> 機檢:perf 席-m#F1' before True after False
'- **機檢:** perf 席-m#F1' before True after False
'• 機檢:perf 席-m#F1' before True after False
```

## F4 超限分段時,大常數表讓無關的小改動整支不檢查,訊息還指錯地方
severity: minor
blocking: 否
引句:「if kind != "other" or any(ln <= x <= end for x in changed):」
file: `scripts/lumos:55682`
- 輸入:檔案頂層有超大的 `T = [1, 1, …]`(產生出來的資料檔最常超過上限),只改到後面一個兩行函式。
- 走法:常數指派不管多大一律保留,`kept` 超過上限。
- 結果:整支不檢查,訊息說「改到的頂層區塊合計語法單元」超限,但改到的區塊很小。
- 歸因:未判定。分段是這次新增的,修前沒有同一條路。
依據: repro: `_FR_MAX_TOKENS=60`,100 項常數表加一個小函式,`changed={4}`
```
([], [{'file': 't.py', 'why': '改到的頂層區塊合計語法單元 226 個,超過上限 60'}])
```

## F5 超限分段丟掉條件式 import,改到的 json 取值無聲漏報
severity: minor
blocking: 否
引句:「if first in ("import", "from"):」
file: `scripts/lumos:55703`
- 輸入:超限的大檔,頂層是 `try: import json / except ImportError: json = None`,改到後面的 `return json.loads(s)['k']`。
- 走法:整個 try 被歸為 `other`,沒改到就換成空行,`json.loads` 解析不出來。
- 結果:沒有命中,也沒有列進「沒檢查」。同一段原始碼不分段時會報。
- 歸因:未判定。上限是調小後測的,沒用真的超限大檔跑兩版。
依據: repro: 同上做法,`changed={最後一行}`
```
cond-import ([], [])
uncapped ['fr/json-shape-unchecked']
```

## F6 分段的行號對齊沒有測試守著
severity: minor
blocking: 否
引句:「# 只照 \n 切:splitlines 另把換頁、\u2028 這類也當換行,行號會跟斷詞器對不上」
file: `scripts/lumos:55686`
- 改壞方式:把 `src.split("\n")` 換成 `src.splitlines()`。
- 結果:`-k t_finding_rules` 沒有任何測試因此變紅。帶換頁字元的超限大檔,改到的行會對錯位置。
- 歸因:未判定(新增程式,修前沒有)。
依據: repro: 在副本同時套這個改壞與 F2 右端檢查的另一個改壞,跑 `test_lumos.py -k t_finding_rules`
```
✗ S11 範圍一端以 - 開頭擋下、不交給 git(--output=x.txt...HEAD)   ← 只有另一個改壞翻紅
231 passed, 1 failed
```

## F7 註解裡的斷詞耗時跟實測差很多
severity: minor
blocking: 否
引句:「# 讀檔與斷詞的上限(斷詞 16MB 約 1.4 秒、14MB 記憶體)」
file: `scripts/lumos:54756`
- 輸入:16MB 密集短行(`a=1`)。
- 結果:實測斷詞 9.9 秒與 18.5 秒(兩次,機器有負載)。長行內容的 16MB 是 0.7 秒。
- 影響:32MB 上限下,密集檔光斷詞就要數十秒;拿這個註解估時間會估錯。
- 歸因:未判定。
依據: repro: `tokenize.generate_tokens` 跑兩種 16MB 輸入
```
dense 16777216 16777217 9.9
prose 16944972 838861 0.7
tokenize16MB 16777217 18.5
```

## 三問

**① 原問題的修復效果有何行為證據**

做法是用修後的測試檔分別配兩版 `scripts/lumos` 跑 `-k t_finding_rules`。修後 232 過 0 敗;配修前程式 205 過 19 敗。以下同一案例修前紅、修後綠:

| 案例 | 修前 | 修後 |
|---|---|---|
| 同名重複指派 30000 組 | 超過 180 秒逾時 | 5.9 秒通過 |
| 空樹當起點 | rc 2 | 通過 |
| BOM 檔(`--diff` 與給路徑) | 語法錯誤 | 照報 |
| 二進位 `.py` | 沒列出 | 列進沒檢查 |
| 「沒抽到」計數 | 2 | 1 |
| 決策帳是符號連結 | rc 0,寫進外部檔 | 擋下 |
| 拒絕不可機械類別後 `--all` | 看不到 | 列出 |
| 類別表換行、stderr 的 ESC | 紅 | 通過 |
| 行首反引號標記 | 漏算 | 照算 |
| regexp、surrogateescape 分類 | 空 | 命中 |
| 批次讀取 | 紅 | 通過 |

`HEAD..--output=x.txt` 那條修前也擋(rc 2),只是訊息文字不同,不算行為修復證據。語法單元上限在修前沒有對應常數,只能看到修後通過;原本「密集短行吃爆記憶體」我沒重現,留未判定。

**② 正常、錯誤與相鄰呼叫路徑是否仍成立**
- JSON 規則的既有行為不成立,見 F1。標記解析也有退化,見 F3。
- `_escape_log_guard` 的另兩個呼叫端:修後 `-k t_escape` 126 過 0 敗。修前沒跑,兩版比較留未判定。
- finding-rules 其他路徑:修後 232 條全過。這不代表整體沒有回歸。

**③ 新發現同一案例的兩版結果**

F1 與 F3 有兩版實跑(見各條)。F2、F4、F5、F6、F7 留未判定,原因寫在各條。

## 逐條判定

**pitfalls 清單與證據包**
- `r1-manifest.json` 的 `open(` 一條:誤報。`_fr_read_head` 用 `with open` 讀,提早回傳也會關。
- `E571e27abc06f`(資源,`scripts/lumos:54851`):誤報,同上。
- 證據包另記秘密掃描沒跑(`off`),這一項沒有人檢查過。
- 併發類題目:判範圍外。

**固定席節點**

以下「不影響」的依據是:修補差異沒有改到它描述的函式或行為。

| 節點 | 判定 |
|---|---|
| lumos-cli-read(search 預設排除已作廢) | 不影響,沒動 search |
| guard-kill(回傳碼順序、`--json` 純淨) | 不影響 |
| design-loop(處置閘第五步) | 不影響 |
| bound-tests-gate | 不影響,沒動合約測試的跑法 |
| lumos-cli-lifecycle(re-inject 保留區塊外內容) | 不影響 |
| 測試假綠形態 | 修前紅、修後綠的案例如上表;覆蓋缺口見 F6 與 F2 |
| pitfalls-code-loop、loop-convergence-recording | 不影響 |
| 只列名的其餘節點(含各計劃) | 沒逐篇打開。修補碰到的共用函式裡,只有 `_escape_log_guard` 改了行為(多 `label`、路徑改成跳脫後印出),相關測試通過 |

**新增殘留**

沒有。治理帳在這段範圍新增的 41 列裡,我看到的是規格閘、設計迴圈、簽核、放行等紀錄,沒有 `residual-ask` 列;`governance/residual-index.json` 沒有差異。

**其他**

派工沒附角色卡,這項略過。我的暫存目錄已依指定的字面指令刪除,repo 內沒有改任何檔。

最高等級是 major(F1),其餘六條是 minor。
