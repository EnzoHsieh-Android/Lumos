severity: minor

整份讀完,沒有 blocking 級的洞。我實跑了實驗專案複本(Gradle 8.13,`--offline`)、用 `importlib` 載入 `scripts/lumos` 跑原型、逐項核對 spec 引用的函式與常數,以下是殘留的 minor。

**已讀、無 finding 的段落**
- 〈名詞〉、〈為什麼〉、〈需求原話〉、〈現況〉、〈範圍〉、〈不做〉、〈驗收條款〉、〈回退〉、〈審計修正紀錄〉已讀,無 finding。
- 引用的函式、常數都存在,行為與 spec 描述一致。
- 〈實務隱患〉的併發、資源釋放、回滾逐類答了;唯一的 I/O 風險是列 `src`,見 b3。
- `_srcset_name_kind` 對 S1 各列名字的分類(`androidTest`、`androidTestDemo`、`androidInstrumentedTest`、`androidUnitTest`、小寫 `androidtest` 等)我實跑確認,和預期值表一致。
- 色碼夾行:我用 `--console=rich` 實跑,後一行長相是 `^[[33m> ^[[39mUnknown…`,`_ANSI_RE` 剝得掉,S4 的描述屬實。
- 兩行相鄰、`-q` 下訊息仍會印,實測屬實。

**b1**
severity: minor
blocking: 否 此條只讓錯誤訊息重複,不會讓實作者做錯決定或做出壞系統。
- spec 段落:〈旁證〉第 4 點、S3、〈驗收條款〉。
- 引句:「每個擋下的任務的原因句在原本的字後面接依據」
- 問題:同一個任務在指令裡出現兩次(`./gradlew :app:test :app:test --tests '*{method}'`)時,spec 沒寫處置。
  - `_gradle_blocked_tasks` 會回 `[':app:test', ':app:test']`,原因句因此印兩遍。
  - 新增的依據括號會跟著重複兩次,整段變長。
  - `why` 用任務名當鍵,不會壞,只是訊息冗長。
- 佐證:file: `scripts/lumos:95639-95643` 的迴圈對每個重複的任務各 append 一次;file: `scripts/lumos:95808` 的 `if t not in bad` 只過濾跨段重複,過濾不到同一段內的重複。
  - 我實跑 `_situation_rule_android_cmd_problem`,輸出「任務 :app:test 是 Android 的 test 任務…;任務 :app:test 是 Android 的 test 任務…」。
- 這是改動前就有的行為,不是這份 spec 造成的;只是 spec 剛好要在每句後面加長括號。

**b2**
severity: minor
blocking: 否 只是補充句的說明不完整,判定與合併行為不變。
- spec 段落:〈合併那一行〉。
- 引句:「合併快篩只認一個帶模組路徑的任務 test 或 test<變體>UnitTest、用 --tests 帶 {method} 的寫法」
- 問題:`_choice_merge_shape` 回 None 的原因不只任務名。
  - Gradle 段數不是恰好 1 個。
  - `{method}` 不是恰好 1 個。
  - 含 `{method}` 那一段緊接 `&;|<>`。
  - 引號不成對。
- 具體輸入:`./gradlew :app:testDebugUnitTest --tests '*{method}' && ./gradlew :lib:testDebugUnitTest --tests '*{method}'`。
  - 兩個 Gradle 段,任務名都合格,卻被判指令形狀不支援。
  - 補充句只談任務名、舉的例子是 `jvmTest`,會把使用者導去改任務名,改了仍不合併。
- 佐證:file: `scripts/lumos:35418-35455`。
- S6 的四列都沒測這類輸入。
- 補充句不誤導的做法:補上「只認一個 Gradle 段」之類的條件,或把例子限縮成「任務名不認得時」。

**b3**
severity: minor
blocking: 否 spec 文字已寫 OSError → None,缺的只是驗收列。
- spec 段落:〈旁證〉第 1 點末段、S1 預期值表。
- 引句:「`mdir` 是 None、不存在、不是資料夾、讀不了(`OSError`)→ None」
- 問題:預期值表只有「不存在」「給的是一般檔」「給 None」三種輸入,沒有 `src` 讀不了(`chmod 000`)、`src` 是一般檔(而 `mdir` 是資料夾)、`mdir` 是斷掉的符號連結。
  - 實作者若只接 `FileNotFoundError`,`src` 讀不了或不是資料夾時,`os.scandir` 會直接拋出,事前檢查崩潰,`choice-kill` 在推送前那條路上跟著崩。
  - 「給的是一般檔」那列若實作先判 `is_dir()`,根本走不到 `scandir` 的例外分支。
- 佐證:我實跑 Python 3.14,三種輸入各丟 `FileNotFoundError`、`NotADirectoryError`、`PermissionError`。
  - 同一個 `chmod 000` 的 `src`,`Path.is_dir()`、`is_file()` 回 False 不拋,只有列 `src` 會拋。
  - 所以 a、b 兩種旁證安全,風險只在 c 種的列表。
- 補一列各回 None 的輸入。`chmod 000` 在以 root 跑的 CI 不生效,要註明。

**b4**
severity: minor
blocking: 否 不影響結果,只有前提不成立。
- spec 段落:〈事後翻譯〉第 1 點、S4 第二列。
- 引句:「行尾的 `\r` 去掉」
- 問題:這條路徑上輸出已經過 Python 的 universal newlines,`\r` 及 `\r\n` 在 `_kill_run` 讀回時全變成 `\n`。
  - 所以「Gradle 輸出只有 `\r` 換行」在實際路徑上不會到達函式。
  - S4 的 `\r\n` 那列只是在測函式對裸輸入的容錯,不是真實路徑的防護。
  - 函式不會因此錯,但 spec 〈隱患〉沒說明這點,日後有人會誤以為這列守著真實情境。
