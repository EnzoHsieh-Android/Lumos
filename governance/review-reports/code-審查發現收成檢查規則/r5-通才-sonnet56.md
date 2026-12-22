severity: major

## F1 同名重複讀 json 且中間沒取值時變成平方時間,守線性的測試照綠

severity: major
blocking: 是
引句:「if isinstance(lst, list) and any(x is a for x in lst):」
file: `scripts/lumos:55901`(`_fr_same_block`,由 `_fr_rule_json_assigned` 呼叫)

失敗場景:
- 輸入:同一個函式裡連續多行 `x = json.loads(a)`,中間沒有對 `x` 取值。
- 路徑:每次讀取的取值段都是空的,進入新加的 `_fr_same_block` 分支。它對整串陳述做兩次線性掃描,總共是 O(N²)。
- 實測:2 萬行修前 2.1 秒、修後 15.1 秒。6 萬行修前 4.1 秒、修後 165.8 秒。
- 6 萬行仍在語法單元上限內,所以不會被列進「沒檢查」。
- `t_finding_rules_dup_assign_linear` 的兩組長輸入都不走這條路:每次 `json.loads` 後面緊跟一次取值,取值段非空。`-k finding_rules` 是 275 passed、0 failed。
- 這打破了函式說明裡「同名重複寫幾千次也是線性」的宣稱,以及 [S18] 的不平方爆炸要求。

歸因:有證據的修復回歸。同一份輸入分別用 `34888c5b` 與 `1fd7951ef` 的 `scripts/lumos` 跑,數字如上。

依據: repro: `python3.14 -c "print('import json\ndef f(a):'); [print('    x = json.loads(a)') for i in range(60000)]" > big.py; /usr/bin/time -p python3.14 <lumos> finding-rules check big.py --repo <任一 git repo>`
```
修前 34888c5b : 三條規則都沒有命中(檢查了 1 支)。 real 4.14
修後 1fd7951ef: 三條規則都沒有命中(檢查了 1 支)。 real 165.77
```

## F2 「同一串陳述就一定被蓋掉」不成立,原本報得到的寫法現在漏掉

severity: minor
blocking: 否
引句:「uses = []                  # 下一次讀取跟這次在同一串陳述裡、中間沒有分支:這次的值一定被蓋掉」
file: `scripts/lumos:55894`

失敗場景:
- `x = json.loads(a)`、`x += json.loads(b)`、`return x["k"]`:第一次的值沒有被蓋掉,而 `+=` 那次讀取本身不會被檢查。修前報第 5 行,修後整支「都沒有命中」。
- 迴圈裡 `cfg = json.loads(s)`、`if s: break`、`cfg = json.loads("{}")`,迴圈後取值:第一次的值經 `break` 流到後面。修前報第 6、9 行,修後只報第 9 行。
- try 本體裡兩次讀取,中間的呼叫丟 `OSError` 被接住後取值:修前報第 6、8 行,修後只報第 8 行。
- 後兩種在 `--diff` 只改到第一次讀取那一行時,會完全漏報。
- 函式說明只提到中間 return 或丟例外,並說前一句的值更到不了後面。try 接住例外時這句不成立。

歸因:有證據的修復回歸。三支小檔在兩版各跑一次,結果如下。

依據: repro: `python3.14 <lumos> finding-rules check aug.py`(另兩支同法:`brk.py`、`tr.py`)
```
aug 修前: 1 處 aug.py:5      修後: 三條規則都沒有命中(檢查了 1 支)
brk 修前: 2 處 :6 :9         修後: 1 處 :9
tr  修前: 2 處 :6 :8         修後: 1 處 :8
```

## F3 只改 Makefile 或 LICENSE 時,被說成「範圍裡的 Python 檔只有刪行」

severity: minor
blocking: 否
引句:「if diff and had_py:     # 有改到 Python 檔、只是沒有新增行(只刪行、純改名、只改權限):不說成沒改到」
file: `scripts/lumos:56269`(旗標設在 `_fr_check_diff`,`scripts/lumos:56076`)

失敗場景:
- 範圍裡只在 `Makefile` 新增一行,沒有任何 Python 檔。
- `_fr_py_candidate` 把所有沒副檔名的檔都算候選,所以 `seen["py"]` 被設成真。
- 內容判定它不是 Python,`checked` 是 0,於是印出「Python 檔只有刪行、改名或改權限,沒有新增或改寫的行」。
- 兩件事都是假的:沒有 Python 檔,而且有新增行。技能文件要求把這段結果貼進前置紀錄。

歸因:有證據的修復回歸。

依據: repro: `python3.14 <lumos> finding-rules check --diff HEAD~1..HEAD --repo <只在 Makefile 加一行的 repo>`
```
修前: 沒有可檢查的 Python 檔(範圍裡沒改到 Python 檔),三條規則都沒跑。
修後: 沒有可檢查的 Python 檔(範圍裡的 Python 檔只有刪行、改名或改權限,沒有新增或改寫的行),三條規則都沒跑。
```

## F4 新的符號連結與大小過濾在大範圍或 NFD 檔名時默默失效

severity: minor
blocking: 否
引句:「items = _ls_tree_items(top, right, spec=[g[-1] for g in groups], timeout=120)」
file: `scripts/lumos:56110`

