severity: minor

## F1 單次略過的記帳與放行規則跟既有的 `LUMOS_SKIP_` 不同,卻寫成沿用慣例
severity: minor
blocking: 否 — 結構相同(環境變數只認 1、在工具裡判、寫治理帳),不同的是錯誤處理和帳事件命名
引句:「先寫帳再放行;帳寫不進去就不略過。帳上記誰、哪個版本、原本會擋的原因。」

對照:
- 既有的單次略過,寫帳失敗照樣略過,只把訊息換成「沒有留下紀錄」。`file: scripts/lumos:3243`(`_skip_env_note`)、`file: scripts/lumos:81690`、`file: scripts/lumos:72364`、`file: scripts/lumos:73862` 都是如此。
- 帳事件種類一律叫 `skipped-env`。快照只寫「新的略過事件」,沒有給種類名。
- 專案裡「寫不進帳就不算數」的做法有先例,但用在人的簽核與人裁,不是環境變數略過:`file: scripts/lumos:23639`、`file: scripts/lumos:32201`。

建議:
- 事件種類沿用 `skipped-env`。
- 「帳寫不進去就照擋」如果是刻意的(需求要求略過一定留帳),在計劃裡寫明這一道比鄰居嚴、為什麼。〈依據來源〉與 S15 的「既有單次略過的寫法」也要跟著改。
- ⚠ 交編排者:若把「略過的放行條件改變」認定為第二種做法,這條應升 major。

## F2 `lands_in` 漏了掛鉤行為的落點,代理繞閘問人那篇可能沒有東西可寫
severity: minor
blocking: 否 — 是筆記落點,不影響分層或做法
引句:「或專案沒有圖譜時,也先問有沒有宣告,有就擋並印單次略過的寫法。」

對照:
- S11 改的是 `scripts/hooks/pre-push`。`lands_in` 四篇裡,規格閘只管 `scripts/lumos`,其餘三篇各管 `bypass-ask-hook.py`、`new_project.py`、`test_lumos.py`,沒有一篇是這支掛鉤的家。掛鉤的家是別的節點,例如 `file: docs/lumos-toolchain-knowledge/Systems/棧別提問表態閘.md`、`file: docs/lumos-toolchain-knowledge/Systems/bound-tests-gate.md`。
- 代理繞閘問人已經用前綴認所有 `LUMOS_SKIP_*`(`file: scripts/hooks/claude/bypass-ask-hook.py:1029`),新的 `LUMOS_SKIP_CHOICE` 不必改它。

建議:
- `lands_in` 補一篇掛鉤的家,寫「規格閘沒跑成時掛鉤怎麼擋」。
- 代理繞閘問人若不改程式,從 `lands_in` 拿掉,或寫明要補的是哪一句。
- 規格閘那篇寫進既有的即可,不用另開。

## 四問

**1. 分層與依賴方向:對齊**
- 掛鉤不自己判,改叫主程式查詢,跟既有寫法一致(`file: scripts/hooks/pre-push:995` 註明開關、記帳都在工具裡判)。
- 可信版本的定義跟 `_trusted_decl_ref` 一致(`file: scripts/lumos:90728`)。
- 放行走既有的 `lint-waive` 入口(`file: scripts/lumos:57277`)。

**2. 命名與錯誤處理:大致對齊,例外見 F1**
- `choice-file:` 前綴跟 `choice:`、`secret:`、`contract:` 同一形狀。分類與確認問句各加一種,也是照既有加法(`file: scripts/lumos:57180`、`file: scripts/lumos:57144`)。
- `LUMOS_SKIP_CHOICE` 只認 1,跟鄰居一致(`file: scripts/lumos:81690`)。
- 工具不在時第一行給安裝指令、不自動安裝,跟秘密掃描一致(`file: scripts/lumos:73899`)。秘密掃描要設了 `require_tool` 或 `--ci` 才擋,這份是一律擋;快照已在〈被推翻的舊裁定〉寫明理由,不列為不對齊。

**3. 有沒有第二種做法:對齊,有一處提醒實作者**
- 測試用設定只有執行器認,沿用 `_kt_under_test_runner`(`file: scripts/lumos:52577`、`file: scripts/lumos:111400`)。
- 自動產生檔用語言表既有的規則,沒有另立一份。
- 登記表加掃原始碼的測試,跟專案既有的分類守衛同一類。
- ⚠ 「被推版本找測試」在專案裡已有 `_test_in_tree`(用 `git grep` 直接查提交,`file: scripts/lumos:106480`)。快照改成寫暫存目錄再交原本找測試的程式,目的是跟現在的判法一致,我不列為第二套。實作時讀檔應重用既有的批次讀取(`_kt_sit_read_many`,或 `_nodehome_cat_blobs_capped`,後者見 `file: scripts/lumos:12589`),不要再寫一支讀檔。

**4. 落點:大致合理,見 F2**
- 規格閘、專案檢查總表、測試執行器三篇都已存在,寫進既有那篇即可,不必另開。
- 代理繞閘問人是否需要寫、掛鉤的家是否漏列,見 F2。

不對齊共 2 條,其中 major 0 條。

本次只讀 repo,沒有建立任何暫存檔,所以沒有執行刪除。
