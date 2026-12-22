severity: major

## F1 同名 JSON 連續讀取時,判斷耗時隨行數平方成長
severity: major
blocking: 是
引句:「elif k < len(lst) and _fr_same_block(sx, p, sx.parent.get(lst[k][3])):」

file: `scripts/lumos:55893`

- 輸入:同一函式裡連續很多行 `d = json.loads(s)`,中間沒有取值。
- 路徑:每次讀取的區段都是空的(`j <= i`),於是進到 `_fr_same_block`。它用 `any(x is a for x in lst)` 與 `any(x is b ...)` 把整串陳述線性掃一遍。
- 結果:4000 / 16000 / 32000 行,修後耗時 0.42 / 6.91 / 34.3 秒;修前是 0.13 / 0.6 / 1.57 秒。
- 32000 行的檔不到 1MB,遠低於語法單元上限。按平方推算,上限內約 18 萬行要跑十幾分鐘以上(推算,沒實跑)。
- 現有「同一行 20000 組」測試每組都有取值,走不到這條分支,所以照綠。
- 歸因:有證據的修復回歸。兩版跑同一支探針,命令與輸出見下。

依據: repro: `python3.14 probe.py <版本目錄>`。探針用 `SourceFileLoader` 載入該版 `scripts/lumos`,對 `"import json\ndef f(s):\n" + "    d = json.loads(s)\n"*n` 呼叫 `_fr_check_source` 並計時。
```
== before (34888c5b)          == after (1e58a962)
perf 4000 0.13                perf 4000 0.42
perf 16000 0.6                perf 16000 6.91
perf 32000 1.57               perf 32000 34.3
```

## F2 「同一串陳述就一定被蓋掉」不成立,三種寫法從有報變成漏報
severity: major
blocking: 是
引句:「(除非中間先 return 或丟例外,那樣前一句的值更到不了後面)。」

file: `scripts/lumos:55903`

前一次讀到的值在下列情況仍會流到後面的 `d['k']`:

- **try 裡丟例外**:`try: d = json.loads(a); d = json.loads(b) / except ValueError: pass`,之後 `return d['k']`。第二次讀取失敗時 `d` 還是第一次的值。修前報第 4、5 行,修後只報第 5 行。
- **break**:`while True: d = json.loads(a); if d: break; d = json.loads(b)`,之後 `return d['k']`。走到取值的正是第一次的值。修前報 4、7 行,修後只報 7 行。
- **`+=`**:`d = json.loads(a); d += json.loads(b); return d['k']`。`+=` 不是覆寫,但被當成「下一次讀取」。`AugAssign` 本身又不被 `_fr_rule_json` 處理,所以整段一條都不報。修前報第 3 行,修後是空的。

`--diff` 只改到前一次讀取時會整個漏掉。註解寫的「中間先 return 或丟例外就到不了後面」在有 except 或 break 時是錯的。

- 歸因:有證據的修復回歸。同一支探針兩版各跑一次。

依據: repro: `python3.14 probe.py <版本目錄>`(上面三段原始碼逐一丟給 `_fr_check_source`,印命中行號)
```
== before        == after
aug [3]          aug []
break [4, 7]     break [7]
try [4, 5]       try [4, 5] → try [5]
```
(最後一列修前是 `[4, 5]`,修後是 `[5]`。)

## F3 `--repo` 指到子資料夾時,共用函式規則默默不跑,卻回報三條都沒命中
severity: major
blocking: 是
引句:「★在 repo 根跑、全域帶 --literal-pathspecs 與 core.precomposeunicode=false、路徑不加 :(literal) 前綴★」

file: `scripts/lumos:56302`

- 輸入:repo 根的 `.lumos/config.json` 設了 `shlex.quote → _q`,範圍裡新增 `sub/h.py` 直接呼叫 `shlex.quote`,執行時帶 `--repo <repo>/sub`。
- 路徑:這次修補只讓取差異改在 repo 根跑。`cmd_finding_rules_check` 仍用子資料夾呼叫 `_fr_load_helpers(repo_root)`,讀不到設定就回 `([], [])`,沒有任何提醒。
- 結果:印「三條規則都沒有命中(檢查了 1 支)」。同一範圍用 repo 根跑會命中 1 處。
- 新測試只驗路徑前綴規則,抓不到這個。
- 歸因:有證據的原有漏查。修前子資料夾印「範圍裡沒改到 Python 檔」;修後變成聲稱查過且乾淨。

