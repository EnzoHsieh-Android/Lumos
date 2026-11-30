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
