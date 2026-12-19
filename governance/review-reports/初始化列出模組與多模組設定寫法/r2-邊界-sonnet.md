severity: major

我造了假專案,用既有函式加上照計劃字面寫的 `_gradle_layout_fs` 原型實跑邊界輸入。

先說沒問題的部分。預期值表 S1 的各列拿原型實跑,全部對得上,涵蓋:
- 符號連結(迴圈、指向不存在的檔、指到一般檔)
- 層數正好 6 層與 7 層
- 沒有讀取權限的資料夾(略過,不丟例外)
- `root` 不存在或是一般檔(回空結果)
- 建置根巢狀
- 實驗專案(四個模組都對,`build-logic` 底下的不列進來)

在 `_module_cmds_key_issue` 這一關,`we*ird`、`a:b`、控制字元、前後有空白的名字都被濾掉,模組數 200 與 201 的邊界也對。我的檔案系統(APFS)建不出不能編成 UTF-8 的資料夾名,這一項沒法實測。用字串代替時,`_e2e_relpath_err` 會擋下含代理字元的名字,`_kill_esc` 也能跳脫它。

量時間的結果如下。
- 4 萬個資料夾的樹走一次約 1.9 秒。
- 單層 5 萬個資料夾約 2.3 秒。
- `_module_cmds_key_issue` 對同一層有 5 萬個兄弟資料夾的 200 個模組逐一問,共約 5.6 秒。這個情形很極端,我只當參考,不算發現。

### b1 設定檔是壞 JSON 或 test_profile 打錯時,健檢印「不適用」,等於替沒讀到的設定報平安
severity: major
blocking: 是
引句:「設定讀不了的時候分不出專案有沒有 Kotlin、Java 平台,所以這一行不分技術棧都印(印綠勾或「不適用」都等於替一份沒讀到的設定報平安)。」
問題:計劃只接 `load_platforms` 丟的 `ValueError` 與 `TypeError`。但最常見的「設定讀不了」根本不會丟例外。
- 壞 JSON 時,`load_platforms` 只在 stderr 印一行,然後退回 `csharp-xunit` 的單平台預設。
- `test_profile` 打錯(例如 `"kotlin"`)時,同樣退回 csharp 預設。
- 兩種情形下,字面實作的 `_doctor_android_setup_lines` 都會回 `None`,印「不適用(沒有宣告 Kotlin、Java 的測試平台)」。
- 設定檔明明宣告了 Kotlin,這句話是錯的,也正是計劃自己要防的那種報平安。
- 頂層是 JSON 陣列(`[]`)時 `load_platforms` 丟 `AttributeError`。這個會被外層的「跑到一半出錯」接住,影響較小。

既有程式也講過這件事:`_platform_decl_cfg` 的說明就寫「load_platforms 沒設定、打錯 profile 名時會退回 csharp-xunit 預設,所以『有沒有宣告』不能看它的回傳」。預期值表 S5 沒有壞 JSON 或 profile 打錯的列。
證據:我用 `python3.14 -B` 載入 `scripts/lumos` 實跑 `load_platforms`。
- 壞 JSON 回 `{'multiplatform': False, 'default_platform': 'csharp-xunit', ...}`,stderr 印「.lumos/config.json 解析失敗,用 csharp-xunit 預設」。
- `test_profile: ["kotlin-junit"]` 丟 `TypeError`(unhashable)。
- `scripts/lumos` 的 `_platform_decl_cfg`(約第 7010 行)與 `_platform_declares` 是判「有沒有宣告」的既有做法。
建議:「有沒有 Kotlin、Java 平台」的判斷改用 `_platform_declares` 或 `_platform_decl_cfg` 的讀法。該檔存在而 `_platform_decl_cfg` 回 `None` 時,印「設定讀不了或平台/profile 名不合法,這段沒查」,不回 `None`。預期值表補壞 JSON 與 `test_profile` 打錯各一列。

### b2 b 行建議的「往下找到的 Gradle 專案」路徑相對平台根,卻叫人填進相對 repo 根的 root
severity: major
blocking: 是
引句:「`_gradle_layout_fs(平台根)` 的 `tops` 去掉空字串(平台根自己;它自己有設定檔、只是少了 `gradlew` 時 `tops` 就是它,那不是往下找到的)之後不空時接「;往下找到的 Gradle 專案:<最多三個>」」
問題:
- 輸入:多平台寫法,`platforms.kotlin.root` 是 `apps`。`apps` 底下沒有 `gradlew`,`apps/android/settings.gradle` 存在。
- 實際:`_gradle_layout_fs("apps")` 回的 `tops` 是 `["android"]`,訊息寫「往下找到的 Gradle 專案:android;把 platforms.kotlin.root 指過去」。
- 結果:人照做填 `root: "android"`,指到 repo 根下一個不存在的資料夾(`load_platforms` 只印「root 不存在」),正確的是 `apps/android`。
- S5 只測了 `root` 是 `.` 的情形,看不出來。
- 同一份計劃的骨架段,C 方向的路徑都是相對各自的基準,這裡把兩個基準混在一起了。
證據:`load_platforms` 的 `root = (repo_root / root_str).resolve()` 相對 repo 根。我的原型 `layout(base/"apps")` 回的路徑相對傳入的資料夾,`r4` 那列(`android/…`)實測可以看到這個形狀。
建議:候選前面接上平台根的相對路徑(平台根是 `.` 就不接),再給人填。預期值表補一列 `root` 非 `.` 的 b。

### b3 S5「印出的行不超過 `_DOCTOR_LINE_MAX`」跟計劃指定的 `_esc_clean` 互相矛盾
severity: minor
blocking: 否
引句:「印出的那一行長度不超過 `_DOCTOR_LINE_MAX`」
問題:計劃要求用 `_esc_clean` 搭配 `_DOCTOR_LINE_MAX`。`_esc_clean` 超長時回 `out[:limit] + "…"`,長度是 limit 加 1。照字面寫「長度不超過」的測試會紅,實作者得自己猜要改測試還是改函式。
證據:`_esc_clean('x'*400, L._DOCTOR_LINE_MAX)` 回的長度是 301,而 `_DOCTOR_LINE_MAX` 是 300。
建議:預期值寫成「長度不超過 `_DOCTOR_LINE_MAX` 加 1(含省略號)」,或測試改成確認結尾是 `…` 且總長可預期。

### b4 `./gradlew` 後面沒東西,或接 tab 時,b 的判定沒定義
severity: minor
blocking: 否
引句:「以 `./gradlew` 接一個空白字元開頭」
問題:`run_cmd` 剛好是 `./gradlew`(後面沒有東西)時,字面規則判不成立,不報 b,但那個指令在沒有 `gradlew` 的平台根一樣跑不起來。「空白字元」是只認半形空格,還是 `str.isspace()`(含 tab),計劃沒講。接 tab 的指令會因實作不同而判不同。
證據:對照預期值表 S5 的 b 各列,都沒有這兩種輸入。
建議:明寫成「去掉前面空白後等於 `./gradlew`,或以 `./gradlew` 加任一空白字元(`isspace()`)開頭」,表裡補兩列。

總結:共 4 條,blocking 2 條。
