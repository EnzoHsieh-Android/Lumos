severity: major

## F1 r4 的「同一串陳述就不報」在例外被接住與 continue 兩種路徑上漏報
severity: major
blocking: 是
引句:「下一次讀取跟這次在同一串陳述裡、中間沒有分支:這次的值一定被蓋掉」
file: `scripts/lumos:55894`

- 輸入一(try):`d = None` 後,`try:` 裡連著 `d = json.loads(a)`、`d = json.loads(b)`,`except ValueError: pass`,最後 `return d['k']`。第二次讀取丟例外時,第一次的值會走到 `d['k']`。
- 輸入二(迴圈):迴圈本體依序是 `d = json.loads(x)`、`if c: continue`、`d = json.loads(b)`,迴圈後 `return d['k']`。最後一輪走 `continue` 時,第一次的值會被取用。
- `_fr_same_block` 只看兩句是否在同一個清單,不看中間有沒有 `continue`、`break`,也不看外層有沒有接住例外。它的註解只假設「先 return 或丟例外」,而且假設丟例外後值到不了後面。
- 結果:兩例的第一次讀取都不報。用 `--diff` 只改到那一行時整個漏報。
- 合約:S8 寫「先讀再條件覆寫……後面才取值時應兩次讀取都報」,輸入二正是這種情形。
- `t_finding_rules_json_branch_both_loads` 只有沒有分支的直線案例,抓不到。

歸因:有證據的修復回歸。同兩支檔(x.py、y.py),`python3.14 <副本>/scripts/lumos finding-rules check x.py y.py`:修前 34888c5b 報 x.py:5、x.py:6、y.py:4、y.py:7 四處;送審版 1fd7951e 只報 x.py:6、y.py:7 兩處。

依據: repro: `python3.14 scripts/lumos finding-rules check x.py y.py`(x.py、y.py 即上面兩種輸入)
```
== before(34888c5b)
審查常挑的寫法,這裡有 4 處  x.py:5  x.py:6  y.py:4  y.py:7  (皆 fr/json-shape-unchecked)
== 1fd7951e
審查常挑的寫法,這裡有 2 處  x.py:6  y.py:7
```
(輸出有刪節,保留命中的檔與行。)

## F2 只改到 Makefile 這類沒副檔名的檔,卻說「範圍裡的 Python 檔只有刪行、改名或改權限」
severity: minor
blocking: 否
引句:「why = "(範圍裡的 Python 檔只有刪行、改名或改權限,沒有新增或改寫的行)"」
file: `scripts/lumos:56076`

- 輸入:範圍裡只在 `Makefile` 加了兩行,沒有任何 Python 檔。
- `_fr_py_candidate` 把沒副檔名的檔都當候選,所以 `seen["py"]` 被設為 True。
- 讀到內容後判定不是 Python,`checked=0`、`skipped` 為空,於是印出上面那句。
- 結果:訊息與事實相反,說有 Python 檔,而且說它沒有新增行。`LICENSE`、shell 掛鉤腳本等同樣會觸發,代碼審前置紀錄會照抄。
- 只刪行的測試用的是 `.py`,抓不到。

歸因:有證據的修復回歸。同一臨時 repo(只改 Makefile),`finding-rules check --diff HEAD~1..HEAD`:修前印「(範圍裡沒改到 Python 檔)」,送審版印「(範圍裡的 Python 檔只有刪行、改名或改權限,沒有新增或改寫的行)」。

依據: repro: `lumos finding-rules check --repo <只改 Makefile 的 repo> --diff HEAD~1..HEAD`
```
== before
沒有可檢查的 Python 檔(範圍裡沒改到 Python 檔),三條規則都沒跑。
== 1fd7951e
沒有可檢查的 Python 檔(範圍裡的 Python 檔只有刪行、改名或改權限,沒有新增或改寫的行),三條規則都沒跑。
```

## F3 --repo 指到子資料夾時共用函式那條規則默默不跑,卻回報三條都沒命中
severity: minor
blocking: 否
引句:「★在 repo 根跑、全域帶 --literal-pathspecs 與 core.precomposeunicode=false、路徑不加 :(literal) 前綴★」
file: `scripts/lumos:56302`

