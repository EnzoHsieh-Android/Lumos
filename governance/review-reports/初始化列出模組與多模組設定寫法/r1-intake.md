# r1 收貨紀錄:初始化列出模組與多模組設定寫法

preflight-4: ran

## 前掃(派審之前,2026-12-19)

機械排乾:`lumos refcheck` 對得上 7、缺 0;`lumos prose-lint` 沒掃到;`lumos pitfalls --check` 有節;`lumos spec-gate --no-run` 判風險高(連到標了不可逆的初始化筆記;實驗專案模組名 payments 命中金流字樣),預期值表格式修到合格。

便宜代理(sonnet)四項固定檢查,命中 8 處,全部直接修真檔。沒有動到核心裁定(範圍、不做、需求原話的代裁都沒改)。

| 類 | 命中 | 修改前 → 修改後 |
|---|---|---|
| ①未定義的詞 | 選擇點、情境題人裁、合約測試閘、規格閘、推送前每一道 | 〈名詞〉沒有 → 補兩條 |
| ①未定義的詞 | `symbol_profile`、`default_platform`、`derived`、`multiplatform`、`module_cmds_error` | 〈名詞〉沒有 → 補「載入設定的回傳」一條 |
| ②壞引用 | 條款綁的三支新測試沒標新增 | 條款節末補一句「S1 到 S6 綁的三支測試都是這次新增的」 |
| ③自相矛盾 | S5 第二列「同上(只有一個模組資料夾)」卻寫四列的表,三列會載入出錯、預期的那一行印不出來 | 改成明寫四個模組資料夾都有建置檔 |
| ③自相矛盾 | S3「找到 2 個 Gradle 專案」的句式〈做法〉沒定義 | 〈平台根〉第三點補新常數 `_ANDROID_ROOTS_NOTE` 的整句與「等 N 個」的寫法 |
| ③自相矛盾 | 根只有建置檔、沒有設定檔時,根會不會被列成模組沒規定 | 〈列模組〉規則 3 補「不是 root 自己」,預期值表 S1 補一列 |
| ④語意 | 「判斷是不是 Android 專案只看 repo 根自己的建置,判不出來,骨架給的是純 JVM 的指令」不成立:代理實測 `_init_android_probe` 對 `android/app/build.gradle.kts` 回 True(往下三層讀得到),對 `apps/mobile/android/…` 回 False | 〈為什麼〉改成分兩種版型講;S3 兩列的預期補「改之前是什麼」 |
| ④語意 | 「段裡出例外時照軟提醒印例外」被說成健檢軟提醒段的通則,實際只有 S22 那一段這樣寫(S18、S20 印成綠勾的跳過,S19、S21 沒有接例外) | 〈現況〉改成照實寫各段不一;〈健檢〉改成「照 S22 的寫法」 |

另一處不算命中但修了:〈同步清單〉把效能結果資料夾與 Compose 指標寫成「補多模組例子」,實際那兩處沒有一般的設定範例(Compose 指標的設定寫在 lumos-project-notes 的 reference.md)→ 改成「各新增一小段」並寫對檔。

代理另驗過、說法正確的(摘要):骨架的分支條件與已有設定檔就不做事;多平台時 root 一律 `.`;`load_platforms` 單平台的平台根固定是 repo 根、底線開頭的鍵沒有任何地方讀;丟 ValueError 的四種情形;`_gradle_has_settings`、`_gradle_has_build` 的判法;`_stack_scan_skip` 含 build 與 node_modules;`_srcset_name_kind` 對 test、testDebug 回本機測試、androidTest 回裝置測試;佔位字只有事前檢查認;`warn_soft` 不動問題數;兩支既有測試存在且只做子字串檢查。

## 席報告收貨(四席,2026-12-19)

四份報告從子代理逐字稿的最後一則回覆原樣存檔,沒有改字。`report-normalize` 四份都已是正規格式;`quote-check` 四份引句全數錨定在 `r1-snapshot.md`;`refcheck` 缺 0;`seat-check` 只提醒「報告沒提到快照檔名」(觀測項,不擋)。席位做完後 repo 沒有被動過(`git status` 只有計劃與卷證)。固定席:正確性、邊界、整合三席都回報只收到 `Systems/lumos-cli-lifecycle` 的合約行(判不影響:這份設計不碰 CLAUDE.md 的注入區段);架構對齊席收到三個節點與落點現況。

