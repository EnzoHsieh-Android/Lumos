severity: major

（注意：第 2 版快照第 71–80 行是範圍 1–7，第 110 行是 S25。以下 file 欄的行號指 scripts/lumos 的既有做法。）

**問 1 分層與依賴方向：大致對齊，一處有疑慮**
- 對齊：快取用 `_home_cache_read`/`_home_cache_write`（`scripts/lumos:76643`、`76673`）。派工掛鉤只呼叫 lumos，組字在 `lumos dispatch-lens`，掛鉤不自己開快取檔，這跟現行一致。
- 對齊：資安掃描併進新增告警閘的 `.lumos/lint-project.json` / `.lumos/lint.json`（`scripts/lumos:48051`、`48110`）。證據包只讀判定，沒有自己跑掃描命令，這是 r1 之後收斂的好方向。
- ⚠ S15 寫「不另外執行那條命令」，範圍 6 寫「讀新增告警閘的判定」，但兩處都沒說判定存在哪裡。新增告警閘的 SARIF 是放暫存目錄，事後會被清掉（`scripts/lumos:48545` 一帶的清理）。證據包產生時若要靠它，不是得去呼叫新增告警閘的執行路徑，就是它要先把結果存起來。這個銜接點設計沒寫，我沒法判是否跨層直呼，交編排者。
- 範圍 2 寫「另開背景行程、不佔鏡頭的等待時間」。既有背景工作的啟動寫法在 `scripts/lumos:78020`，帶 `LUMOS_LENS_LOCK_OWNER` 環境變數，不是另一套，但設計沒說明要不要重用，建議在實作時指到那支。

**問 2 命名與錯誤處理：大致對齊，三處 minor**
- 對齊：開關 `evidence_pack.gate`、`review_basis.gate` 值 block/warn/off，跟 `lint_new.gate`（`scripts/lumos:47888`、`48246`）同形。
- 對齊：`--json` 與 `lumos evidence-pack` 的命名風格跟既有的 kebab 指令相同。
- 對齊：記帳擋下回 2（S8）與既有 `--refuted-set` 一帶的 rc2 一致（`scripts/lumos:21131` 起）。
- 不對齊 F2：`_REVIEW_BASIS_SINCE` 沒寫環境變數覆寫。
- 不對齊 F3：證據包段排最前，跟既有附加段的接法不同。
- 不對齊 F4：依據狀態的帳欄、旗標名與判讀位置沒寫清楚。

**問 3 第二種做法：一處 major**
- 不對齊 F1：新發明「鎖檔逾時視為殘留、可接手」，跟既有鎖的明文設計相反。
- 快取清理（寫入時順手刪 7 天以上的檔）：既有 `_home_cache_write` 沒有這一步，但新增告警閘有同類的清理（`scripts/lumos:48545` 附近，`_LINT_NEW_STALE_SEC`）。這算沿用已有手法，不另列。
- 生效日常數與 `_REPLAY_ENGINE_REV` 改版（`scripts/lumos:20066`、`20845`）：命名與用法對齊。
- 資安來源誤報要另一席同意：沒有既有同類，但這是新規則，不是第二套機制。

**問 4 落點：大致合理，一處 minor**
- 派工鏡頭：已存在、有負責範圍、0 KEY，適合寫注入那一半。
- loop-convergence-recording 與 convergence-evidence-gate：已存在、各有 12–14 行 KEY，寫記帳與處置閘的新判法合理，另開一篇反而會把同一條判法切成兩半。
- 另開 `Systems/證據包` 管產生、編號、快取與來源狀態：合理，既有三篇都不管「產生一份證據」。
- 不對齊 F5：lands_in 沒列到實際要改的幾處家。

**F1 鎖檔逾時接手是第二種鎖做法**
severity: major
blocking: 是
file: `scripts/lumos:77951`、`scripts/lumos:77956`（`_excl_lock_try` 的 docstring 明寫「不自動接手既有鎖」，理由是 ABA 與背景工作可能仍活著，`stale_sec` 只能拿來診斷、不得拿來偷鎖）；另見 `scripts/lumos:77988`（`_lens_report_lock_timeout` 的處理是只回可查證的狀態、要人確認）。
引句:「鎖檔超過「掃描逾時上限加 60 秒」視為殘留、可以接手」
說明：同一個專案裡鎖有明文規則，逾時只診斷、不接手。證據包這把鎖是新的，但做法跟既有相反，S25 的「鎖檔超過時限時下一個程序應接手」就是為它寫的測試。設計沒說它為什麼不能沿用既有鎖，也沒處理既有 docstring 指出的接手後兩個程序都拿到鎖的風險。建議改成沿用 `_excl_lock_try` 與 `_excl_lock_is_mine`，逾時只回狀態（比照 `_lens_report_lock_timeout`）。或者設計要寫明為何證據包的鎖可以破例，並解決 ABA 問題。