依據: repro: `python3.14 <版本>/scripts/lumos finding-rules check --diff HEAD~1..HEAD --repo <repo>[/sub]`
```
== before root    sub/h.py:2  fr/raw-api-has-helper
== before subdir  沒有可檢查的 Python 檔(範圍裡沒改到 Python 檔),三條規則都沒跑。
== after  root    sub/h.py:2  fr/raw-api-has-helper
== after  subdir  三條規則都沒有命中(檢查了 1 支,只看範圍裡改到的行)。
```

## F4 「只有刪行」訊息在新增內容的範圍上講反話
severity: minor
blocking: 否
引句:「if diff and had_py:     # 有改到 Python 檔、只是沒有新增行(只刪行、純改名、只改權限):不說成沒改到」

file: `scripts/lumos:56269`

- `had_py` 只代表有「候選檔」,也就是 `.py` 或任何沒副檔名的檔,分支又不看 `skipped`。
- 只新增 `Makefile` 時,印「範圍裡的 Python 檔只有刪行…沒有新增或改寫的行」。實際上沒有任何 Python 檔,而且有新增行。
- 只新增一支語法錯誤的 `.py` 時印同一句,下一行卻列出該檔語法錯誤。
- 超過大小上限或符號連結的新檔會走同一分支。
- 歸因:有證據的修復回歸。

依據: repro: `finding-rules check --diff <只加 bad.py 或 Makefile 的範圍>`
```
== before Makefile  沒有可檢查的 Python 檔(範圍裡沒改到 Python 檔),三條規則都沒跑。
== after  Makefile  沒有可檢查的 Python 檔(範圍裡的 Python 檔只有刪行、改名或改權限,沒有新增或改寫的行),三條規則都沒跑。
== before bad.py    沒有可檢查的 Python 檔,三條規則都沒跑。 + bad.py——語法錯誤(第 1 行)
== after  bad.py    (同上那句「只有刪行…」)+ bad.py——語法錯誤(第 1 行)
```

## F5 路徑總長超過命令列上限時,符號連結與大小上限兩道過濾整個失效
severity: minor
blocking: 否
引句:「items = _ls_tree_items(top, right, spec=[g[-1] for g in groups], timeout=120)」

file: `scripts/lumos:56110`

- 取差異有分批,但 `ls-tree` 把全部路徑一次塞進命令列。
- 3001 支、路徑共約 123 萬字元(本機 ARG_MAX 是 1048576)時,`_ls_tree_items` 回 `None`。
- 之後所有檔都走 `keep`:`.py` 符號連結被算成「檢查了」,超大檔照樣先進差異,而且沒有任何提醒。
- 另一個入口(讀碼推得,未實跑):任一路徑含換行時 `_nodehome_cat_sizes` 整批回 `None`,大小過濾同樣整個關掉。
- 歸因:有證據的原有漏查(修補宣稱要擋,在這個規模沒擋到)。

依據: repro: 建 1 個 `zz_link.py` 符號連結加 3000 個長檔名 `.py`,跑 `check --diff HEAD~1..HEAD`
```
before: 三條規則都沒有命中(檢查了 3001 支,…)
after : 三條規則都沒有命中(檢查了 3001 支,…)
after 直接呼叫: ls_tree_items -> None
```

## F6 沒檢查清單帶非 UTF-8 檔名時,整份 SARIF 寫不出來
severity: minor
blocking: 否
引句:「notes = [{"level": "warning", "message": {"text": f"沒檢查:{s_['file']}——{s_['why']}"}} for s_ in skipped]」

file: `scripts/lumos:56248`

- 輸入:`check good.py $'no\xff.py' --sarif o.sarif`。
- 新增的 notes 把帶代理字元的檔名原樣放進 JSON,`.encode("utf-8")` 丟 `UnicodeEncodeError`。
- 只印提醒、rc 照舊,SARIF 沒產生。若舊的 `o.sarif` 存在會留著被下游讀(這點是推論,未實跑)。
- 歸因:有證據的修復回歸。

