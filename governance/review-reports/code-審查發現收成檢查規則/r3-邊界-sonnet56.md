severity: major

## F1 超過語法單元上限時,挑頂層區塊是平方時間,--diff 會卡住
severity: major
blocking: 是
引句:「        if kind != "other" or any(ln <= x <= end for x in changed):」
file: `scripts/lumos:55682`
- 輸入:`--diff` 範圍裡有一支新的密集短行檔。實測是 30 萬行 `a.b()` 加一個函式,約 1.8MB、超過 150 萬個語法單元。
- 路徑:`_fr_check_diff` → `_fr_cap_source` → `_fr_chunk`。每個頂層陳述都從頭走訪一次改到行的集合,陳述數乘改到行數是 30 萬乘 30 萬。
- 「改到的區塊超過上限就列進沒檢查」的判斷排在這段之後,所以跑不到。
- 單獨量 `_fr_chunk`(全部行都改):2 萬行 13.0 秒、4 萬行 42.2 秒、8 萬行 189 秒。
- 端到端:修前 14.1 秒跑完,rc 0 並報出命中;修後 300 秒仍未完成。代碼審前置步驟會掛在這裡。
- 新測試 `t_finding_rules_token_cap` 的原始碼只有幾十行,這個平方寫法照綠。
- 歸因:有證據的修復回歸。兩版都跑 `finding-rules check --diff HEAD~1..HEAD`,同一個臨時 repo,結果如下。

依據: repro: `python3.14 <副本>/scripts/lumos finding-rules check --diff HEAD~1..HEAD --repo <臨時 repo>`(gen.py=一個函式加 30 萬行 `a.b()`,外層 timeout 300 秒)
```
--- before --diff
0 14.1 審查常挑的寫法,這裡有 1 處(只報不擋,誤報由讀的人判):
  gen.py:2  fr/path-prefix-startswith  ...
--- after --diff
300 秒逾時未完成
```

## F2 同名有第二次 json 讀取時,第一次讀取的取值不再報,--diff 會整個漏掉
severity: major
blocking: 是
引句:「    stop = apos[k][0] if k < len(apos) else None              # 同名的下一次 json 指派那一行為止(那行右邊讀的還是這個值)」
file: `scripts/lumos:55569`
- 輸入:`if x: d = json.loads(a)`、`else: d = json.loads(b)`,然後 `return d['k']`。
- 第一個讀取的停點是 else 那行的指派,後面的 `d['k']` 不算給它,所以第一個讀取沒有命中。
- `try: d = json.loads(a)`、`except: d = json.loads('{}')` 也一樣:只報退路那行的常數,真正的外來輸入那行不報。
- 「先讀一次、條件成立時再讀一次覆寫」同樣只報第二次。
- `--diff` 只改到 if 分支那一行時(`d = None` 改成 `d = json.loads(a)`):唯一的命中掛在沒改到的 else 行,結果印「三條規則都沒有命中」,沒檢查清單也是空的。
- 同一段的文件字串寫「兩條分支都可能流到後面的取值…寧可多報」,但只處理了非 json 的覆寫。
- `t_finding_rules_dup_assign_linear` 沒有兩個分支都是 json 讀取的案例。
- 歸因:有證據的修復回歸。兩版跑同一輸入,結果如下。

依據: repro: `_fr_check_source` 兩版對照(行號, 命中涵蓋行),以及 `check --diff HEAD~1..HEAD`
```
if/else 兩邊都 json 修前 [(5, [5, 8]), (7, [7, 8])]
if/else 兩邊都 json 修後 [(7, [7, 8])]
try/except 退路也是 json 修前 [(5, [5, 8]), (7, [7, 8])]
try/except 退路也是 json 修後 [(7, [7, 8])]
條件覆寫 修前 [(4, [4, 7]), (6, [6, 7])]
條件覆寫 修後 [(6, [6, 7])]
== before (--diff 只改 if 分支)
  j.py:5  fr/json-shape-unchecked  ...
== after
三條規則都沒有命中(只看範圍裡改到的行)。
```

