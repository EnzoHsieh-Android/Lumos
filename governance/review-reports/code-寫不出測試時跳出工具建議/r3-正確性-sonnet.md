severity: minor

**F1. 「Gradle 行尾註解」案例其實是整行註解，行尾註解沒有測試守住**
severity: minor
blocking: 否
引句:「("Gradle 行尾註解", "app/build.gradle.kts", _TIH_GRADLE_BARE + '// 之後再加 testImplementation("org.robolectric:robolectric:4.18.1")\n')」
file: `scripts/test_lumos.py:205940`（行號是估的，我沒逐行核對）
失敗場景：
- 輸入：`_TIH_GRADLE_BARE` 以 `}\n` 結尾，後面接的 `// 之後再加 …` 從行首開始。這是整行註解，不是行尾註解。
- 驗證：我複製 `scripts/` 到臨時目錄，把 `_test_tools_build_clean` 的 `.gradle`/`.kts` 分支改成「只剝 `/* */` 區塊與行首 `//`」，行尾 `//` 不剝。
- 結果：`python3.14 scripts/test_lumos.py -k t_test_tools_project_scan` 回 21 過 0 敗。
- 對照：把該分支改成完全不剝，四條 Gradle 註解斷言轉紅（整行、區塊、行尾、Groovy 各一條），所以這支測試的執行環境確實吃到改壞的複本。
- 缺口：只有「版本目錄行尾 `#`」是真的行尾註解。驗證紀錄寫的「行尾註解」測到的只有 TOML 那一種。
- 影響：Gradle 行尾 `//` 的行為目前只靠共用的 `_strip_c_comments` 自己的測試。
- 如果有人改壞，例如 `testImplementation("org.robolectric:robolectric:4.18.1") // 暫時` 又被當成「專案已經有」，這支測試抓不到。
- 因為被保護的行為是「共用函式」，不是本修補新寫的程式，所以降為 minor。
歸因:有證據的原有漏查（這個案例是修補同一個提交新加的，修前版本根本沒有這種案例；修前版本用的是自寫的正規式，兩版查證命令與結果如上）。

**三問**
1. 原問題修復效果的證據：
   - 實跑 `_test_tools_build_clean`，輸入 Groovy 單引號、Kotlin 三引號字串、`https://` 與 `xmlns="http://…"`、`.toml` 的 `#`（行首、tab 前、字串內），字串內的 `//`、`#` 與 `http://` 都沒被誤剝，註解內的相依被剝掉。
   - 版本目錄行尾 `#` 剝掉；`"…"#c` 這種 `#` 前面沒空白的寫法不剝（少見，且只會多算一次「已經有」）。
2. 修補處的正常、錯誤與相鄰路徑：
   - 錯誤訊息行號：我把 `=== stack kotlin`（檔內第 21 行）改成 `=== stak kotlin`，載入回報「內文第 5 行 … (行號從檔頭的授權行與說明註解之後起算)」。內文確實是 meta 塊 4 行加空行後的第 5 行，說明正確。`_test_tools_parse` 所有帶行號的訊息都以「內文第 」開頭，`startswith` 不會漏接。
   - 效能：對 512 KiB 的壞輸入各跑一次，包括 `/*`、`"`、`'`、`"${`、`<!--`、`<!--x-->`、混合字元與沒收尾的區塊註解，全部在 0.05 秒內，沒有平方級退化。
   - 例外與資源：`_test_tools_build_clean` 沒開檔也沒開子程序。沒收尾的 `/*` 讓整份建置檔文字變空，只會把「專案已經有」誤判成「沒有」，多印建議，不影響回傳碼。
3. 修前與修後對照：F1 的案例修前不存在，不適用回歸判斷。
   - 下面這些我用修補後的版本實跑過，沒有跑修前版本：
     - 區塊註解、整行、版本目錄行尾註解與對照、跨行 XML 註解、沒收尾輸入的測試，在修補後版本全綠。
     - 把 Gradle 分支完全不剝，四條 Gradle 斷言紅。
   - 沒有把 `.toml`/xml 分流做翻紅實驗（整份只有一處改壞）。

**已驗主張與未驗範圍**
- 文件事實：我重讀官方頁 `https://developer.android.com/studio/preview/compose-screenshot-testing`。內容對得上改過的建議表與調研筆記：「no longer maintained」、完整 IDE 整合要 AGP 9.0 以上、只跑 Gradle 任務要 8.5.0 以上、改用的 AGP 測試套件要 AGP 9.5 以上。
- 沒有發現新的洞：Kotlin 區塊註解可巢狀（Kotlin 語言本身支援，我沒實測它），`.kts` 走非 Kotlin 模式的 `_strip_c_comments`，`/* a /* b */ testImplementation(…) */` 會留下活的相依。我實跑了，輸出是 `' testimplementation("org.robolectric:robolectric:4") */\n'`。這跟 `_android_build_texts` 既有行為一致，場景極罕見，且只多算一次「已經有」，所以不另列 finding。
- 本席原有鏡頭 (a) (b) (c)：這次修補沒碰 choice-kill 與 situation-rule 的呼叫路徑、也沒碰分份平行。(c) 的「註解掉的相依」我用上面的實跑驗了，子字串與大小寫比對這次沒動。(a)(b) 我只看了修補差異，沒有另外重跑，未判定。
- 圖譜鏡頭：這次沒附固定席節點。翻修補差異，四篇筆記（計劃、調研、`Systems/test-tool-hints`、驗證）的改動只是把「整行註解」改成「剝註解重用既有函式」，行為說明與程式一致，沒有新增殘留決策。
- 驗證紀錄「59 種改壞」我沒重算，未判定。
- 沒跑全套測試，只跑了 `-k t_test_tools_project_scan`。

臨時目錄 `/tmp/lumos-seat-work/code-寫不出測試時跳出工具建議/正確性-sonnet` 已刪。
