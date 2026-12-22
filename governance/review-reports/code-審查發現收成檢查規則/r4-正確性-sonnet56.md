severity: major

## F1 `--diff` 在 `--repo` 指到子目錄(或設了 `GIT_LITERAL_PATHSPECS=1`)時整段查不到,卻說「範圍裡沒改到 Python 檔」
severity: major
blocking: 是
引句:「part = _ns_diff(repo_root, rng, "--", *[":(literal)" + x for g in groups[k:k + 200] for x in g], timeout=120)」

file: `scripts/lumos:55739`

- **輸入**:repo 裡有 `sub/x.py`,最後一次提交加了沒補分隔符的 `src.startswith(root)`,在 repo 根跑 `check --diff HEAD~1..HEAD --repo sub`。
- **走到哪裡**:`_fr_diff_py_paths` 的 `--name-status` 回的是相對 git 頂層的路徑 `sub/x.py`。
- **壞在哪**:`git -C sub diff -- :(literal)sub/x.py` 的路徑規格相對 `sub/` 解讀,變成 `sub/sub/x.py`,差異是空的。輸出「沒有可檢查的 Python 檔(範圍裡沒改到 Python 檔)」,rc 0。
- **修前**:同一指令報出 1 處。修前是不帶路徑取整段差異,所以不受影響。
- **第二個觸發條件**:環境有 `GIT_LITERAL_PATHSPECS=1` 時,在 repo 根跑也得到同樣的假結果,因為 `:(literal)` 被當成檔名的一部分。
- **測試缺口**:`t_finding_rules_diff_only_python` 只在頂層跑,抓不到這個。
- **修向**:用 `:(top,literal)`,並處理 literal pathspec 環境變數。這一句沒有實測。

歸因:有證據的修復回歸。兩版同一個臨時 repo、同一指令:修前 214c70c5 報 `sub/x.py:2`;修後 34888c5b 說沒改到 Python 檔。不帶 `--repo`、在 `sub/` 裡跑,兩版都報 1 處。`GIT_LITERAL_PATHSPECS=1` 只跑了修後版。

依據: repro: python3.14 <副本>/scripts/lumos finding-rules check --diff HEAD~1..HEAD --repo sub
```
-- before
審查常挑的寫法,這裡有 1 處(只報不擋,誤報由讀的人判):
  sub/x.py:2  fr/path-prefix-startswith  路徑用 startswith 比前綴、比較對象沒補分隔符:…
-- after
沒有可檢查的 Python 檔(範圍裡沒改到 Python 檔),三條規則都沒跑。
```

## F2 只刪行的 Python 改動被說成「範圍裡沒改到 Python 檔」
severity: minor
blocking: 否
引句:「_fr_out("沒有可檢查的 Python 檔" + ("(範圍裡沒改到 Python 檔)" if diff and not skipped else "") + ",三條規則都沒跑。")」

file: `scripts/lumos:55900`

- **輸入**:一次提交只刪掉 `x.py` 裡的兩行 `isinstance` 防護(`x.py | 2 --`)。
- **走到哪裡**:`_fr_diff_targets` 因為沒有新增行而略過這支,`todo` 與 `skipped` 都是空的,`done` 是 0。
- **壞在哪**:輸出斷言「範圍裡沒改到 Python 檔」,事實是改了。這句會被貼進代碼審的前置紀錄。刪掉整支 `.py` 或純改名也走同一條。
- **修向**:改說「沒有新增或改寫的 Python 行」。

歸因:有證據的修復回歸(這句假話是修補新增的)。同一案例修前輸出「三條規則都沒有命中(只看範圍裡改到的行)」,修後輸出上面那句。

依據: repro: python3.14 <副本>/scripts/lumos finding-rules check --diff HEAD~1..HEAD
```
沒有可檢查的 Python 檔(範圍裡沒改到 Python 檔),三條規則都沒跑。
 x.py | 2 --
```

## F3 直線覆寫的前一次 `json.loads` 現在也被報「取值或走訪」
severity: minor
blocking: 否
引句:「uses = qline[i:j] if j > i else qline[i:i + 1]     # 各段互不重疊,切片總共線性;這段是空的就取後面第一個」

file: `scripts/lumos:55578`

- **輸入**:`d = json.loads(a)`、`log(d)`、`d = json.loads(b)`、`return d["k"]`,中間沒有分支。
- **走到哪裡**:第一次讀取那段沒有取值,於是借用後面第一個取值,也就是第二次讀取之後的 `d["k"]`。
- **壞在哪**:第 3 行被報「取值或走訪」,但它的值在任何取值之前就被覆寫了。docstring 給的理由是兩條分支都讀,這個案例沒有分支。
- **影響**:規則只報不擋,代價是多一條誤報。

歸因:有證據的修復回歸。同一檔修前只報 `o.py:5`,修後報 `o.py:3` 和 `o.py:5`。

依據: repro: python3.14 <副本>/scripts/lumos finding-rules check o.py
```
(before) o.py:5  fr/json-shape-unchecked
(after)  o.py:3  fr/json-shape-unchecked
         o.py:5  fr/json-shape-unchecked
```

