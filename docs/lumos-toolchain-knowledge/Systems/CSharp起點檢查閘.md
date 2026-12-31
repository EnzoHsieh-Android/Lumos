---
type: system
status: done
created: 2026-12-30
updated: 2026-12-31
responsibility: 負責 C# 新專案的起始檔、守門測試,與推送前和雲端跑它的那道閘(lumos dotnet-checks,含必中的壞程式);不負責何時寫起始檔的登記表、分析器規則怎麼選、既有的新增告警閘
aliases: []
about_code:
  - scripts/lumos
  - configs/new-project/csharp/starter/src/App/Program.cs
  - configs/new-project/csharp/starter/tests/App.Tests/ApiGuardTests.cs
tags:
  - type/system
  - scope/guards-gates
  - status/done
summary: |-
  WHY:起始檔、守門測試與必中的壞程式自成一道閘 [出處:[[Projects/CSharp新專案起點就擋得住_計劃]] 2026-12-30 設計審第 2 輪] [因:既有的新增告警閘把一條命令當一整塊,逾時會連編譯器的告警一起放行;只刪測試檔、只改放行檔的推送它也看不到] [不選:接進新增告警閘,再開三個特例——兩輪審查的擋路意見都出在那些特例] [代價:每次推送多建置幾次] [test:t_dotnet_checks_block_and_unknown]
  WHY:四條守門測試是量過才留的;「沒標誰能呼叫」換過寫法,「看不出回什麼」與「時間沒帶時區」拿掉 [出處:[[Projects/CSharp新專案起點就擋得住_計劃]]〈為什麼〉的表,2026-12-30 量 4 個公開產品 1,031 個端點] [因:假告警超過一成的不擋。沒標誰能呼叫原寫法抽 20 筆有 9 筆假,改成拿沒登入的人去問整站預設政策後剩 2 筆;看不出回什麼 20 筆假 17 筆;時間沒帶時區 19 筆假 10 筆] [代價:用了 IActionResult 這類沒宣告型別的端點,看不到它回什麼] [test:t_guard_tests_catch]
  WHY:故意放五處一定會被抓的壞程式,少中就算沒檢查 [出處:[[Projects/CSharp新專案起點就擋得住_計劃]] 2026-12-30 Oreo 代裁,待主人複核] [因:設定壞掉時分析器安靜通過,跟真的沒問題長得一樣] [不選:只看設定檔裡有沒有寫那條規則——寫了不等於有生效] [test:t_probe_miss_is_unchecked]
  WHY:放行鑰匙帶檢查名 [出處:[[Projects/CSharp新專案起點就擋得住_計劃]] 2026-12-30 設計審第 1 輪] [因:同一個端點會同時中幾條,替「公開」寫的理由不能順帶放過它把資料表送出去] [test:t_guard_waiver_named]
  RULE:起始檔的內容要自己合格,不准替它開豁免,也不准寫成有人簽過或答過 [依據:人] [since:2026-12-30] [confirmed:2026-12-30] [retire:人裁] [until:2027-06-30] [test:t_starter_written_and_marked]
  PITFALL:測試檔被刪掉,測試指令照樣成功 [出處:2026-12-30 官方文件與實測] [根因:沒有測試可跑時離開碼是 0] [觸發:用測試指令的離開碼當成測試有跑] [不適用:測試抓到真 bug 時別改預期值] [修法:讀結果檔,核對每一支都有結果] [test:t_dotnet_checks_block_and_unknown]
  PITFALL:專案根掛了分析器,某個子資料夾的專案卻一條都不報 [出處:2026-12-30 設計審第 1 輪] [根因:建置設定只自動吃往上找到的第一份,子資料夾多放一份就蓋掉根目錄的] [觸發:驗證檢查有沒有生效時只驗專案根] [不適用:測試抓到真 bug 時別改預期值] [修法:壞程式放在每個正式專案旁邊,不放根目錄;測試專案不放,它的分析器有沒有生效不驗] [test:t_probe_miss_is_unchecked]
  PITFALL:一次編好幾個框架的測試專案,只剩最後一個框架的結果 [出處:2026-12-31 代碼審第 1 輪] [根因:指定結果檔名時,後寫的框架蓋掉先寫的] [觸發:讀測試結果檔又指定檔名] [不適用:測試抓到真 bug 時別改預期值] [修法:不指定檔名,把結果夾裡每一份都讀] [test:t_dotnet_checks_every_framework]
  WHY:守門測試的放行鑰匙帶測試專案的資料夾,不只帶檢查名;涵蓋那條帶網站專案檔的路徑,必中壞程式那條只帶名字、放一次整個版本庫都放 [出處:2026-12-31 代碼審第 1、2 輪] [因:放行檔整個版本庫共用一份,兩個網站有同樣的路徑時會一起放掉] [不選:帶網站專案的名字——不同資料夾可以有同名的專案] [代價:測試專案搬家,放行要重做] [test:t_guard_tests_catch]
  WHY:帶型別參數、又沒有不帶參數子類別的資料庫類別算紅 [出處:2026-12-31 代碼審第 2 輪] [因:不知道實際裝了什麼型別,問不到它的資料表] [不選:略過——它的資料表會整批沒人看,而且不出聲] [test:t_guard_tests_catch]
  SEE:[[Projects/CSharp新專案起點就擋得住_計劃]] [[Systems/專案檢查總表]] [[Systems/csharp規則包]] [[Systems/套件漏洞閘]] [[Systems/ef-guard]] [[Systems/pitfalls-lint-adapter]]
verified_by:
  - "[[Verification/2026-12-30_CSharp新專案起點實跑]]"
---
# CSharp起點檢查閘

空的 C# 專案初始化時拿到一份小起點:入口 `configs/new-project/csharp/starter/src/App/Program.cs` 與守門測試 `configs/new-project/csharp/starter/tests/App.Tests/ApiGuardTests.cs`。這道閘在推送前與雲端跑守門測試,並放幾行故意寫錯的程式,確認分析器還在抓。閘本身是 `scripts/lumos` 的 `cmd_dotnet_gate` 帶 `dotnet-checks` 那一半(`_dc_` 開頭的函式),骨架跟 [[Systems/套件漏洞閘]] 共用。條款與離開碼在 [[Projects/CSharp新專案起點就擋得住_計劃]]。

守門測試是專案的檔,寫進去之後歸專案;工具更新不會回頭改它。閘認的是檔名與四支測試的名字,改名會變成「沒查到」。

本 repo 的雲端檢查用真的 .NET 跑四支測試;平常的全套裡它們沒設環境變數,只驗不靠 .NET 的那一半。

## 量過但沒放進來

- 換一個使用者去拿別人的資料、同一個請求送兩次:要先填「怎麼建一筆」,目前只是候選。
REVISIT:2027-01-31 C# 這段進主線之後,用至少二十個端點的專案重做換人與重送測試的對照,有用就放進起始檔。

## 不涵蓋

- 沒宣告回傳型別的端點回了什麼。
- 寫在專案檔裡的消音、只對某幾支檔生效的規則。
- 資料庫連線底層與輕量查詢套件的字串拼接。
