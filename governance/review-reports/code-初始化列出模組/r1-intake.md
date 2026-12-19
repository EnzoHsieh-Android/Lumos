# code-初始化列出模組 r1 收貨紀錄

- 範圍:`6ed1b55c5adef6b03c9763a1fa6f2388c14e9368..eb75b61548ee139f80e8771eceb242a10d7c68c6`;材料 2577 行,超過一份 1800 行,拆兩包:程式包 `r1-code.patch`(1066 行)、文件包 `r1-docs.patch`(1368 行,不含兩本帳、簽章基準、凍結判定與卷證)。
- 三席:正確性-sonnet(程式包)、文件-sonnet(文件包)、架構對齊-sonnet(程式包)。外家不派(預設)。
- 圖譜鏡頭:派工前暖過快取(算一次 70 秒),兩席回報固定席沒附上(掛鉤超時);正確性席與文件席自己對照改到的筆記判了不影響。照實記,不補派。
- 收貨:三份報告從逐字稿存;正確性席與文件席最後一行原本寫「max severity: minor」,格式檢查當成多一條宣告,請兩席只把那一行改成「總結:」開頭整份重交(其他字未改,重交後引句全數錨定)。三份 quote-check 全錨、refcheck 無缺、seat-check 只有 unreported 觀測。席位沒動 repo(`git status` 只有編排者自己記的表態帳)。

## 重現表

| id | 席與原條 | 重現 | 結果 | 去向 |
|---|---|---|---|---|
| c1 | 正確性 #1 空白骨架被講成宣告不成立 | 補測試「init 的空白骨架 → 不適用」先跑 | HIT(紅,回宣告不成立那一行) | 折:`_platform_decl_unset` 的 test_profile 口徑改成跟 `load_test_profile` 一致(null 與空字串算沒設;只有空白照舊算寫錯,另補測試) |
| c2 | 正確性 #2 platforms 空物件、test_profile null 沒測試 | 補兩條測試先跑 | HIT(覆蓋缺口成立;兩條本來就綠,改壞那半會紅) | 折:補測試 |
| c3 | 正確性 #3 單平台平台根沒解析、符號連結路徑印成絕對路徑 | 補測試「從符號連結路徑進 repo,平台根印成 .」先跑 | HIT(紅,印出符號連結的絕對路徑) | 折:先解析再算相對路徑,註解改寫 |
| d1 | 文件 #1 根層共用基準檔跟變體檔名衝突 | 對照同檔既有實測(變體任務在檔名後加變體名) | HIT(兩段說法對不上) | 折:linter 精選目錄與 kotlin-idioms 補「帶變體的任務每個變體各一支」 |
| d2 | 文件 #2 驗證紀錄寫七列 | 數預期值表 S10 列數 | HIT(表是六列) | 折:改成六列、後兩列與表外 Android Lint 那一節 |
| a1 | 架構對齊 #1 回傳裝小函式的字典 | AST 搜尋(席位已做)+ 自己搜 `^class ` | HIT(專案有 72 個類別,小類別裝共用狀態有先例 `_KillTrees`;裝函式的字典沒有先例) | 折:改成小類別 `_InitGradleScan` |
| a2 | 架構對齊 #2 第三套往下走訪 | 讀 `_android_build_texts` 與 `_gradle_layout_fs` | HIT(確實是另一份走訪) | 放行:用途不同(列版面 vs 讀建置檔內容,層數不同),兩者共用判建置根與建置檔的兩支;計劃〈做法〉已裁這樣分開,docstring 寫明 |
| a3 | 架構對齊 #3 第三種往上找建置根 | 讀 `_gradle_root_of` 與 `_gradle_dir_prefixes` | HIT | 折:刪掉新函式,改用 `_gradle_root_of`(集合不含起點,沒找到回空字串,起點自己是建置根另外判) |
| a4 | 架構對齊 #4 (結果, 早退值) 二元組 | 讀先例 `scripts/lumos` 的 `(值, 錯誤說明)` | HIT(形狀接近但第二格語意不同) | 放行:專案已有二元組回傳先例;第二格是「呼叫端要原樣回傳的值」,docstring 寫明三種情形;改成三態回傳或拆兩支函式又要多一次讀設定,不划算 |
| a5 | 架構對齊 #5 終端行回傳再印、body 就地改 | 讀 `_init_cs_warn` | HIT(終端行那半) | 折:終端行改回在函式裡直接印(同 `_init_cs_warn`);body 就地寫入是拆函式之前原本就有的行為(模組骨架表本來就寫進 body 那一段),docstring 已寫明,不另改 |

## 先查世界

- PRIOR-ART:查「回傳一組共享狀態的閉包 vs 小類別」。Python 社群的經驗法則是:只有一支函式、只帶固定狀態用閉包;有可變狀態或多支相關函式用類別,「裝閉包的字典」等於手刻的類別、狀態藏在 cell 裡不好看也不好除錯(https://kiwix.lema.org/stackoverflow.com_en_all_2023-11/questions/3182603/objects-or-closures-when-to-use 、https://mail.python.org/archives/list/python-ideas@python.org/thread/FPQHN44MU3HUSS2H4UOTWLU2IKE7H2E5/ )。採用:改成小類別,形狀照專案既有的 `_KillTrees`。不採 `functools.cached_property`:專案沒有用過,版面快取要帶參數(資料夾),只有建置根一格適合,混用兩種快取反而多一種寫法。
- PRIOR-ART:查「設定檔的空字串算不算沒設」。沒有正式標準;常見工具把字串選項的空值當沒設,需要區分時才明確查有沒有寫(https://app.semanticdiff.com/gh/vercel/turbo/commit/6f88b88a66445ad374331c4282f1680669442425 、https://go.googlesource.com/go/+/HEAD/src/os/env.go )。採用:跟本專案自己的載入程式一致(它把 null 與空字串走預設、只有空白當不認得的名字),健檢不另立口徑。
- 其餘(路徑先解析再比、文件列數、基準檔變體檔名)是本專案自己的事實,照程式與既有實測改,不需外查。

## 統計

- 報 10 條(正確性 3、文件 2、架構對齊 5;major 1 條、minor 9 條);重現 10 條都成立;折 8 條、放行 2 條(都是原報 minor,記帳帶逐條來源);重現不到 0 條。
- 這輪修補後的測試:見 r1-fix.json 與功能提交前跑的子集。
