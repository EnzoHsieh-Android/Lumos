# csharp流程證據門檻 r1 收貨

preflight-4: ran

## 首輪前掃(sonnet 一席,四項清單;程式語意以程序內實呼叫 _stack_norm_line、_stack_applicability 佐證)

- ① 未定義的詞、② 壞引用(無)、③ 範圍自相矛盾:直接修真檔,不算發現。
- ④ 語意類命中(修真檔並留前後對照;都沒動到核心裁定,不升級):
  - 寫側形狀函式不知道題號:前「寫側 `_disp_satisfied_shape` 與 tension 選 suggested 的證據遇到帶旗標的題」→ 後「`_disp_satisfied_shape` 與 `_dispositions_tension_shape`(兩支目前都不知道是哪一題,要多收一個參數…)」。
  - 讀側判斷位置:前「讀側 `_one` 的 satisfied 與 tension 分支同一條判」→ 後「在 `_one` 裡兩條路共用的 `_ev` 之前判(讀側 tension 形狀函式帶 check_evidence=False、不驗證據)」。
  - 誤觸發描述反了:前「註解剝掉後的 `compensation` 字樣都會亮」→ 後「識別字會亮;整行註解與字串裡的不會(另列兩種沒被剝的註解)」。
  - na 門檻:前「≥10 字」→ 後「去空白標點後中文 ≥10 字或總長 ≥25 字」;todo 的理由同門檻補進用詞。
  - `--carry`:前「只答新題」→ 後「帶過 id 相同且仍適用的舊答案,新題留空」。
  - 預期值表行數門檻列:前「(`cs-async` 以外照舊)」→ 後「其餘非 shape_only 的五題照舊因門檻亮」,輸入改寫成「超過專案行數門檻(預設 300)」。
  - 預期值表 Idempotency-Key 列 when/when_raw 自相矛盾:改成「放 when_raw」一種說法。
  - 漏觸發:補 `(?:Add|Use)Wolverine`、`Automatonymous` 兩個觸發字;限制補「只認 .cs」「狀態機只認 MassTransit」;隱患補「.NET 的 *.Tests/ 測試專案不被排除,要求的測試本身會再觸發」。
- 前掃確認成立的宣稱:字串會被剝(Idempotency-Key 放 when 永遠不亮)、只有 .cs 走 cs 題組、shape_only 不因門檻亮也不進整組清單、全表 id 由 t_stack_question_triggers 釘住、表態不合法回 2 不寫入、讀側自動 na 判要人答。

## 六席收貨(2026-12-13)

- 機械三道:六份 quote-check 全數錨定、refcheck 全部 ok、seat-check 只觀測(六份都沒寫凍結快照的檔名,但引句都錨回快照,不算漏看)。回滾、正確性、併發三份等級行縮排,用 report-normalize --write 純搬格式。
- 發現編號:架構對齊 ar1–ar2、邊界 bd1–bd8、整合 ig1–ig5、回滾 rb1–rb6、正確性 cr1–cr5、併發 cc1–cc8,共 34 條;major 8 條(bd1、ig1、ig2、ig3、rb2、cr1、cc1、cc2)。

## 依根因分組與去向

