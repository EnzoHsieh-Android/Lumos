---
type: project
status: doing
created: 2026-12-19
updated: 2026-12-19
tags:
  - type/project
  - status/doing
  - scope/guards-gates
lands_in:
  - Systems/代碼審修正關卡
  - Systems/派工鏡頭
  - Systems/pitfalls-code-loop
  - Systems/macrobenchmark-adapter
---
# 多平台寫法讀設定與站錯資料夾小修_計劃

白話:多模組總路線做完後留下的三篇問題單裡,挑出小而確定的三件一起修。①測試設定用「每個平台各寫一份」(`platforms`)而最上層沒寫 `test_profile` 時,代碼審修正關卡與派工鏡頭的備援段把專案當成 C#,一個少一句提示、一個找不到任何測試;②Gradle 專案放子資料夾的專案,把 `lumos code-loop` 的 `--repo` 指到子資料夾、或站在子資料夾跑 `lumos macrobench`,不講站錯資料夾;③一支測試在暫存資料夾放 `/private/tmp` 底下時紅 2 條,查過是測試的假 Gradle 腳本造了工具不知道的路徑寫法,工具沒有漏遮。

## 為什麼

- 第一件:2026-12-19 起 `lumos init` 看到 Gradle 專案放在子資料夾時,連單語言專案也產多平台寫法,會走到這兩處的專案變多了;而且錯的方向是「不出聲」。來源:[[Issues/多平台寫法下兩處仍讀最上層測試設定]]。
- 第二件:手動帶 `--repo` 指到子資料夾時,實機驗收那一道判成不用驗、其他各道的範圍也算錯;設定檢查說「沒有設定檔」回 0。實機驗收的六個子指令已經會擋([[Projects/子資料夾裡的Gradle根_計劃]]),這兩條路沒跟上。來源:[[Issues/站錯資料夾時code-loop_check與設定檢查不出聲]]。
- 第三件:問題單 [[Issues/選擇點與殺傷力基準不綠時原因看不到與感染觀測用詞]] 第 5 件懷疑遮路徑的程式少認一種寫法。2026-12-19 重現後讀測試:假腳本從目前工作目錄去掉 `/private` 前綴推出「工具知道的路徑」,這只在系統預設暫存位置(`/var/folders/…`)成立;暫存放 `/private/tmp/…` 時它印出 `/tmp/…`,這是工具從沒拿到過的寫法。真的 Gradle 印的是工具給它的工作目錄或真實路徑,兩種工具都會遮,所以只改測試。

