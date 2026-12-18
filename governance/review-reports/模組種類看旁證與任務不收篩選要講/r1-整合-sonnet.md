severity: major

審查範圍:逐節讀完整份 r1-snapshot.md,對照程式碼(`scripts/lumos`、`scripts/test_lumos.py`)、圖譜筆記與實驗專案。未建臨時目錄,不用刪。

## Findings

### i1
severity: major
blocking: 是——實作者照 spec 做完,三條路裡有一條(選擇點)看不到翻譯句,而 spec 宣稱三條都有。
- 位置:〈事後翻譯〉末句「三條會跑殺傷力的路(`guard kill`、`choice-kill`、`situation-rule`)都走這兩處,不用各自接」,以及〈為什麼〉要解的「失敗的說明只有基準不綠」。
- 問題:翻譯句只接在結果列的 `detail` 欄。choice-kill 判定時,基準不綠的原因取 `fail_excerpt or detail`,Gradle 失敗時 `fail_excerpt` 幾乎一定非空,所以翻譯句不會顯示。
- 佐證:
  - file: `scripts/lumos:98218`:`ex = next((rows[t].get("fail_excerpt") or rows[t].get("detail") or "" ...`;`scripts/lumos:99411` 由 `_choice_kill_reason(why, excerpt, trow)` 組出印出的原因。
  - 覆蓋量測路徑另有一條。file: `scripts/lumos:36743-36757` 的 `red_rerun` 把原因記成 `"基準不綠"`,既沒有摘錄也沒有 `detail`。choice-kill 預設開覆蓋,這條路更可能先碰到。
  - 只有人裁會同時印 `fail_excerpt` 與 `detail`(`scripts/lumos:95177-95183`)。
  - S5、S10 只驗結果列的 `detail`,不驗使用者實際看到的畫面,所以驗收抓不到。
- 建議:二選一。一是明寫翻譯句同時接進 choice-kill 的原因(例如 `_choice_kill_reason` 或 `fail_excerpt` 末尾)。二是把〈事後翻譯〉末句和 S10 改成「只有 guard kill 與人裁看得到」,並補一列對 choice-kill 畫面的驗收。

### i2
severity: major
blocking: 是——spec 自己宣稱的防誤擋手段沒有程式依據,實作者會照字面做出一行通用字。
- 位置:〈做法〉旁證第 4 點(固定一行)對比〈實務隱患〉第一條、旁證第 1 段「回字串(看到的第一種旁證)」。
- 問題:
  - 〈實務隱患〉說「擋下訊息多的那一行就是給這種情形看的(看得出是哪種東西害的)」。
  - 但第 4 點把那一行定成固定字,三種旁證和建置檔字樣全列出來,沒說這次是哪一種觸發。
  - `_gradle_blocked_tasks` 又明定「回傳不變」,仍然只回任務名清單。
  - 結果是 `_gradle_android_evidence` 回的「哪一種旁證」字串沒有任何消費者。S1 的預期值表還把它當重點逐列釘死。
- 佐證:file: `scripts/lumos:95629-95649`。目前回傳只有 `bad` 清單,沒有把觸發原因帶出去的通道。
- 建議:要嘛讓訊息點名實際看到的那一種(要改回傳形狀或加旁路,並補 S2、S3);要嘛把〈實務隱患〉那句和回字串的設計砍掉,改成回 bool。

### i3
severity: minor
blocking: 否——只是同步漏項,不會做出壞系統。
- 位置:〈同步清單〉。
- 問題:清單有三處寫得太輕或漏掉,有些句子做完必然變錯。
  - 〈人裁殺傷力在真實Android專案跑得起來_計劃〉〈用詞〉第 39 行 (b) 寫死「模組資料夾的 build.gradle(.kts) 剝完註解後 `_KT_BUILD_ANDROID` 認得」,spec 做完它必然過期。spec 寫「打開確認…不成立才改」,應直接列為要改。
  - `_gradle_blocked_tasks` 與 `_situation_rule_android_cmd_problem` 的 docstring 也寫著「自己的建置檔是 Android(只讀那一層)」。清單只列筆記和文件,沒列程式內說明。
  - 〈棧別提問表態閘〉第 102 行寫「Android 任務檢查讀那個模組資料夾的建置檔」,會過期,spec 有對應到。但整篇 Systems 筆記沒有一段在講「擋下的 test 任務」的規則(grep 為空),清單說的「補」其實是新寫。
