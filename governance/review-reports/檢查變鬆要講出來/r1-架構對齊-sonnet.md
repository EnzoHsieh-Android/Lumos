severity: major

**問 1　分層與依賴方向：大致對齊，收工掛鉤的記帳路徑不對齊（F1）**

1. 旋鈕開關做成模組變數，只在指令分派處用 `with` 打開，跟鄰居一致。既有的模組旗標也是進出時設回，見 file: `scripts/lumos:73510`。讀法沿用 file: `scripts/lumos:97922`。
2. 旋鈕與逾時的點名、記帳放在規格閘開頭和 `cmd_codeloop_choice_only`，就是現有測試專用設定點名的兩處。對照 file: `scripts/lumos:3326`、`scripts/lumos:121598`。記帳沿用 file: `scripts/lumos:3230`。
3. 共用函式放 `_hookshared.py`、標記另開目錄，跟既有的分目錄做法一致，見 file: `scripts/hooks/claude/_hookshared.py:27`、`scripts/hooks/claude/check-graph-sync.py:988`。`systemMessage` 也有先例，見 file: `scripts/hooks/claude/deploy-verify-hook.py:2343`。
4. 雲端變數收斂到一支函式，加上靜態守衛，跟既有寫法一致，見 file: `scripts/lumos:229`、`scripts/lumos_tests/test_choice_checked.py:71`。

**問 2　命名與錯誤處理：命名對齊，本機帳的新種類有缺口（F2）**

1. 「登記表另列一類、守衛跟著認」跟現有的分類結構一致，見 file: `scripts/lumos:3286`。
2. `LUMOS_RANK_*` 改走同一支旋鈕讀法，是收斂，不是新做法。

**問 3　有沒有第二種做法：有一處（F1）**

## F1
severity: major
blocking: 是
引句:「先記本機帳並拿到成不成功,再看」
file: `scripts/hooks/claude/_hookevent.py:176`

1. 現有慣例是掛鉤不自己寫存活事件。`guard()` 在 `main()` 回來後統一寫一筆；要改種類的地方只呼叫 `mark()`（file: `scripts/hooks/claude/_hookevent.py:160`）。我在掛鉤目錄查 `record(`，只有 `_hookevent.py` 自己在叫。
2. 計劃讓 `_hookshared.py` 的新函式在本業中途就寫帳並拿回傳值。這是 `guard()` 之外的第二條寫入路徑。
3. 照現況，`guard()` 之後還會再寫一筆 `ok`。要做到計劃寫的「取代那一次的 `ok`」，得另外發明壓掉 `guard()` 那筆的機制，計劃沒有交代。
4. 建議把這件事做進 `_hookevent`：掛鉤用 `mark("off")`，由 `guard()` 寫帳，寫不進去時的「照講」也由它回呼。若一定要同步拿到結果，就在 `_hookevent` 提供正式入口，讓 `guard()` 知道這次已經記過。計劃要寫明選哪一種。

## F2
severity: minor
blocking: 否
引句:「本機帳加一種結果 `off`(檢查被關掉),取代那一次的 `ok`」
file: `scripts/lumos:25583`

1. 事件種類有兩處清單：`_hookevent.py:37` 的 `KINDS`，以及治理統計裡寫死的 `ok`、`timeout`、`error` 三欄。
2. 計劃只講加種類。統計那一側不改的話，`off` 會被靜默丟掉，跟現有「每種結果分開列」的做法不一致。
3. 計劃要把統計那支一起列進去。

**問 4　落點：既有五篇都該沿用，不必另開新篇，但漏了兩篇（F3、F4）**

## F3
severity: minor
blocking: 否
引句:「旋鈕的讀法預設一律回內建值;只有離線評分走的兩個入口」
file: `docs/lumos-toolchain-knowledge/Systems/retrieval-ranking.md:14`

1. 波及查詢旋鈕的現況記在 `Systems/retrieval-ranking`。第 14 行寫 `LUMOS_IMPACT_HOME=0` 回到舊制，第 17 行寫 `LUMOS_IMPACT_HARD_PIN=1` 的行為。
2. 改完之後，這些旋鈕只在兩個入口有效。`lands_in` 沒列這篇，那幾行會過期。
3. 範圍 1 應加上這篇；`pitfalls-code-loop` 只留推送閘不認旋鈕與點名記帳的部分。

## F4
severity: minor
blocking: 否
引句:「推送總結(乙)用這次推送的編號去治理帳找 `skipped-env` 的紀錄」
file: `docs/lumos-toolchain-knowledge/Systems/bound-tests-gate.md:8`

1. 這篇的負責範圍明寫管「推送前掛鉤的閘順序與一次列出全部擋下原因」，`push-summary` 的決策紀錄也在這篇。
2. 計劃把範圍 3 只掛到 `Systems/pitfalls-code-loop`。應改寫進 `bound-tests-gate`，並加進 `lands_in`。

**⚠ 交編排者（不計入條數）**

1. ⚠ 範圍 7 要合約測試與測試執行器「照同一套規則讀」逾時，目前是兩處各自解析（file: `scripts/lumos:105902`、`scripts/test_lumos.py:478`）。計劃沒說用同一支函式，還是逐字複本加守衛，專案裡兩種先例都有。建議寫明。
2. ⚠ 範圍 3 找略過紀錄，已有讀「帶推送編號事件」的 `_push_events`（file: `scripts/lumos:49433`）。它版控帳與本機帳都讀，計劃只寫治理帳。實作時應沿用這支，不要另寫讀法。

我對照了凍結材料與上列原始碼、筆記，沒有跑任何測試，也沒有改 repo 裡的檔；我那一層暫存目錄的刪除指令已執行。

result: 架構對齊審查完成，整份最高 major：收工掛鉤在 `guard()` 之外另寫本機帳是第二種做法，另有三條 minor（統計漏新種類、落點漏兩篇）。

不對齊共 4 條,其中 major 1 條
