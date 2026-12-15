---
type: verification
status: pass
date: 2026-12-15
valid_under: Gradle 8.13、Android Gradle 外掛 8.13.2、Kotlin 2.2.21、JDK 17
revalidate_when: Gradle 或 Android Gradle 外掛升大版本;實驗專案結構改動
tags:
  - type/verification
  - status/pass
  - scope/guards-gates
plan_refs:
  - "[[Projects/Android多模組版型語料與基線_計劃]]"
---
# Android多模組實驗專案實跑基線

白話:在一個真的編得過的多模組 Android 專案上,把「各模組怎麼跑單支測試、跑錯模組會怎樣、結果檔放哪、新工作樹第一次編多久」實際跑一次記下來。後面幾批改工具時,判讀 Gradle 輸出與選預設值都以這裡的原文為準。量的是 Gradle 的行為,不是 Lumos 的行為;這一次沒有拿 Lumos 的任何一道閘去跑這個專案。

## 環境與建法

- 日期 2026-12-15;macOS;Gradle 8.13、Android Gradle 外掛 8.13.2、Kotlin 2.2.21、JDK 17(JetBrains Runtime 17.0.14)、JUnit 4.13.2。
- 實驗專案是獨立的 git 專案(本機 harness 資料夾下的 lumos-android-lab-multimodule,單一提交,標題「chore: 建立多模組實驗專案骨架」),不在這個 repo。別台機器要重建,照下面的結構建即可。
- 結構(設定檔用四行 include 加一行 `project(":legacy-pay").projectDir = file("payments/legacy-pay-impl")`;建置邏輯用 `includeBuild("build-logic")` 接進來):

| Gradle 路徑 | 資料夾 | 建置檔裡的外掛寫法 | 單元測試任務 |
|---|---|---|---|
| `:app` | app | 直寫 Android 應用程式外掛;一個風味維度(demo、prod) | `:app:testDemoDebugUnitTest`(沒有 `testDebugUnitTest`) |
| `:core:money` | core/money | 只有自家外掛 `lab.jvm.library`(純 Kotlin) | `:core:money:test` |
| `:feature:checkout:impl` | feature/checkout/impl | 只有自家外掛 `lab.android.library` | `:feature:checkout:impl:testDebugUnitTest` |
| `:legacy-pay` | payments/legacy-pay-impl | 只有自家外掛 `lab.android.library` | `:legacy-pay:testDebugUnitTest` |
| 建置邏輯 | build-logic/convention | 兩支外掛類別 | 無 |

- 中間層資料夾(core、feature、feature/checkout、payments)沒有建置檔。兩個 Android 函式庫模組與純 Kotlin 模組的建置檔裡搜不到 `com.android` 或 `android {`。
- 共 16 支測試;`zeroIsRejected` 同時在 `:core:money` 與 `:feature:checkout:impl` 各有一支,其餘不重名。app 的 `src/testDemo` 有兩支只在 demo 風味跑的測試。

## 五組指令

**A. 四個模組各自的任務一起跑**:離開碼 0,`BUILD SUCCESSFUL in 58s`,`72 actionable tasks: 68 executed, 4 up-to-date`;16 支全過。

**B. 單支篩選(各模組用自己的任務加 `--tests '*方法名'`)**:四次離開碼都是 0。結果檔位置:

| 任務 | 結果檔資料夾 |
|---|---|
| `:core:money:test` | core/money/build/test-results/test |
| `:legacy-pay:testDebugUnitTest` | payments/legacy-pay-impl/build/test-results/testDebugUnitTest |
| `:feature:checkout:impl:testDebugUnitTest` | feature/checkout/impl/build/test-results/testDebugUnitTest |
| `:app:testDemoDebugUnitTest` | app/build/test-results/testDemoDebugUnitTest |

- 結果檔跟著模組的實際資料夾走,不是 Gradle 路徑:`:legacy-pay` 的結果在 payments/legacy-pay-impl 底下。把模組路徑各段當資料夾去找會找不到。
- 篩選跑完後,那個任務的結果資料夾只剩被篩到的那個類別的結果檔,前一次全跑留下的其他結果檔會被清掉。

**C. 拿別模組的測試名去跑**(`:app:testDemoDebugUnitTest --tests '*amountEqualToThresholdQualifies'`,那支測試在 `:core:money`):離開碼 1。訊息原文:

```
> Task :app:testDemoDebugUnitTest FAILED
* What went wrong:
Execution failed for task ':app:testDemoDebugUnitTest'.
> No tests found for given includes: [*amountEqualToThresholdQualifies](--tests filter)
BUILD FAILED in 12s
```

