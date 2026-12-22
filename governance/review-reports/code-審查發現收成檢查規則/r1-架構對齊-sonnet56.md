severity: major

## F1 `check --diff` 取差異時少了 `--no-textconv`

severity: major
blocking: 是

引句:「r = _fr_git(repo_root, "-c", "core.quotePath=false", "diff", "-U0", "--no-color", "--no-ext-diff", rng, "--")」

file: `scripts/lumos:55563`

具體失敗場景:
- 專案的做法是「取差異內容的呼叫一律關掉外部程式與文字轉換」,註解在 `scripts/lumos:84176-84177`。同類呼叫(`scripts/lumos:84179`、`89277`)兩個旗標都帶,這支只帶了 `--no-ext-diff`。
- 輸入:被檢查的 repo 有一份未提交的 `.gitattributes`(`*.py diff=x`),本機設定裡有 `diff.x.textconv`。
- 走到 `_fr_check_diff` 後,git 會執行那支 textconv 程式。
- 差異內容同時被換成轉換後的文字,行號集合變成空的。原本該報的 `fr/path-prefix-startswith` 消失,印「沒有命中」,rc 0。
- 既有守衛 `t_lumos_content_diffs_all_disable_external_drivers` 的判法(`scripts/test_lumos.py` 的 `_content_diff_unguarded`)只要求 `--no-ext-diff`,照判法讀這一處不會翻紅。這一點是讀碼判斷,沒有跑那支測試。

依據: repro: 臨時 repo 第二個提交加一行 `return p.startswith(root)`,跑 `python3.14 <副本>/lumos finding-rules check --repo <臨時 repo> --diff HEAD~1..HEAD`;先不設 textconv,再設一次(`tc.sh` 寫一個記號檔後固定輸出 `same`)
```
--- 沒設 textconv
審查常挑的寫法,這裡有 1 處(只報不擋,誤報由讀的人判):
  a.py:3  fr/path-prefix-startswith  路徑用 startswith 比前綴、比較對象沒補分隔符:…
--- 設了 textconv(未提交的 .gitattributes)
三條規則都沒有命中(只看範圍裡改到的行)。
rc=0
textconv-ran 內容:
ran
ran
```

## F2 另寫了一支 git 包裝 `_fr_git`

severity: minor
blocking: 否

引句:「"""跑一支 git(逾時 120 秒);回 CompletedProcess,跑不起來回 None。"""」

file: `scripts/lumos:55548`

具體失敗場景:
- 既有的 `_lens_git(repo_root, *args, quote=True, binary=True, timeout=120)`(`scripts/lumos:88606`)做的是同一件事。它的說明還記了先前架構審的結論「不另寫第三個 git 包裝」。
- 新包裝少接了 `ValueError`(`_lens_git` 因參數含 NUL 崩過才補上)。之後對 `_lens_git` 的防護修補不會套到這裡。
- 專案裡已另有 `_ns_git`、`_lint_wt_git`,鄰居本身不只一支;目前從命令列也構不出行為差異,所以列 minor。

依據: file: `scripts/lumos:88606`

## F3 「是不是 Python 檔」的 shebang 判斷又寫一份

severity: minor
blocking: 否

引句:「return first.startswith(b"#!") and b"python" in first」

file: `scripts/lumos:55539`

具體失敗場景:
- 既有的唯一判定是 `_shebang_line_is_python`(`scripts/lumos:18322`),派工鏡頭與存量漂移共用。`_drift_probe_is_py` 的說明記了先前架構審把另寫的一份併掉。
- `_fr_is_python` 又內嵌一份。日後改首行判定(例如認別的直譯器寫法),`finding-rules check` 不會跟著改,同一支無副檔名的檔在兩處判法不同。

依據: file: `scripts/lumos:18322`

## F4 自寫中位數

severity: minor
blocking: 否

引句:「return xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2」

file: `scripts/lumos:54947`

具體失敗場景:
- 專案的治理報表一律在函式內 `import statistics` 用 `statistics.median`(`scripts/lumos:22667`、`23132`)。
- `_fr_median` 是第二份實作。算出的值相同,差別只在多一支要維護的工具函式。

依據: file: `scripts/lumos:22667`

## F5 範圍右端自己拆

severity: minor
blocking: 否

