# 第二輪配對案例(待驗範圍,不是結論)

修前 4f8a22b598d33bfdd4af67a1e7b3729d960e6e6f → 修後 503e2e8d8888570c7fdf07ff537375453351cbe1。
每組列「原問題(repair)」與「要維持的既有行為(preserve)」候選;席位獨立核對、可以補案例。出處欄的「計劃」指 docs/lumos-toolchain-knowledge/Projects/多模組依模組選測試指令_計劃.md。

| 組 | 角色 | 待驗行為 | 出處 | 守它的測試 |
|---|---|---|---|---|
| G1 測試缺口 | repair | 上一輪列的改壞(取最差順序對調、整套跑分支、提示排序、消毒、延後判斷不看錯誤、去重鍵多比模組)現在各自會讓測試紅 | 計劃驗收條款 S3、S4、S6 | t_bound_tests_module_cmd、t_bound_prechecks_module_cmd、t_platform_cmd_key、t_module_cmd_targets |
| G1 | preserve | 沒有表的設定下判定、說明、跑的指令跟改之前相同 | 計劃條款 S7 | t_bound_tests_module_cmd |
| G2 權限與鍵型別 | repair | 上層資料夾沒有進入權限、可進不可列、可列不可進 → 講「讀不到資料夾」;鍵不是字串 → 記成錯誤不丟例外 | 計劃預期值表 S1 新增列 | t_module_cmds_config |
| G2 | preserve | 資料夾不存在、路徑中間是檔、名字過長 → 照舊講「沒有 Gradle 建置檔」;合法的表載入結果不變 | 計劃預期值表 S1 | t_module_cmds_config |
| G3 看不見的字 | repair | 鍵夾零寬字元 → 訊息印成看得見的寫法 | 計劃預期值表 S1 新增列 | t_module_cmds_config、t_platform_cmd_key |
| G3 | preserve | 一般的鍵、中文名、帶 ESC 的名字印法跟修前相同;每段 80 字截短仍成立 | 計劃預期值表 S1(200 個 a、500 個 p 那幾列) | t_module_cmds_config |
| G4 多平台提醒 | repair | 寫了 platforms 而最上層 test 有 module_cmds → 提醒一次 | 計劃驗收條款 S1(本輪補的一句) | t_module_cmds_config |
| G4 | preserve | 單平台寫法的 test.module_cmds 照樣生效、不提醒;load_platforms 回傳不因提醒改變;表有錯的警告「收聲那次不算講過」的規則不變 | 計劃預期值表 S1 | t_module_cmds_config |
| G5 項數上限與開頭 | repair | 三百個模組同名 → 說明與錯誤句各只列五項;殺傷力三種錯誤說明都以「模組指令表:」開頭 | 計劃預期值表 S3、S5 新增列 | t_bound_tests_module_cmd、t_guard_kill_module_cmd |
| G5 | preserve | 兩個模組同名時說明的逐字寫法與順序不變;取最差的判定、輸出尾巴旁路填最差那一項不變;讀殺傷力結果列說明的既有程式不受開頭影響 | 計劃預期值表 S3 | t_bound_tests_module_cmd、-k guard_kill |
| G6 比對規則 | repair | U+1E9B U+0323 對 U+1E69 找得到對應的名字 | Unicode 核心規格第 3 章 D145;計劃預期值表 S1 新增列 | t_module_cmds_config |
| G6 | preserve | Core/Money 對 core/money、合成對分解的 café、大寫合成 CAFÉ 對小寫分解三列的訊息不變;「只差組合寫法」那句的判斷不變 | 計劃預期值表 S1 | t_module_cmds_config |
| G7 快取往下傳 | repair | 一次合約測試閘、一次規格閘(含相依回歸)、一次修正關卡各只建一次索引 | 計劃預期值表 S4 | t_bound_prechecks_module_cmd |
| G7 | preserve | 不給快取的呼叫端(直接叫跑綁定測試的共用函式、不傳旁路或傳一般 dict)行為不變;同一份快取跨兩個同名不同根的平台不互相拿錯;沒有表時不讀任何檔 | 計劃預期值表 S2(兩個 Gradle 平台那列、沒有表那列) | t_module_cmd_targets、-k bound_tests、-k spec_gate、-k fix_check |
| G8 說明文字 | repair | 被借用的路徑檢查在自己的說明寫明模組指令表也在用;區塊開頭有命名對照 | 上一輪架構對齊席 | (只有註解,無測試) |
| G8 | preserve | 無行為改動;無適用的保留案例(只動說明文字) | — | — |
| 文件(w1、i1、i2) | repair | 自訂建置檔名的巢狀模組照實寫成「歸到上層」;三行回頭條件改綁後半會新增的測試名;實驗專案實跑寫成還沒做 | 上一輪世界、整合兩席 | lint、drift scan |
| 文件 | preserve | 筆記裡其餘說法與程式行為一致(尤其這輪改了行為的五處:提醒、訊息、上限、快取、比對) | 各 Systems 筆記 | --suite docs |

未覆蓋:實驗專案實跑(條款 S9)還沒做;修補與拆函式沒有分開保存的中間版本。
