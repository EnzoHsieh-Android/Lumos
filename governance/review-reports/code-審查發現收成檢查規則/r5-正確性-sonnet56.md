severity: major

## F1 同一串陳述裡連續讀 JSON 變成平方時間(本次修補造成)
severity: major
blocking: 是
引句:「elif k < len(lst) and _fr_same_block(sx, p, sx.parent.get(lst[k][3])):」
file: `scripts/lumos:55893`(另見 `scripts/lumos:55901` 的 `_fr_same_block`)

- 輸入:一個函式裡連寫 N 行 `d = json.loads(a)`,最後 `return d['k']`。把同樣的語句用 `;` 寫在同一行也一樣。
- 走法:除最後一次讀取外,每次都是 `j <= i`,於是呼叫 `_fr_same_block`。它用兩個 `any(x is … for x in lst)` 從頭掃整個函式本體,總量是 N²。
- 壞在哪:
  - 2 萬行從 0.88 秒變 10.8 秒,4 萬行從 1.9 秒變 61.7 秒。
  - 這些都遠在語法單元上限內,照平方外推,接近上限時要十幾分鐘。
  - 剖析顯示 2 萬行時 54 秒中有 53 秒花在 `_fr_same_block`(含剖析負擔)。
- 測試抓不到:`t_finding_rules_json_branch_both_loads` 的同一行案例只有 8000 次(限 15 秒);2 萬組那條每次讀取後面都有取值,走不到這個分支。修後版本 `-k finding_rules` 是 275 全過。
- 修法方向:每串陳述只建一次「陳述 → 所在清單」的表,之後查表。

依據: repro: `_fr_check_source("import json\ndef f(a):\n" + "    d = json.loads(a)\n"*N + "    return d['k']\n", "t.py", [])` 分別載入修前與修後的 `scripts/lumos` 計時
```
before straight 20000 0.88      after straight 20000 10.78
before 40000lines 1.93          after 40000lines 61.67
before oneline20000 0.9         after oneline20000 11.33
after ncalls 19999 _fr_same_block tottime 30.124 cumtime 52.730
```
歸因:有證據的修復回歸。同一支腳本跑 34888c5b 與 1e58a962,結果如上。

## F2 明明有新增行,卻說「只有刪行、改名或改權限」
severity: minor
blocking: 否
引句:「if diff and had_py:     # 有改到 Python 檔、只是沒有新增行(只刪行、純改名、只改權限):不說成沒改到(代碼審 r4 四席)」
file: `scripts/lumos:56269`

- `had_py` 只代表「有候選路徑」,沒副檔名的檔也算候選;條件也沒看 `skipped`。
- 範圍只改 `Makefile`(完全沒有 Python 檔,而且有新增行):印出「範圍裡的 Python 檔只有刪行…沒有新增或改寫的行」。
- 新增一支語法錯的 `bad.py`、超過語法單元上限的 `big.py`、或符號連結 `link.py`:印同一句,下面卻緊接著列「語法錯誤」等原因,自相矛盾。
- 修法方向:只有「沒有任何檔進到 todo、skipped 也是空的,而且確實有 `.py` 路徑」時才用這句。

依據: repro: 臨時 repo 依序提交 `bad.py`(`def (:`)、只提交 `Makefile`,各跑 `lumos finding-rules check --diff <該提交> --repo t`
```
before Makefile: 沒有可檢查的 Python 檔(範圍裡沒改到 Python 檔),三條規則都沒跑。
after  Makefile: 沒有可檢查的 Python 檔(範圍裡的 Python 檔只有刪行、改名或改權限,沒有新增或改寫的行),三條規則都沒跑。
before bad.py:   沒有可檢查的 Python 檔,三條規則都沒跑。 / bad.py——語法錯誤(第 1 行)
after  bad.py:   …只有刪行、改名或改權限,沒有新增或改寫的行… / bad.py——語法錯誤(第 1 行)
```
歸因:有證據的修復回歸。兩版同一 repo、同一命令,輸出如上。

## F3 「同一串陳述就一定被蓋掉」遇到例外或 continue 不成立
severity: minor
blocking: 否
引句:「uses = []                  # 下一次讀取跟這次在同一串陳述裡、中間沒有分支:這次的值一定被蓋掉(代碼審 r4 正確性、世界席)」
file: `scripts/lumos:55894`

