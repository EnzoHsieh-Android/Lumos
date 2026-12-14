# 代碼審 r1 收貨紀錄(code-csharp對帳不變量範本)

- 分級:standard;席位:單審-sonnet(正確性兼測試能否抓錯)、架構對齊-sonnet。
- 凍結材料:r1-snapshot.patch,sha256 478b6619723bb20e450f658b1394ddb58bb7336975166492685bf07713a74f80;派工起點 430f96f1c。
- 機械三道:兩份報告 report-normalize 已是正規化格式;quote-check 全數錨定(單審 2/2、架構 3/3);refcheck 全對得上(2/2、4/4);seat-check 各一筆 unreported(報告沒提到 patch 檔名本身,只觀測不擋)。
- 收貨後 `git reflog -3`:最新仍是 430f96f1c,席位沒有動到 repo。

## 重現表

| id | 席 | 原報 | 重現指令與結果 | 判讀 |
|---|---|---|---|---|
| a1 | 架構對齊-sonnet | major | 在範本 ③ 的 `#nullable enable` 後插一行 `## 圍欄裡的井號行`,舊 `_t4_section` 取節 → `_t4_shape_problems` 報八條性質都不在程式碼、缺 using(節被截在框內那行) | HIT,成立;另立第二套切節寫法也是事實 |
| a2 | 架構對齊-sonnet | minor | 讀 `_cs_restore_build` 與 `_arch_tpl_cs_dotnet_test`:同一份環境變數表與拿掉強制色彩的迴圈逐字重複 | HIT,成立 |
| a3 | 架構對齊-sonnet | minor | 讀 `_T4_FIX_SAMPLE` 等:約百行 C# 內嵌在測試檔;前例 `_ARCH_TPL_CS_FIXTURE` 指 repo 內檔案 | HIT,現象成立;計劃 r2 已決定兩個類別以上再搬檔並有 REVISIT 2027-06-30 |
| s1 | 單審-sonnet | minor | 在副本把 ReversalId/轉接註解/Assert.False/Assert.All/Sample 計數各拿掉 → 修前 `-k t4_recon_shape` 全綠(席位實跑 11 passed) | HIT,成立 |
| s2 | 單審-sonnet | minor | 讀 `t_csharp_t4_recon_dotnet`:還原失敗只印「還原失敗」,沒有計劃範圍 3 要的離線提示 | HIT,成立 |

## 處置

- a1 折:`_t4_section` 改成呼叫既有 `_cssec_md_section`(框內行不當標題)。先紅測試:`t_csharp_t4_recon_shape` 新增「框內 ## 行不截斷 T4 一節」,修前紅、修後綠。
- a2 折:抽出 `_cs_dotnet_env(env_extra)`,兩支共用;`-k arch_template` 1487 綠,架構那支行為不變。
- a3 放行:理由——計劃 r2 已裁「夾具到兩個類別以上再搬檔」並寫 REVISIT 2027-06-30;實跑由 LUMOS_RECON_DOTNET 開關,和前例 LUMOS_ARCH_DOTNET 同一做法;放法偏好,席位自己標 blocking:否。
- s1 折:`bad` 字典補五種改壞(拿掉 ReversalId、拿掉轉接範例註解、用 Assert.False、用 Assert.All、多一個 Sample 呼叫),每列加「改壞有套上」斷言。
- s2 折:`_cs_restore_build` 在還原那步失敗時輸出開頭帶「多半是離線或 NuGet 連不上」提示,編譯失敗不帶;新測試 `t_cs_restore_build_hint` 用假的 dotnet 指令模擬兩種失敗,修前紅、修後綠。
- 重現不到的:無(refuted none)。

## 修後驗證

- 逐道改壞(副本,每次清 __pycache__,改完還原並 cmp 確認):拿掉 ReversalId 檢查、拿掉轉接註解檢查、拿掉 Assert.False、拿掉 Assert.All、拿掉 Sample 計數、提示不分步驟、提示拿掉 → 七種各自 1 failed。
- 子集:`-k t4_recon` 33 綠、`-k restore_build_hint` 4 綠、`-k arch_template` 1487 綠;設 LUMOS_RECON_DOTNET=1 實跑 15 綠。
- lint-new 652199720..HEAD:clean。
- 修補提交 0948919b9。

## 先查世界

- PRIOR-ART:a1(markdown 取一節)——查 CommonMark 規格:程式碼框內容不做區塊解析,所以框內 `#` 開頭的行不是標題;rumdl 等 linter 也把框的判定交給照規格實作的 pulldown-cmark。採用:改用專案已照這條寫好的 `_cssec_md_section`,不另寫。來源 https://spec.commonmark.org/0.31.2/ 、https://docs.rs/rumdl/0.2.0/src/rumdl_lib/utils/code_block_utils.rs.html
- PRIOR-ART:s2(還原失敗提示)——查 NuGet 錯誤 NU1301:來源不可用時還原失敗,原因可能是離線、來源掛掉或驗證失敗;官方建議先看詳細訊息。採用:提示寫「多半是」而不是斷定,並保留原始輸出。來源 https://learn.microsoft.com/en-us/nuget/reference/errors-and-warnings/nu1301
- PRIOR-ART:a2、s1——專案內既有做法(共用輔助、每道檢查各改壞一次的變異驗證),沒有另查外部;a3 放行不修。