引句:「right = (rng.split("...", 1)[1] if "..." in rng else rng.rsplit("..", 1)[1]) or "HEAD"」

file: `scripts/lumos:55562`

具體失敗場景:
- 既有 `_diff_range_ends(root, rng)`(`scripts/lumos:44010`)已回「起點、終點」,涵蓋 `A..B`、`A..`、`A...B`。
- 這裡另拆一次。日後範圍寫法的處理改在共用函式時,這支讀的「右端那一版」不會跟著改。

依據: file: `scripts/lumos:44010`

## F6 修補紀錄自己讀,沒走既有讀法

severity: minor
blocking: 否

引句:「files = sorted(base.glob("*/r*-fix.json"))」

file: `scripts/lumos:54992`

具體失敗場景:
- 既有 `_fix_load_record`(`scripts/lumos:29192`)是修正紀錄的讀法,含大小上限與形狀驗證。
- `_fr_fix_categories` 另訂 2MB 上限,超過就截半再解析,解析失敗靜默略過。形狀條件也不同:沒有 `base` 型別檢查。
- 結果是同一份 `rN-fix.json`,修正關卡判「讀不懂」,stats 卻照算分類(或反過來)。

依據: file: `scripts/lumos:29192`

## 逐條判定

**固定席合約**(我對照 `scripts/lumos` 的 hunk 位置:簿記檔清單、新增區塊、cochange 排除清單、HELP_WHEN、parser、分派):
- `guard kill` 兩條、`search` 排除 superseded、re-inject 保留手寫內容、處置閘第五步:這次的 hunk 沒碰這些路徑。
- `bound-tests`:沒改閘本身。簿記檔清單多一個決策帳,跟其他帳同一種處理。
- 測試假綠形態:新增的是新功能測試,不是「修 bug 的還原翻紅釘」,不適用。
- 上述合約綁的測試我都沒有跑。

**其他固定席節點**(只列名的那些):沒有逐篇打開,不下判定。

**新增殘留那一題**:被審快照的檔案清單沒有 `governance/residual-index.json`;`docs/.governance-log.jsonl` 新增的行裡沒有 `residual-ask`。依此看,沒有換編號或改字重問的殘留可對,「第二個代理」也沒有問答列可比。這只憑快照裡的差異,機器那段自己標了「算不出來」。

**manifest 與證據包**:派工詞沒有附 manifest,「證據包全文在下一行指的檔」後面沒有給路徑,所以沒有判。

**清理**:我那一層臨時目錄已用指定的整行指令刪掉。

## 三問

**1. 分層與依賴方向:對齊。**
- 新區塊放在 `cmd_rule_gap` 與 `_testlayers_load_config` 之間(`scripts/lumos:54721` 之後),入口是 `cmd_*`,由 `main()` 分派。
- `_fr_dispatch` 有 `_perf_assume_dispatch`(`scripts/lumos:59559`)的先例。
- 重用了 `_anchor_repo_root`、`_canary_ledger_rows`、`_jsonl_append_verified`、`_write_bytes_atomic`、`_visible_lines`、`_report_severity_lines`、`_diff_added_lines`、`_rules_load`、`_rules_declared_ids`。
- 沒看到跨層直呼。

**2. 命名與錯誤處理:對齊。**
- `_fr_` 前綴、`cmd_finding_rules_*`、`fr_*` 的 argparse dest,跟 `rule-gap` 的 `rg_*` 同一套。
- 擋下走 stderr「擋下:」加 rc 2(`_anchor_repo_root`,`scripts/lumos:46384`)。
- 決策帳追加寫加讀回自驗,跟審查帳同一支。
- 測試用 `_load_lumos_inproc`、`check`、`gctl-` 前綴,跟既有 `t_*` 一致。
- 讀 `.lumos/config.json` 是直讀加 fail-open,鄰居也有這種寫法。

**3. 第二種做法:有。**
- F2 git 包裝、F3 shebang 判定、F4 中位數、F5 範圍拆解、F6 修正紀錄讀法。
- F1 是沒照既有的取差異旗標寫法,而且會產生錯的行為。
- 三條規則的 AST 走訪(`_FrScope`):我沒有找到專案裡有同功能的作用域與 import 解析,只看到各處自己 `ast.walk`,所以不列。這一點沒有窮舉搜尋。

不對齊共 6 條,其中 major 1 條。

最高等級是 major。