**F2 生效日常數少了環境變數覆寫**
severity: minor
blocking: 否
file: `scripts/lumos:20844`、`scripts/lumos:20850`（`_FINDING_SEAT_SINCE` 另留 `LUMOS_FINDING_SEAT_SINCE` 覆寫，因為既有 87 處造帳測試用當下時間記載體，測試總檔預設推到 9999 年讓它們停在生效前）。
引句:「上線日是程式常數 `_REVIEW_BASIS_SINCE`」
說明：範圍 7 說比照 `_FINDING_SEAT_SINCE`，但只寫了常數，沒寫覆寫。`_REVIEW_BASIS_SINCE` 一旦生效，既有造帳測試的記帳都會被套上依據判讀（S23 的測試也需要能覆寫）。比照做法是同時給 `LUMOS_REVIEW_BASIS_SINCE` 與同形的可比鍵函式。

**F3 證據包排最前，跟既有附加段的接法不同**
severity: minor
blocking: 否
file: `scripts/lumos:78190`（`_lens_emit_with_extra` 把附加段「接在派工鏡頭原本的輸出後面」，`parts` 是追加）；`scripts/lumos:77403`（`_lens_text_cap` 對整段只有一個 `cap`，加 `tail`）。
引句:「`lumos dispatch-lens` 組派工附加內容時把證據包段排最前」
說明：既有的角色段、架構段都是接在圖譜輸出之後，沒有「放在圖譜前面」的先例。要做到 S4 需要擴充 `_lens_emit_with_extra`（例如加前置段），或另寫一條組字路徑。設計沒指定是哪一種；另寫會變成第二個組字點。兩段各自上限也需要確認是用 `_lens_text_cap` 的 `cap` 參數兩次呼叫，而不是自己重寫截斷。

**F4 依據狀態的帳欄與旗標沒寫，判讀位置跟既有模式不同**
severity: minor
blocking: 否
⚠ 交編排者確認既有慣例是否適用。
file: `scripts/lumos:93632`（`--finding-seat` 與 `--finding-source` 是可重複的 `id=…` 旗標，由編排者填、記帳寫側與處置閘共用 `_minor_release_check`，`scripts/lumos:41486`，兩邊用同一支核對、都驗報告 sha）。
引句:「判讀結果在記帳時寫進帳(每個發現 id 一個依據狀態)」
說明：既有慣例是「寫側與閘共用一支核對函式、帳上只存留痕的路徑與 sha」。設計改成記帳時判讀、把結果寫進帳、處置閘只讀帳。這樣設計有理由（切換開關後舊輪判定不翻），但它引入了跟 `_minor_release_check` 不同的做法。另外：新帳欄名、承載 `rN-evidence.json` 路徑與 sha 的旗標名（比照 `--report`/`--snapshot`/`--intake`/`--spec`）、`誤報:`/`複核:` 從報告讀出時走哪個既有讀報告函式（`_report_reader`，`scripts/lumos:20697`），這三件都沒寫名字。

**F5 lands_in 沒涵蓋實際要改的幾處家**
severity: minor
blocking: 否
file: `scripts/lumos:95246`（secret-scan 在 csharp-sec-b 有自己的家，主線沒有）；`scripts/lumos:18745`（`_KNOWN_GATES` 與 gov 統計的家是 canary-audit / reversibility-governance-ledger 一帶）。
引句:「新增 `--json`,只印規則、檔、行、提交前 8 碼與指紋」
說明：計劃要改 secret-scan（加 `--json`），也要改 `gov --stats`（S12、S13），這兩處的家不在 lands_in 裡。secret-scan 的 `--json` 要等它進主線，其家也要同步；`gov --stats` 的新段落要寫進實際管它的那篇（`Systems/canary-audit` 或 `Systems/reversibility-governance-ledger`）。計劃寫了 `Systems/證據包` 另開，可以，但另兩處應補列或註明「寫進哪篇」。

不對齊共 5 條，其中 major 1 條
