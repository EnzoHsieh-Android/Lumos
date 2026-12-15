# r3 收貨紀錄(code-CSharp問題單輸出批)

一席:正確性-sonnet(全新席,帶修補鏡頭;固定席筆記由編排者預算後貼進派工詞)。引句全錨、行號全對。整輪最高 minor,共 4 條。r3 是 standard 上限輪。

## 發現與去向

| id | 嚴重度 | 一句 | 歸因 | 去向 | 重現 |
|---|---|---|---|---|---|
| s1 | minor | 名字備援「整段全小寫以 tests 結尾」把 contests、protests、attests 也算成測試目錄,正式碼被列成候選 | 上一輪修補造成(修前 no_tests、修後列出) | 放行 | HIT:dir_name_is_test('contests')、('protests') 回 True |
| s2 | minor | 名字備援「駝峰任一詞是 Test」把 TestData、TestUtils 也算進去,小寫 testdata 不算,前後不一致 | 上一輪修補造成 | 放行 | HIT:dir_name_is_test('TestData')、('TestUtils') 回 True,('testdata') 回 False |
| s3 | minor | 工作樹模式 SIGTERM 處理器不收 _KILL_RUN_LIVE 的建置程序就刪借用暫存目錄 | 原有漏查(這段兩版都沒改) | 放行 | HIT:席位附重現,程序仍活、暫存已刪;同一件事第一輪修補者也回報過 |
| s4 | minor | 非工作樹模式第二個中斷訊號強制結束時,_kill_run 開的 dotnet 專屬暫存目錄沒人刪 | 原有漏查(兩版都有) | 放行 | HIT:席位附重現,rc130 後私有暫存剩 lumos-dotnet-tmp-* |

regression_set:s1、s2。

## 先查世界

- PRIOR-ART:s1/s2 名字判讀連三輪各從一邊被打穿(r1 子字串太寬、r2 正則太窄、r3 拆詞又寬)。上一輪已查過方向並換成「專案宣告為主」(.NET 以 IsTestProject、Microsoft.NET.Test.Sdk、MSTest.Sdk 判,https://learn.microsoft.com/dotnet/core/testing/unit-testing-mstest-sdk ;Jest 只認固定目錄 __tests__ 與檔名格式,https://archive.jestjs.io/docs/en/configuration )。名字備援本質是啟發式,上限輪不再改,方向與取捨寫進問題單交人裁。
- 方向:對 — 主判已換成結構判,兩個來源同上;剩下的是備援的寬窄取捨。
- PRIOR-ART:s3/s4 比照 repo 內 _lint_wt_reap 的「先收工具、再刪暫存」與第二輪在 _situation_rule_force_exit 的改法;兩條是本批問題單範圍外的原有收尾缺口,不在上限輪新開改動。

## 放行理由

- s1、s2:方向是多算候選(多掃幾支檔),不會把有測試的目錄講成沒有測試;.NET 測試專案由結構判先認到。延後到 Issues/測試目錄名備援把contests與TestData也算進去。
- s3、s4:原有收尾缺口,殘骸是系統暫存區的建置暫存,不影響閘的判定;延後到 Issues/中斷收尾沒先收建置程序也沒刪dotnet暫存。
