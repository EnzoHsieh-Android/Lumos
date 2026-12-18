severity: minor

整份讀完,沒有會擋住實作的發現。幾個核心假設都對得上現況:
- `_gradle_blocked_tasks` 只有一個呼叫端(`_situation_rule_android_cmd_problem`)。
- 基準不綠的結果列只在兩處組出來。
- `_kill_run` 回傳全文,所以翻譯句找得到那兩行。
- 選擇點讀的原因欄上限 300 字(`_CHOICE_REASON_MAX`),夠放翻譯句。
- 統計用 `split(":")[0]`,不受影響。
- 既有測試(`t_situation_rule_android_run_cmd_check` 與其 segments 測試、`t_csharp_lab_fixes2_merge_msg`、`t_choice_kill_merge_off_reasons`、`_MCN_EXPECT_*` 黃金比對)的字面比對都不會因新增字而紅。

網址我抓得到的兩個都支持 spec 的宣稱:
- nowinandroid 的 `lint/build.gradle.kts` 確實是 `java-library`、`kotlin("jvm")` 加 `nowinandroid.android.lint`。
- Gradle `ConsoleOutput` 文件確實寫「沒接主控台時用 ANSI 控制字元編碼」。

其餘網址抓不到的我沒查,不作主張。

S10 引用的專案與筆記都在:
- `feature/checkout/impl` 的 `build.gradle.kts` 只有 `id("lab.android.library")`,沒有清單檔也沒有 `res`。
- `shippingWaivedWhenSubtotalReachesThreshold` 在 `CheckoutCalculatorTest.kt` 裡。
- `Verification/選擇點與人裁依模組換指令實驗專案實跑` 有 D 項。
- 主線提交 `7b0bb0231` 存在。

**i1**
severity: minor
blocking: 否:筆記會留下兩句過時的話、多一條重複的 WHY,不影響程式行為,S11 逐項核對時也看得到。
spec 段落:〈同步清單〉第二項(棧別提問表態閘)。
引句:「另新寫一條 WHY 講擋下的 test 任務怎麼判(這篇現在沒有一段講這條規則)與原因句會點名依據」
問題:「這篇現在沒有一段講這條規則」不實。
- file: `docs/lumos-toolchain-knowledge/Systems/棧別提問表態閘.md:87` 的情境題人裁 WHY ③ 已講這條規則(Android 專案的頂層 test、Android 模組的 `:模組:test`),綁了 `[test:t_situation_rule_android_run_cmd_check]`。它的 `[代價:…所以 :模組:test 只看那個模組自己的建置檔]` 加旁證後就過時了。
- file: `docs/lumos-toolchain-knowledge/Systems/棧別提問表態閘.md:102` 的摘要 WHY 寫「Android 任務檢查讀那個模組資料夾的建置檔」。
- file: `docs/lumos-toolchain-knowledge/Systems/棧別提問表態閘.md:241` 的正文粗體段也寫同一句。
spec 只說「那一句」補旁證,照做的人會多寫一條重複的 WHY,並留下第 87 行的代價句與兩處「讀建置檔」的舊寫法。

**i2**
severity: minor
blocking: 否:只影響訊息裡報的依據,不影響擋與不擋。
spec 段落:〈旁證〉第 3、4 點(`why` 字典)。
引句:「`why` 有給時記 `why[任務] = 依據`」
問題:字典以任務名為鍵,沒講是每個 Gradle 段一本還是整條指令共用一本。
- file: `scripts/lumos:95807-95809`:`_situation_rule_android_cmd_problem` 逐段呼叫 `_gradle_blocked_tasks`,結果用 `if t not in bad` 去重。
- 兩段含同名任務、擋下的依據不同時(例:一段靠建置檔字樣,另一段用 `-p` 靠旁證),共用字典會被後一段覆蓋,訊息報的依據與實際先擋下的那一段對不上。
spec 要寫明每段各用一本字典,或同名只記第一次。

