# code-CSharp實驗小修第二批 r3 收貨紀錄

兩席(正確性-sonnet、架構對齊-sonnet)同輪收齊後才寫進卷證;報告從逐字稿原樣存檔(取各席以 `severity:` 開頭的那一則完整報告)。兩份都全數錨定、已是正規化格式。

## 上一輪修補之後的檢查(r2-intake.md 指紋已入帳,補在這裡)

- 第二輪修補提交後跑 `-k kill_merge` 365、`-k spec_gate` 807、`-k bound_tests` 402、`-k roster` 92、`-k loop_next` 148、`-k t_pitfalls_tier` 24、`-k csharp_lab` 106,全綠;掃描器單元測試(在 scripts 目錄內 `python3.14 -m unittest test_test_quality_scan`)32 支 OK;`-k test_quality` 85 支綠。
- 修正關卡 r2:第一次跑因 output-path 類上一輪也修過、紀錄缺上次為什麼沒守住與這次換什麼做法被擋;補上後全部通過(r2-fixcheck.out)。它點名的殺傷力配方 canary-audit 259cf76bb8ae 重跑仍 killed(r2-guardkill.out)。
- 回頭重讀:5 篇守檔筆記重新對照,判定者點出 Systems/test-quality-multilang 一句「沒裝 Semgrep 時原本直接崩」不成立(原程式已接住 OSError,只是原因是英文錯誤碼原文),已改寫該句(提交 051715d2);其餘 4 篇無。
- 新增告警檢查 `lint-new --diff f8849f0..HEAD`:rc0、狀態 clean。

## 發現與去向

| id | 席 | 原報 | 去向 | 摘要 |
|---|---|---|---|---|
| c1 | 正確性-sonnet | minor | 放行 | 結果檔筆數對巢狀類別「+」的處理沒有測試守住,改回不換「+」測試照綠 |
| a1 | 架構對齊-sonnet | minor | 放行 | 掃描器另寫一份 .NET 建置輸出資料夾判斷,大小寫處理跟主程式既有那份不同 |

本輪沒有 major 席,原報 minor 可附理由放行。

## 機械重現

| id | 重現 | 結果 |
|---|---|---|
| c1 | 載入主程式,`_bt_cs_ran_count({"rows":[("Ns.Outer+Inner","M","Passed")]},"Outer+Inner.M","csharp-xunit")` 回 1;測試總檔裡 cs_count 與 cs_ran_wiring 兩支沒有任何帶「+」的綁定名 | HIT:現行為正確,但沒有測試守著 |
| a1 | 掃描器 `any(n.endswith(DOTNET_PROJECT_EXTS) for n in ["Foo.CSPROJ"])` 回 False;主程式 `_dotnet_output_dir("bin", ["Foo.CSPROJ"])` 回 True | HIT:兩份判法在全大寫副檔名上不同 |

## 歸因

- c1:`_bound_cs_name` 與 `_bt_cs_ran_count` 在修補前的 dc8ddcc9 已是這個形狀,第二輪修補沒動;有證據的原有漏查,不是修補造成。
- a1:bin/obj 判斷在第二輪修補才改成「同層有專案檔才略過」;大小寫差異是那次修補帶進來的寫法,但行為上比修補前(任何叫 bin、obj 的都略過)更窄、不是更錯;修補時沒對照主程式既有那份。這段程式是第二輪修補新寫的,所以記成上一輪修補造成的發現(regression-set 填 a1);行為上沒有比修補前差(修補前根本不看專案檔)。

## 放行理由

- c1:只影響印給人看的「執行了幾筆」,判紅判綠走 `_bound_cs_judge`,已有測試守著;現行為正確(重現回 1)。這一輪是 standard 的最後一輪,補測試會改測試總檔、需要再派一輪全新席而超過上限,代價大於這條印出數字的覆蓋缺口。
- a1:掃描器是獨立打包、有指紋校驗、零依賴的檔,不能 import 主程式,只能複製一份(席位也這樣判,只把大小寫交人裁)。差異只在副檔名全大寫的專案檔(例如 `Foo.CSPROJ`);dotnet 新建專案一律產小寫副檔名,實務上極少見,而且後果只是那種專案的 bin、obj 會被多掃(多報候選、不會漏報)。

這一輪沒有修補,所以不寫修正紀錄。