| 組 | 根因 | 條目 | 去向 |
|---|---|---|---|
| G1 | 題號違反全表題號格式守衛(只准一個連字號) | bd1、ig1、cr1 | 折:改名 cs-dedupe、cs-compensate、cs-comprerun、cs-timeoutdone;不放寬守衛 |
| G2 | 「satisfied 可附 path:line」的文字與提示句沒跟新規則同步 | ig2、bd8、cc7、cr5、ig4 | 折:範圍 3 列齊節點、skill、指令說明;範圍 2 提示文字分題;效能檢核目錄題數整串照實重寫 |
| G3 | 型錄 D-列對應寫錯、「情境決策表不出題」散在多處 | ig3、cc2 | 折:只宣稱 D-3、D-11、D-14;D-2、D-10 列進不做;冪等鍵字樣移出觸發字;SKILL 與 csharp規則包同步 |
| G4 | 寫側與讀側版本錯開 | rb2 | 折:隱患節寫清兩種情況,上主線時補一行相容 RULE(照表態閘既有先例);不加版本檢查機制,理由寫在隱患節 |
| G5 | 題目原文沒寫出來、沒涵蓋同時重送、做到一半失敗、亂序 | cc1 | 折:新增〈四題原文〉一節 |
| G6 | 觸發字漏亮、誤亮與限制沒寫全 | bd5、bd6、cr3、cr4、cc5、bd7、cc6、ig5 | 折:補 ServiceBusTrigger 等、Saga 拿掉字邊界、補重試寫法、`\s*<`;摘要改「或」;隱患補刪除行、只改內文不亮(全框架)、工具鏈範例檔 |
| G7 | 逃口與證據強度 | bd2、cr2、cc4、cc3、bd3、bd4 | 折:隱患補 tension existing 逃口;限制補 Skip/空殼、test: 前綴寫側只驗形狀、平台前綴不驗;不做補「不擋 Skip」 |
| G8 | 呼叫點與旗標分工 | ar1、ar2 | 折:寫側改在 _dispositions_validate 迴圈分流、不改形狀函式簽名;旗標改名 test_evidence_only(test_only 已用在別處);寫明與 needs_backing 分工 |
| G9 | 回退節與統計口徑 | rb1、rb3、rb4、rb5、rb6 | 折:回退節照程式改寫(照常 --carry)、只拿旗標的後果、整包清單補齊;隱患補已過代碼審分支補測試會失效;RETIRE-IF 以分支 × 題去重 |
| — | 既有 _stack_norm_line 對大量未收尾 /* 的最壞情況 | cc8 | 放行:不是這份造成;一般輸入 2 萬行 0.3 秒;新觸發字沒有巢狀量詞 |

## 機械重現

| id | 命令 | 結果 |
|---|---|---|
| bd1、ig1、cr1 | `re.fullmatch(r"[a-z]+-[a-z0-9]+", "cs-flow-compensate")` | HIT(None);新四名全匹配 |
| cr3、cr4、cc2、bd7 | 程序內把新四題與新觸發字掛進題目表、重建 _STACK_TRIGGERS,跑預期值表 13 列 | HIT 舊觸發漏亮已補;13 列全對(含 `[ServiceBusTrigger("q")]` 亮、`AddSagaStateMachine` 亮、`MaxRetryAttempts` 只亮逾時題、`Idempotency-Key` 不亮、400 行一般寫法只亮既有五題) |
| rb1 | 讀 scripts/lumos 缺表態時「題組換過了」那段:`_stack_spec_by_id(q)[0] or None` 不在 meta 的都算舊題 | HIT:退掉的 id 也被說成別棧舊題 |
| rb2 | 讀 Systems/棧別提問表態閘 盲判 spec 欄那條 RULE(依據:相容) | HIT:同類先例存在,本計劃沒寫 |

refuted: none

## 先查世界

PRIOR-ART: G4 版本錯開——Kubernetes 版本差距政策規定元件允許的版本差距與升級順序(先升伺服端、用戶端跟上),不在用戶端做版本握手;採用「寫明升級順序的 RULE」這個形狀,不採版本檢查機制(要另做全題表指紋,範圍外)。來源 https://kubernetes.io/releases/version-skew-policy/
方向:對 — 本 repo 同一張表態閘已用相容 RULE 處理過盲判欄位的版本錯開;業界大型系統也是靠升級順序政策而不是每次握手。來源 https://kubernetes.io/releases/version-skew-policy/ ;Systems/棧別提問表態閘 盲判 spec 欄 RULE
PRIOR-ART: G5 題目涵蓋同時重送——DZone〈idempotency under concurrency〉與 Milan Jovanović〈inbox pattern〉:應用層先查後寫在同時重送下兩份都會過,唯一鍵是序列化點、去重標記要與業務寫入同交易;NServiceBus outbox 範例以送重複訊息集驗證。採用:題目原文要求涵蓋依序、同時、做到一半失敗三種。來源 https://dzone.com/articles/idempotency-under-concurrency ;https://milanjovanovic.tech/blog/implementing-the-inbox-pattern-for-reliable-message-consumption ;https://docs.particular.net/samples/outbox/rabbit
PRIOR-ART: G3 型錄對應——MassTransit transactional outbox 文件說明 outbox 是發送端保證、in-memory outbox 不當 inbox;所以 outbox(D-2)不能由消費端去重題代問,列進不做。來源 https://masstransit.io/documentation/patterns/transactional-outbox
PRIOR-ART: G1、G2、G6–G9 是本工具內部格式、文件同步與觸發字範圍,沒有外部對應做法;查了「idempotency key header server side」相關脈絡只用於 G3 判 D-10 屬伺服端。

## 處置

- 折入 33 條:ar1 ar2 bd1–bd8 ig1–ig5 rb1–rb6 cr1–cr5 cc1–cc7。
- 放行 1 條:cc8(理由見分組表)。
- 新增機制只有 test_evidence_only 旗標(原計劃就有);這輪沒有新增機制,G4 刻意不加版本檢查。