- 佐證:file: `docs/lumos-toolchain-knowledge/Projects/人裁殺傷力在真實Android專案跑得起來_計劃.md:39`、`scripts/lumos:95630`、`docs/lumos-toolchain-knowledge/Systems/棧別提問表態閘.md:102`。
- 補充:README、README.en.md、skills/ 用清單的字樣搜過,沒有講「Android 的 test 任務不收 --tests」的地方,最後一項預期是空操作。`skills/lumos-project-notes/reference.md:541-544` 講 module_cmds 與 legacy-pay 的寫法,與本計劃的「模組另外指定資料夾時要寫進模組指令表」一致,不用改。

### i4
severity: minor
blocking: 否——是未來才會觸發的維護陷阱,這一批的實作不受影響。
- 位置:〈語料與筆記〉與〈同步清單〉第 5 項。
- 問題:這一批之後,已知答錯清單永遠剩 5 格:`jvmTest`、`testAndroidHostTest`、`:legacy-pay`、自家外掛別名、自家外掛 id。後者靠事後翻譯,不靠修判斷。語料計劃的條件卻假設清單會清空,第 95 行寫 `REVISIT:[when-status:Projects/Android多模組支援總路線_計劃=done][by:2027-06-30] 已知答錯清單應該已清空`,RETIRE-IF 也寫「清單清空」。總路線 done 之後的推送會被這條點名並預設擋下。
- 佐證:file: `docs/lumos-toolchain-knowledge/Projects/Android多模組版型語料與基線_計劃.md:27,95`。
- 建議:同步清單明列要改語料計劃的這兩行(改成「逐格寫明留著的理由」),不要只寫「確認不成立才改」。

### i5
severity: minor
blocking: 否——事實本身不影響實作。
- 位置:〈依據來源〉。
- 問題:
  - `https://developer.android.com/build#sourcesets`:實際讀頁面,只講 `src/main/` 與 `src/<buildType>/`、`src/<flavor>/`,沒有提到 `AndroidManifest.xml`、`res`、`androidTest`。「Android 官方:這三個是預設原始碼集位置」這一句,該頁並不直接支持。
  - 「工具既有做法:選擇點的 C# 跑法在同一欄用分號多接幾句原因 → [[Systems/guard-kill]]」:程式確實這樣做(file: `scripts/lumos:35096-35097`),但 guard-kill 筆記裡沒有寫。
  - 「事前檢查只在確定時擋」引的是人裁殺傷力計劃,該計劃沒有「判不出就不擋」這種寫法。
  - PRIOR-ART ③「IDE 與分析工具認模組種類是跑 Gradle 問專案模型」沒有出處,〈依據來源〉表也沒列。
- 其他核實結果:
  - nowinandroid 的 `lint/build.gradle.kts` 確實是 `java-library` 加 `kotlin("jvm")` 加 `libs.plugins.nowinandroid.android.lint`,PRIOR-ART ② 成立。
  - 它的別名第一段是 nowinandroid,不會被現有 `libs\.plugins\.android` 字樣誤認。
  - Gradle 與 Android 的 `--tests` 文件也確認存在。

### i6
severity: minor
blocking: 否——只是邊界沒寫清楚,實作者能自行補。
- 位置:〈事後翻譯〉。
- 問題:
  - 任務名要怎麼從 `Problem configuring task <任務> from command line.` 擷取,沒定字元集。S4 要求 200 字與控制字元兩列,卻沒說是 `\S+` 還是 `.+`。
  - 翻譯句說「Android 的 test 與跨平台的彙總測試任務都不收」。同樣訊息也會出現在任何不收 `--tests` 的任務(如 `assemble`、裝置測試 `connected…`),建議改用 `test<Variant>UnitTest` 對裝置測試是錯的。
  - 跨平台部分沒有實跑佐證,實驗專案也沒有跨平台模組。
- 另:說明欄長度。人裁會把 `detail` 截 300 字(file: `scripts/lumos:95182`),翻譯句約 150 到 200 字,目前放得下。spec 沒寫這個上限,將來句子加長會被截。

