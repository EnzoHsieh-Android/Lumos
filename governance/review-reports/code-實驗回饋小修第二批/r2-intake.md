# code-實驗回饋小修第二批 r2 收貨紀錄

## 修補配對案例(派工前列,給新席當待驗範圍;不是已修好的證明)

| 組 | 角色 | 待驗行為 | 出處 | 測試或 probe |
|---|---|---|---|---|
| G1 | repair | roster 遇到沒有 auditor 的扁平派工單照舊跳過、印提醒並累計 skipped;卷證 code-seat-input-validation 第一輪內容的輸出與主線一字不差 | r1 C1、E1、G1 | `t_roster_flat_without_auditor_skipped` |
| G1 | preserve | 頂層同時有 auditor 與非空 seats 時數 seats 裡的席;auditor 是數字或物件的扁平派工單照舊算一席歸 unknown;seat-check 對扁平派工單照舊算一席 | 計劃範圍 2、S4 | `-k roster`、`t_seat_check_reads_seats_array` |
| G2 | repair | 同一段範圍的工具副本起點、終點狀態只算一次;改動裡沒有工具副本檔名時不算清單(收進 `_vendored_skip`) | r1 R1、G3、A2、R2 | `t_small_change_vendored_state_once` |
| G2 | preserve | 只豁免這次新增的原封不動副本、換掉或刪掉 hook 照點名、改名只看新路徑 | 計劃範圍 1、S1、S2 | `t_small_change_skips_vendored`、`t_lint_new_skips_vendored` |
| G3 | repair | 挑不到席只接專屬例外,其他程式錯誤不被印成挑不到席 | r1 G4、A1 | `t_seat_check_pick_error_only` |
| G4 | repair | 含孤立代理字元的材料、席名印出時不崩潰(JSON 用 ensure_ascii、文字改跳脫) | r1 E2 | `t_seat_check_lone_surrogate` |
| G4 | preserve | 能由 surrogateescape 編回位元組的材料路徑照收(異常派工單回報輸入錯誤_計劃的原決定) | 舊計劃做法 1 | `t_s1_seat_check_surrogateescape_dispatch` |
| G5 | repair | `minSdk` 寫在 `@Config(` 前面的行不列 | r1 C2 | `t_tq_config_sdk_not_skip` |
| G6 | repair | lint-waive 在主線與算不出起點兩條路的重跑提示通順;choice-points 的提示一字不改 | r1 C3 | `t_lint_waive_choice_with_diff_on_main` |
| G7 | repair | `lint-new --diff 4b825dc..HEAD` 起點收成完整空樹 | r1 A3 | `t_lint_new_diff_accepts_empty_tree` |
| 文件 | repair | 舊計劃與手冊跟上挑不到席 rc2、頂層陣列合法、`@Config` 兩個已知邊界例子 | r1 I1、I2、I3、E3、G2 | `lumos lint` 改到的節點 |

實作過程中編排者另裁一件(記在計劃審計修正紀錄):第 4 組原派工要求材料路徑改 UTF-8 嚴格驗證,會推翻 [[Projects/異常派工單回報輸入錯誤_計劃]] 依 Python 官方文件保留非 UTF-8 檔名的決定;改成只修印出,路徑照收。

## r2 席報告收貨(七席同輪收齊才落地,從逐字稿存)

report-normalize 七份已正規化;quote-check 五份全錨定,資源席 clean 沒有引句,資安席 S3 一句引的是 `governance/anchor-baseline.json`(不在快照裡)錨不到,由下表讀檔重現。seat-check 七份都過。通才席這輪逐條判了固定席;各席都沒讀上一輪報告。

| id | 席 | 等級 | 重現 | 歸因 |
|---|---|---|---|---|
| A1 | 架構對齊 | major | HIT:`grep -n 'except UnicodeEncodeError' scripts/lumos`,只有 `_seat_check_say` 是包在 print 外的備援,鄰居都是先消毒(`_esc_clean`、`_drift_m1_show`) | 上一輪修補(G4)帶進的第二種做法 |
| C1 | 正確性 | major | HIT:三席各自實跑,席名含 `\udc80`、帶 `--ledger`、有出界引句 → UnicodeEncodeError、rc1、帳檔 0 位元組 | 上一輪 G4 只修 stdout,同族路徑漏修 |
| C2 | 正確性 | major | HIT:讀 `t_seat_check_lone_surrogate`,五段都沒帶 `--ledger` | 同上 |
| G1 | 通才 | major | HIT:同 C1 | 同上 |
| S1 | 資安 | minor | HIT:同 C1 | 同上 |
| E1 | 邊界 | minor | HIT:同 C1 | 同上(主線舊版也會崩) |
| G2 | 通才 | minor | HIT:讀碼,頂層 auditor 加 `seats: []` 主線 1 席、新版 0 席;非陣列 seats 被當壞檔 | 上一輪修補(G1)的選擇 |
| E2 | 邊界 | minor | HIT:席位實跑 20 萬層巢狀,RecursionError、rc1 | 原有漏查 |
| E3 | 邊界 | minor | HIT:席位實跑 `E...H`(完整空樹加三點)回 env-unavailable,`4b825dc...H` 回 blocked | 上一輪修補(G7)的改寫條件不完整 |
| S2 | 資安 | minor | HIT:讀 `_sc_judge` 只看新路徑 `f[0]` | 原有行為,新註解寫得比行為寬 |
| S3 | 資安 | minor | HIT:讀 `governance/anchor-baseline.json` 的 note 與 `.lumos/lint-waivers.json` 三筆 C901 理由,依據是 12-01 無人值守授權 | 流程(授權判讀) |
| I1 | 整合 | minor | HIT:讀 Systems/規格閘 第 139 行與 `_small_change_check` 註解 | 上一輪文件沒跟上 |
| I2 | 整合 | minor | HIT:讀 Systems/design-loop 第 63 行 | 原有文件 |
| I3 | 整合 | minor | HIT:讀 異常派工單回報輸入錯誤_計劃〈做法〉1 | 上一輪只改了 [S1] |
| I4 | 整合 | minor | HIT:計劃全文沒有 `_sc_judge` | 上一輪文件沒跟上 |

## 先查世界

- PRIOR-ART: 外來字串在輸出的地方統一編碼或消毒,不在各個 print 外面各自補救(OWASP 輸出編碼原則,https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html 的「output encoding」;Python 的編碼錯誤處理器 backslashreplace/surrogateescape 說明,https://docs.python.org/3/library/codecs.html#error-handlers )。採用:外來字串組進文字、JSON、帳本前,用專案既有的消毒函式處理。
  - 方向:要換 — 上一輪在輸出端包一層「印不出才補救」,只蓋到 stdout 一條路,寫帳那條照崩、還多了第二種做法;換成源頭消毒,三條輸出路一次涵蓋,而且沿用專案既有函式。來源同上兩個網址。
- PRIOR-ART: JSON 解析超深巢狀會丟 RecursionError,不是 ValueError(Python json 文件說明遞迴限制,https://docs.python.org/3/library/json.html );採用:併進壞損 JSON 的處置。

## 處置

15 條全部折入:A1/C1/C2/G1/S1/E1(源頭消毒、補帶 --ledger 的測試)、G2(roster 空或非陣列 seats 回主線算法)、E2(RecursionError)、E3(起點是空樹一律改寫成兩點)、S2(裁判檔也看改名的舊路徑)、I1–I4(文件)、S3(流程:授權依據寫進收尾報告給使用者看,finding-kind=process)。資源席 clean。
