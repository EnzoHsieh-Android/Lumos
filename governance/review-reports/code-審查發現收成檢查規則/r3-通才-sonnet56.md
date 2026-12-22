severity: major

## F1 同名的下一次 json 指派在另一條分支時,前一次讀取整個不報

severity: major
blocking: 是

引句:「while k < len(lst) and not _fr_is_json_call(sx, lst[k][3]):」

file: `scripts/lumos:55567`

失敗場景:
- 輸入是 `if c: cfg = json.loads(a)`、`else: cfg = json.loads(b)`,之後 `return cfg["k"]`。
- `_fr_rule_json_assigned` 把 else 裡的指派當成第一次讀取的停點,分支外的取值行號超過停點。第一個呼叫因此一筆使用都沒有,不報。
- `--diff` 只改到第一條分支時,第二個呼叫的命中行不含改動行,整次輸出「沒有命中」。修前版本報得出來。
- `try: cfg = json.loads(a)` 加 `except: cfg = json.loads(b)` 同樣漏掉第一個。
- `data = json.loads(x)` 後接 `if y: data = json.loads(y)`,再取值,也同樣漏掉第一個。
- 同一函式的說明寫了「兩條分支都可能流到後面的取值」,所以改設成 `{}` 不算停點。改設成另一個 `json.loads` 卻算停點。
- 現有的線性與 except 測試沒有「兩條分支都讀 json」的案例。

歸因:有證據的修復回歸。兩版對同一案例跑 `_fr_check_source`:修前三例都報兩筆(例 if/else 在第 4、6 行),修後只剩第 6 行。`check --diff` 端到端的結果如下。

依據: repro: 暫存 repo 裡第一版 `x.py` 的 if 分支是 `cfg = {}`、else 是 `cfg = json.loads(b)`、最後 `return cfg["k"]`;第二版只把 if 分支改成 `cfg = json.loads(a)`;兩版工具各跑 `python3.14 <版本>/scripts/lumos finding-rules check --diff HEAD~1..HEAD --repo <demo>`

```
== old
審查常挑的寫法,這裡有 1 處(只報不擋,誤報由讀的人判):
  x.py:5  fr/json-shape-unchecked  JSON 讀進來沒驗形狀就取值或走訪:內容是清單、字串或 null 時會丟例外;先 isinstance 檢查型別
== new
三條規則都沒有命中(只看範圍裡改到的行)。
```

## F2 `A...-x` 形式繞過開頭減號檢查,選項照樣交給 git merge-base

severity: minor
blocking: 否

引句:「if any(part.strip().startswith("-") for part in rng.split("..")):」

file: `scripts/lumos:55812`

失敗場景:
- 輸入 `--diff 'HEAD...--independent'`。用 `split("..")` 切出來是 `HEAD` 和 `.--independent`,第二段以點開頭,檢查放行。
- `_diff_range_ends` 改用 `...` 切,把 `--independent` 原樣交給 `git merge-base`。
- 最後由 `rev-parse` 擋成「認不得範圍」,rc 2。`merge-base` 沒有寫檔選項,我沒找到實際損害。
- 函式說明寫「任一段以 - 開頭的在拆範圍之前就擋(…不能讓選項先進去)」,對 `...` 右端不成立。
- 測試只放了左端的 `--output=x.txt...HEAD`。

歸因:有證據的原有漏查。兩版加 `GIT_TRACE` 跑同一指令,都出現同一行 merge-base;修補宣稱要擋,但沒擋到。

依據: repro: `GIT_TRACE=<檔> python3.14 scripts/lumos finding-rules check --diff 'HEAD...--independent'`,再 `grep merge-base <檔>`

```
擋下:git 認不得範圍 'HEAD...--independent' 的 '--independent'
old rc=2
... trace: built-in: git merge-base HEAD --independent
new rc=2
... trace: built-in: git merge-base HEAD --independent
```

## F3 不在行首的標記現在靜靜丟掉,計劃仍寫「一行含」

severity: minor
blocking: 否

引句:「要在行首(可帶清單記號);句中引述的寫法不算」

file: `scripts/lumos:54823`

失敗場景:
- 收貨紀錄寫 `**機檢:perf a#F1**`、`**機檢:**perf a#F1` 或表格列 `| 機檢:perf a#F1 |`。
- 修前版本認得這三種寫法。修後 `match` 不中,既不算進類別,也不列進「對不到的明確標記」,寫的人看不出標記沒生效。
- 本計劃〈名詞〉與〈範圍〉第 4 項仍寫「一行含 `機檢:`」「含 `機檢:` 的行」(計劃筆記第 112、120 行),沒有寫「要在行首」。

歸因:有證據的修復回歸(可接受的寫法變窄)。兩版對同一批字串套各自的比對式:

依據: repro: 載入兩版 `_FR_TAG_RE`,修前用 `search`(先去反引號),修後用 `match`

```
../old '**機檢:**perf a#F1' True
../old '**機檢:perf a#F1**' True
../old '| 機檢:perf a#F1 |' True
../new '**機檢:**perf a#F1' False
../new '**機檢:perf a#F1**' False
../new '| 機檢:perf a#F1 |' False
```

