severity: major

沒有附加段。

### F1 〈共用查法〉第 8 步在 Gradle 根低於平台根的專案裡會安靜漏跑非表模組的同名測試
severity: major
blocking: 是
判準:安靜少跑一份被綁的測試,而且這是設計自己說要防的那種漏跑。

spec 段落:〈共用查法〉第 8 步與預期值表 S2「平台根自己放著設定檔」那一列。

引句:「從檔所在的資料夾往上、到平台根為止(不含平台根),有任何一層放著 Gradle 設定檔就是」

問題:第 8 步只排除「平台根」那一層。平台根常常是專案根,真正的 Gradle 根在子資料夾。單平台寫法的平台根固定是 repo 根,多平台寫法 `root: "."` 也一樣。`run_cmd` 用 `cd android && ./gradlew …` 或 `-p android` 就是這種布局,既有的 `_gradle_task_list` 也明確支援 `-p`。

在這種布局下,`android/settings.gradle.kts` 是真正的 Gradle 根,位置在平台根之下。它落在每支測試檔「往上到平台根」的路徑上,所以每一支不在表裡的測試檔都被判成「另一個 Gradle 建置」而丟掉。

重現(場景推論,見下方說明):
- 平台根 `.`,`android/settings.gradle.kts` 存在。
- `android/app` 與 `android/core/money` 各有建置檔,各放一支 `zeroIsRejected`。
- 表的鍵是 `android/core/money`,`run_cmd` 是 `./gradlew -p android :app:testDebugUnitTest --tests '*{method}'`。
- `android/app` 那份是真的屬於這個建置的模組,只是沒列進表。第 8 步把它丟掉,`zeroIsRejected` 只剩 money 那條指令。
- 結果:`app` 那份從來沒被 `run_cmd` 跑到,合約測試閘判綠,一般殺傷力驗證也只拿 money 那份背書。

這就是〈共用查法〉自己寫的後果:「少跑一條就是有一份沒人守」。spec 把這個後果當成三個條件同時成立才會發生的例外,並聲稱出口是把模組列進表。但在這種布局下,所有不在表裡的模組都中招,而且沒有任何訊息。

佐證:
- 我在臨時樹實跑 `_platform_name_files` 加 `_gradle_dir_prefixes`,再逐層 `isfile` 查 `settings.gradle(.kts)`。這是依第 8 步字面的手動模擬,因為 `_module_cmd_targets` 還不存在。輸出:`android/app/src/test/T.kt settings layers: ['android']`,`android/core/money/src/test/T.kt settings layers: ['android']`。非表那份有設定檔層,被丟掉。表內那份靠「一律算數」才保住。
- file: `scripts/lumos:99158` 附近是無關程式;`_gradle_task_list` 的 `-p` 支援在 `scripts/lumos` 的 `_gradle_task_list` 說明裡,可知這個布局在既有程式裡是被認可的。
- 要補的條件:第 8 步應該只算「平台根到 Gradle 根這段之外」的設定檔,或說明 Gradle 根低於平台根時整步不套用。

### F2 新警告的「已印過」集合不在兩處既有的收聲點上,警告會被吞掉並記成已講過
severity: minor
blocking: 否
判準:只損失一條診斷,四條會讀 `module_cmds_error` 的路徑仍判得出。

spec 段落:〈設定與載入〉載入警告那一條,以及〈依據來源〉「表有錯時載入印一次警告」那一列。

引句:「寫法照平台根不存在的那一行警告」

問題:spec 說的理由是 doctor 這類不看錯誤的指令「完全看不到表有錯」。但既有程式有兩處會把 `load_platforms` 的標準錯誤收走,而新集合沒有人還原。

- `_kill_cfg_load` 用 `redirect_stderr(buf)` 吞掉警告,而且不還原集合。doctor 的 P2 配方檢查走 `_kill_check_ctx`,會呼叫它。
- `_unseen_decl` 吞掉標準錯誤,並只還原 `_PLATFORM_ROOT_WARNED`。新集合若照「另開一個集合」做,不會被還原。

結果:同一個程序裡,只要先經過這兩處,之後真正該印警告的那次載入就被判成「已講過」而不印。

佐證:
- 我拿既有的 root 不存在警告做同構實驗。先呼叫 `_kill_cfg_load(R)`,再呼叫 `load_platforms(R)`,第二次什麼都沒印。
- file: `scripts/lumos:29473`(`_kill_cfg_load`)、`scripts/lumos:99158-99164`(`_unseen_decl` 只還原舊集合)。
- 測試總檔既有案例(`scripts/test_lumos.py:186408` 附近)只清舊集合。沒有案例用到 `module_cmds`,所以不會因多一行標準錯誤而紅。

### F3 「整句訊息有長度上限」的前提不成立:路徑規則有三個分支把鍵原文整串放進訊息
severity: minor
blocking: 否
判準:只是訊息很長,不影響判定;但 spec 的事實宣稱與程式不符,而且 S1 的截短案例只測了 spec 自己新寫的冒號分支。

spec 段落:〈設定與載入〉錯誤訊息那一條。

引句:「整句訊息因此有長度上限,也不會把控制字元帶到終端或帳上」