### i7
severity: minor
blocking: 否——使用者明裁的範圍內已有理由,只是缺逃生口與去向。
- 位置:〈實務隱患〉第一條、旁證第 4 點「純 JVM 模組被誤判時回報」。
- 問題:
  - 「回報」沒說回報給誰、走什麼管道。
  - 誤擋時沒有放行開關。事前檢查同樣擋選擇點推送閘(file: `scripts/lumos:102350`)。純 JVM 模組若剛好有 `src/main/res`,又寫 `:mod:test --tests`,會被擋下,只能改指令,而改不出能用的寫法。
  - 機率低,且有 REVISIT:2027-03-31。但「沒有開關」與「純 JVM 的 test 本來收 `--tests`」放在一起是死路。
  - 建議至少寫出替代指令(例如該模組的實際任務名)或放行方式。

## 其他檢查結果(已讀,無 finding)

- **對原話的四個差別**:理由站得住,沒有悄悄縮掉使用者要的東西。
  - 「判不出時印出」改成失敗時才講,理由合理(純 JVM 與 Android 建置檔同樣只有自家外掛名)。
  - 跨平台旁證與共用函式不做,屬收窄,已明寫。
  - 唯一補充:原話「不預設成任何一種」,`_gradle_module_android` 回 bool 等於預設成非 Android,但已被「只問有沒有 Android 證據」那條涵蓋。
- **跨批對照**:
  - 第五批、根因三的後兩處、根因四、待裁決第一題(合併快篩、覆蓋、合批編譯對跨平台任務名不做)都有對應,沒有被安靜漏掉。
  - 「模組候選那行不改」成立,該行已寫「模組用 projectDir 改過目錄時照實際填」。
  - 與總路線的 `commonTest` 項目對應清楚。
- **交叉引用**:〈旁證〉第 N 點、〈事後翻譯〉第二點、〈合併那一行〉第二點、〈現況〉第一點、〈語料與筆記〉等引用都對得上標題。
  - 既有測試 `t_situation_rule_android_run_cmd_check`、`t_csharp_lab_fixes2_merge_msg` 存在。
  - 新測試名 `t_gradle_android_evidence`、`t_gradle_tests_opt_hint`、`t_kill_merge_gradle_note` 尚未建立,屬預期。
  - 既有的 `_SRCSET_DEVICE_NAME_RE` 在 `scripts/lumos:95570`,位置在 `_gradle_blocked_tasks` 之前,可直接用。
  - 既有事前檢查測試沒有含 `AndroidManifest` 或 `src/main/res` 的夾具,S7 保持應不衝突。
- **lands_in**:
  - 〈gradle模組認法〉的 responsibility 寫「不負責拿模組去擋什麼」。新增的 `_gradle_android_evidence` 只做辨認,放這裡合;`_gradle_blocked_tasks` 的擋人邏輯另屬。
  - `_gradle_tests_opt_hint`、合併補充句放〈guard-kill〉合。
  - 〈棧別提問表態閘〉的 responsibility 沒涵蓋 Android 事前檢查,第 102 行放的是人裁事前檢查的說明,可補,但見 i3。
- **固定席節點(guard-kill)**:兩條 `★INVARIANT★`(rc 優先序、`--json` 純度)都不影響。
  - 只多接 `detail` 文字,判定與離開碼不變。
  - 合併那一行走 stderr,stdout 的 JSON 行不變。
  - `startswith(_MODULE_CMDS_TAG)` 一類的讀者,翻譯句接在原句後面,不破壞前綴。
- **`detail` 欄讀者**:程式內沒有字串比對或欄寬截斷會把它截壞。僅人裁截 300 字(見 i6),測試用 `in` 比對。技能手冊與 README 沒有把這欄格式寫死。
- **實務隱患逐類**:
  - 回滾:整個提交 revert 即可,不動帳或格式,答案成立。
  - 升版後使用者看到的差別:spec 列了三項。再補一項,choice-kill 路徑看不到翻譯(i1)。
  - 效能:每次事前檢查只多列一次 `src`,量級可忽略,spec 已寫。
  - 資安:只看檔在不在與名字,跟著符號連結看但不讀內容,無新增風險。
  - 金流、對外、不可逆:已排除,同意。
  - 併發:無,單人依序執行。
  - 相容:僅限 `src/main/AndroidManifest.xml`、`res`、`androidTest*` 三種,KMP 的 `androidMain` 清單不認,spec 已把跨平台排除在外。

最嚴重 severity 是 major,blocking 共 2 條(i1、i2)。