失敗場景:
- 取差異有分批(每批 200 組),這裡卻把全部路徑一次放上命令列。
- 6001 個 Python 路徑(路徑字元合計約 1.14MB)時,`_ls_tree_items` 回 `None`。所有檔都被照留,超過單檔上限的與符號連結都不再剔除,也沒有任何提示。
- 同一範圍裡的 `.py` 符號連結被算進「檢查了 6001 支」。只取最後 100 個路徑時,它會正確列進沒檢查。
- 另一條路:這個呼叫沒帶 `core.precomposeunicode=false`。macOS 上 NFD 檔名的 `.py` 符號連結比不到,修後印「三條規則都沒有命中(檢查了 1 支)」。
- 大小過濾失效是依程式推得的:同一個 `None` 分支讓 `sizes` 不查。我沒有另造超大檔實跑。後面讀內容時仍有單檔上限,但整份差異會先進記憶體。

歸因:有證據的原有漏查(修補沒蓋到)。大範圍案例修前、修後都算成檢查了 6001 支。NFD 案例修前印「範圍裡沒改到 Python 檔」,修後印「檢查了 1 支」。

依據: repro: 用 `git update-index --index-info` 造 6000 支約 190 字元路徑的 `.py` 加一支 `zz_link.py` 符號連結,跑 `finding-rules check --diff HEAD~1..HEAD`,並直接呼叫 `_ls_tree_items`
```
6001 1140010 items: None
small subset skipped: [{'file': 'zz_link.py', 'why': '符號連結或子模組,沒讀它指到的內容'}]
full skipped: [] 6001
== nfd symlink lumos (0, '三條規則都沒有命中(檢查了 1 支,只看範圍裡改到的行)。\n', '')
```

## F5 沒檢查的檔名含非 UTF-8 位元組時,整份 SARIF 寫不出來

severity: minor
blocking: 否
引句:「notes = [{"level": "warning", "message": {"text": f"沒檢查:{s_['file']}——{s_['why']}"}} for s_ in skipped]」
file: `scripts/lumos:56248`

失敗場景:
- 範圍裡有一支正常的 `ok.py`(有命中),加一支檔名含位元組 `0xff` 的 `.py` 符號連結。
- 檔名以替身字元進到 `skipped`,修後原樣寫進通知訊息。
- `.encode("utf-8")` 丟 `UnicodeEncodeError`,只印提醒、rc 0,SARIF 檔不存在。`ok.py` 的命中也沒進 SARIF。

歸因:有證據的修復回歸。

依據: repro: `python3.14 <lumos> finding-rules check --diff HEAD~1..HEAD --repo <上述 repo> --sarif out.sarif`
```
修前: 1 處 ok.py:2 ... sarif exists: True
修後: 提醒:SARIF 寫不進 ...(UnicodeEncodeError: ... '\udcff' ... surrogates not allowed) sarif exists: False
```

## 三問

**① 原問題的修復效果有何行為證據?**
- 決策帳目錄:`docs` 指到 repo 內時,修前擋下 (rc 2),修後寫入 (rc 0)。指到 repo 外時,兩版都擋下 (rc 2)。
- 同一串陳述裡前一次讀取被蓋掉的誤報:我沒有跑純覆寫的兩版對照,未判定。同一段改動造成的漏報見 F2。
- 一長串取值的 try 豁免加速:沒有自己造那個輸入量兩版,未判定。
- 子資料夾 `--repo`、`GIT_LITERAL_PATHSPECS`、SARIF 新欄位、截斷提示:沒有兩版對照,未判定。修後 `-k finding_rules` 全過,但這不能單獨證明問題解決。

**② 修補處的正常、錯誤與相鄰路徑是否仍成立?**
- 決策帳的 `docs` 捷徑案例成立,證據同上。
- 逃逸帳共用的 `_escape_log_guard` 拿掉了父目錄捷徑檢查。相對主線原碼沒有變化;它是本分支前一輪加上、這輪又移掉的。我沒有對逃逸帳實跑,未判定。
- 不成立的路徑見 F1 到 F5。其他路徑不做整體無回歸的保證。

**③ 新發現在修前、修後各是什麼結果?**
- 寫在各條的歸因與輸出裡。F1、F2、F3、F5 是修後才出現,F4 是修後仍沒蓋到。

## 逐條判定

**manifest**
- `scripts/lumos` 第 55140 行的 `open(`:誤報。它在 `_fr_read_head` 裡,用 `with` 開檔。
- 併發類題目:本次 manifest 沒有列出。

**證據包**
- E88dac5bbf65c:同上,誤報。
- 秘密掃描是 `not_checked`(off),我沒有另外掃。

**固定席節點**(依附上的摘要行判;沒有逐篇開全文)
- `lumos-cli-read`:不影響,這次沒動 search 的濾網。
- `guard-kill`:不影響,沒動 guard kill 的結束碼與 `--json` 路徑。
- `design-loop`:不影響,沒動處置閘。
- `bound-tests-gate`:不影響,沒動綁定測試的判定。
- `lumos-cli-lifecycle`:不影響,沒動 re-inject 的 sentinel 邏輯。
- `測試假綠形態`:有關。F1 是「現場走不到被測分支」的同類:守線性的測試沒走到新加的分支。
- `pitfalls-code-loop`、`loop-convergence-recording`:不影響,簿記白名單只多一個決策帳檔,沒動分級與收斂記帳。
- 只列名的節點:只看了名字,沒有逐篇查,未判定。

**殘留**
- `governance/residual-index.json` 在 `62cc7613..1fd7951ef` 沒有改動。
- 治理帳在同一範圍新增的 52 行裡,含 `residual` 字樣的是 0 行。所以沒有可逐筆對照的新殘留問答,換編號、改字重問與第二代理這幾題不適用。

我的實驗目錄 `/tmp/lumos-seat-work/code-審查發現收成檢查規則/通才-sonnet56` 已刪。repo 內沒有改任何檔。

最高等級是 major。
