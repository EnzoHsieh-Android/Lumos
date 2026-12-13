severity: minor

**1. 分層與依賴方向:對齊。**
- 判讀掛在 `canary record --report` 既有的讀報告路徑上。接點是 `_report_severity_lines`(`scripts/lumos:20109`),也就是 `_report_reported_count` 和 `report-normalize --items` 用的那一套。
- 新欄位寫進帳列,放行判定不讀它們。這跟 `reported`(`scripts/lumos:21378`)的角色相同,是只給統計看的欄位。
- `gov --stats` 走 `cmd_gov` 的 canary mapper(`scripts/lumos:19870` 一帶)和 `_review_yield_round`(`scripts/lumos:20364`),沒有跨層直呼。
- 讀證據包沿用證據包計劃範圍 4 的讀端防護(逐段 lstat、`O_NOFOLLOW`、1 MB),沒有自寫第二套。
- 讀 head 樹用 `git show`,跟既有做法同一類。
- 找不到跨層直呼。

**2. 命名與錯誤處理:大致對齊,有兩處不一致。**
- 對齊的部分:
  - 新欄位登記進 `_GOV_FIELD_TYPES`(`scripts/lumos:19656`),跟 `finding_seats`、`reported` 同一處。
  - `_REVIEW_BASIS_SINCE` 加 `LUMOS_REVIEW_BASIS_SINCE`,照 `_finding_seat_since_key`(`scripts/lumos:20848`)和 `_FINDING_SEAT_SINCE`(`scripts/lumos:20845`)。
  - `_review_basis_config` 回 `{"mode","warnings"}`,照 `_note_lint_config`(`scripts/lumos:13228`)。
  - 去重鍵照 `_review_yield_round`。
- 不對齊的部分:見 F1、F2。

**3. 第二種做法:沒有 major 級的。**
- 證據包讀檔、生效日、開關、去重、帳欄登記都用既有的做法。
- 唯一接近的是 F1 的讀端失敗原因表。它是失敗訊息的寫法,不是另一套讀檔防護,所以只列 minor。

**4. 落點:合理。**
- 兩篇都已存在,`about_code` 都列 `scripts/lumos`(`loop-convergence-recording.md:92`、`reversibility-governance-ledger.md:85`)。
- 記帳時的判讀、誤報紀錄和密鑰清單屬於 `canary record`,寫進 `Systems/loop-convergence-recording`。
- 帳欄、`_GOV_FIELD_TYPES`、`gov --stats` 的誤報段寫進 `Systems/reversibility-governance-ledger`。
- 不需要另開一篇。
- 兩篇現在都沒寫負責範圍,建議實作時一併補上。
- 我沒有確認這兩篇各自的內容是否剛好對得上這些項目,這不影響落點判斷。

**F1. 證據包讀不到的原因另寫一套自由文字,沒用證據包計劃的代碼表,也沒核對 sha256**
severity: minor
blocking: 否
file: `scripts/lumos:20844`
引句:「證據包判不了時(沒帶 `--evidence`,或讀檔被擋、不是合法 JSON、三項核對任一不過)」
- 證據包計劃把讀端失敗集中成一張代碼表(`missing`、`outside`、`symlink`、`too_large`、`sha_mismatch`、`bad_json`、`bad_version`、`range_mismatch`、`internal`),並由測試守住鍵集合。
- 這份只寫「判不了:<原因>」,原因沒指定要用同一張表。
- 這份也沒有核對 sha256。dispatch 端的標記是 `路徑#sha256`,這份的 `--evidence` 只收路徑,卻另外記 `evidence_sha256`。讀端少一道 `sha_mismatch`。
- 建議:`why` 欄直接存證據包計劃的代碼,說明句也取自那張表。

**F2. 生效日被環境變數推遲時,這份沒寫要不要留事件和提醒**
severity: minor
blocking: 否
file: `scripts/lumos:20891`
引句:「可用環境變數 `LUMOS_REVIEW_BASIS_SINCE` 覆寫(讀法照 `_finding_seat_since_key`」
- `_finding_seat_required_block` 在環境變數把生效日推遲時,會印提醒並留 canary warned 事件(`scripts/lumos:20889` 一帶)。
- 這份只說讀法照抄,沒說有沒有這段提醒。
- 首筆帳時間讀不出時,既有做法是擋下並留事件,這份改成「當生效前」,只是靜默跳過。
- 這份判讀不是閘,不擋是合理的。但靜默跳過跟既有的留痕習慣不同。建議明寫「推遲時印一行提醒並留事件,或明確不留」。

⚠ 交編排者:兩個小處既有本身就不一致,我不硬判。
- `note_lint.gate` 預設是 `warn`(三值),這份的 `review_basis.gate` 是 on/off 二值、預設 on。`_nodehome_config`、`_fix_check_config` 等也各自不同,既有沒有統一。
- 範圍 2 說 `base` 只核對是 40 碼十六進位,S6 卻寫 base 或 head 不是凍結 patch 範圍兩端就判不了。條文自己對不上,屬設計審正確性席的範圍。

不對齊共 2 條,其中 major 0 條
