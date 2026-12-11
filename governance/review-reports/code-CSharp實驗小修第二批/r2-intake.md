# code-CSharp實驗小修第二批 r2 收貨紀錄

兩席(正確性-sonnet、架構對齊-sonnet)同輪收齊後才寫進卷證;報告從逐字稿原樣存檔(取各席以 `severity:` 開頭的那一則完整報告)。兩份都全數錨定、行號對得上、已是正規化格式。正確性席交報告後另補兩則短訊:`-k loop_next` 148 支全綠(補它原本標未驗的一項);`-k kill_merge` 361 綠 4 紅、正在重跑。那次 `-k kill_merge` 跑的時候編排者正在同一個工作目錄對主程式做暫時改壞驗證(見下〈改壞驗證〉),測試讀到改壞的版本;編排者停掉該席的重跑(它還在編排者的工作目錄裡跑測試),改在最終版程式上自己重跑,結果記在〈修補後檢查〉。

## 上一輪修補之後的檢查(r1-intake.md 指紋已入帳,補在這裡)

- 第一輪修補提交後跑 `-k csharp_lab` 103、`-k bound_tests_cs` 241、`-k bound_tests` 402、`-k t_cs_gate` 291、`-k loop_next` 148、`-k lens_scope` 84、`-k t_pitfalls_tier` 24、`-k t_lumos_content_diffs` 87,全綠。
- 修正關卡 r1:第一次跑紀錄欄位不全(分類 other 要寫說明)被擋,補說明後全部通過(r1-fixcheck.out);它點名的殺傷力配方 canary-audit 259cf76bb8ae 重跑仍 killed(r1-guardkill.out)。
- **編排者自己發現的修補回歸**:`-k roster` 有 2 條紅(t_roster_code_high_has_security_seat 寫死舊標籤「必派(問閘會擋)」)。第一輪修 c2 改了標籤字串,修之前沒搜同字串的其他出處。第二輪派工前修掉(提交 954fe4f7:測試改新字串、Projects/代碼審資安席_計劃 兩句現況說明同步;驗證紀錄、調研表、舊計劃的當時現況段、舊卷證是歷史紀錄不改),`-k roster` 92 支全綠。這一筆不是本輪席位的發現,不進 regression-set。

## 發現與去向

| id | 席 | 原報 | 去向 | 摘要 |
|---|---|---|---|---|
| c1 | 正確性-sonnet | major | 折入 | _run_bound_tests 填 tails.cs_ran 的接線沒有測試守著,整段刪掉測試照綠 |
| c2 | 正確性-sonnet | minor | 折入 | C# 判紅時寫進說明欄的「執行了 N 筆」各輸出端都不印,測試卻斷言它存在 |
| c3 | 正確性-sonnet | minor | 折入 | keeps「計劃已提交時不多印那句」沒有測試,docstring 卻宣稱抓得到 |
| c4 | 正確性-sonnet | minor | 折入 | 「必派;缺席只提醒,問閘不擋」對舊 panel 閘迴圈不成立(那種閘數席) |
| c5 | 正確性-sonnet | minor | 折入 | 掃描器把任何叫 bin、obj 的目錄都略過,Python 專案 tests/bin/ 的測試漏掃 |
| a1 | 架構對齊-sonnet | minor | 折入 | 判斷函式取 cs_ran 用 getattr,同函式取 noresult 是直接讀屬性 |
| a2 | 架構對齊-sonnet | minor | 折入 | 用整句相等判斷原因句,既有慣例是標記開頭加 startswith |

本輪有 major,原報 minor 一律折入、不放行。

## 機械重現