## F3 大檔挑區塊時丟掉 try/if 裡的頂層 import,漏報又不列沒檢查
severity: minor
blocking: 否
引句:「    """只留碰到改動行的頂層陳述,加上頂層 import 與常數指派(名字解析要用);其餘行換成空行,行號不變。」
file: `scripts/lumos:55678`
- 輸入:超過上限的檔,開頭是 `try: import shlex / except ImportError: shlex = None`,改到下面函式裡的 `shlex.quote(p)`。
- try 整段被歸為 other,沒改到就清成空行,`shlex` 解析不出來。
- 結果是零命中,沒檢查清單也是空的。上限調回大值時第 7 行照報。
- 相關的另一點:頂層的任何 `名字 = …` 都會留下。大型資料表本身超過上限時,改一個兩行的函式也整支不檢查,訊息卻寫「改到的頂層區塊合計語法單元 327 個」(上限 60 的重現),指錯原因。
- 歸因:未判定。修前沒有挑區塊這條路,超過位元組上限是整支列進沒檢查,兩版不是同一條件。

依據: repro: `_FR_MAX_TOKENS` 暫調 60 後呼叫 `_fr_check_source(src, "t.py", helpers, changed={7})`
```
cap 10000000 [7] []
cap 60 [] []
([], [{'file': 't.py', 'why': '改到的頂層區塊合計語法單元 327 個,超過上限 60'}])
```

## F4 數語法單元本身要吃上 GB 記憶體,註解寫的量測值不成立
severity: minor
blocking: 否
引句:「_FR_MAX_SRC_BYTES = 32 * 1024 * 1024   # 讀檔與斷詞的上限(斷詞 16MB 約 1.4 秒、14MB 記憶體);解析的記憶體另由語法單元數卡」
file: `scripts/lumos:54739`
- 輸入:16MB、800 萬行 `a`。
- `_fr_top_starts` 每個頂層陳述存一筆清單,一行一陳述就是 800 萬筆。
- 實測 32 秒、峰值約 1.44GB,之後才列進沒檢查。上限是 32MB,照比例約兩倍。
- 修前同一支檔因超過 10MB,3.3 秒、約 0.5GB(整個程序)就略過。
- 註解的「14MB 記憶體」只對陳述少的檔成立。照這個數字估上限會估錯約一百倍。
- 歸因:有證據的修復回歸(僅資源用量,結果同為「沒檢查」)。兩版跑 `check dense.py`。

依據: repro: `/usr/bin/time -l python3.14 <副本>/scripts/lumos finding-rules check dense.py`
```
修後:語法單元 16000001 個,超過上限 1500000 / 32.24 real / 1440595968 maximum resident set size
修前:超過 10MB / 3.32 real / 509296640 maximum resident set size
```

## F5 「任一段以 - 開頭就在拆範圍之前擋」對三點範圍右端不成立
severity: minor
blocking: 否
引句:「    任一段以 - 開頭的在拆範圍之前就擋(拆 A...B 會先叫 git merge-base,不能讓選項先進去)。"""」
file: `scripts/lumos:55812`
- 輸入:`--diff=HEAD...--all`。
- `split("..")` 得到 `HEAD` 與 `.--all`,後者不以 `-` 開頭,檢查放行。
- `_diff_range_ends` 照樣執行 `git merge-base HEAD --all`,之後 rev-parse 才擋下。
- 實際結果仍是 rc 2,merge-base 沒有能寫檔的選項,所以沒有造成損害,只是文件字串的保證不成立。
- 新測試只放了左端的三點案例 `--output=x.txt...HEAD`。
- 歸因:未判定。修前只檢查整串開頭,右端同樣進得去;我沒在修前跑這個輸入。

依據: repro: `finding-rules check --diff=<範圍>`
```
== HEAD...--all
擋下:git 認不得範圍 'HEAD...--all' 的 '--all'
== --x...HEAD
擋下:git 認不得範圍 '--x...HEAD':有一端以 - 開頭,會被 git 當成選項
```

