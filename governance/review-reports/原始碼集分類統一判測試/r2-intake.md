# r2 收貨紀錄(原始碼集分類統一判測試)

## 席報告收貨(2026-12-17,五席全部交回後才一次存檔)

- 五份席報告從逐字稿原樣存檔。正確性、整合知識同步兩席的開場總結句提到比檔級宣告更高的等級字樣(記帳工具會擋),退回該席只改那一句重交;正確性席同時把一句抄錯的引句改成逐字原文、把條數更正成 8 條。重交版取代先到的版本,發現的條數、等級、內容都沒變。架構對齊席由 `report-normalize --write` 做了 4 處純格式搬移。
- `quote-check`(對 `r2-snapshot.md`):正確性、邊界可執行、整合知識同步三席全數錨定;架構對齊席 3 句裡有 1 句因為引句裡又包了一層引號被截斷(2jg3,下表機械重現);世界席的引句沒照格式寫、抽不到,不當載體。載體用邊界可執行席。
- `refcheck`:五席引的檔與行號全部對得上。
- 共 34 條:major 2(2bj1、2bj2),其餘 minor;沒有 blocker。

## 編排者機械重現

| id | 重現的指令或讀的地方 | 結果 |
|---|---|---|
| 2bj1 | 暫存 git 專案,四個提交各新增一支同內容的 Kotlin 檔(一行 `GlobalScope.launch { }`、一行 `db.execSQL("INSERT INTO t VALUES (1)")`),放在 `shared/src/commonMain`、`app/src/testDebug`、`app/src/abTest`、`shared/src/commonTest`;用現行主程式各跑 `_pitfall_diff_collect(範圍, 專案, no_lint=True)` | HIT:四個都是 tier high、claims 有那支檔、棧別題是 kt、情境段有那支檔。照第二輪被審的寫法(逐行那一段也跳過)`abTest` 那支的 claims 會變空;讀 `_pitfall_tier` 與推送閘:沒有 claims 就只剩「有程式檔」→ standard,推送閘只對 high 要求代碼審 |
| 2bj2 | 同一個實驗的 `commonTest` 提交;讀 `_PITFALL_DIFF_PATTERNS` | HIT:`GlobalScope.launch` 不在風險型樣裡,被審稿的那一列 claims 改前改後都空,紅不起來 |
| 2zq6 | 讀 `_pitfall_diff_collect`:`added` 在測試檔判斷之前就收,後面交給 `_lint_stacks_for_diff` | HIT:宣告了檢查指令的專案,測試原始碼集的檔照樣被檢查工具跑 |
| 2zq4 | 載入主程式算 `_PITFALL_DIFF_TEST_PAT.search("app/src/main/java/a/src/test/java/X.kt")`;讀 `_choice_is_test` 與 `_nodehome_in_stack_test_dir` 的迴圈 | HIT:字面樣式本來就中;兩支都是每個 `src` 位置都看 |
| 2zq8 | 讀 `_nodehome_layout`:認到第一個 `src/main` 就 `break` | HIT:被審稿沒寫停不停 |
| 2jg3 | 在 `r2-snapshot.md` 搜「以共用名字規則為準,它是對照表那兩個名字的超集」 | HIT:快照有這一句;引句只是被巢狀引號截斷,採信 |
| 2zh4 | 讀 [[Systems/test-guard]] 講 C# 測試檔判法的那一行 | HIT:寫著「共用的測試檔判法本體不改」 |
| 2zh10 | 在 [[Systems/規格閘]] 搜「原始碼集名」「Test 結尾」「skip_dirs」 | HIT:三處各自寫著規則或範圍 |
| 2sj1、2sj2 | 世界席附的 Konsist 頁原文、Sonar 只有社群討論串 | 採信:改寫措辭、拿掉沒有官方出處的那一句、補 Kover |

沒有重現不到的發現(`--refuted-set none`)。

## 判讀與去向(依根因分組)