- 例外:`try:` 裡依序 `d = json.loads(a)`、`g()`、`d = json.loads(b)`,接著 `except OSError: pass`,最後 `return d['k']`。`g()` 丟例外時,用到的是第一次的值。
- 迴圈:`d = json.loads(a)`、`if c: continue`、`d = json.loads(b)`,迴圈後 `return d['k']`。最後一圈走 `continue` 時同樣用到第一次的值。
- 結果:第一次讀取不再報;`--diff` 只改到那一行時整個漏掉。
- 函式註解寫「前一句的值更到不了後面」,這兩例是反例。

依據: repro: 上述兩段原始碼分別送進兩版的 `_fr_check_source`,列出命中行號
```
before try-swallow [4, 6]    after try-swallow [6]
before continue    [4, 7]    after continue    [7]
```
歸因:有證據的修復回歸。兩版同一輸入,結果如上。

## F4 NFD 檔名的符號連結仍算「檢查了」
severity: minor
blocking: 否
引句:「items = _ls_tree_items(top, right, spec=[g[-1] for g in groups], timeout=120)」
file: `scripts/lumos:56110`

- `_ls_tree_items` 沒帶 `core.precomposeunicode=false`,macOS 把 NFD 參數轉成 NFC 後查不到這支檔。
- 查不到時 `ent` 是 None,走 `keep`,符號連結檢查和超過單檔上限的預先剔除都跳過。
- 輸入:提交一個 NFD 名稱的 `café.py` 符號連結,指向 `keep.py`。輸出是「三條規則都沒有命中(檢查了 1 支…)」。
- 同一修補的其他 git 呼叫特地關了轉換,只有這一處沒關。

依據: repro: 臨時 repo 用 `git -c core.precomposeunicode=false add` 提交該連結,再跑 `lumos finding-rules check --diff HEAD~1..HEAD`
```
after HEAD~1..HEAD: 三條規則都沒有命中(檢查了 1 支,只看範圍裡改到的行)。
```
歸因:有證據的原有漏查。修前版本在普通名稱與 NFD 名稱的連結上都算「檢查了 1 支」;修後只修到普通名稱。

## F5 ls-tree 沒分批,路徑總長超過系統上限時過濾整個靜默失效
severity: minor
blocking: 否
引句:「items = _ls_tree_items(top, right, spec=[g[-1] for g in groups], timeout=120)」
file: `scripts/lumos:56110`

- 取差異有按 200 組分批,這一步卻把全部路徑放進一次命令列。
- 輸入:範圍內 6000 支約 205 字元長的 `.py`,加一個 `link.py` 符號連結(本機 `ARG_MAX` 為 1048576)。
- git 起不來,`items` 為 None,全部照留,沒有任何提醒。
- 結果 `checked` 為 6001,`skipped` 為空,符號連結被算成檢查過,超過上限的檔也不會預先剔除。

依據: repro: `lumos finding-rules check --diff HEAD~1..HEAD --repo many --json`,印 `checked`、`skipped`、`warnings`
```
6001 [] []
```
歸因:有證據的原有漏查。修前本來就沒有符號連結過濾;修後新加的過濾在這個輸入下沒生效。

## F6 `--repo` 指到子資料夾時讀不到共用函式清單,卻說「沒有命中」
severity: minor
blocking: 否
引句:「top = _git_toplevel(repo_root)」
file: `scripts/lumos:56302`

- 修補讓取差異改在 repo 根跑,但 `_fr_load_helpers(repo_root)` 仍從子資料夾找 `.lumos/config.json`。
- 輸入:根目錄設定了 `shlex.quote` 的共用函式,提交 `sub/q.py` 直接呼叫它,跑 `--repo <根>/sub`。
- 結果第一條規則整個沒跑,輸出是「三條規則都沒有命中(檢查了 1 支)」,沒有任何提醒。同一範圍用根目錄跑會報 `sub/q.py:3`。
- 新測試的子資料夾案例只用了路徑前綴規則,抓不到這個。

依據: repro: 同一臨時 repo 分別用 `--repo subr` 與 `--repo subr/sub` 跑 `--diff HEAD~1..HEAD`
```
before root: sub/q.py:3 fr/raw-api-has-helper   before sub: (範圍裡沒改到 Python 檔),三條規則都沒跑
after  root: sub/q.py:3 fr/raw-api-has-helper   after  sub: 三條規則都沒有命中(檢查了 1 支,只看範圍裡改到的行)
```
歸因:有證據的原有漏查。修前子資料夾整批漏掉;修後只補回取差異,設定仍讀錯位置。