- 佐證:file: `scripts/lumos:34261-34325`。`_kill_run` 用 `tempfile.TemporaryFile(mode="w+", encoding="utf-8")` 且未設 `newline`,讀回時會轉換。

**b5**
severity: minor
blocking: 否 spec 已承認這個限制且退回現狀。
- spec 段落:〈實務隱患〉第 4 點、〈事後翻譯〉第 1 點。
- 引句:「終端色碼只剝顏色那一種(`_ANSI_RE` 認的);主控台模式輸出的其他控制序列(游標移動)夾在那兩行裡時認不到」
- 問題:repo 裡已有涵蓋所有 CSI 序列的 `_SS_ANSI_RE`(`\x1b\[[0-9;?]*[ -/]*[@-~]`),可以不留這個限制。
  - 我實跑的 rich 輸出裡確實出現 `^[[0K`、`^[[1B`、`^[[2K`,只是 8.13 的這兩行本身是乾淨的,沒有實際壞例,所以只列 minor。⚠ 其他 Gradle 版本是否會把游標碼放進這兩行,我沒驗。
- 佐證:file: `scripts/lumos:66170` 的 `_SS_ANSI_RE`;file: `scripts/lumos:91224` 的 `_ANSI_RE`。

**b6**
severity: minor
blocking: 否 影響的是手驗能否照做,不是設計。
- spec 段落:S10 預期值表第 1、3 列(準備與問事前檢查)。
- 引句:「一小段 Python 載入改之後的工具,用工具自己讀設定的函式讀複本的設定,叫 `_situation_rule_android_cmd_problem`(指令寫進實作紀錄)」
- 問題:
  - 沒寫要用哪支函式讀設定,也沒寫怎麼載入沒有 `.py` 副檔名的 `scripts/lumos`。我用 `SourceFileLoader` 載入才跑得通。
  - 沒寫前置環境。複本是從 git clone 來的,`local.properties` 被 `.gitignore` 排除,隔離工作樹裡也沒有,要靠環境變數 `ANDROID_HOME`。
    - 我實測:`local.properties` 搬走、`ANDROID_HOME` 有設時,Gradle 照樣走到 `Unknown command-line option '--tests'`。
    - 兩者都沒有時,`:app` 設定階段會先因 SDK 路徑失敗,翻譯句不會出現,S10 第 2、6、7 列會得到不同的錯誤輸出。⚠ 這個分支我沒實跑。
  - 第 1 列要「寫一篇合約筆記、登記殺傷力配方」,只指向 Verification D 項,而那份紀錄的環境是模組指令表,不是單一 `kotlin-junit` 平台。

**b7**
severity: minor
blocking: 否 超出這份 spec 宣稱的範圍,是平行路徑的觀察。
- spec 段落:〈範圍〉2、〈事後翻譯〉第 4 點。
- 引句:「三條路讀的欄不一樣。`lumos guard kill` 印說明欄;情境題人裁先印失敗摘錄(前幾行)再印說明欄」
- 問題:同一條 `<模組>:test --tests` 指令也會被合約測試閘與規格閘執行,翻譯只接在殺傷力三條路。
  - `kotlin-junit` 不在 `_RAN_EVIDENCE` 的鍵裡,`_run_no_result` 對它回 False,所以規格閘、合約測試閘把 `Unknown command-line option '--tests'` 當成一般的紅。
  - 翻譯與事前擋都沒有碰到這兩條路。
- 佐證:file: `scripts/lumos:91290-91298`(`_run_no_result` 在 kotlin 回 False);file: `scripts/lumos:91068`(`_ENV_MISSING_EVIDENCE` 的 kotlin 只認裝置缺失樣式)。
  - 這條路徑我只讀碼,沒實跑 ⚠。若要處理,是另一份計劃的事。

**固定席節點判斷**
- `Systems/guard-kill` 的 `t_guard_kill_rc_precedence`:不影響。翻譯只改 `detail` 與 `fail_excerpt` 兩個自由文字欄,判定與 rc 的計算沒動,abort 仍回 rc 2。
- `Systems/guard-kill` 的 `t_guard_kill_json_purity`:不影響。`--json` 在 abort 時仍印出完整 `results`(file: `scripts/lumos:35255`),只是欄位字串變長,仍是一行。
- 該節點 line 108 的 WHY 寫「只有這一種原因、只有 C# 平台」,這份 spec 讓它變得不完整。〈同步清單〉有列 guard-kill,實作時要把那句一起改。
- `Systems/gradle模組認法`:其 responsibility 寫「不負責拿模組…去擋什麼」。spec 只加「認有沒有旁證」,擋仍在 `_gradle_blocked_tasks` 與棧別提問表態閘,不衝突。
- `Systems/棧別提問表態閘`:原因句前半逐字不變(S3 第 3 列),不影響既有的 `t_situation_rule_android_run_cmd_check`。

最嚴重 severity 是 minor,blocking 共 0 條;我的臨時目錄 `/tmp/lumos-seat-work/模組種類看旁證與任務不收篩選要講/邊界-sonnet` 已刪(Gradle 常駐程序已用 `./gradlew --stop` 收掉)。