## F4 超大檔只解析改到的區塊時,頂層 try/if 裡的 import 被丟掉且不提示

severity: minor
blocking: 否

引句:「if kind != "other" or any(ln <= x <= end for x in changed):」

file: `scripts/lumos:55682`

失敗場景:
- 檔案超過 150 萬個語法單元(`scripts/test_lumos.py` 實測 2,822,093 個),走 `--diff`。
- 頂層是 `try: import json` 加 `except ImportError: json = None`,這段被歸成 other。改動不在這段裡,它就被換成空行。
- 改到的函式裡的 `json.loads(s)['k']` 解析不出是 json 模組,結果是 0 命中,也沒有「沒檢查」。
- `if X: import …` 同理。

歸因:有證據的原有漏查不適用,屬修補新增路徑的缺口,回歸與否未判定。修前版本對超過 10MB 的檔是列進「沒檢查」(由程式碼讀出,沒有用同一案例實跑)。

依據: repro: 把 `_FR_MAX_TOKENS` 調成 60,原始碼是上述 try import、`def f(s): return json.loads(s)['k']`、再加 40 個空函式,`changed={7}`

```
chunk try-import ([], [])
full [(7, 'fr/json-shape-unchecked')]
```

## 逐條判定

**manifest 與證據包**
- `open(` 資源題(證據 E571e27abc06f):誤報。`_fr_read_head` 用 `with open` 開檔。
- 併發類題目:範圍外,標誤報。
- 秘密掃描是 off,沒有檢查到,不算乾淨。

**固定席節點**
- lumos-cli-read:不影響。`search` 的 superseded 濾網沒被碰到。
- guard-kill:不影響。結束碼與 `--json` 的程式沒改。
- design-loop:不影響。處置閘第五步沒改。
- bound-tests-gate:不影響。綁定測試的執行邏輯沒改;改名的測試在規格閘留痕裡用的是新名。
- lumos-cli-lifecycle:不影響。re-inject 沒改。
- 測試假綠形態:本次新測試多數在修前會紅(見下),沒看到違反。F1、F2 是案例沒涵蓋。
- pitfalls-code-loop、loop-convergence-recording:不影響。簿記清單只多一本決策帳。
- `_escape_log_guard` 加了 `label`:預設值讓逃逸帳的訊息文字不變,只是路徑多過一次跳脫。
- 只列名的其餘節點:沒逐篇讀,未判定。

**圖譜鏡頭「新增殘留」**
我用 `git diff 359309ad..HEAD` 查:`governance/residual-index.json` 沒有變動,治理帳新增行裡沒有 `residual` 字樣。所以沒有要逐條回答的殘留,「換編號重問」與「第二個代理」兩題沒有對象。

**其他**
- `--diff` 改成整批讀 blob,沒有設總量上限。我沒有量測,不列為發現。
- 角度 2、4、5、7、8:除上列外沒有講得出具體失敗情境的候選。

## 三問

**① 原問題的修復有何行為證據**
把修後的 `test_lumos.py` 放到修前版本(800b65d5)跑 `-k finding_rules`,結果 205 過、19 敗;修後版本(214c70c5)232 過、0 敗。同一案例兩版結果如下:

| 案例 | 修前 | 修後 |
|---|---|---|
| 空樹當起點 | 擋成認不得範圍 | 照報 |
| 開頭有 BOM | 語法錯誤 | 照報 |
| 二進位 `.py` | 不列 | 列進沒檢查 |
| 決策帳是符號連結 | 寫進連結指的檔 | 不寫 |
| 同名重複指派 30000 組 | 超過 180 秒逾時 | 通過 |
| 行首反引號標記 | 不算 | 算 |
| 類別表換行、stderr 裡的 ESC | 原樣或跳脫錯 | 正確 |
| 拒絕的類別 `--all` | 看不到 | 列出 |
| 批次讀取 | 逐檔讀 | 一次讀完 |
| 長英文詞變形 | 不算 | 算 |

語法單元上限在修前沒有 `_FR_MAX_TOKENS`,測試跑不起來,修前結果未判定。

**② 修補處的正常、錯誤與相鄰路徑是否仍成立**
- 修後的 finding_rules 子集全過。
- 修後對 `359309ad..214c70c5` 實跑 `check --diff` 正常出結果,命中 13 處。
- `test_lumos.py` 的分塊解析約 4 秒、峰值記憶體約 600MB。
- 相鄰路徑不成立的有 F1(分支讀 json)與 F3(標記寫法)。
- 逃逸帳的相關測試和全套我沒跑,整體有無回歸未判定。

**③ 新發現在修前、修後的結果**
- F1:修前報、修後不報。
- F2:兩版相同。
- F3:修前認得、修後不認得。
- F4:修前版本對這種超大檔的行為只由程式碼讀出,未實跑,未判定。

**暫存**
我那一層(`/tmp/lumos-seat-work/code-審查發現收成檢查規則/通才-sonnet56`)已刪。在修前副本跑紅測試時,測試執行器另外保留了 `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-la2wlhvj`。派工限定我只能刪自己那一層,所以沒動它,請編排者決定是否刪除。

最高等級是 major(F1),其餘三條是 minor。
