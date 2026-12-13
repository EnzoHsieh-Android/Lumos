# csharp流程證據門檻 r2 收貨

## 六席收貨(2026-12-13)

- 材料:r2-snapshot.md(spec_commit 2421b9b700bd8da268eae1e896fefe5a54ed0b8d)。
- 機械三道:六份 quote-check 全數錨定;refcheck 只有回滾席一條 missing(`docs/x-knowledge/Issues/foo.md`,是該席在自己臨時 repo 造的實驗檔,不是 repo 宣稱)。架構對齊那份用 report-normalize --write 純搬格式。
- 發現編號:架構對齊 ar1–ar2、併發 cc1–cc5、回滾 rb1–rb4、整合 ig1–ig7、邊界 bd1–bd9、正確性 cr1–cr5,共 32 條;major 3 條(cc1、ig1、bd1)。

## 依根因分組與去向

| 組 | 根因 | 條目 | 去向 |
|---|---|---|---|
| H1 | 「提示文字分題」與「不改形狀函式簽名」互斥,分題的改動對象沒列齊或不存在(r1 折入時自己寫出的矛盾) | ig1、bd1、cr1、ar1、ig2、bd2、bd3 | 折:改走既有 `fmt=` 往下傳,三支函式加選填 `fmt`、新常數 `_DISP_TEST_EVIDENCE_FMT`;tension 缺 evidence 句與共用規則行列入;樣板不另加欄位(題目原文已寫 test:);共用函式非字串回空讓位 |
| H2 | 題目原文漏了流程實例的同時事件與資料庫真實性 | cc1、cc2 | 折:`cs-compensate` 補同一實例同時收事件、`cs-comprerun` 補補償與遲到成功同時;`cs-dedupe` 補同時處理要用會執行唯一索引的資料庫 |
| H3 | 觸發字範圍與共用 | cc3、cc4、bd6、cr4、bd7 | 折:補對沖、EF Core 連線韌性、MassTransit 訊息重試、`.Retry(`、`RetryForever`、Event Hubs 與儲存體佇列觸發;沒收的框架寫進限制;流程觸發字定成共用常數;修法行也觸發寫進隱患 |
| H4 | 文件同步、既有決策與落點 | ar2、ig3、ig4、ig5、ig6、bd9、rb3 | 折:型錄與 SKILL 改成「補一句」不刪「不接閘」;csharp規則包 WHY 標被取代並另寫新 WHY,舊否決比對補這條與調研的偏離說明;noclause 照實寫並加 REVISIT;lands_in 補 Systems/每輪修補差異派工;效能檢核目錄只補 cs;只拿掉旗標的回退補要改回的文件 |
| H5 | 回退與在途分支描述跟程式不符 | rb1、rb2、rb4 | 折:新建 Issue 也會讓留痕失效;回退節講明工具那句提示沒帶 --carry、照回退節做;S4 補 tension 選 suggested 一列 |
| H6 | 張力提示把人推向不用測試的 tension existing | bd5、cr3 | 折:寫進隱患 AI 逃題與〈不做〉,說明為何不為四題另開例外 |
| H7 | 事實描述錯誤 | ig7、bd4、cr2、cr5、bd8、cc5 | 折:範例檔整批被排除不會出題;行尾註解剝除條件改成前後任一邊;S1 改「這四題不應亮」;去重紀錄保留期限列進不做與限制 |

## 機械重現

| id | 命令 | 結果 |
|---|---|---|
| ig1、bd1、cr1、ar1 | 讀 `_disp_satisfied_shape(ent, platforms, default_platform)` 與 `_disp_type_err(ent, key, what)`:都沒有題號也沒有 fmt 參數,只有 `_disp_value_type_err` 收 fmt | HIT |
| cr2、ig7、bd4 | `grep -rniE "saga|compensat" configs/ast-grep/csharp-choice/samples` 零命中;`_RULEPACK_SAMPLE_RE` 存在 | HIT |
| cc3、bd6、H3 補字 | 程序內掛四題與新觸發字、重建 _STACK_TRIGGERS:對沖、EnableRetryOnFailure、UseMessageRetry、Policy…Retry(3)、EventHubTrigger 都亮逾時題或去重題;GetRetryCountAsync、RetryPayment、new Queue<int>() 不亮;預期值表全列對 | HIT;BAD 0 |
| rb1 | 回滾席在臨時 repo 實測新增 Issues 筆記後 `_codeloop_record_valid` 回 False | HIT(採信該席實測,簿記白名單不含 Issues/) |

refuted: none

## 先查世界

PRIOR-ART: H2 流程實例同時收事件——MassTransit saga 指引把「同時有多個事件對應到同一實例」列為最常見的 saga 併發問題,建議樂觀併發加重試或資料庫鎖;NServiceBus saga 併發文件同樣把資料爭用列為要處理的情境。採用:流程題原文要求涵蓋同時事件。來源 https://masstransit-project.com/usage/sagas/guidance ;https://docs.particular.net/nservicebus/sagas/concurrency
PRIOR-ART: H2 測試資料庫真實性——微軟 EF Core InMemory 文件不建議拿它測試,第三方實測顯示唯一索引在 InMemory 不擋重複、換 SQLite 記憶體模式或真資料庫才擋。採用:題目原文寫明不收 InMemory。來源 https://learn.microsoft.com/ef/core/providers/in-memory/ ;https://www.dotnet-guide.com/articles/ef-core-inmemory-provider-pitfalls/
PRIOR-ART: H3 重試來源——微軟 .NET HTTP 韌性文件說明對沖會並行重送慢請求、標準處理器預設對所有方法重試(併發席已核對)。採用:觸發字補對沖與連線韌性。來源 https://learn.microsoft.com/en-us/dotnet/core/resilience/http-resilience
PRIOR-ART: H1 是本工具內部的錯誤句組法,沿用 repo 既有 `fmt=` 往下傳的先例(`_disp_value_type_err` docstring 記的代碼審決定),不查外部。
方向檢查:H1 與 r1 的 G2(文件同步)不同根因——r1 是文件與提示句沒列齊,r2 是 r1 折入時自己寫出「不改簽名」與「要分題」互斥;不算同一組連兩輪 major,不觸發方向檢查。H1 屬「修補本身造成的新問題」,r3 驗收時特別看折入段落。

## 處置

- 折入 32 條:ar1 ar2 cc1–cc5 rb1–rb4 ig1–ig7 bd1–bd9 cr1–cr5。
- 放行 0 條。
- 新增機制:無(`fmt` 選填參數是既有做法的延伸;沒有新設定鍵、新帳欄、新指令或旗標)。
