# 選擇點表android業務寫法 r1 收貨紀錄

preflight-4: ran

## 首輪前掃(2026-12-01,sonnet 一席,四項)

未定義詞 2、壞引用 4、範圍矛盾 5、語意 4(另 1 條驗證屬實不計),全部直接修真檔。

### 語意類命中(改前 → 改後)

1. 同名工作政策對應決策表:改前「對應決策表 D-11」(需要重試)→ 改後 D-12(防重複送出;型錄 D-12 的例子就是 `enqueueUniqueWork(name, ExistingWorkPolicy.KEEP, req)`)。
2. `_choice_also` 補 import:改前「若跟這批不合才補分支」→ 改後「一定不合」:它用兄弟寫法的套件拼原寫法 import(`androidx.compose.runtime.rememberSaveable`),真實套件是 `androidx.compose.runtime.saveable`,一定回 None;改成加「原寫法名 → 套件」小表,並涵蓋萬用 import `androidx.compose.runtime.saveable.*`(S1 預期值表加一列)。
3. S6 沒有偵測力:改前查「以 `不收(` 開頭的那一行」→ 那一行本來就沒有 `remember`↔`rememberSaveable`(實際在說明段「第二批(C-32 起…)」那段的「不收:」清單);改後 S6 查那一段,並要求有「Android 批翻案:」一行。
4. doWork 限定的預期值:改前用帶引數的 `kotlin.Result.failure(e)` → 會被空引數限定先排掉,守不到 doWork 限定;改後用不帶引數的 `Result.failure()` 在 doWork 外,另加 doWork 裡區域函式一列(〈用詞〉改成最近一層 function_declaration,範圍 2 的 inside 改 stopBy 到第一個 function_declaration)。

### 其他(直接修,不逐條留對照)
- 列數 17 → 16;實測 30 支斷言補註(14 組、有的組三種寫法);〈用詞〉補調研分級、分帳本實驗專案、調研實驗專案;乾節點表 → 乾節點規則。
- 「不收」位置與第二批〈不做〉→ 改指第二批 PRIOR-ART、型錄說明段第二批那段、Systems/kotlin規則包 第二批 WHY。
- R13 → 型錄 STATE-5、UI-4;補 DATA-22、DATA-30 的比對。
- test-templates:T8 WorkManager、T9 Compose UI 已有範本;Room T6 跑模擬器。
- 雙重否定:判準含往下找,16 條全用 `has`,全部外包;S10 與預期值表跟著改。
- D-41 改成對應 `inclusive` 兩列。

## r1 席報告收貨(2026-12-01,四席同輪收齊才落地;從逐字稿存)

席:正確性-sonnet(major,7 條 c1–c7)、邊界-sonnet(major,6 條 b1–b6)、整合-sonnet(minor,9 條 i1–i9)、架構對齊-sonnet(major,3 條 a1–a3)。格式退回兩次:整合席總結句提到更高等級(否定句,收貨工具誤判,實驗 T42 同型)、邊界席等級寫在列表項與巢狀「」,都退回原席只改格式。收貨三道:引句全錨定、refcheck 無缺、seat-check 對 seats 陣列派工單照舊豁免(已知)。

### 分組與去向(全部重現於程式或官方文件,沒有駁回)

| 組 | 發現 | 一句 | 去向 |
|---|---|---|---|
| G1 | a2(major) | `_choice_also` 另立「原寫法名→套件」小表=第二個來源 | 折:改成兄弟寫法與原寫法不同套件時「檔頭還不能用兄弟寫法就補」,不需原寫法套件 |
| G2 | a1 | 檔名測試名用 android,前例用批次序號 | 折:改 batch5 |
| G3 | a3、c4、i3 | lands_in 有規格閘但範圍 5 沒寫 | 折:範圍 5 補規格閘 WHY |
| G4 | c1(major) | S6 無條件,撤 `rememberSaveable` 列就紅 | 折:加「表裡有那列時」 |
| G5 | c2 | S1 的 runtime.* 那列守不住「已有不補」 | 折:改成同時有原寫法 import |
| G6 | c3、b5、i1 | PRIOR-ART 殘留 17 列 | 折 |
| G7 | b1(major)、c5、i6 | 週期工作 `UPDATE` 要 WorkManager 2.8.0-alpha03 | 折:實務隱患、天花板第 5 條、依據來源、Verification 記版本(版本經官方版本紀錄查證) |
| G8 | c6 | 沒比對 STATE-27、DATA-36 | 折:舊否決比對補一條 |
| G9 | c7、b2、b3、b4、i7 | 完整套件名、別名、裸常數、註解夾中、`this.`、`popBackStack<T>(true)`、FQN Result、startWork/RxWorker 漏判 | 折:天花板第 2 條逐項列;舊否決比對的「互不重疊」改寫 |
| G10 | b6 | 週期工作兩列對 D-12 不準 | 折:改 — |
| G11 | i2 | WorkManagerTestInitHelper 沒範本 | 折:實務隱患改寫 |
| G12 | i4 | S5 缺三種不命中 | 折:預期值表補三列 |
| G13 | i5 | 樣本測試列號範圍寫死、掃描失敗被濾掉 | 折:S5 改從型錄讀、掃描失敗算紅;補 S12(對稱第三批 S10) |
| G14 | i8 | S8、S11 依賴私人資料夾 | 折:Verification 記實編用的各依賴版本 |
| — | i9 | 固定席逐條判「不影響」 | 放行:資訊性,無要改處 |

另:邊界席提醒 doWork 名稱判定要用 has、不能 nthChild,已寫進範圍 2。

### 先查世界

- PRIOR-ART: G1 補 import——PIT、Stryker 這類變異工具在位元組碼或同語言 AST 上改,不碰 import;Kotlin 端靠專案自己的 `_situation_rule_has_import` 判已有 import。不另立對照表,照架構對齊席指出的單一來源原則。
- PRIOR-ART: G7 版本——WorkManager 官方版本紀錄 https://developer.android.com/jetpack/androidx/releases/work(2.8.0-alpha03:「ExistingPeriodicWorkPolicy.UPDATE was added」),官方 update-work 指南 https://developer.android.com/guide/background/persistent/how-to/update-work 。
- PRIOR-ART: G9 漏判——前三批對完整套件名一律漏判並寫進天花板(第三批〈天花板〉第 3 條),照同做法。

熔斷提醒(r1 累計折入 24 條 > 20,建議拆小):不拆。16 列是同一類(Android 框架業務選擇)、共用同一套規則形狀與測試做法,拆成多份會重複審同一套形狀;折入大多是文字與條款精度,程式面只有 _choice_also 一處。實作後的代碼審照常把關。
