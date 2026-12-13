# csharp流程證據門檻 r3 收貨

## 為什麼有這一輪

r2 處置閘第一次問是過的;之後編排者照鏡像核對的結果又改了計劃三處(摘要框架清單、殺傷力 S3 分兩條路、補兩條依據來源),才再問閘,G3 判「spec 於審計後被改動」。正確順序是鏡像核對與小修都在記帳之前做完;這次反了,只能再審一輪。這輪是上限的最後一輪。

## 三席收貨(2026-12-13)

- 材料:r3-snapshot.md(spec_commit 7efe372ae7fd29a1978211ebcf9e7710c4930cbb)。
- 編制:末輪驗收只派前兩輪出過 major 的三個鏡頭(正確性、整合、資源併發);邊界、回滾、架構對齊這輪不派(工具規則:缺席提醒、處置閘不擋)。
- 機械三道:三份 quote-check 全數錨定;refcheck 無 missing。
- 發現編號:正確性 cr1–cr4、整合 ig1–ig4、併發 cc1–cc5,共 13 條;major 0 條。

## 依根因分組與去向

| 組 | 根因 | 條目 | 去向 |
|---|---|---|---|
| J1 | `fmt` 往下傳的細節沒寫定(預設值求值順序、tension 句型、新常數第二格、兩句錯誤) | cr1、cr2、cr3、cr4 | 折:`fmt=None` 函式內補;兩種 tension 句逐字寫定;新常數兩格寫定;共用函式只在形狀函式回空時呼叫 |
| J2 | 題目原文與觸發字、證據規則的落差 | cc1、cc2、cc4、cc5 | 折:`cs-dedupe` 補擋下那份要確認掉、單連線 SQLite 不算、證據填最直接一支其餘寫 reason;`cs-timeoutdone` 原文涵蓋對沖、提交結果不明、訊息重試;限制補三種齊不齊不驗 |
| J3 | 依據來源網址失效或宣稱對不上 | ig3、cc3 | 折:拿掉打不開的 dzone;MassTransit 例外頁換成能開的網址;saga 那列改「常見原因之一」;InMemory 那列改指 EF Core 測試策略頁加第三方實測 |
| J4 | 文件同步清單與回頭條件 | ig1、ig2、ig4 | 折:補 Systems/補新語言SOP 題數行;型錄、SKILL、csharp規則包原句限縮主詞再補句;REVISIT 改成逐處打開確認、grep 詞放寬 |

## 機械重現

| id | 命令 | 結果 |
|---|---|---|
| cr1 | 讀 scripts/lumos:`def _disp_type_err` 在 `_DISP_EVIDENCE_FMT = …` 之前 | HIT |
| cr2 | 讀 `_dispositions_tension_shape` 缺 evidence 句:「chosen=suggested 要附 evidence(這次改動裡採新做法的那一行 path:line,或 test:<名>)」,與 `_DISP_EVIDENCE_FMT[0]` 字面不同 | HIT |
| ig1 | 讀 Systems/補新語言SOP 第 86 行「題數參考：kt=7、cs=5…」 | HIT |
| ig3、cc3 | 兩席各自實測網址狀態;編排者另以網搜確認 EF Core 連線韌性頁與 MassTransit 例外頁內容 | HIT(採信兩席實測的 404、403) |

refuted: none

## 先查世界

PRIOR-ART: J2 擋下的那份要當重複確認——inbox 模式文章與網搜結果一致:唯一鍵違反是「成功路徑」不是錯誤,輸的一方應被當成重複處理。來源 https://milanjovanovic.tech/blog/implementing-the-inbox-pattern-for-reliable-message-consumption ;https://oneuptime.com/blog/post/2026-07-22-inbox-pattern-atomic-deduplication/view
PRIOR-ART: J2 單連線 SQLite in-memory——EF Core 測試策略文件說明 SQLite in-memory 要保持單一連線開著。來源 https://learn.microsoft.com/ef/core/testing/choosing-a-testing-strategy
PRIOR-ART: J1 是本工具內部的錯誤句組法,沿用既有 `fmt=` 先例;J3、J4 是出處與文件同步,不查外部做法。
方向檢查:前兩輪 major 的組(題號、文件同步、提示分題、題目涵蓋)這輪都沒有 major,不觸發。

## 處置

- 折入 13 條:cr1–cr4 ig1–ig4 cc1–cc5。
- 放行 0 條。
- 新增機制:無。
- 順序:這次鏡像核對與小修在記帳前做完。