| id | 重現 | 結果 |
|---|---|---|
| c1 | 新測試 t_csharp_lab_fixes2_cs_ran_wiring(真實 _run_bound_tests、假指令寫結果檔)在修前程式跑會綠(接線本身是對的);把接線那行改成 pass 再跑 | HIT:改壞後紅;鍵少了節點也紅 |
| c2 | 讀 _spec_gate_run_clauses、推送前、留痕三個消費端:紅列只印紅與失敗細節 | HIT:新斷言「紅的說明欄照舊」在修前程式紅 |
| c3 | 補計劃已提交的情境,在修前程式跑會綠;把「另外這幾條」改成計劃已提交也印再跑 | HIT:改壞後紅 |
| c4 | 讀 panel 閘(舊迴圈 gate_width、min-seats 不足判席數不足) | HIT:標籤講「問閘不擋」,舊迴圈的問閘會數席;新斷言要求「處置閘不擋」在修前程式紅 |
| c5 | 新單元測試 tests/bin/test_cli.py、tests/obj/test_model.py 旁邊沒有專案檔 | HIT:修前程式漏掃這兩支(測試紅) |
| a1 | 讀 _spec_gate_judge_items:同函式 tails.noresult 直接取 | HIT |
| a2 | 讀 _BOUND_CS_TAG 與 _NAME_COLLISION_TAG 的 startswith 判法 | HIT |

## 歸因

- c1、c2、c3、c5:程式出自本分支第一個提交(63e226e4 之前就在),第一輪修補沒動這幾段;有證據的原有漏查。正確性席把 c3、c5 標成「修復新增」,實際它們是本分支本來的改動,不是第一輪修補造成。
- c4:標籤是本分支新加的;第一輪修補只把括號換成分號,「問閘不擋」這幾個字修補前就在;原有漏查。
- a1、a2:本分支第一個提交就有;原有漏查。
- 本輪 regression-set:none(七條都判過因果,沒有一條是第一輪修補造成)。

## 分組(依根因)與出處清單

1. 接線與消費端沒對上(c1、c2):cs_ran 的寫者只有 _run_bound_tests 一處、讀者只有 _spec_gate_judge_items 一處(grep `cs_ran`);紅列說明欄的消費端三處(_spec_gate_run_clauses、推送前、留痕)都只印紅與細節。修法:補走真實流程的接線測試;說明欄只改綠的,紅的照舊。
2. 測試宣稱抓得到卻沒有那個情境(c3):docstring 列的三種錯逐一對案例,只缺「計劃已提交」;補上。
3. 標籤說法不準(c4):出處——_REQUIREMENT_LABEL、兩支測試(t_csharp_lab_fixes2_requirement_label、t_roster_code_high_has_security_seat 只查 required-gated、不受影響)、Systems/派工鏡頭 那行;required-gated 的「問閘會擋」對新舊迴圈都成立,不改。
4. 名字當判準太寬(c5):EXCLUDED 只放跟語言無關的目錄;bin、obj 改成「同一層有 .NET 專案檔才略過」,說明文字(--help 那行)與筆記同步。
5. 跟同函式寫法不一致(a1、a2):直接取屬性;改用 startswith。

## 先查世界

- PRIOR-ART:c5 查 .NET 建置輸出放哪——MSBuild 文件寫 BaseIntermediateOutputPath 預設 obj\、輸出路徑以 BaseOutputPath 為底,都是相對專案目錄的路徑,所以 bin、obj 預設在專案檔旁(https://learn.microsoft.com/en-us/visualstudio/msbuild/common-msbuild-project-properties 、https://learn.microsoft.com/en-us/visualstudio/msbuild/customize-by-directory)。採用:同一層有專案檔才略過;用 Directory.Build.props 把輸出搬走的專案不略過,往多掃的方向錯。排除:照名字一律略過(會吞掉別的語言的 bin 目錄)。
- PRIOR-ART:c1–c4、a1、a2 是本 repo 的接線、測試覆蓋與輸出慣例,沒有外部做法可比,照同檔既有寫法。

## 改壞驗證(修補後的程式上,各自改壞一處、跑測試、還原並逐位元比對)

| 改壞 | 測試 | 結果 |
|---|---|---|
| 接線那行改成 pass | t_csharp_lab_fixes2_cs_ran_wiring | 紅 |
| 鍵少了節點 | t_csharp_lab_fixes2_cs_ran_wiring | 紅 |
| 計劃已提交也多印「另外這幾條」 | t_csharp_lab_fixes2_keeps_all_at_once | 紅 |
| 紅的也改說明欄 | t_csharp_lab_fixes2_cs_count | 紅 |

## 修補後檢查

(在下一份 r3 收貨紀錄補)