PRIOR-ART:git 在非裸倉庫跑掛鉤前先切到工作樹最上層(https://git-scm.com/docs/githooks),pre-commit 一律在倉庫根執行(https://medium.com/@david.danier/about-pre-commit-when-working-with-monorepos-8d9aaa23ab08)——專案層級的工具以工作樹最上層為準是通例。本 repo 兩支既有判法各借一處、不另寫:`lumos macrobench` 借實機驗收六個子指令用的 `_e2e_wrong_root`(它判的正是「這裡沒有 macrobench.json、git 根有」,同一份設定檔);`lumos code-loop --repo` 借取 repo 根的 `_git_toplevel`(只問「是不是最上層」,不看任何設定檔)。兩支問的事不同,所以不併。多平台讀法借既有的 `load_platforms`(單平台寫法回的那一格就是最上層設定,一條規則涵蓋兩種寫法),不在兩處各自分支。
RETIRE-IF:`load_test_profile` 改成本身就看得懂多平台寫法(那時兩處改回直接讀也對);或 `code-loop` 拿掉 `--repo` 參數、改成一律自己找最上層。

## 需求原話

- 2026-12-19 使用者對我列的四堆遺留問題單回:「照這個順序」。第一堆是:多平台寫法下兩處讀錯測試設定、站錯資料夾時兩個指令不出聲、一支測試在 `/private/tmp` 底下紅。
- 修好的樣子取自三篇問題單各自的〈什麼條件算修好〉;「站錯資料夾要擋下還是自己改用最上層」問題單留給實作決定,這份選擋下(理由見〈不做〉)。

## 範圍

1. 修正關卡判「這輪改到的檔裡有沒有測試檔」(`_fix_changed_tests`)與派工鏡頭備援段的「受影響測試」格(`_lens_fallback`)改成走 `load_platforms`:每個平台用自己的根與測試設定,修正關卡取各平台測試檔的聯集,鏡頭備援對每支測試檔用各平台的測試方法寫法抽名字;鏡頭那處照舊只讀起點版本的設定。落在 `scripts/lumos`,說明寫進 [[Systems/代碼審修正關卡]] 與 [[Systems/派工鏡頭]]。
2. `lumos code-loop` 帶 `--repo` 而那個資料夾不是它所在 git 工作樹的最上層時,擋下(rc 2)並講最上層在哪——判法用既有取 repo 根的唯一一支 `_git_toplevel`(問 git「這裡在倉庫的哪個子路徑」,不比路徑字面,符號連結寫法不影響;舊否決紀錄寫明取根只能用它);`lumos macrobench`(每一種模式都算,不只 `--check-config`)給的資料夾沒有 `.lumos/macrobench.json`、而它所在的 git 根有時,在讀任何東西之前擋下並點名 git 根(直接叫 `_e2e_wrong_root_blocked`,跟實機驗收同一句)。子資料夾只有門檻檔、git 根有設定檔時也擋:門檻檔與設定檔一律成對放在 git 根。落在 `scripts/lumos`,說明寫進 [[Systems/pitfalls-code-loop]] 與 [[Systems/macrobenchmark-adapter]]。
3. 測試 `t_kill_log_fail_excerpt` 的假 Gradle 腳本改成用 `tempfile.gettempdir()` 取暫存資料夾的字面寫法(它只取絕對路徑、不解連結;沒設環境變數時也有值),把目前工作目錄的真實路徑前綴換回那個字面,當成「工具知道的路徑」;暫存放 `/private/tmp` 底下也綠。落在 `scripts/test_lumos.py`。
4. 三篇問題單照結果更新:第一篇與第二篇改 done;第三篇的第 5 件寫明查清是測試的問題、已修,其餘幾件照舊開著。

## 不做

- 第二件不改成「自動改用最上層」:擋下講明比默默換資料夾好查,也跟實機驗收六個子指令同一種做法。
- 其他直接讀最上層 `test_profile` 的地方這次不掃:問題單點名的就這兩處,其他呼叫端要嘛自己分了兩種寫法、要嘛由呼叫的人傳平台設定進去(問題單〈根因〉)。

## 驗收條款

- [S1] 系統應在多平台寫法、最上層沒有 test_profile 的 Kotlin 專案上,讓修正關卡認得改到的 Kotlin 測試檔;單平台寫法照舊 [scope:1] [test:t_fix_changed_tests_multiplatform]
- [S2] 系統應在同樣的專案上,讓派工鏡頭備援段的受影響測試格抽得到 Kotlin 測試名,而且只讀起點版本的設定 [scope:1] [test:t_lens_fallback_multiplatform]
- [S3] 系統應在 code-loop 的 --repo 指到 git 工作樹子資料夾時回 2 並印最上層路徑;指到最上層或不是 git 專案的資料夾照舊 [scope:2] [test:t_code_loop_repo_not_toplevel]
- [S4] 系統應在 macrobench(任何模式)給的資料夾沒有設定檔、git 根有時回 2 並點名 git 根;資料夾自己有設定檔時照舊 [scope:2] [test:t_macrobench_wrong_root]
- [S5] 系統應讓 t_kill_log_fail_excerpt 在暫存資料夾放 /private/tmp 底下時全綠 [scope:3] [manual:把 TMPDIR 設到 /private/tmp 底下的資料夾跑 -k t_kill_log_fail_excerpt,看到 0 failed]
- [S6] 系統應讓三篇問題單的狀態與內容跟這次結果一致 [scope:4] [manual:lumos lint 三篇問題單 0 問題,且第一、二篇 status 是 done]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 設定只寫 platforms.kotlin(profile kotlin-junit、root 是 android),最上層沒有 test_profile;改到的檔是 android/app/src/test/kotlin/FooTest.kt | 判成改到了測試檔 | 問題單〈什麼條件算修好〉第 1、2 點 |
| S1 | 單平台寫法(最上層 test_profile python),改到的是 tests/test_x.py | 判成改到了測試檔(跟改之前相同) | 問題單〈什麼條件算修好〉第 1 點「單平台寫法照舊」 |
| S2 | 起點版本設定同 S1 第一列,Kotlin 測試檔裡有 `@Test fun clampCaps()` 且內文提到改動的檔名 | 受影響測試格列出 clampCaps | 問題單〈什麼條件算修好〉第 1、2 點 |
| S2 | 起點版本是 Kotlin 多平台、分支把設定改成 csharp-xunit | 照起點版本抽到 clampCaps(分支設定不生效) | 問題單〈什麼條件算修好〉第 3 點 |
| S3 | 在 git 工作樹的子資料夾 android 跑 code-loop check --repo android | 回 2,訊息含最上層的路徑 | 問題單〈什麼條件算修好〉第 1 點 |
| S3 | --repo 指到最上層 | 照舊判定(不因這次擋下) | 問題單〈什麼條件算修好〉第 1 點 |
| S4 | 設定在 git 根、在子資料夾 android 跑 macrobench --check-config --repo android | 回 2,訊息點名 git 根 | 問題單〈什麼條件算修好〉第 2 點 |
| S4 | 設定在 git 根、在子資料夾 android 跑 macrobench --repo android(不帶 --check-config) | 回 2,訊息點名 git 根 | 這份計劃〈範圍〉2「每一種模式都算」 |
| S4 | 子資料夾 android 自己有 .lumos/macrobench.json | 照舊用它、不擋 | 問題單〈什麼條件算修好〉第 2 點;實機驗收 `_e2e_wrong_root` 的既有行為 |
| S5 | TMPDIR 設到 /private/tmp 底下的資料夾,跑 -k t_kill_log_fail_excerpt | 0 failed | 問題單第 5 件〈什麼條件算修好〉:是測試就讓它先解析暫存路徑 |
| S6 | 對三篇問題單跑 lumos lint | 0 問題;第一、二篇 status 是 done | 這份計劃〈範圍〉4 |

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 兩處改走平台資料 | 單平台寫法下 `load_platforms` 回的那一格就是 `load_test_profile` 的結果,多平台寫法每格是那個平台自己的設定;一條規則涵蓋兩種寫法 | `scripts/lumos` 的 `load_platforms` 說明;[[Systems/test-profile-multiplatform]] |
| 子資料夾擋下、講最上層 | git 掛鉤與 pre-commit 都以工作樹最上層為準;本 repo 實機驗收六個子指令已用同一種擋法 | https://git-scm.com/docs/githooks ;https://medium.com/@david.danier/about-pre-commit-when-working-with-monorepos-8d9aaa23ab08 ;[[Projects/子資料夾裡的Gradle根_計劃]] |
| 測試路徑寫法改從暫存環境變數推 | Python 的暫存資料夾取環境變數的字面(只取絕對路徑、不解連結),工具拿到的工作樹路徑就是那個字面 | https://docs.python.org/3/library/tempfile.html#tempfile.gettempdir |

## 實務隱患

- 第二件會讓過去「帶子資料夾也照跑」的呼叫改成擋下。推送前掛鉤帶的是 git 根,不受影響;測試裡帶 `--repo` 的地方要跑一次代碼審相關子集確認沒有帶子資料夾的。
- 修正關卡那處改走平台資料後:每個平台的根可能是子資料夾,測試檔路徑要換成相對「被核對的樹」(不是相對平台根),不然跟改動清單比不到;原本「設定讀不懂就當沒有」的包法要保留(平台資料遇到設定錯會丟例外)。設定檔壞掉時平台資料與單平台讀法會各印一次「讀不了」提醒,修正關卡那處只在需要時算一次,接受。
- git 掛鉤裡設了 `GIT_DIR` 時,問最上層可能回目前資料夾;那時兩邊相同、不擋(放行方向),跟實機驗收那支判法一樣。
- 守衛面碰得到:第二件在代碼審指令的入口多一道擋下(只會多擋、不會少擋),所以不寫已排除、照走設計審。
- 已排除:金流:不碰任何付款或點數。
- 已排除:對外送出:不寄信、不呼叫外部服務,只印訊息。
- 已排除:不可逆:擋下只回 2,不刪檔、不寫帳。

## 回退

三件各自獨立,revert 對應的提交即可;沒有資料要救。

## 審計修正紀錄

## 實作紀錄
