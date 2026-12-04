preflight-4: ran

# r1 收貨紀錄

## 前掃(2026-12-04,sonnet 一席,固定清單四項)

語意類命中逐條修改前→後(修進真檔,不算 findings;本計劃沒有「核心裁定」節,使用者裁定「只提醒不擋」未動):

| 編號 | 類 | 修改前 | 修改後 |
|---|---|---|---|
| H1 | 4 | 白話稱推送判定「還印『作弊比對看過改動』」 | 改寫:推送放行時新增告警閘整行被轉印過濾吞掉,使用者什麼都看不到;誤導句只在手跑 check 與 CI 看得到 |
| H2 | 4 | 範圍 4「另印一行提醒」未指定位置 | 指定放在 `_cl_say_ok_extras` 另起一段、不依賴新增告警閘有沒有跑;S3 加 no-config 情形 |
| H3 | 4 | 只涵蓋 not-checked | 新增告警閘 no-config、no-files 也算沒看;用詞補四種狀態白話、S4 涵蓋四種 |
| H4 | 4 | 共用函式吃「範圍」 | 吃各道實際比對的範圍(選擇點 `_choice_range`、作弊比對 `_tg_start`) |
| H5 | 4 | 沒看的檔=有增行 | 作弊比對口徑改「任何改動」(含純刪行);選擇點維持有增行;S2 改用刪斷言 |
| H6 | 4 | 宣告取 `TEST_PROFILES` 的 exts | 先看設定檔存在且明寫 platforms/test_profile,再取 `load_platforms` 載入後(含覆蓋)的 exts;讀錯不唸不出錯;新增依據來源一列 |
| H7 | 4 | 宣告的語言=所有 profile | 限縮為程式語言型 profile 清單,排除 maestro、playwright;S5 加 maestro 案例 |
| H8 | 4 | 提醒行在統計行之後 | 在任何提早結束之前印;S1 加 ast-grep 不在案例 |
| H9 | 4 | 範圍沒提推送前選擇點那道 | 不做清單寫明它對沒有 kotlin-junit 的專案本來不印,統一由推送判定放行小結給;天花板補一句 |
| H10 | 3 | 預期值「不出現單獨的『作弊比對看過改動(』」與範圍 4 新字面衝突 | 新字面定為「作弊比對只看 Kotlin/Java 的改動(…)」,預期值改「不出現不含『只看 Kotlin/Java』的舊字面」 |
| H11 | 3 | 選擇點是否排除測試檔未寫 | 用詞寫明排除 `_choice_is_test` 與 `choice.skip_dirs` |
| H12 | 3 | 回退只說多印提醒與一個欄位 | 補改了三處既有字面 |
| T1-T6 | 1 | 推送判定、放行小結、宣告(兩義)、not-checked 等、回合結束掛鉤名、S3/S4 未定義 | 用詞補定義;「宣告」拆成測試平台宣告與檢查工具宣告;掛鉤改連 [[Systems/回合結束寫法檢查]];S3、S4 改寫成範圍 4、5 的兩支測試 |

另:S5「原封不動的 .cs 工具副本」實際不存在(清單無 .cs),條款改寫為測試裡造假清單項。

修改前全文暫存:/private/tmp/claude-501/s/775841488459/scratchpad/honest-plan-before-preflight.md(收輪後刪)

## r1 席報告收貨(2026-12-04)

六席(正確性、邊界、整合、資源併發、回滾、架構對齊,皆 sonnet)報告存 `r1-<席>-sonnet.md`;report-normalize 後 quote-check 六份全數錨定、refcheck 全數對得上;seat-check 只觀測到「沒在文字點名快照檔」,不影響。

編號:正確性 c1-c6、邊界 b1-b8、整合 i1-i5(第 6 項是判不影響、不算 finding)、資源併發 r1-r7、回滾 h1-h2、架構對齊 a1-a6(四問依序:Q1、Q2、Q3a、Q3b、Q3c、Q4)。

### 編排者重現

| 編號 | 重現 | 結果 | 處置 |
|---|---|---|---|
| a3 b3 c3 | 載入 `scripts/lumos`,帶版面跑 `_nodehome_is_test`:`LandmarkMember.Tests/VoucherTests.cs`→True、`LandmarkMember.Tests/Helpers/Builder.cs`→False、`_rg_is_test_path` 不認 `.cs` 檔名 | HIT | 採信:兩道改用同一套 `_nodehome_is_test`;`X.Tests/` 輔助檔認法列不做、屬第 1 層 |
| r1 r2 r5 | 讀 `_cl_say_ok_extras(dv)` 簽名與 `cmd_choice_points` 的 try 只包 `_choice_compute`;pre-push 放行路徑 `cl_rc -eq 1` 當擋下 | HIT | 採信:改在判定那一步算、包既有錯誤處理;算不出來印提醒不回空 |
| r3 c2 i2 b5 | 讀 `_tg_start`(分岔點)、`_choice_range`、`_lint_new_changed_files`(跳 D)三套起點與口徑 | HIT | 採信:三道各算各的數,不合併成一個 N |
| b1 | 讀 `_choice_compute` docstring「沒有改到的 .kt 正式碼時不跑 ast-grep」 | HIT | 採信:S1 rc 3 情境改成同時改 `.kt` 與 `.cs` |
| b2 r4 | 讀 `_sc_changed_files`:`--numstat -z`、`core.quotePath=false`,有增刪行數與改名兩路徑 | HIT | 採信:改用它,加逾時參數 |
| b4 c4 | 讀 `load_platforms`:JSON 壞吞例外回預設、`not plats` 走 legacy、未知 profile 名改 csharp-xunit | HIT | 採信:自己先驗三件事再傳 cfg 給 `load_platforms`,任何例外不判 |
| c1 r6 | 讀 `_lint_new_tools` 只在 `not cmd_targets` 設 no-files;自動放行行不含「提醒」 | HIT | 採信:新增告警閘口徑改按副檔名對應;自動放行改提醒開頭 |
| h1 | `git show --stat eb67fa629` 只動 anchor-baseline 與治理帳 | HIT | 採信:回退補重簽錨點與重跑代碼審 |
| i1 | 本 repo `.lumos/config.json` 宣告 python | HIT | 放行:提醒內容屬實,一次推送最多一行;寫進實務隱患與 REVISIT |
| 其餘 minor | 照報告字面核對對應段落 | HIT | 折入 |

### 先查世界

- PRIOR-ART:SonarQube 對沒有分析器的副檔名預設忽略、記錄不一定寫,社群一再回報(https://community.sonarsource.com/t/ts-files-are-ignored/64369 、 https://docs.sonarsource.com/sonarqube-server/2026.1/analyzing-source-code/troubleshooting-the-analysis )——採用「不認得要講出來」的方向,不採它的「放進記錄檔」做法(推送時沒人看記錄)。
- PRIOR-ART:git 非 ASCII 檔名預設帶引號跳脫,腳本用 `-z` 或關 quotePath(https://lore.kernel.org/git/xmqq35u9ax5j.fsf@gitster.g/t/ )——採用,沿用已這樣做的 `_sc_changed_files`。
- PRIOR-ART:.NET 測試專案命名只是慣例,微軟文件說名稱任意(https://learn.microsoft.com/dotnet/core/testing/unit-testing-best-practices 、 https://learn.microsoft.com/visualstudio/test/unit-test-basics )——`X.Tests/` 認法不在這一層硬寫,延到第 1 層一併處理測試路徑認法。
- 新增機制只有兩個:`last_unseen`(不加的最小解=放行小結自己算,但它拿不到範圍、且違反「判定層算、印字層讀」慣例)、掛鉤具名變數(不加的最小解=測試抄一份樣式,會與掛鉤漂移)。