## F4 計劃〈做法〉仍寫「超過上限時只解析改到的頂層陳述」,跟程式與同篇其他段落相反
severity: minor
blocking: 否
引句:「帶 `--diff` 時語法單元超過上限就只解析碰到改到的行的頂層陳述」

file: `docs/lumos-toolchain-knowledge/Projects/審查發現收成檢查規則_計劃.md:124`

- **現況**:這次修補刪掉了那條路(`_fr_top_spans`、`_fr_chunk`),`_fr_cap_source` 超過上限一律不解析。
- **矛盾**:同一篇的 S18 預期值寫「不解析改到的區塊」,REVISIT 行寫這個做法「代碼審 r3 已否決」。
- **後果**:下一個照〈做法〉第 8 項讀的人,會以為超大檔在 `--diff` 下仍有檢查。

歸因:有證據的修復回歸。修前版本的 `_fr_cap_source(src, changed)` 確實只解析改到的區塊,修補改了行為,這段沒跟著改。查證是讀兩版的 `scripts/lumos` 與修後版的計劃檔。

依據: file: `docs/lumos-toolchain-knowledge/Projects/審查發現收成檢查規則_計劃.md:124`

## 逐條判定

**pitfalls manifest 與證據包**
- `open(` 資源題(manifest 第 54802 行、證據 `Ecc29e1834fae`):誤報。`_fr_read_head` 用 `with open`,讀失敗回 None。
- 併發類:manifest 沒有列。
- 秘密掃描:證據包標 off(沒檢查),我沒有另外掃。

**固定席節點**
- `lumos-cli-read`:不影響,search 的 superseded 濾網沒被這段修補碰到。
- `guard-kill`:不影響,rc 優先序與 `--json` 單行輸出沒改。
- `design-loop`:不影響,處置閘沒改。
- `bound-tests-gate`:不影響,閘的判定沒改。
- `lumos-cli-lifecycle`:不影響,re-inject 沒改。
- `測試假綠形態`:新測試在修前版上多數會紅(見三問),沒有發現現場走不到的還原翻紅釘。
- `pitfalls-code-loop`、`loop-convergence-recording`:修補沒改它們宣稱的行為。
- 只列名的節點:我沒有逐篇打開,未判定。
- 修補另外改了共用的 `_escape_log_guard`,逃逸帳的三個呼叫端(撤回、手動記、決策帳)現在多擋「父資料夾是捷徑」。`t_finding_rules_log_dir_symlink` 修後綠、修前紅。我沒有發現正常路徑被誤擋。

**殘留逐條**
- `359309ad..34888c5b` 之間 `governance/residual-index.json` 沒有變動。
- `docs/.governance-log.jsonl` 新增的列裡沒有 `residual-ask`。
- 所以沒有新增殘留可答,也就沒有「換編號重問」或「換代理」的對象。

**角色卡**:尾端沒有附卡,略過。

## 三問

做法:把修後版的 `scripts/test_lumos.py` 分別對兩版的 `scripts/lumos` 跑 `-k finding_rules`(Python 3.14)。修後 34888c5b 是 260 過、0 敗;修前 214c70c5 是 228 過、31 敗,含 2 支逾時。

**① 原問題的修復效果(repair,兩版同一案例)**

| 案例 | 修前 | 修後 |
|---|---|---|
| 空樹縮寫當起點、終點是樹 | 紅 | 綠 |
| if/else、try/except、條件覆寫兩次讀取都報 | 紅(只報後一次) | 綠 |
| 同一行重複 8000 次 json 指派 | 紅(34 秒) | 綠 |
| 標題後 20 萬空白 | 逾時 | 綠 |
| 決策帳與逃逸帳的資料夾是捷徑 | 紅(寫到外面) | 綠 |
| 一支都沒檢查時不說沒有命中 | 紅 | 綠 |
| 粗體、引用、勾選框、表格、• 開頭的標記 | 紅 | 綠 |
| 數語法單元到上限就停 | 紅(數了 824 個) | 綠 |
| 只取 Python 差異、分批讀、引號二進位檔 | 紅 | 綠 |

這些只證明測試釘住的案例修好了。超大輸入的記憶體與耗時數字我沒有重量,未判定。

**② 正常、錯誤與相鄰路徑(preserve)**
- `--diff` 在 repo 根、或在子目錄不帶 `--repo` 跑:兩版都報同一處,成立。
- `--diff` 帶 `--repo <子目錄>`:不成立,見 F1。
- 迴圈裡同一行指派再取值(`d = json.loads(x)` 後 `d.get`):兩版輸出相同。
- 三個點的範圍(`HEAD~1...HEAD`):修前接受,修後 rc 2。這是計劃與測試寫明的刻意改動。
- 只刪行的改動:訊息變成假話,見 F2。
- 單行 20 萬到 80 萬個語法單元的斷詞:修後耗時隨大小線性(0.08、0.16、0.32 秒),沒有修前對照。

**③ 新發現的同一案例兩版結果**
- F1:修前報 1 處,修後 0 處。
- F2:修前說沒有命中,修後說沒改到 Python 檔。
- F3:修前 1 條,修後 2 條。
- F4:修前文件與程式一致,修後相反。

我沒有對整體做無回歸保證。臨時目錄已用指定的字面路徑刪除,repo 內沒有改任何檔。

最高等級是 major。
