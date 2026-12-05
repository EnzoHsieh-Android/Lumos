# code-CSharp檢查閘真的擋 第一輪收貨紀錄

preflight-4: 不適用(代碼審;審材是凍結的 patch)

七席(正確性、資源、邊界、整合、通才、架構對齊、資安;都是 sonnet)全部交回後才一次存進卷證。報告原文從子代理逐字稿取出。

## 編排者對席報告做過的格式處理(不動內容)

- 六份報告結尾有一行 `max severity: <值>`、架構對齊那份結尾有一行重複的 `severity: minor`:都跟檔首那一行檔級宣告同值,記帳工具把它當成格式殘留或多數一條發現。只刪那一行,其餘一字未動。
- 其餘照 `lumos report-normalize` 判定已是正規化格式。

## 機械驗

- `lumos quote-check`:七份的引句全部錨得到各自那一包凍結 patch。
- `lumos refcheck`:引用的檔案與行號都存在(0 筆不存在、0 筆超出行數)。
- `lumos seat-check`:只觀測;每席只審派給它的那一包,所以另外兩包顯示沒提到,屬預期。

## 編排者重現

| id | 席 | 重現指令或做法 | 結果 |
|---|---|---|---|
| c1、b1 | 正確性、邊界 | 假建置工具出一條沒有 `locations` 的 error,跑 `python3.14 scripts/test_lumos.py -k t_cs_gate_project_locless`(修前) | HIT:狀態 clean、新增 0 條(紅燈輸出存 scratchpad 的 l1c-r1-red.txt) |
| g1 | 通才 | 複本把聯集改成只取第一條命令的清單,跑 `-k t_cs_gate_project_coverage` | HIT:修前照綠;補案例後翻紅 |
| g2 | 通才 | 複本把消毒字元類改成比不到任何字、拿掉 `-v q`,跑 `-k t_cs_gate_dotnet_sarif` | HIT:修前照綠;補斷言後翻紅 |
| s1、i1 | 資安、整合 | 範圍只改 `tests/Lib.Tests/BarTests.cs` 並讓現在那邊多一條 error | HIT:修前整專案命令 0 次執行 |
| r3 | 資源 | 子程序跑推送判定那一步,送 SIGTERM | HIT:修前標準錯誤有 Traceback、離開碼不是 130 |
| b2 | 邊界 | 直接呼叫 `_lint_project_keep`(改動前那邊、沒掃的檔、有改名對照) | HIT:檔名換成現在的路徑;我原先自報「等價」是錯的,收回 |

其餘小問題照讀碼判定採信,沒有另外重現。

## 根因分組與去向

1. **沒有位置的編譯錯誤被丟掉**(c1、b1,重大):折。整專案路徑把沒有位置的 error 收成專案層級的一條,訊息裡取出樹的路徑先拿掉;檔案命令行為不變。
2. **測試釘不住**(g1、g2 重大;g3、b2 小):折。補「改到的檔只在第二條命令的清單」、消毒字元類字面與實際替換、安靜參數、假建置工具照真的編譯器做百分號編碼、改名對照的單元案例。
3. **不掃的檔(測試路徑)那一半沒顧到**(s1、i1、i2、g4):折。觸發改看這次所有改到與刪掉的檔;改名對照收所有改到的檔;文件寫明測試路徑目前認哪幾種名字。
4. **輸出與分類的一致性**(s2、a2、a3、b3、r3):折。那幾行輸出先消毒;整專案的沒跑到紀錄帶結構欄位、分類不比字首;工作樹清理兩處用同一支;宣告鍵形狀要驗;被中斷印一行、以 130 離開。
5. **放行**(a1、r1、r2):
   - a1(整專案命令開程序用另一支既有函式):不改。整專案命令要讀輸出最後一行、要登記進強制結束時會收的那張表,檔案命令用的那支兩樣都沒有;選它的理由已寫在函式說明。
   - r1(現在那邊剩餘時間小於改動前耗時仍開跑):不改。現在那邊常比改動前快(套件還原已有快取),拿改動前耗時預判會把本來跑得完的推送變成擋下;逾時的後果是自動放行並留帳、訊息已指向調大預算。
   - r2(超大報告整份載入):不改。門檻是單一專案十萬條以上告警;失敗方式是記成環境類並留帳,不是壞資料。計劃的回頭條件已含看實際專案的報告大小。

## 先查世界

- PRIOR-ART:沒有位置的結果——GitHub 上傳 SARIF 把 `locations` 列為必填,沒有位置的結果不收;Clang 的 SARIF 輸出對沒有有效位置的診斷另有一條專門路徑,可見「沒有位置的診斷」是編譯器輸出裡的既有形狀。我們是比兩版差異的閘、不是顯示器,丟掉等於漏判,所以採「收成專案層級一條」而不採 GitHub 的丟棄。來源:https://docs.github.com/en/code-security/reference/code-scanning/sarif-files/sarif-support 、https://clang.llvm.org/doxygen/SARIFDiagnosticPrinter_8cpp_source.html 、https://source.dot.net/Microsoft.CodeAnalysis/CommandLine/SarifV2ErrorLogger.cs.html (Roslyn 寫報告的那支;無位置時不寫 `locations`,另由兩席用本機 dotnet 9 實測坐實)
- PRIOR-ART:被中斷的命令列工具——慣例是接住 KeyboardInterrupt、標準錯誤印一行、以 130(128 加 SIGINT 的 2)離開、不吐堆疊。採用。來源:https://discuss.python.org/t/keyboardinterrupt-instance-have-an-exit-code/104130 、https://bugs.launchpad.net/bugs/1373231
- PRIOR-ART:只改測試檔要不要跑建置——查了「CI path filter test-only changes still build」,搜尋結果沒有直接談這題的來源;照本計劃自己的條款(連帶的編譯錯誤連測試路徑都算)推出要跑。
- 排除:拿改動前那邊的耗時預判現在那邊會不會逾時(見上面 r1 的放行理由)。

## 修補後的逐道改壞

結果表存 scratchpad 的 mut2-result.txt,摘要寫進修正紀錄 r1-fix.json 與載體記帳的說明。
