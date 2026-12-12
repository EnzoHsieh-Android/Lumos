severity: minor

這輪我看過凍結 patch 裡的每一支檔,也在臨時 clone(9290fca3)裡對照了真代碼。三類裡沒有可直接利用的洞,只有一條縱深防禦類的 minor。

## 逐類

**① 提示注入:已看,無可利用的洞。**
- 證據包裡的規則代號、檔名、driver 名、狀態說明、`detail`,進派工詞前都走 `_lens_author_name_show`。這支會把框線字元 `─`、單角引號、反引號、反斜線和控制字元跳脫,並把隱形字轉成 `\uXXXX`。
- 這些外來字串都放在 `_frame_injected` 的注入框裡,框內遇到偽造的 `─────` 行會先拆掉。
- 工具寫死的指示句(`_LENS_EVIDENCE_HEAD`、`_LENS_EVIDENCE_MUST`)在框外,內容由工具決定,外來字串進不去。
- 編號 `id` 用 `E[0-9a-f]{12}(-[0-9]{1,6})?` 做 `fullmatch`,不符的照名字出口處理。
- `line`、`omitted` 只認真正的 int(排除 bool)。數字過大或型別怪異會丟例外,被 `except Exception` 接住,只附「internal」一行說明。
- 最後整段再過 `_lens_visible`。

**② 讀寫與執行越界:已看,無可利用的洞。**
- 讀端:`--evidence` 的路徑要通過 `_review_reports_segs_ok(strict=True)`。這一道擋空段、`.`、`..`、反斜線、NUL 和 `.git` 段,而且要以 `governance/review-reports/` 開頭。
- 讀檔再依序過:逐段 `lstat`(符號連結或非一般檔就擋,FIFO 也擋)、`resolve()` 必須在 repo 內、`O_NOFOLLOW` 開檔、1 MB 上限(讀 cap+1 位元組判斷)。
- 之後還要 sha256、`format` 欄位、`base`、`head` 都對得上才採用。讀不到的失敗訊息是固定句,不會回顯檔案內容。
- 寫端:`--out` 走 `_spec_freeze_out_path`,只收卷證資料夾,沿途不准符號連結或 `.git`,並且原子寫入。
- 掛鉤:`subprocess.run` 用 argv 清單,值是 `--evidence=<值>` 這一個元素,不會被當成選項,也沒有 shell 插值。含 NUL 或孤立代理字元的值不傳。過長導致 E2BIG 時,`OSError` 被接住、照常放行。
- 重叫舊版 lumos 時,只拿掉 `ev_at` 那一個元素。
- patch 裡沒有新寫的密鑰或信箱。測試檔的假檢查工具是測試自己寫進臨時目錄的腳本,沒有拿外來輸入拼命令。

**③ 非刻意、一步就能繞過的守衛:已看,有 1 條 minor。**
- 訊號遮罩改成多擋 SIGINT、SIGHUP(只擋處理器是 Python 函式的那幾個)。`_lint_spawn` 與 `_ss_touched` 兩處都是登記完才在 finally 解除。`Popen` 丟錯時也會解除。
- 遮罩會被子程序繼承,但程式註解已說明收工具一律用 SIGKILL,子程序也開在新 session,所以不影響收尾。
- `_lint_new_tools` 新增的 `_LINT_WT_REG["work"]` 寫入與還原,跟既有的工作樹模式同形,沒有發現漏刪或蓋掉別人那格的路徑。

## Finding

證據包開關讀的是審查中工作樹的 `.lumos/config.json`,被審分支能把證據包段整段關掉
severity: minor
blocking: 否
引句:「if cfg["mode"] == "off":」
- 這條只能標「推論、縱深防禦」。寫成 off 要刻意改設定檔,屬於範圍外的刻意偽造,我只順手提一句。
- 攻擊路徑:
  - 誰:被審分支的作者(AI 或人)。
  - 從哪:同一分支裡改 `.lumos/config.json`,寫入 `{"evidence_pack":{"gate":"off"}}`。
  - 送什麼:`_evidence_pack_config` 從 repo 工作樹直接讀這個檔,信任基準不是主線或 base 版。
  - 拿到什麼:`dispatch-lens --evidence` 回 `("", None)`,派工詞裡完全沒有證據包段,連「沒附上」的說明也沒有。審查席看不到密鑰命中的逐條必答題,這一步也不會留痕。
- 結構性觀察:`cmd_evidence_pack` 本身不看這個開關,關掉的只有派工端。
- 上輪對新增告警閘有「放寬前改讀分岔點版」的做法,這個新開關沒有比照。
- file:line:`scripts/lumos:81346`(`_dispatch_lens_evidence`,函式從 `scripts/lumos:81335` 起),設定讀取在 `_evidence_pack_config`。
- 重現:未能重現,已按規則自降為 minor。理由是它需要刻意改設定才成立,而且我沒有實際跑通這條路。

## 看過的檔(凍結 patch 裡每支)
- `ARCHITECTURE.md`
- `docs/lumos-toolchain-knowledge/Issues/證據包截斷多刪與測試缺口.md`
- `docs/lumos-toolchain-knowledge/Projects/證據包產生與派工注入_計劃.md`
- `docs/lumos-toolchain-knowledge/Systems/codex-harness.md`
- `docs/lumos-toolchain-knowledge/Systems/secret-scan.md`
- `docs/lumos-toolchain-knowledge/Systems/派工鏡頭.md`
- `docs/lumos-toolchain-knowledge/Systems/證據包.md`
- `scripts/hooks/claude/dispatch-lens-hook.py`
- `scripts/lumos`
- `scripts/test_lumos.py`(重點讀了 `_evp_*` 輔助函式、S8 訊號相關測試與 `_SPAWN_WINDOW_CHILD`;其餘測試用 grep 掃過危險寫法,沒有發現)
- `skills/lumos-code-loop/SKILL.md`
- `skills/lumos-design-loop/templates.md`
- `skills/lumos-project-notes/commands/06-代碼審與推送.md`
- `skills/lumos-project-notes/reference.md`

編排者附的 `r5-lens.txt` 讀過了。「這次新增的殘留算不出來」那段我自己翻了 patch:本輪沒有動 `governance/residual-index.json` 或 `docs/.governance-log.jsonl`,所以沒有殘留問答換編號或改字重問的情況。

臨時目錄 `/tmp/lumos-seat-work/code-證據包產生與派工注入/資安-sonnet` 已照字面指令刪除。

最高嚴重度:minor