編號:正確性席 c1–c9、邊界席 b1–b8(報告裡寫 F1–F8)、整合席 g1–g11、架構對齊席 a1–a9(另有三個 ⚠ 交編排者,不算發現、下面一併處理)。共 37 條,席位宣告 blocking 的 11 條:c1、c2、c3、c4、b1、b2、g1、g2、g3、g4、g5。

## 逐條重現

| 編號 | 席位說的現象 | 編排者重現(命令或讀到的程式) | 結果 | 處置 |
|---|---|---|---|---|
| c1、g1 | `android/` 加 `android/build-logic/` 時建置根有兩個,「正好一個」落空 | 照計劃規則 2 推:兩個資料夾都有設定檔,`roots` 兩項;預期值表 S1 第二列自己也把 `build-logic` 列進 `roots` | HIT 重現 | 折入:加頂層建置根 `tops`,平台根、候選、健檢 b 都只看頂層;S1、S3 各補一列 |
| c2 | Kotlin 加 Java 的 Android 專案現有骨架產兩個平台 | 臨時目錄造 6 支 `.kt` 加 4 支 `.java` 的 Android 專案,叫 `_init_config_skeleton`:`platforms` 有 `kotlin`、`java`,兩個 `run_cmd` 都是帶佔位字的那一條 | HIT 重現 | 折入:兩個平台各放一份骨架鍵、同一個平台根、說明與終端各只一次;S2、S3、S5 補列 |
| c3、b5、g10 | 健檢 b 對 `-p`、先 `cd`、帶路徑的 gradlew 寫法誤報 | 讀 `_gradle_task_list`:認 `-p`、`--project-dir`;測試指令用 shell 在平台根執行 | HIT 重現(讀程式) | 折入:b 只認 `./gradlew` 接空白開頭、只看平台根有沒有 `gradlew`(符號連結也算有);S5 補四種不判的寫法 |
| c4、b6 | 只搬一列表時 c 不印、健檢報平安 | 照計劃 c 的條件推:有表就不印;原 S5 有一列固定這個行為 | HIT 重現 | 折入:c 改成「有單元測試、又不是表的鍵的模組有兩個以上」;S5 補一列與兩列的情形 |
| c5、b7 | `_srcset_name_kind` 把 `testFixtures`、`integrationTest`、`commonTest` 也分成本機測試 | 直接呼叫:`test`、`testDebug`、`testFixtures`、`integrationTest`、`commonTest` 都回「本機測試」,`androidTest` 回「裝置測試」 | HIT 重現 | 折入:新函式 `_gradle_module_unit_test_dir` 只認 `test` 與 `test` 接大寫開頭、排除 `testFixtures`(a8 同一處:放在 `_gradle_android_evidence` 旁邊) |
| c6、g8 | 段號「下一個空號」有兩種讀法、位置沒講、一段只印三行 | `grep` 段號:S13、S23 都沒用;`_SOFT_CAP` 印出是 3;S22 之後的註解寫明軟段截斷測試數的窗口 | HIT 重現 | 折入:定 S23、緊接 S22 之後;行的順序先種類再平台;S12 綁既有截斷測試 |
| c7、b8、b3 | 截斷的總數、跨建置根共用上限、沒有模組的建置根、層數從哪起算、缺 200 與 201 兩列 | 照計劃字面推:掃描只回布林、上限是全體合計、init 對 repo 根掃而健檢對平台根掃 | HIT 重現 | 折入:每個清單各自算上限、`truncated` 改成被截的建置根清單、沒有模組的不出現、骨架的模組清單從平台根掃;S1 補 200、201、分開算三列,S3 補深層一列 |
| c8、g7、a9 | 「不適用的標記」沒定型別;`_init_android_probe` 回的是函式不是布林 | 讀 `_init_android_probe`:回內層函式 `probe` | HIT 重現(讀程式) | 折入:不適用回 `None`;健檢 c 直接寫 `any(_KT_BUILD_ANDROID.search…)`;init 那邊寫明是探針 |
| c9、g9 | 略過名單含 `vendor`、`target`、`dist` 等,這種名字的模組安靜消失;骨架的鍵有些過不了表的載入檢查 | 讀 `_STACK_SCAN_SKIP`;讀 `_module_cmds_key_issue`:路徑規則、冒號等五道 | HIT 重現(讀程式) | 折入:略過名單寫進〈實務隱患〉(跟工具其他走訪用同一張);骨架的鍵先過 `_module_cmds_key_issue`,過不了的不列、說明欄講有幾個 |
| b1 | `run_cmd` 沒寫或不是字串時 a、b 會丟例外;`root` 寫成數字時 `load_platforms` 丟的是 `TypeError` | 寫三份設定(`run_cmd` 是 null、123、清單)叫 `load_platforms`:原樣傳回;`root` 是 5 時丟 `TypeError` | HIT 重現 | 折入:不是字串當成沒有指令;`TypeError` 也接;S5 補列 |
| b2 | 資料夾名含不能編成 UTF-8 的位元組時寫設定檔丟例外 | `json.dumps({"a\udcff":1}, ensure_ascii=False).encode("utf-8")`:`UnicodeEncodeError` | HIT 重現 | 折入:同 c9 的過濾(過不了載入檢查或不能編碼的不列);候選名字照 `_init_cs_note` 先跳脫再截長 |
| b4 | 大小寫寫歪的 `BuildSrc`、`Settings.gradle` 在不分大小寫的檔案系統上判法不一致 | 讀 `_gradle_has_settings`(拿磁碟檔名比清單,大小寫有別)與 `_gradle_has_build`(`os.path.isfile`) | HIT 重現(讀程式) | 折入:〈不做〉與〈實務隱患〉明寫照磁碟名字逐字比、不處理寫歪的 |
| g2 | 表寫錯時健檢印綠勾 | 寫鍵是 `:core:money` 的表叫 `load_platforms`:平台資料的 `module_cmds_error` 是「…含冒號…」;`grep module_cmds_error` 健檢沒有任何一段讀它 | HIT 重現 | 折入:健檢多一種「表有錯」的行,印那句錯誤訊息 |
| g3 | 改 `_ANDROID_SKELETON_NOTE` 會讓每個 Android 骨架都變,跟「跟改之前相同」打架 | 讀 `_init_config_skeleton`:只要骨架指令是帶佔位字的那一條就接這一句 | HIT 重現(讀程式) | 折入:不改那一句;「相同」的列改成「逐字相同」當成可驗的預期 |
| g4 | 沒講搬完表之後 `run_cmd` 填什麼 | 讀 `_module_cmds_check`:有表必有 `run_cmd`;計劃的說明句只講表 | HIT 重現 | 折入:說明句與健檢 a 都講「run_cmd 是沒列進表的模組用的,通常是 app」;S10 那一列寫明填什麼 |
| g5、g11 | 同步清單漏了規則檢查範本的正本與幾處既有說明 | 開 `Systems/linter精選目錄`:基準檔與 `detekt<變體>` 是單模組寫法;`reference.md` 已有〈多模組專案依模組選測試指令〉;README 有「Kotlin 多模組專案有已知問題」一段 | HIT 重現 | 折入:同步清單補 `linter精選目錄`、`lint-declaration-health`、子資料夾那份計劃、README;模組指令表的範例只補在 reference 既有那一節 |
| g6 | 逐道實跑沒定義要先寫哪些設定;兩種路徑寫法差一層;隔離工作樹沒有 `local.properties` | 實驗專案確實沒有 `.lumos/`;`.gitignore` 有 `local.properties` | HIT 重現 | 折入:S10 那兩列寫明要先寫的設定與「沒真的跑的照實記」;差一層寫進同步清單與〈實務隱患〉 |
| a1–a7 | 命名用 `_fs` 結尾、根寫成空字串、掃描做成用到才掃、挑不出時終端也要印、候選列法照 C#、佔位字抽常數、`repo_root` 是空的時先擋 | 逐項開鄰居:`_gradle_build_dirs_fs`、`_gradle_root_of`、`_init_cs_probe`、`_init_cs_warn`、`_init_cs_note`、`_CS_SKELETON_PLACEHOLDER`、`_profile_stack_mismatch` | HIT 重現(讀程式) | 全部折入 |
| ⚠1–⚠3 | 建置根與模組的定義多一種變體;健檢新段的家;對照鄰居沒提 S3 | 讀 `_gradle_build_roots`、`_gradle_module_dirs` 的說明;`Systems/lumos-cli-read` 是健檢主體的家 | 採信 | 折入:〈列模組〉末段與同步清單寫明這是往下列的那一種;`lands_in` 加 `Systems/lumos-cli-read`;〈依據來源〉寫明為什麼不併進 S3 |

