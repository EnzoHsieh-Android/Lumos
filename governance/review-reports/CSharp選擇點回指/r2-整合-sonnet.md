severity: major

我是三個月後接手的審稿人。整份 spec 逐節讀過,對照 `/Users/enzo/harness/lumos-csharp-l2` 的程式碼,結論是 3 條 major、5 條 minor。實驗用的小專案和腳本都放在我自己的臨時目錄,報告交出前已刪掉。

## Finding

### 1. 建議的綁定寫法 `類別.方法` 在條款讀取端被判懸空,守的測試會是空的
severity: major
blocking: 是(不改,照 skill 建議綁名的使用者會讓所有 C# 選擇點悄悄變成「沒有測試守,只能人驗」,或先被規格閘擋成「寫錯」)
引句:「綁定的測試名建議寫成 `類別.方法`(篩選是包含式的)」

- spec 範圍 3 與範圍 8 要 skill 建議綁 `類別.方法`,S15 的正例也綁 `OrderTests.Total`。
- 真正決定「守的測試」的路是 `_choice_guard` 呼叫 `clause_bindings`,只收狀態是 `bound` 的條款。
- 我造了 xunit 小專案實跑:`[test:Total]` 判 `bound`,`[test:OrderTests.Total]` 判 `dangling`。
- 原因在 `_classify_one` 不認 `類別.方法`,它只看名稱是否在方法集合或原始碼文字裡。`_classify_test_refs` 與 `_choice_test_blobs` 才有 `_dotted_ident` 取最後一段的處理。同一個名字在兩條路被判成不同結果。
- 後果:
  - 規格閘會把條款報成懸空。
  - 就算閘放過,`_choice_guard` 也會丟掉這支測試。
  - 推送前走「沒有測試守」那條只提醒、不擋的路。
- S15 這類測試直接呼叫 `_kill_attribute`,看不到這個問題。
- spec 沒要求把 `_classify_one` 或 `clause_bindings` 對齊 `_classify_test_refs`。
- 撞名檢查不接 C#:`csharp-xunit` 的 `name_filter` 預設是 `ident`,`_name_collision_reason` 直接回 None,跟 spec 的「不做」一致。
- file: `scripts/lumos:26375-26390`(`_classify_one`)、`scripts/lumos:16421`(`clause_bindings` 用它)、`scripts/lumos:77975`(`_classify_test_refs` 的 dotted 處理)、`scripts/lumos:83180`(`_choice_guard` 只收 `bound`)、`scripts/lumos:78366`(撞名判定)。

### 2. S13 要求「兩處」都含「對 C# 還沒生效」,但推送判定小結的輸出格式放不下這句
severity: major
blocking: 是(S13 與範圍 7 互相矛盾,照字面做不出能同時過 S13 的實作)
引句:「宣告了 C# 平台而 C# 的生效日晚於今天(含被環境變數推到未來)時,這兩處 應 把它列出來」

- 範圍 7 的提醒字樣(「選擇點對 C# 還沒生效」「選擇點只看 Kotlin、C#」)只能加在 `_unseen_choice_lines`。這支只被 `cmd_choice_points` 呼叫。
- 推送判定小結走 `_cl_say_unseen`,只印「選擇點 N 支 .cs」這種計數,沒有原因字樣。範圍 7 自己也寫「小結印…選擇點支數」。
- S13 卻要求「這兩處」的提醒行都含那句字樣,而且 Java 的「選擇點只看 Kotlin、C#」也套用兩處。
- 小結的格式要不要改、怎麼改,spec 沒講。
- 範圍 7 點名要改斷言的測試 `t_cs_gate_unseen_counts_project_decl` 其實只斷言 `"選擇點" in ln`。真正帶「選擇點只看 Kotlin」字樣的只有 `t_honest_choice_points_names_unseen_cs`。這條名單不準,小問題。
- file: `scripts/lumos:87857-87870`(`_unseen_choice_lines`)、`scripts/lumos:87935-87946`(`_cl_say_unseen`)、`scripts/lumos:82937`(唯一呼叫端)、`scripts/test_lumos.py:162985`、`scripts/test_lumos.py:164366`。

### 3. 保留 CRLF 的寫檔規則沒講多行 `old`,S18 只有單行換字
severity: major
blocking: 是(照字面最容易的做法會讓 CRLF 的 C# 檔在多行壞法上全部走到「漂移/跑不出結果」)
引句:「原檔每一行的換行字元照原樣寫回(原檔是 CRLF 就還是 CRLF)」

- 現況:`cmd_guard_kill` 用文字模式讀檔,換行被正規化成 `\n`。接著 `_count_overlapping(src, old)` 要求 `old` 恰好出現一次,否則記 `drifted`,再寫回。
- `old` 在不唯一時會往前後各帶 2 行(`_CHOICE_OLD_PAD`),所以 `old` 常是含 `\n` 的多行字串。
- 若實作改成 `newline=""` 讀,CRLF 檔裡的多行 `old` 對不上,壞法變 `drifted`,記成「跑不出結果」。
- 若實作改成寫回時一律把 `\n` 轉 `\r\n`,混合換行的檔會被改掉,不符「逐位元組相同」。
- spec 沒寫怎麼匹配與回填。S18 的三條預期值(三行 CRLF 換第二行的 `>`)都是單行,多行 `old` 與混合換行都沒有預期值。
- 這是 C# 專案(常見 CRLF)上最會踩到的洞。
- file: `scripts/lumos:29483-29508`(讀、驗、寫)、`scripts/lumos:81758` 與 `scripts/lumos:82504-82525`(`old` 的前後各 2 行與「換行都是 \n」)。

### 4. 五個非推送入口的「表壞」訊息與隔離規則沒指定
severity: major
blocking: 是(混合專案裡 C# 型錄壞時,列出、跑壞法、判讀、放行會印出指到 Kotlin 的訊息,而且連 Kotlin 的行也一起算不出來)
引句:「某個語言的型錄或規則包壞了:只有在這次改到那個語言的正式碼而且要求時才讀它的表」

- 範圍 2 的「另一個語言的檔照常算」與「訊息依語言」只寫了推送前那條路。
- 其他呼叫端都寫死 `Kotlin 型錄的選擇點表{why}` 並整個回 rc 2:
  - `cmd_choice_points`
  - `_choice_kill_scan`
  - `_choice_layer_scope`
  - `_choice_waive_target`
  - `_situation_rule_point_target`
- 另外「沒有測試守」的字樣也有寫死 `kotlin-junit` 的地方:`_choice_kill_guard` 與推送前那行。範圍 3 只提到把推送前那行的平台名換成 `csharp-xunit`。
- 範圍 2 還說列出選擇點的指令「用專案宣告了、且已生效的語言」,所以它會讀 C# 表,即使這次只改 Kotlin。這跟上面那句「只有改到才讀」互相打架。
- S2 與預期值表也只驗了推送那一條。
- file: `scripts/lumos:82944`、`83469`、`83496`、`84942`、`86906`、`86956`、`87064`、`87126`。

### 5. 強制環境變數的「共用入口」沒有平台資訊
severity: minor
blocking: 否(S17 會抓到,但實作者要自己找出要穿幾層參數)
引句:「建置、基準、每個壞法都帶;加在現有清理環境變數的那個共用入口,只對 C# 平台」

- 現有入口是 `_choice_shard_scrub_env()`,由 `_kill_run(cmd, cwd, timeout, …)` 呼叫,兩者都不帶平台參數。
- `_kill_run` 有 9 個呼叫端:基準、壞法、合批編譯、合併快篩,另有合約測試閘 `_run_bound_tests` 與探測。
- 直接加在入口會讓 Kotlin 也被帶上這三個變數,違反 S17。
- 暖身建置是新呼叫,spec 沒說它走哪條。
- file: `scripts/lumos:29151`、`29168`、`46415`、`86042`。

### 6. 三個開跑前檢查只寫了 choice-kill,人裁路徑一樣會跑 C# 壞法
severity: minor
blocking: 否(沒有被誤判成殺掉的方向,但會留下 5.7GB 傾印的風險)
引句:「跑壞法的指令(choice-kill)對 C# 平台的開跑前檢查,一律先照 shell 規則切詞再比對」

- `situation-rule --point` 與 `guard kill` 也走 `cmd_guard_kill` 跑同一條 `dotnet test`。
- 它們不經過 choice-kill 的前置檢查。`--blame-hang` 沒帶 `--blame-hang-dump-type none` 的傾印風險在這兩條路上照樣存在。
- spec 沒說這兩條路要不要擋,也沒說不擋的理由。

### 7. `.cs` 規則包樣本會被當成產品程式掃
severity: minor
blocking: 否(只會讓工具鏈自己的推送分級被樣本撐高,屬於同步清單漏項)
引句:「設定檔、選擇點規則、乾節點規則、語法錯誤規則、樣本」

- 現況 `_RULEPACK_SAMPLE_RE` 只排除 `configs/ast-grep/<包>/samples/*.kt` 與 `*.kts`,程式註解也寫「同目錄放別的檔照掃」。
- 我實跑確認:`configs/ast-grep/csharp-choice/samples/choice.cs` 經 `_stack_changed_ok` 與 `_kt_sit_path_ok` 都回 True,會被風險分級與棧別題當成新寫的程式。
- 範圍 8 的文件同步清單、範圍 4 的檔案清單都沒列這條正規式。
- file: `scripts/lumos:69525`。

### 8. 測試檔判法的洞比 spec 描述的大,「守衛面」段沒提
severity: minor
blocking: 否
引句:「測試檔判法的洞(不在頂層的測試專案資料夾裡、檔名又不以 Tests 結尾的輔助檔會被當正式碼)」

- 我實跑 `_choice_is_test`:
  - `src/MyApp.Tests/OrderServiceTest.cs`(單數 `Test`)回 False。
  - `src/MyApp.Tests/Orders/PricingFacts.cs` 回 False。
  - 帶 Tests 結尾的才回 True。
- 這種檔連「測試類別本身」都被當正式碼。
- 兩個後果:
  - 生效日起,改這些檔會被挑壞法並被「無規格」擋。
  - `_choice_test_blobs` 找守的測試所在檔時要求在測試路徑裡,找不到就記 `_CHOICE_TESTS_UNKNOWN`,存活行每次都重跑。
- 〈實務隱患〉的「守衛面(多擋)」只談了自動產生的檔。〈不做〉的這條也沒有帶日期的回頭條件。
- file: `scripts/lumos:83326-83380`(`_choice_test_blobs`)、`scripts/lumos:52452`(`_nodehome_is_test`)。

## 其他逐項判讀

下面九項沒有 finding。

- **回報上限的檔數**:`_choice_push_files` 只讀 numstat。要排除「檔頭有 `<auto-generated`」的檔得讀內容,而這支函式沒有 `at_sha`。要補,但不足以成立 finding。file: `scripts/lumos:86870` 附近。
- **邊界值提示**:範圍 4〈不做〉說「C# 這一版不出」,但類別提示(`CHOICE_KILL_HINTS`,鍵是類別 ROR、AOR 等)在 C# 一樣會印。被抑制的只有 `C-[1-8]` 才有的「建議輸入」那半句。純措辭,不影響判定。
- **治理統計與型錄雜湊**:`_row_key` 只認 `C-`,`CS-10` 會排在 `CS-2` 前,spec 已指出。`_choice_catalog_sha` 只讀 Kotlin 型錄,spec 已指出要依語言。
- **除錯版資料夾排除設定**(`choice.skip_dirs`):形狀是 `<模組>/src/<source set>`,`.cs` 路徑只有在使用者自己寫出同形狀時才會命中,spec 的「C# 沒有對應」成立。
- **型錄與規則包檔頭**:`check.py` 的 `_CHOICE_SAMPLE_MARK` 用 `//` 與 `[\w -]`,`CS-1` 與 C# 的 `//` 註解都相容。列號前綴與乾節點前綴不重疊的設計可行。
- **歸因整字比對**:`_kill_attribute` 的 5 行窗與「窗內另一個測試名就停」的啟發式,對 dotnet 的 `Failed X [n ms]` 與 `[FAIL]` 行,標記都在同一行,不影響。要改成帶平台的整字比對,需要讓 `_kill_attribute` 多一個參數,spec 已寫要改。
- **生效日逐語言**:測試執行器預設 `LUMOS_CHOICE_SINCE=9999-12-31`。C# 變數有設就用它,Kotlin 的 `t_choice_` 測試不受影響。
- **通過代碼審前的預判**:`_choice_push_has_kotlin` 對應範圍 3 的改法成立。
- **文件同步清單**:`skills/lumos-code-loop/SKILL.md` 第 16 與 84 行、`06-代碼審與推送.md` 第 7 與 17 行、`README.md` 第 304 行都找到了。另有三處寫死 Kotlin 或 Android 的文字沒列進同步清單。
  - `scripts/lumos` 的 `choice-kill` 與 `choice-points` 說明字串,寫「Android 平台(設定 compile_check,預設開)」。
  - `Systems/規格閘` 筆記裡的 `compile_check` 說明。
  - 前一點是 minor 漏項,不單獨成條。

## 實務隱患鏡頭
- **守衛面**:
  - 既有 Kotlin 專案:Kotlin 判定與訊息預期不變(逐字),唯一例外是共用寫檔改成保留原換行。
  - 既有治理帳:判定鍵跟語言無關,舊帳不用搬。
  - 新舊版工具混用:舊版讀到 `CS-` 列號只是排到最後,spec 的回退段說法成立。
  - 新的多擋點:finding 8(測試檔判法)與 finding 4(混合專案表壞時的 Kotlin 行連帶受影響)。
- **併發、資源釋放、效能**:
  - 暖身建置與逾時上限加暖身耗時的設計合理。
  - `_kill_run` 的程序群組收尾與臨時目錄清理沿用現有路徑。
  - 沒找到新的洩漏點。
  - 環境變數入口見 finding 5。
- **回滾**:`LUMOS_CHOICE_SINCE_CSHARP` 與「拿掉語言表 csharp 那一列」兩條退路成立,寫檔保留換行是共用路徑、退不掉,spec 已寫明。
- **牽連節點判讀**:
  - 對 `Systems/kotlin規則包`:規則包的 `choice_tables` 與 `CHOICE_*` 詞表被共用,spec 要求 Kotlin 表結果不變,S8 有守。判「不影響」,前提是 `choice_tables` 的新參數預設值等於現在的 `C-`、`A-` 與 `kotlin-choice`。
  - 對 `Systems/guard-kill`:共用的寫檔、歸因、環境變數與編譯錯誤判定,Kotlin 行為被 S1、S12、S15、S17、S18 守住。上面 finding 3、5、6 是需要補的缺口。

最嚴重 severity:major;blocking 共 4 條(finding 1、2、3、4)。
