severity: minor

審查範圍是 `git diff` 凍結差異(程式包、測試包、筆記包都對過)。結論:沒有第二種做法,也沒有跨層直呼,只有五條結構正確、但跟鄰居寫法不一樣的小處。

## 問 1 分層與依賴方向:對齊
- 新指令 `cmd_loop_evidence_xz` 放在 `scripts/lumos:1823` 附近,緊鄰 `cmd_loop_replay` 與 `cmd_loop_rewrite`,跟既有迴圈指令同一區。
- 讀側的共用核心 `_evidence_xz_decompress`、`_snapshot_read`(`scripts/lumos:41600` 附近)放在 `_prov_read` 旁邊。回放(`scripts/lumos:1330`)和處置閘都往它呼叫。這個方向跟既有的「回放往處置閘呼叫」(`_loop_status_disposal`)一致,不是跨層直呼。
- 分派對應 `scripts/lumos:95545` 的 `evidence-xz` 分支,跟 `compress`、`verify-progress` 的寫法一致。參數名 `ex_files`、`ex_repo` 照 `rp_`、`rw_`、`vp_` 的前綴慣例。`HELP_WHEN` 也補了。
- `--repo` 的解法是 `Path(repo).resolve() if repo else _vault_repo_root(env)`,逐字等於 `_retro_root`(`scripts/lumos:25469`)和 `cmd_loop_replay`(`scripts/lumos:1380`)。
- 離開碼:2 是拒絕、1 是已動手但失敗,跟 `cmd_loop_cap_decision`(`scripts/lumos:26233`)的「不符回 2、寫不進去回 1」同形。
- 判定檔直接叫 `_codeloop_pass_read_verdict`(`scripts/lumos:80200`),不另寫一套讀法;這支只回傳、不印字,所以沒有混進 code-loop pass 的訊息。
- 路徑限制重用 `_spec_freeze_out_path`,並把共用段抽成 `_spec_freeze_out_parts`,沒有複製一份。

## 問 2 命名與錯誤處理:大致對齊,有三條小出入
- 命名:`_evidence_xz_*`、`cmd_loop_evidence_xz`、`_CANARY_EVIDENCE_SOFT_CAP_BYTES`(鄰居是 `_CANARY_SCOPE_SOFT_CAP_LINES`)都跟鄰居一致。
- 印字:外來文字一律走單一出口 `_say_block`(內含 `_out_clean`),成功行也過 `_out_clean`。`canary record` 的提醒用 `_esc_clean(...,80)`,跟上一段指紋提醒同款。放行指令用 `_codeloop_path_arg` 加引號,跟 code-loop 一族一致。
- 記帳:`_loop_gov_mark(env, lp, "evidence-xz", rel)` 已有先例 `replay-refreeze`(`scripts/lumos:1504`),也是 fail-open。
- 不對齊的三條見下面 C1、C2、C4。

## 問 3 第二種做法:沒有
- 讀審查帳走共用核心 `_canary_ledger_rows` 與 `_canary_ledger_scan`。原子寫入走 `_write_bytes_atomic`。檔案寫入前檢查走 `_write_refusal_reason`。路徑限制走 `_repo_walk_lstat` 一族。
- `_evidence_xz_sync`(F_FULLFSYNC 加資料夾落盤)是專案裡原本沒有的能力,不是既有函式的另一種寫法:既有的 `os.fsync` 只用在簽核帳(`scripts/lumos:18831`、`scripts/lumos:18856`),`_write_bytes_atomic` 本身不落盤。
- ⚠ 交編排者:路徑限制專案本來就有兩套,一套是 `_repo_path_unsafe`(`scripts/lumos:62286`,筆記審、回顧、判定檔讀取用),一套是 `_repo_walk_lstat`(`scripts/lumos:79052`,spec-freeze 的 `--out` 和圖譜資料夾用)。新指令選了後者,理由是它收的是使用者給的 review-reports 底下路徑,跟 `spec-freeze --out` 同形。鄰居本身不一致,我不判它不對齊。