問題:spec 說「路徑規則那句自己已經過同一支」,但 `_e2e_relpath_err` 只有兩個分支(控制字元、超過 64 層)用 `_out_clean(p, 80)`。「要是相對專案根的路徑」「不准指專案根本身或跳出專案根」「要寫成正規的相對路徑」三個分支都是原樣印 `{p}`。這句訊息會原封不動變成 `module_cmds_error`、載入警告和各閘的說明。

佐證:
- 我實跑 `_e2e_relpath_err`:
  - `"../"+"a"*5000` 回傳長度 5020
  - `"/"+"a"*5000` 回傳長度 5022
  - `"a"*60+"//"+"b"*5000` 回傳長度 5099
  - `"a"*5000+"/*"` 回傳長度 5039
- file: `scripts/lumos:54538-54558`,第 54551、54555、54558 行附近的三處 `{p}` 沒過 `_out_clean`。
- 再加上「相對專案根」改講「相對平台根」是字串替換,鍵本身含這幾個字時會被一起改寫。

### F4 檢查順序只寫了清單、沒寫「逐鍵做完全部檢查」還是「逐道檢查跑完全部鍵」,同一組輸入會出兩種訊息
severity: minor
blocking: 否
判準:兩種做法都判成「有錯、當成沒表」,只是點名的鍵與原因不同。

spec 段落:〈設定與載入〉檢查清單。

引句:「表的檢查照下面的順序做,第一條不合就停,這張表算有錯、只記那一句」

問題:清單的第 4 條說「鍵照原字串的字典序逐個檢查」。第 5 條(冒號)到第 8 條(大小寫)是並列的小項,沒說是在每個鍵的迴圈裡接著做,還是整張表依序跑完一道再跑下一道。

重現:表有 `"a": ""`(資料夾有建置檔,值是空字串)與 `"b:x": "cmd"`(含冒號)。
- 「逐鍵」的做法先在 `a` 回「值要是非空字串」。
- 「逐道」的做法先在 `b:x` 回「這裡要寫資料夾」。

S1 唯一的多錯列(`:a` 與 `zz/none`)恰好兩種讀法同結果,測不出這個差異。

### F5 殺傷力分組呼叫共用查法時,測試名的取法沒寫,配方帶平台前綴或反引號時會對不到索引
severity: minor
blocking: 否
判準:結果是基準不綠的報錯,不是假綠;但分組對錯取決於實作者自己猜。

spec 段落:〈一般殺傷力驗證〉分組鍵。

引句:「平台有表:對配方綁的測試叫共用查法」

問題:`cmd_guard_kill` 跑配方用的是 `_kill_method_name(r["test"], pdata)`,它會剝平台前綴(`android:plain`)與反引號。spec 只寫「對配方綁的測試叫共用查法」,沒說傳哪個字串。若傳 `r["test"]` 原文,索引找不到,配方分到「平台, None」,用 `run_cmd` 去量基準。

佐證:
- 我實跑:Kotlin 測試 `` `rejects zero` `` 在 `_platform_name_files` 的索引鍵是 `rejects zero`(已拆殼)。
- `_kill_method_name("`rejects zero`")` 回 `rejects zero`,`_kill_method_name("android:plain")` 回 `plain`。
- file: `scripts/lumos:29432`(`_kill_method_name`)、`scripts/lumos:34399`(`_platform_name_files`)。
- `run_cmd` 帶 `{method}` 時,表內模組的測試在 app 的指令下找不到,記基準不綠(有聲)。`run_cmd` 沒有 `{method}` 時整套跑會綠,但記成弱證據。

### 逐項查證結論(未列 finding 的部分)
- 〈共用查法〉第 8 步:
  - `buildSrc` 與 `build-logic` 這種有設定檔的資料夾,裡面的測試被丟掉,對只有一份的測試結果不變。
  - 設定檔放在平台根之上、平台根是某個模組子資料夾時,不會被丟,正確。
  - 表內模組一律算數;全部被丟掉時落回 `run_cmd`。這與找不到名字同路,整套跑的假綠是上線前就有的行為,不是新增。
  - 設定檔是資料夾或符號連結:沿用 `isfile`,資料夾不算、指向檔案的連結算。極罕見,只會多跑一條而判紅,不列。
- 測試名比對:`rejects zero` 這類 Kotlin 反引號名,索引鍵已拆殼。共用查法第 4 步的 `_test_ref_method(…, dotted=False)` 對 Kotlin 整串比,與合約測試閘一致。
- 固定標記:
  - 認標記的三處都用 `startswith`,偵測的是工具自己組的說明,不是使用者輸出的開頭,誤認風險可忽略。
  - `_spec_gate_verdict` 會原樣回說明,而 `_run_bound_tests` 的 `red` 說明以 `rc=` 開頭,不會撞。
  - 撞名標記在 Kotlin 與 Java 平台不會出現,所以多項合成時說明不以標記開頭沒有實際影響。
- 其餘怪輸入:
  - 中文資料夾名的組合字與分解字不同時,結果是有錯並顯示磁碟寫法,有聲,不列。
  - 上層資料夾列不出來(只有執行權限):規格沒寫例外處理,可能丟 `OSError`,極罕見,不列。
  - 修正關卡的提交樹缺資料夾:`load_platforms(tree)` 外面有 `try/except`,表有錯會走「擋下:樹裡的設定讀不懂」,有聲。

最嚴重等級:major;blocking 共 1 條(F1)。