G1 測試原始碼集裡的風險型樣要不要跳過(2bj1、2bj2、2jg1、2zq6):
- 席位的觀察對(誤認時分級會掉、那一列紅不起來)。它建議的修法之一是「只靠名字認出的測試照掃」;我自己想的判準是:風險型樣命中決定要不要過代碼審,名字規則一半沒有官方保證,所以這一段整個不跟——逐行掃描那三處不改、區域函式拿掉。這比被審稿少一個機制,現況行為(多查)不變;S3 換成會命中的輸入並加一列專釘 `abTest`,S4 加一組。全部折入。

G2 釘法與守衛(2bj5、2zq7、2bj6、2zq1):
- 拿掉雜湊釘法;守衛改看語法樹名字節點、函式外的別名也抓、只解析一次。折入。

G3 規則文字的邊角(2zq3、2zq4、2zq5、2zq8、2bj3、2bj4、2sj3):
- `_nodehome_layout` 每個位置都記;S5 改成點名七條路徑;〈實務隱患〉補傳統 Java 版面、資源檔被排掉、大寫副檔名、新截圖測試資料夾形狀,改正「只有實機驗收受影響」那句。折入。

G4 名字來源與裁定的說法(2jg2、2jg3、2jg4、2zh3):
- 寫明對照表哪一格退成只供副檔名與守衛、兩條各管不同版面;「不翻裁定」改成「裁定縮窄」。折入。

G5 同步清單、落點、回頭條件、出處(2zh1、2zh2、2zh4–2zh12、2zq2、2bj7、2sj1、2sj2):
- 同步清單逐項改寫、補 test-guard 與漏列的說明文字、規格閘三處改連結、拿掉無關的一項;回頭條件改成純日期;總路線後一半清單補四件;出處改寫;S8 步驟寫明。折入。
- 2zh5 拿掉的那一項(另一份計劃裡「每次建置都要帶」的措辭)跟這份無關,另外處理,不放在這份計劃。

34 條全部折入,沒有放行的。

## 先查世界

PRIOR-ART: G1 — 查「安全掃描工具預設跳過測試碼時怎麼認測試」。Semgrep 沒有忽略檔時的內建清單只列固定幾個名字(`test/`、`tests/`、`testsuite/`、`*_test.go`),其餘要使用者自己寫忽略檔;CodeQL 的討論串則是建議「不要把測試碼建進資料庫」由使用者決定。採用:安全類的掃描只在確定的名字上跳過(現況的字面樣式),靠形狀猜的不跳;不採「名字形狀也跳過」。來源:https://semgrep.dev/docs/semgrepignore-v2-reference ;https://github.community/t/application-code/196661(後者只看到搜尋摘要,沒開原頁)
PRIOR-ART: G2 — 守衛「某個名字只准在列名的地方用」:用語法樹的名字節點比,是 Python 靜態檢查工具的通常做法(文字搜尋會撞到子字串);本 repo 既有守衛測試也有讀語法樹的先例。沒有另外上網查。
PRIOR-ART: G3、G4、G5 — 規則文字、說法與筆記同步,不涉及外部做法;世界席這一輪獨立重查的結論(方向:對,十一列出處逐列核對)見 `r2-世界-sonnet.md`。新截圖測試資料夾形狀的出處:https://developer.android.com/studio/preview/compose-screenshot-testing-with-testsuites ;Kover 預設只排 `test`:https://kotlin.github.io/kotlinx-kover/gradle-plugin/
方向:要換 — G1 跟第一輪的 bj1(誤認的後果牽動風險分級)是同一類、連兩輪都有 major,所以查了方向:「靠名字形狀讓風險掃描跳過」這個形狀換掉,改成風險掃描這一段完全不跟(只有提問類跟)。依據兩個來源:安全掃描工具的預設跳過只認固定名字(https://semgrep.dev/docs/semgrepignore-v2-reference);靜態檢查工具的預設排除也是逐個列名、其餘靠使用者設定(https://github.com/detekt/detekt/blob/main/detekt-core/src/main/resources/default-detekt-config.yml)。換方向照規矩要攤給人裁;這次依「無人值守，我授權你全權決定，直到這個議題搞定為止」由編排者代裁,回報時會列出。整份計劃的大方向(名字形狀加旁證、宣告留後一半)兩輪世界席都判對,不變。