**D1. 從根目錄用不帶模組的任務名廣播篩選**(`testDebugUnitTest --tests '*malformedLegacyAmountThrows'`,那支測試只在 `:legacy-pay`):離開碼 1。只有名字正好有這個任務的兩個模組被選中(`:app` 有風味、`:core:money` 是純 Kotlin,都沒有這個任務名,沒跑);`:legacy-pay` 那一份通過,`:feature:checkout:impl` 那一份因找不到測試而失敗,整體算失敗;加 `--continue` 結果相同。訊息原文:

```
> Task :feature:checkout:impl:testDebugUnitTest FAILED
* What went wrong:
Execution failed for task ':feature:checkout:impl:testDebugUnitTest'.
> No tests found for given includes: [*malformedLegacyAmountThrows](--tests filter)
BUILD FAILED in 19s
```

**D2. 從根目錄廣播頂層 test 任務加篩選**(`test --tests '*amountEqualToThresholdQualifies'`):離開碼 1,設定階段就失敗,沒有任何測試跑,連有那支測試的 `:core:money:test` 也沒跑。訊息原文:

```
* What went wrong:
Problem configuring task :app:test from command line.
> Unknown command-line option '--tests'.
BUILD FAILED in 2s
```

**E. Android 模組的頂層 test 任務不收篩選**:`:app:test --tests …` 與 `:feature:checkout:impl:test --tests …` 都是離開碼 1,訊息同 D2 的 `Unknown command-line option '--tests'`(任務名換成各自的)。純 Kotlin 模組的 `:core:money:test` 收。

## 兩項量測

**新工作樹第一次跑單支測試的時間**(每格是一棵全新的 git 工作樹、只量一次;六次都成功):

| 條件 | `:core:money:test` 單支 | `:feature:checkout:impl:testDebugUnitTest` 單支 |
|---|---|---|
| 預設 | 52.1 秒(8 個任務全執行;含新開常駐程序) | 34.3 秒(22 個任務全執行;重用常駐程序) |
| 加 `--build-cache` | 26.7 秒(4 個取自快取;含新開常駐程序) | 16.1 秒(14 個取自快取) |
| 再加 `--offline` | 7.0 秒(4 個取自快取) | 29.2 秒(14 個取自快取) |

- 本機建置快取有用:同樣含新開常駐程序的兩格比,52 秒降到 27 秒;同樣重用的兩格比,34 秒降到 16 秒。
- 每格只量一次,秒數混了常駐程序冷啟(約 20 秒)與機器負載;最後一格 29 秒比上一格 16 秒慢而執行的任務完全一樣,判斷是雜訊,沒有重量確認。這張表只能支持「快取大約省一半」,不能拿來訂精確門檻。
- 開了建置快取時,測試任務本身也會取自快取、不真的執行;原始碼變了才會重跑。變異測試每次都改原始碼,所以不受影響,但「原始碼沒變、想確認測試真的跑過」時不能開。
- 快取項目寫在使用者層級的 Gradle 快取資料夾,在專案資料夾之外。

**邊界改壞測試會不會紅**:把 `:core:money` 免運門檻判斷的 `>=` 改成 `>`,跑 `:core:money:test --tests '*amountEqualToThresholdQualifies'`,離開碼 1:

```
FreeShippingRuleTest > amountEqualToThresholdQualifies FAILED
1 test completed, 1 failed
```

還原後同一道指令離開碼 0。這個專案可以拿來實跑選擇點與殺傷力驗證。

## 對後面各批的含意

- 第一批:每個模組要有自己的指令(A、B 成立;C、D1、D2 三種「一條指令打全部」都失敗,而且失敗訊息有兩種長相:執行階段的 `No tests found for given includes` 與設定階段的 `Unknown command-line option '--tests'`)。結果檔位置要從資料夾算,不能從模組路徑算。同名測試在兩個模組各有一支是實際會出現的情況。
- 第五批:Android 模組的頂層 test 任務不收篩選、純 Kotlin 模組的收,這條既有的擋法在自家外掛名的模組上判不出模組種類(建置檔沒有任何 Android 字樣)。有風味的模組沒有 `testDebugUnitTest`。
- 成本:新工作樹第一次跑一支測試要半分鐘到一分鐘,開本機建置快取約省一半。

## 這次沒驗的

- 沒有拿 Lumos 的選擇點、殺傷力驗證、合約測試閘去跑這個專案(那是各批做完之後的事)。
- 沒有跨平台模組。
- 時間只量一次,沒有重複量、沒有算變異。
- 跑的過程用 `./gradlew --stop` 停過常駐程序,這個指令會停同版本的全部常駐程序、不分專案;之後在有別的會談同時用 Gradle 的機器上不要用它收尾。