- 輸入:repo 根的 `.lumos/config.json` 宣告了 `shlex.quote` → `_sh_quote`,範圍在 `s/k.py` 新增 `shlex.quote(p)`,帶 `--repo <根>/s`。
- r4 讓取差異改在 repo 根跑,檔案會被檢查到。但 `_fr_load_helpers(repo_root)` 仍讀子資料夾下的設定,讀不到就不出聲。
- 結果:印「三條規則都沒有命中(檢查了 1 支)」。同一範圍帶 `--repo <根>` 會報 `s/k.py:3 fr/raw-api-has-helper`。
- 新測試只驗路徑前綴那條,抓不到。

歸因:有證據的原有漏查。修前這個情境印「沒改到 Python 檔」(整批沒查);送審版改成宣稱三條都沒命中。修補只修了一半。

依據: repro: `lumos finding-rules check --repo <根>/s --diff HEAD~1..HEAD`
```
== before
沒有可檢查的 Python 檔(範圍裡沒改到 Python 檔),三條規則都沒跑。
== 1fd7951e
三條規則都沒有命中(檢查了 1 支,只看範圍裡改到的行)。
== 1fd7951e, --repo <根>
  s/k.py:3  fr/raw-api-has-helper  已有 `_sh_quote`,改用它…
```

## F4 大範圍時取差異前的過濾整個失效,符號連結又算成檢查過
severity: minor
blocking: 否
引句:「items = _ls_tree_items(top, right, spec=[g[-1] for g in groups], timeout=120)」
file: `scripts/lumos:56110`

- 取差異是每 200 組分批,但這次 `ls-tree` 把全部路徑一次放上命令列。
- 路徑總長超過系統參數上限(本機 1048576)時,`_ls_tree_items` 回 None。此時所有檔都走 `keep`,符號連結、子模組與超過上限三道預先過濾全部跳過,也沒有任何提醒。
- 實測:9000 支長檔名加一個 `z/link.py` 符號連結,`--diff 4b825dc..HEAD` 回 `checked=9002`、`skipped=[]`。預期是連結列進沒檢查。
- 超大檔在後段仍會被大小檢查擋下,但整份差異會先讀進記憶體,正是 r4 要避免的事。
- 觸發需要很大的範圍(路徑總長約 1MB 以上),所以列為輕微。

歸因:有證據的原有漏查。修前沒有這道過濾,符號連結本來就算檢查過;修補在大輸入下沒有生效。

依據: repro: 對該範圍直接呼叫 `_ls_tree_items`
```
checked 9002 []                      (finding-rules check --diff 4b825dc..HEAD --json)
all True                             (_ls_tree_items 帶 9002 條路徑 → None)
two {b'z/keep.py': ('100644', …), b'z/link.py': ('120000', …)}
```

## F5 Issue 筆記說本功能取差異走 _ns_diff,r4 之後已經不是
severity: minor
blocking: 否
引句:「審查發現收成檢查規則那個功能自己的取差異已改走 `_ns_diff`」
file: `docs/lumos-toolchain-knowledge/Issues/取內容的差異呼叫沒全帶不執行textconv.md:31`

- 接手的人照這句去找,會以為 `_fr_check_diff` 呼叫 `_ns_diff`。
- 實際是 `_ns_git(top, *_FR_DIFF_GIT, "diff", "--no-ext-diff", *_NS_DIFF_ARGS, …)`。旗標等價,保護沒有少。
- 影響:修這篇 Issue 時,如果只改 `_ns_diff`,改不到這個呼叫點。

歸因:有證據的修復回歸(文件漂移)。修補差異把 `part = _ns_diff(...)` 換成 `_ns_git(...)`,筆記沒跟著改。

依據: file: `scripts/lumos:55011`