依據: repro: 上述命令兩版各跑一次
```
before: o.sarif 產生
after : 提醒:SARIF 寫不進 o.sarif(UnicodeEncodeError: … surrogates not allowed);ls: o.sarif: No such file or directory
```

## 逐條判定

**manifest / 證據包**
- E88dac5bbf65c(`_fr_read_head` 的 `open`):誤報。它用 `with open(...)`,錯誤路徑回 `None`,handle 一定關閉。
- 併發類(鎖、交易):manifest 沒列這類題;本 repo 依指示判範圍外。
- 證據包的秘密掃描是 `off`(not_checked),不能當作掃過。

**圖譜固定席**(分組;我只看了清單與合約行,沒逐篇打開)
- lumos-cli-read、guard-kill、lumos-cli-lifecycle、測試假綠形態、bound-tests-gate、design-loop:修補差異沒碰 search、guard kill、re-inject、條款綁測試或綁定測試閘的程式,判不影響。
- pitfalls-code-loop、loop-convergence-recording:沒改分級或收斂帳的寫讀,判不影響。
- `_escape_log_guard` 是逃逸帳共用檢查。修後回到只擋帳檔本身是捷徑。`docs` 指到 repo 外時,逃逸帳會照寫出去;這跟 r3 之前一致,binding 與 docstring 表明是刻意的。
- 計劃 S8 條款寫「兩條分支都讀 JSON…應兩次讀取都報」:F2 的 try/except 形狀與它相衝。
- 超出上限只列名的節點:沒逐一判,未判定。

**殘留問答**:沒有。`62cc7613..1fd7951e` 之間 `governance/residual-index.json` 沒有差異,`docs/.governance-log.jsonl` 新增的 52 行裡搜 `residual` 是 0 筆。

## 三問

**① 原問題的修復效果有何行為證據?**
- 同一套新測試(`-k finding_rules`):修後 275 過、0 紅;拿修後測試檔配修前程式是 261 過、13 紅。
- 有兩版對照、判為已修的案例:
  - `--repo` 子資料夾的路徑前綴規則。
  - `GIT_LITERAL_PATHSPECS`。
  - 小型 repo 的 `.py` 符號連結。
  - 直線重讀不再多報。
  - 截斷提示。
  - SARIF 的 notes 與 help。
  - docs 指向 repo 內時可寫決策帳。
  - 16000 項取值,修前 20.4 秒、修後通過 6 秒門檻。
- 上列修復有邊界:子資料夾見 F3,符號連結與上限見 F5。
- NFD 檔名:修前那次執行的輸出只看到 `sub/b.py`,沒看到 `café.py`,修後通過。
- 分批取差異:修前沒有 `_FR_DIFF_BATCH`,測試直接例外,沒有行為對照,未判定。

**② 修補處的正常、錯誤與相鄰路徑是否仍成立?**
- if/else、try/except(讀取分在兩邊)、條件覆寫三個既有案例:修後測試通過。修前配新測試時,該測試只紅了「直線重讀」那一條。
- 根目錄下的 `shlex.quote` 命中:兩版輸出相同。
- try 豁免的記憶化:讀碼判斷與原本走訪等價,巢狀 try 案例修後通過;修前的同案例輸出沒有單獨看到,未判定。
- 不成立的部分:F1、F2、F4、F6。
- `--diff` 範圍不合法、空樹起點、二進位檔等路徑,只有修後測試通過,沒有逐案兩版對照,未判定。

**③ 新發現在修前、修後各是什麼結果?**
見各條:F1、F2、F4、F6 是修復回歸;F3、F5 是原有漏查。

**清理**
- 我自己那層 `/tmp/lumos-seat-work/code-審查發現收成檢查規則/邊界-sonnet56` 已刪。
- 修前程式配新測試那次因為有紅,測試執行器在那一層之外留下 `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-0zt2z08m`。派工只准我刪自己那層,所以沒動它,請編排者處理。
- repo 內沒有改任何檔。

最高等級是 major。