### C1 讀審查帳讀兩遍,解碼方式也跟代碼審通過那一族不同
severity: minor
blocking: 否
引句:「for _d in _canary_ledger_rows(ledger, bad=bad):」
- 輸入:任何一次 `evidence-xz`。`_evidence_xz_ledger`(`scripts/lumos:1613`)先逐行把整本帳讀一遍只為了收壞行號,再呼叫 `_canary_ledger_scan` 又讀一遍。
- 鄰居:`_codeloop_pass_rows`(`scripts/lumos:80165`)一遍讀完、邊讀邊用 `_loop_review_row` 篩,而且用 `errors="replace"`,理由是「指紋要跟凍結時同一種解碼」。
- 不同處:新指令用嚴格解碼,整本帳不是 UTF-8 就拒壓。結構沒錯(兩邊都走共用核心),但讀法和鄰居不同。

### C2 已動手但失敗(離開碼 1)的訊息仍印「擋下:」
severity: minor
blocking: 否
引句:「_say_block(f"{rel}:刪原檔失敗({e.__class__.__name__})」
- 輸入:壓縮到刪原檔那步失敗。`scripts/lumos:1764`、`1781`、`1785`、`1791`、`1805`、`1810` 這幾處離開碼 1 的路徑都走 `_say_block`,開頭印「擋下:」。
- 鄰居:同形的離開碼 1(寫不進去),`cmd_loop_cap_decision` 印的是「沒記到:」,「擋下:」只配離開碼 2(拒絕)。新指令的 1 與 2 因此用同一個開頭,讀訊息分不出有沒有動過檔。

### C3 「原檔不在就改看旁邊 .xz」的判法在三處各寫一份
severity: minor
blocking: 否
引句:「if snapshot and not os.path.lexists(Path(root) / relpath) and os.path.lexists(Path(root) / f"{relpath}.xz"):」
- 三處:`_replay_git_blob`(`scripts/lumos:1318`)、`_evidence_xz_one`(`scripts/lumos:1728`、`1729`)、`_snapshot_read`(`scripts/lumos:41645`)。
- 這三處各自拼 `.xz` 檔名、各自 `lexists` 判斷。`_replay_git_blob` 的註解自己寫「跟快照純讀同一個判法」,卻是手抄一份,沒有共用的小函式,以後改規則要同步三處。
- 鄰居慣例:同類共用判斷(例如 `_repo_path_unsafe`、`_prov_read`)都抽成單一函式。

### C4 回放的凍結列解析多出兩種寫法,攔的例外各不同
severity: minor
blocking: 否
引句:「for line in g.get("rows") or []:」
- 三處:`_replay_file_integrity`(`scripts/lumos:1339`)攔 `ValueError`、`TypeError`、`RecursionError`;`_evidence_xz_scope`(`scripts/lumos:1684` 附近)攔 `ValueError`、`RecursionError`;既有的第三步(`scripts/lumos:1556`)只攔 `ValueError`。
- 鄰居:專案裡逐列解析帳列的讀法已有共用核心 `_canary_ledger_rows`(它統一攔 `ValueError` 與 `RecursionError`)。同一份 golden 的 `rows` 現在有三套互不相同的解析與攔錯。

### C5 凍結指令字串在兩支訊息裡各寫死一份,沒有常數
severity: minor
blocking: 否
引句:「"(git diff <merge-base>..HEAD -- ':/' ':(top,exclude)governance/review-reports/');抓不到檔名多半是材料放錯了。")」
- 位置:`scripts/lumos:41818`(資安席一步)和 `scripts/lumos:21846`(`canary record` 的大檔提醒)都寫死 `-- ':/' ':(top,exclude)governance/review-reports/'`。
- 鄰居:同檔內「印給人照抄的指令」有共用的字串來源,例如 `_codeloop_path_arg`、`_codeloop_freeze_args`、`_CODELOOP_SKIP_CMD`。排除路徑規格以後改一邊會漏另一邊,技能文件裡也還有第三份。

不對齊共 5 條,其中 major 0 條。

severity: minor