## F6 r4 新增的四支測試沒綁進計劃條款,標的條款編號也對不上
severity: minor
blocking: 否
引句:「"""[S10] SARIF 輸出:沒檢查的檔放進 invocations 的 toolExecutionNotifications」
file: `scripts/test_lumos.py:231056`

- 計劃的 S10 是「三則真實發現的寫法各被抓到」,跟 SARIF 無關。
- `t_finding_rules_diff_pathspec_from_top` 標 `[S11][S12]`,但 S12 是效能與大輸入,跟「只刪行」「符號連結」無關。
- 計劃沒有用 `[test:]` 綁這四支:`diff_pathspec_from_top`、`sarif_skipped_and_fields`、`try_exempt_linear`、`report_truncated_counted`。
- SARIF 寫沒檢查清單、符號連結列沒檢查、`stats` 講截斷這三個新行為,計劃條款與〈範圍〉第 5、8 項都沒寫全。
- 照計劃的綁定清單改壞或刪掉這些測試,條款層看不出來。

歸因:有證據的修復回歸。四支測試都是修補差異新增的。逐一比對:`grep -o '^def t_finding_rules_…' scripts/test_lumos.py` 對計劃裡的 `test:` 清單,缺的正好是這四支;計劃列的測試名則全部存在。

依據: file: `docs/lumos-toolchain-knowledge/Projects/審查發現收成檢查規則_計劃.md:187`

## 三問

**① 原問題的修復有何行為證據?**

我把送審版的 `scripts/test_lumos.py` 放到修前 34888c5b 上跑 `-k finding_rules`,得到 261 過、13 紅。送審版跑同一指令是 275 過、0 紅。

| 修復項 | 修前 | 送審版 |
|---|---|---|
| `--repo` 指到子資料夾 | 「沒改到 Python 檔」 | 測試綠 |
| 開了 `GIT_LITERAL_PATHSPECS` | 同上 | 測試綠 |
| 只刪行的訊息 | 「沒改到 Python 檔」 | 測試綠 |
| `.py` 符號連結 | `checked=1` | 測試綠 |
| docs 捷徑指到 repo 內 | `decide` 回 2 | 測試綠 |
| SARIF 沒檢查清單與規則說明 | 沒有 | 測試綠 |
| 超大席報告截斷提示 | 沒有 | 測試綠 |
| 16000 項取值 | 20.9 秒 | 6 秒門檻內 |
| 直線重讀不報前一次 | 報 [3,5] | 測試綠 |

限制:
- NFD 檔名那條在修前版本的輸出是一段 JSON,過濾後看不出它紅的確切原因,列未判定。
- 「分批每一批都算」在修前版本因缺 `_FR_DIFF_BATCH` 而整支丟例外,修前行為列未判定。
- 符號連結的修復只在小範圍成立,大範圍見 F4。

**② 修補處的正常、錯誤與相鄰呼叫路徑是否仍成立?**

- 兩版都能驗的保留案例:`t_lumos_content_diffs` 送審版 87 過;`-k docs_command_count` 4 過;`-k skill` 202 過。這三組只在送審版跑,沒有修前對照。
- S14:`candidates` 在送審版列 18 類,含 dup-impl(74 個迴圈)與 path-boundary(29 個)。只跑送審版。
- 逃逸帳檢查 `_escape_log_guard` 的判斷退回只看帳檔本身,與主線 62cc7613 一致(讀碼比對)。
- 不成立的相鄰路徑:F1(分支與迴圈)、F2(沒副檔名的非 Python 檔)、F3(子資料夾的設定)。

**③ 新發現在修前、修後的結果**

見各條的歸因行。F1、F2、F5、F6 是修復回歸,F3、F4 是原有漏查。

## 逐條判定

**manifest**
- `scripts/lumos:55140`(開檔有沒有 close):誤報。`_fr_read_head` 用 `with open(...)`。

**圖譜固定席**
- `lumos-cli-read`:不影響。這次沒動 `search` 的 superseded 濾網。
- `guard-kill`:不影響。沒動 `guard kill` 的結束碼與 `--json` 輸出。
- `design-loop`:不影響處置閘第五步。文件只加 SEE 與手冊標記句。
- `bound-tests-gate`:不影響。沒動綁定測試的判定。
- `lumos-cli-lifecycle`:不影響。沒動注入區塊。
- `測試假綠形態`:新測試多數附翻紅釘,修前版本也確實紅。F1 那條缺分支案例,屬覆蓋缺口。
- `pitfalls-code-loop`、`loop-convergence-recording`(RISK):不影響閘的判定。
- `pitfalls-lint-adapter`:「第二個例外 fr/」的敘述與程式一致,`fr/` 沒接進閘。
- 其餘只列名的節點:不必答。

**殘留問答**
- 這個範圍的 `governance/residual-index.json` 沒有改動。
- `docs/.governance-log.jsonl` 新增 52 行,其中含 `residual` 字樣的有 0 行。
- 所以沒有新增殘留,也就沒有換編號、改字重問或第二代理身分的問題。

**證據包**
- E88dac5bbf65c(資源,55140):誤報,理由同 manifest。
- secret-scan 是 off,資安這次沒掃到。

**其他**
- 本席的臨時目錄已用字面路徑刪除。repo 內沒有改任何檔。

最高等級是 major。