**i3**
severity: minor
blocking: 否:只漏同步說明文件,S11 是手驗。
spec 段落:〈同步清單〉最後兩項(skills 搜尋、guard-kill)。
引句:「用「不收 --tests」「Android 的 test 任務」「指令形狀不支援」三個詞各搜一次」
問題:這三個詞在 README 與 skills 底下全是 0 筆(我實搜過),照 spec 的方法會得到「搜不到」。講擋法的 skills 句子用的是別的詞。
- file: `skills/lumos-project-notes/commands/06-代碼審與推送.md:21` 寫「頂層 `test` 或 `YOUR_MODULE` 佔位會在跑之前被擋」。
- file: `skills/lumos-code-loop/SKILL.md:56` 寫「Android 的 run_cmd 要是 `:<模組>:test<Variant>UnitTest` 變體任務」。
這兩句本來就漏講 `<模組>:test`,加旁證後更不完整。
另外,file: `docs/lumos-toolchain-knowledge/Systems/guard-kill.md:108` 的既有 WHY 寫「(只有這一種原因、只有 C# 平台)」,綁 `[test:t_csharp_lab_fixes2_merge_msg]`。範圍 3 之後「只有 C# 平台」不再成立,spec 只說「加補充句」,沒列要改這句既有的話。

**i4**
severity: minor
blocking: 否:只是提示字不夠完整。
spec 段落:〈合併那一行〉第 1 點。
引句:「合併快篩只認一個帶模組路徑的任務 test 或 test<變體>UnitTest、用 --tests 帶 {method} 的寫法」
問題:補充句沒講全 `_choice_merge_shape` 的條件。
- file: `scripts/lumos:35420-35435`:除了任務名,還要求恰好一個 `{method}`、恰好一個 Gradle 段、含 `{method}` 那一段引號成對。
- 例如 `./gradlew --stop && ./gradlew :a:testDebugUnitTest --tests '*{method}'`(兩個 Gradle 段)任務名完全合格,卻會印這句,讀的人看不出該改什麼。
- spec 的 S6 預期值表也沒涵蓋這類。

**逐節核對**

- 〈名詞〉、〈為什麼〉、〈需求原話〉、〈現況〉:已讀,無 finding(其中 `_KT_BUILD_ANDROID` 的描述與 file: `scripts/lumos:49344` 的正規式相符)。
- 〈範圍〉、〈不做〉:已讀,無 finding。
- 〈做法〉旁證:S1 預期值表各列對照 `_SRCSET_DEVICE_NAME_RE`(file: `scripts/lumos:95577`)驗過。`androidInstrumentedTest` 排序在 `androidTestDemo` 前面、`androidUnitTest` 與 `androidtest` 回 None 都正確。
- 〈做法〉事後翻譯:`_ANSI_RE`(file: `scripts/lumos:91224`)只認 `\x1b[…m`,spec 已自承其他控制序列退回現狀。翻譯句最長 193 字,在 200 字內。
- 〈語料與筆記〉:已讀,無 finding。
- 〈同步清單〉:Android 多模組支援總路線、人裁殺傷力那篇的〈用詞〉、版型語料那篇的 RETIRE-IF 與 REVISIT,原文都存在。其餘問題見 i1、i3。
- 〈驗收條款〉、〈預期值表〉、〈依據來源〉、〈回退〉:已讀,無 finding。〈回退〉與〈做法〉對得上。
- 〈實務隱患〉風險類逐類:
  - 併發:無,只讀檔系統與印字。
  - 效能:`src` 列一次,數量小,且一次驗證只問一次。
  - 資源釋放:無,不開檔案或程序。
  - 回滾:整個提交 revert,不改帳格式。
  - 對外字面合約:基準不綠的說明欄與失敗摘錄只多字。`detail` 沒有被機器解析(file: `scripts/lumos` 搜尋 `baseline 非綠` 只有產生端),選擇點統計只看冒號前那段。
- 固定席節點 `guard-kill` 的兩條 INVARIANT:
  - rc 優先序(`t_guard_kill_rc_precedence`):判定與離開碼不變,不影響。
  - `--json` 純度(`t_guard_kill_json_purity`):翻譯句只進結果欄位,無換行,不經標準輸出另印,不影響。
- 固定席節點 `gradle模組認法` 與 `棧別提問表態閘`:無 INVARIANT 被破壞。

我沒有建立臨時目錄,沒有東西需要刪。最嚴重是 minor,blocking 共 0 條。