## F6 檔名含引號的二進位 .py 仍然默默不見
severity: minor
blocking: 否
引句:「        bm = _FR_BINARY_RE.match(ln)」
file: `scripts/lumos:55836`
- 輸入:提交一支叫 `bin"q.py`、內容含 NUL 的檔。
- git 把它印成 `Binary files /dev/null and "b/bin\"q.py" differ`,正規式對不上。
- 二進位檔沒有 segs,也不會計入「檔名被 git 加了引號」的數量。
- 結果只印「三條規則都沒有命中」,沒有沒檢查清單。
- 歸因:有證據的原有漏查(依讀碼:修前沒有任何二進位處理)。修前沒跑這個輸入。

依據: repro: `finding-rules check --diff HEAD~1..HEAD`(修後)
```
三條規則都沒有命中(只看範圍裡改到的行)。
```

## 逐條判定

**manifest 與證據包**
- manifest 的資源題(open 有沒有關):誤報,`_fr_read_head` 用 `with open`。
- E571e27abc06f(同一類資源題):誤報,理由同上。
- 證據包的秘密掃描是 off,等於沒檢查。
- 併發類題目:範圍外。

**固定席節點**
- lumos-cli-read(search 排除 superseded):diff 沒碰 search,不影響。
- guard-kill(rc 優先序與 JSON 純度):沒碰 guard kill,不影響。
- design-loop(處置閘第五步):沒碰閘,不影響。
- bound-tests-gate:沒改閘邏輯,不影響。
- lumos-cli-lifecycle(re-inject 保留使用者內容):沒碰,不影響。
- 測試假綠形態(還原翻紅要配前置斷言):不破壞;但 F1、F2 兩條路沒有案例守。
- pitfalls-code-loop、loop-convergence-recording:只加子指令,不影響。
- `_escape_log_guard` 多了 label 參數,預設值保持原訊息;路徑改成跳脫後印出。
- 其餘只列名的節點我沒逐篇打開。

**殘留**
派工鏡頭沒算出清單。我查了 359309ad..214c70c5:`governance/residual-index.json` 沒有改動,`docs/.governance-log.jsonl` 新增行裡搜不到 residual 字樣。所以沒有可逐條回答的殘留;這只是字串搜尋的結果。

## 三問

**① 原問題的修復有沒有行為證據**

我把修後的測試檔放到修前程式上跑 `-k finding_rules`,結果 205 過 19 敗;修後是 232 過 0 敗。下列案例兩版不同,可認定已修:
- 空樹當起點:修前 rc 2,修後照報。
- BOM 檔:修前報語法錯,修後照報。
- 二進位 .py(一般檔名):修前不列,修後列進沒檢查。
- 決策帳是符號連結:修前寫進外部檔,修後 rc 2。
- 行首包反引號的標記、類別表換行、stderr 的 ESC、不可機械類別的已拒清單、「沒抽到」的計數、長詞詞界:修前紅、修後綠。
- 同名重複指派:修前超過 180 秒逾時,修後該測試 9.4 秒。

「記憶體上限」只修好一部分,見 F1、F4。

**② 正常、錯誤與相鄰路徑是否仍成立**
- 批次讀取:40 支 9MB 檔的 `--diff`,兩版都是零命中,峰值記憶體相同(約 2.48GB),耗時修後較短。
- 同名重複 json 讀取的相鄰路徑不成立,見 F2。
- 超過上限的 `--diff` 路徑不成立,見 F1。
- 其他路徑沒做兩版對照,未判定。

**③ 新發現在修前、修後各是什麼結果**
各條的「歸因」行與重現區塊已列。F1、F2、F4 有兩版實測;F3、F5、F6 缺修前同案例,照實標示。

**清理與遺留**
- 我自己那層 `/tmp/lumos-seat-work/code-審查發現收成檢查規則/邊界-sonnet56` 已刪。
- 對修前跑新測試時有紅,測試框架保留了現場 `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-hx_281rj`。它在我那一層之外,派工只准刪自己那層,所以沒動,請編排者處理。
- repo 沒有改任何檔。

最高等級是 major。