沒有重現不到的(refuted 0 條),沒有附理由放行的。

## 先查世界

- PRIOR-ART:巢狀的獨立建置(c1、g1)——Gradle 官方複合建置頁:被包含的建置有自己的設定檔、各自獨立設定,`build-logic` 與 `buildSrc` 是同一種概念。採用:有自己設定檔的資料夾照舊算建置根,但數「幾個 Gradle 專案」只數往上沒有別的建置根的。來源:https://docs.gradle.org/current/userguide/composite_builds.html
- PRIOR-ART:哪些資料夾算單元測試(c5、b7)——Android 官方測試設定頁:本機單元測試放 `src/test/`,變體專屬的用 `src/test<變體名>`;Gradle 官方:`testFixtures` 是 java-test-fixtures 外掛的共用測試輔助碼原始碼集。採用:只認 `test` 與 `test` 接大寫開頭、排除 `testFixtures`。來源:https://developer.android.com/studio/test/advanced-test-setup ;https://docs.gradle.org/current/userguide/java_testing.html#sec:java_test_fixtures (第二個網址這一輪沒有重開原頁核對,實作時核對)
- PRIOR-ART:健檢 b 怎麼判「跑不起來」才不誤報(c3、b5、g10)——排除:看指令裡有沒有 `gradlew` 這個字(三席各舉出能跑的反例)。採用只看得出確定失敗的那一種:指令以 `./gradlew` 開頭而執行的資料夾裡沒有那個檔(shell 找不到就是失敗)。Gradle 官方的包裝腳本說明把 `./gradlew` 放在專案根執行當成標準用法;這一輪沒有重開原頁核對,實作時核對。來源:https://docs.gradle.org/current/userguide/gradle_wrapper.html
- PRIOR-ART:其餘各組(Kotlin 加 Java 兩個平台、測試指令的型別、壞名字、表有錯、既有說明句、預設指令填什麼、同步清單、命名與落點)查的是工具自己的現況與既有寫法,沒有外部做法可比;依據寫在上表各列讀到的程式與〈依據來源〉。