## 逐條判定

**manifest 與證據包**
- `open(` 資源題(E88dac5bbf65c,第 55140 行 `_fr_read_head`):誤報。用 `with` 開檔,`OSError` 回 None。

**圖譜固定席**
- lumos-cli-read(search 預設排除 superseded):不影響,修補沒碰 search。
- guard-kill(rc 優先序、`--json` 一行):不影響,修補沒碰 guard kill。
- design-loop(處置閘第五步):不影響,修補沒碰處置閘。
- bound-tests-gate:不影響,沒改閘本體;新增測試只在 `finding_rules` 範圍。
- lumos-cli-lifecycle(re-inject 保留外部內容):不影響,修補沒碰注入。
- 測試假綠形態(翻紅釘需前置斷言):合約本身不受影響。新測試在修前版本有紅(見下),但 F1、F6 是新測試走不到的路。
- pitfalls-code-loop、loop-convergence-recording 與只列名的節點:修補只動 `finding-rules` 與 `_escape_log_guard`,沒改它們宣稱的行為。`_escape_log_guard` 的變動見下面第②問。

**殘留問答**
沒有新增。`git diff 62cc7613..1fd7951e` 對 `governance/residual-index.json` 無差異,治理帳差異裡 `residual-ask` 出現 0 次。

## 三問

**① 原問題的修復有何行為證據**

我把修後的測試檔複製到修前版本跑 `-k finding_rules`,修前是 261 過、13 紅;修後是 275 全過。同一案例兩版結果:

| 案例 | 修前 | 修後 |
|---|---|---|
| `--repo` 指子資料夾(路徑前綴規則) | 紅 | 綠 |
| `GIT_LITERAL_PATHSPECS=1` | 紅 | 綠 |
| 普通名稱的 `.py` 符號連結 | 紅 | 綠(NFD 名稱見 F4) |
| 只刪行的訊息 | 紅 | 綠(反向誤報見 F2) |
| 直接再讀一次不借後面的取值 | 紅 | 綠(代價見 F1、F3) |
| 16000 項取值 | 20.3 秒 | 限時內通過 |
| 報告截斷提示 | 紅 | 綠 |
| SARIF 沒檢查清單與規則說明 | 紅 | 綠 |
| 決策帳資料夾捷徑指到 repo 內 | 紅 | 綠 |

- NFD 一般檔案例在修前的紅燈輸出被我截斷,只看得出該條失敗。
- 分批那支測試在修前因缺 `_FR_DIFF_BATCH` 而例外中止,分批與上限兩條的修前行為未判定。

**② 修補處的正常、錯誤與相鄰路徑**
- `try_exempt` 記憶化:兩版對 repo 內 101 支 Python 檔(含 `scripts/lumos`)跑三條規則,命中完全相同。這只證明這批檔案上沒有差異。
- JSON 分支:`if/else`、`try/except`、條件覆寫三案在修後測試通過;例外吞掉與 `continue` 兩案退步(F3)。
- `_escape_log_guard`:資料夾捷徑檢查移到只在決策帳判。逃逸帳回到主線 62cc7613 的行為(只看帳檔本身),比修前版本寬。指到 repo 外的 `docs` 捷徑,逃逸帳現在會照寫;這跟主線一致,所以我沒列成發現。
- 決策帳指到 repo 外仍擋下:`t_finding_rules_log_dir_symlink` 修後通過;該條修前版本也沒紅。
- 合併後的送審版本 1fd7951e:我的行為重現都跑在 1e58a962,合併版本上未另跑,未判定。

**③ 新發現的同一案例在修前、修後**
- F1、F2、F3:修後才出現。
- F4、F5、F6:修前就漏,修後仍漏。
- F4 的 NFD 連結修前修後都算「檢查了 1 支」。F5 的 6000 檔案例我只跑了修後,修前沒有這道過濾是讀碼判斷。

實驗目錄 `/tmp/lumos-seat-work/code-審查發現收成檢查規則/正確性-sonnet56` 已刪除,repo 裡沒有改任何檔。

最高等級是 major(F1,一條阻擋項),其餘五條是 minor。
