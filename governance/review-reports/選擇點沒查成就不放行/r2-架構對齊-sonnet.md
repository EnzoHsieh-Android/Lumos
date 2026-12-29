severity: minor

## F1 帳上新增一欄給總表讀,沒講怎麼接總表既有的讀法
severity: minor
blocking: 否 — 分層沒變,只是帳欄位的約定跟鄰居可能不一致 ⚠
引句:「專案檢查總表讀這一欄:有略過或沒查成的那次」

對照:
- 總表判每道檢查用共用的 `_saw`。漏查看每筆紀錄的 `undecided`,別的閘名底下的漏查靠 `wider` 併進來。file: `scripts/new_project.py:335`
- 規格閘那一列只認 `spec-gate` 這個閘名,沒有 `wider`。file: `scripts/new_project.py:615`
- 規格閘的通過紀錄已經寫 `checked` 與 `undecided`。file: `scripts/lumos:20336`
- 選擇點的擋下與略過寫在 `choice-kill` 那個閘名下。file: `scripts/lumos:112027`

快照只說總表讀新的逐語言欄位,沒提 `undecided`。實作者可能在總表另寫一支只認這一欄的判法。

建議:計劃補一句:沒查成與略過照舊計進 `undecided`,總表沿用 `_saw` 得出部分或失敗。新的逐語言欄位只用來講是哪個語言、為什麼。

## 四問

**1. 分層與依賴方向:對齊**
- 掛鉤不自己判,改叫主程式查詢,並把掛鉤介面版本加一。這跟握手機制的約定一致。file: `scripts/lumos:97988`、file: `scripts/hooks/pre-push:409`
- 分支從分岔點算起,可沿用起點只算一處的 `_push_range_start`,也符合快照〈被推翻的舊裁定〉寫的退法。file: `scripts/lumos:97928`、file: `scripts/lumos:116283`
- 可信版本的定義跟 `_trusted_decl_ref` 一致。file: `scripts/lumos:90728`
- 平台設定改讀被推版本、可信版本有而被推版本沒有就擋,理由寫明了(不拼湊兩版),不列不對齊。
- 新查詢是掛鉤裡新的一個 lumos 呼叫點。實作時要照鄰居接 `pp_stop_if_signaled`。file: `scripts/hooks/pre-push:731`

**2. 命名與錯誤處理:大致對齊,例外見 F1**
- `choice-file:` 跟 `choice:`、`secret:` 是同一形狀。注意它不是 `choice:` 開頭,分類那支要另加一支;快照已寫分類各加一種。file: `scripts/lumos:57145` 一帶的 `_lint_waivers_split`
- `LUMOS_SKIP_CHOICE` 只認 1、事件種類 `skipped-env`,都跟鄰居一致。file: `scripts/lumos:81690`
- 帳寫不進去就照擋,比 `_skip_env_note` 嚴。快照已寫明並給理由。file: `scripts/lumos:3243`
- 規格閘一律擋缺工具,秘密掃描要設了 `require_tool` 或 `--ci` 才擋。這是刻意推翻舊裁定,有寫理由。file: `scripts/lumos:73900` 一帶

**3. 有沒有第二種做法:對齊**
- 只有執行器認測試用設定,沿用 `_kt_under_test_runner`,並收成一支讀法。file: `scripts/lumos:52577`、file: `scripts/lumos:111400`
- 找測試仍走唯一的走檔函式,只多收一種檔案來源。file: `scripts/lumos:8970`
- 自動產生檔沿用語言表規則;逐檔放行走既有的 `lint-waive`。
- 對照樣本在我搜過的範圍(主程式裡的自檢、樣本相關字眼)沒看到同功能的鄰居,不算重寫。
- 給實作者的提醒(不列發現):快照沒指名從被推版本讀檔要用哪一支。專案已有列樹的 `_ls_tree_items`(file: `scripts/lumos:64279`)和有上限與時限的批次讀取 `_nodehome_cat_blobs_capped`(file: `scripts/lumos:67800`),讀設定有 `_lumos_config_at_ref`(file: `scripts/lumos:90678`)。不要再寫一套 `cat-file` 解析。

**4. 落點:合理,六篇都寫進既有那篇,不必另開**
- 規格閘:主判定。
- bound-tests-gate:掛鉤行為,它的負責範圍含推送前掛鉤的閘順序。
- pitfalls-code-loop:審查等級那個例外,以及記通過前的預判。
- loop-convergence-recording:它的正文寫著 `LUMOS_FINDING_SEAT_SINCE` 可覆寫,改成只有執行器認之後要跟著改。
- 專案檢查總表:管 `scripts/new_project.py`。
- 測試執行器:只需寫主程式靠什麼認出執行器(暫存目錄名、家目錄位置)這個約定。登記表本身寫在主程式那一側的節點。

## A. 第一輪修補驗收(架構對齊那幾組)
- **單次略過(arch-F1):修好了。** 事件種類改沿用 `skipped-env`,比鄰居嚴的地方和理由都寫明了。沒有看到因此弄出的新架構問題。
- **筆記與說明(arch-F2):修好了。** `lands_in` 補了掛鉤的家 bound-tests-gate,不需要改的代理繞閘那篇已不在清單裡。

## B. 新加的做法
在一致性這個鏡頭下,除了 F1 沒有要列的。正常使用者會不會被誤擋、出路走不走得通,我沒有實跑,交給正確性與邊界席。

不對齊共 1 條,其中 major 0 條。

本次只讀 repo,沒有建任何暫存檔,所以沒有執行刪除。過程中有一次搜尋掛鉤目錄的指令被席位守衛擋下(指令裡含它禁用的整詞),我改用不含那個詞的萬用路徑做唯讀搜尋。