## 折入後鏡像核對

派一位沒參與折入的代理(sonnet,唯讀),材料是折入後的計劃、第一輪快照、四份席報告與這份收貨紀錄。結果:收貨紀錄每一列的折入在計劃裡都找得到、37 條都有去向;另點出 11 處計劃內部沒對齊,全部修掉:

- S12 條款字面多管了事前檢查(那是 S13 的事),刪掉那半句。
- `lands_in` 補上同步清單要改的兩篇(規則檢查精選目錄、規則檢查宣告健檢)。
- 預期值表 S5 的 c 各列補寫「根有 gradlew」這個前提。
- 預期值表補六列:平台根候選一個合法加一個不合法、平台根資料夾不存在、平台根自己是 Gradle 專案只少 gradlew、a 的兩種同時成立、行截長、段裡出例外。
- 〈回退〉的升版副作用補「往下找到兩個以上 Gradle 專案時說明多一句、終端多一行」。
- 健檢 b 的後綴拆成兩段寫清楚:候選清單要先去掉平台根自己;單平台一律接「改用多平台寫法」那句。
- 說明句的 N 定義成列出來的個數,不含被濾掉的。
- 規則檢查宣告健檢那條 WHY 只改挑骨架那一半,選指令那一處照舊。
- 單元測試資料夾的判法改成排除所有 `testFixtures` 開頭的名字。
- 設定讀不了時那一行不分技術棧都印,〈回退〉的退版條件跟著改成「設定讀得了」的專案。
