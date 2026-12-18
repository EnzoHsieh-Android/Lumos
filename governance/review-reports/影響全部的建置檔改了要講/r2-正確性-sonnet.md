severity: major

第二輪讀完整份 spec。我把預期值表 S2、S3、S7 照〈推送前判定〉九步逐列推過一遍,也用程式現況對過,表上的答案跟步驟字面算出來的一致。只有一處會讓守衛漏洞出現,另有三處精度問題。

## 已逐項核過、無 finding 的部分

- **S2 各列**
  - 只有設定檔的 `android/`:算全域建置檔,擋,`uncovered_build_files` 點名那支檔。
  - `android` 列在 `non_app_dirs`:不免除 `android/gradle.properties`,擋。
  - 刪 `android/gradle.properties`:不算全域建置檔,回到既有模組規則,擋 `["android"]`。
  - 1200 資料夾那列:候選超過 `GRADLE_SPEC_MAX`,改列整棵樹,答案是 1201 支。
  - 第 66 層那列:超過層數上限,不判,不出聲。
- **S3 各列**
  - `build-logic` 兩列、`server` 兩列、`tools/gen` 那列。
  - `buildSrc/buildSrc`、`tools/buildSrc`、小寫 `buildsrc`、名叫 `buildSrc` 的檔。
  - 全刪 `buildSrc`、`android/buildSrc`(`android` 列在 `non_app_dirs` 也一樣擋)。
  - 這些列的答案都跟表一致。
- **全域建置檔第四個條件**:「模組是空的、等於 R、或是 R 的上層資料夾」跟〈名詞〉「R 與檔之間沒有別的模組資料夾」等價。
  - R 是只有設定檔的帶 App 建置根、外面包著有建置檔的資料夾:檔算全域,對。
  - 檔在 R 底下的模組裡:不會被誤收,對。
- **第 5 步併集合是否放寬守衛**:我拿 `_e2e_uncovered_modules` 的免除式 `d in non and (m == d or _e2e_under(d, m))` 推過。
  - 集合變大後,模組只會變得更近。
  - 免除所需的 `non_app_dirs` 項只會更深,是原條件的子集。
  - 所以沒有任何輸入從擋變成不擋(z1 那條不屬於此類,它走的是「帶不帶 App」的判斷)。
- **第 7 步扣掉全域建置檔**:扣掉的檔不是被點名擋下,就是被逐檔明列免除。逐檔免除是原本模組免除的子集,所以沒有兩邊都不擋但該擋的檔。
- **`gate_code` 與 `gate_classes` 三種組合**:只有模組、只有建置檔、兩類都有,答案都對。
  - 〈擋下訊息〉三點跟 S4 四列對得上。
  - `_cl_say_e2e_block` 與 `_cl_say_e2e_next` 現有的 `elif` 互斥串,spec 已寫明要改成兩類可同時印。
- **S6 逐列重推**:`_MMG_TREE` 沒有任何設定檔、沒有 `buildSrc`,所以建置根只有 git 根。
  - 「兩個鍵都包住時 app_dirs 贏」那列:`android/gradle.properties` 的最近建置根是 git 根,模組是 `android`,不算全域建置檔,走模組免除,結果不變。
  - 其餘各列也沒變。
- **內部交叉引用**:〈〉節名都存在,`[[…]]` 連結的檔都存在。〈實作紀錄〉節尚未寫,spec 已聲明實作完才寫。

## Findings

### z1 `app_dirs` 只列建置根底下一支檔,會讓沒有建置檔的建置根整個變成放行

- **位置**:〈名詞〉帶 App 的建置根、〈推送前判定〉第 4、5 步、S3(buildSrc 沒有建置檔那兩列)
- **問題**:「帶 App」的判法含「`app_dirs` 有一項在它底下」,所以只列一支檔就夠。
  - 擋下訊息對模組那一擋寫「把資料夾或檔加進 app_dirs」,例句又會點名第一支命中的檔。使用者很可能照做,把那支檔列進去。
  - 這時 `buildSrc`(沒有建置檔)變成帶 App 的建置根,第 5 步不再把它併進模組資料夾。
  - `buildSrc/src/main/kotlin/Dep.kt` 不在 `app_dirs` 裡、不是建置類檔名、模組是空的,所以模組那一擋與全域建置檔那一擋都不出聲。指紋範圍也沒包它,判定結果是 not-required。
  - 修補前被擋的 `buildSrc` 建置邏輯,修補後反而放行。這正是〈為什麼〉第二個相鄰的洞要解的情境。
- **具體輸入**:`app_dirs: ["app", "buildSrc/conventions.gradle.kts"]`,`buildSrc` 沒有建置檔。改 `buildSrc/src/main/kotlin/Dep.kt`。
  - 〈預期值表〉S3 第一列在 `app_dirs` 只有 `app` 時擋。
  - 照字面算,加了那一項之後同一個改動不擋。
  - 沒有建置檔的 `build-logic`、`tools/gen` 同樣如此。
- **佐證**
  - 引句:「有任何一項等於它、在它底下、或包住它的建置根」
  - 引句:「建置根自己也可能是一個放著 App 程式的專案,分不出來就維持原本的做法」
  - file: `scripts/lumos:59563` `_e2e_uncovered_modules` 只靠 `_gradle_module_of(build_dirs, f)` 取模組,建置根不在集合裡就回 `None` 直接略過。
  - file: `scripts/lumos:95451` `_gradle_module_of` 只認有建置檔的資料夾。
- **建議**:判「帶 App」時,「在它底下」的項只在那個建置根自己是模組(有建置檔)時才算。或改成只有等於或包住才算,不算「在它底下」。
severity: major
- blocking: 是。照字面實作會做出放行本該擋的 buildSrc 改動的守衛,不改的話做出的是漏洞。

### z2 後端建置根裡包著一個列了 `app_dirs` 的客戶端建置根時,「一行資料夾免除」不成立

- **位置**:〈回退〉「獨立的 Gradle 專案(後端、工具)照舊一行資料夾就能免除」、〈名詞〉帶 App 的建置根
- **問題**:帶 App 的判定向上傳遞。`app_dirs` 項在外層建置根底下,外層也算帶 App。
- **具體輸入**
  - `platform/` 有設定檔和建置檔,是後端。
  - `platform/clients/android/` 有設定檔。
  - `app_dirs` 為 `["platform/clients/android/app"]`,`non_app_dirs` 為 `["platform"]`。
  - 改 `platform/gradle.properties`:`platform` 帶 App,模組等於 R,算全域建置檔。資料夾項不免除,擋,必須逐檔列。
  - 這跟「一行資料夾就能免除」不符。
- **佐證**:引句:「獨立的 Gradle 專案(後端、工具)照舊一行資料夾就能免除」
- **影響**:只是多擋,有出口(逐檔列),沒有漏。
severity: minor
- blocking: 否。誤擋有出口,不會做出壞系統。

### z3 既有測試的 `_gradle_build_dirs_at` 替身改不到新的提交樹查詢

- **位置**:〈推送前判定〉第 1 步「取代原本那一次」、S6 `[keeps]` 綁 `t_e2e_gate_uncovered_module`
- **問題**:第 1 步讓 `_e2e_gate_modules` 直接呼叫新的 `_gradle_tree_present`,不再呼叫 `_gradle_build_dirs_at`。
  - 既有測試最後一段把 `m2._gradle_build_dirs_at` 換成回 `None` 的替身,期望 `status=="blocked"` 且原因含「建置檔」。
  - 照新設計替身不會被呼叫。實際回的是模組那一擋的原因句,新舊原因句都不含「建置檔」,所以該檢查會紅。
  - S6 寫「跟改之前相同」,但該測試要改替身目標才過。spec 沒提。
- **佐證**
  - 引句:「取代原本那一次,不多問」
  - 引句:「那道的結果 應 跟改之前相同」
  - file: `scripts/test_lumos.py:24163` 起的 `t_e2e_gate_uncovered_module` 最後一段(`m2._gradle_build_dirs_at = lambda *a, **k: None`)。
- **建議**:在 S6 或同步清單註明這一段改成替身 `_gradle_tree_present`。S6 的「相同」也限定為各列的判定欄位,不含原因句措辭,因為原因句會改。
severity: minor
- blocking: 否。實作者跑到測試紅就會發現,不影響設計正確性。

### z4 撤除條件只數 `gate_code`,會少算兩類同時擋下的那幾筆

- **位置**:RETIRE-IF、〈實務隱患〉REVISIT:2027-03-31
- **問題**:兩類同時擋下時,`gate_code` 記的是 `uncovered-module`。
  - RETIRE-IF 與 REVISIT 都說「擋下代碼是 `uncovered-build-file`」。
  - 計數若只看 `gate_code`,這些筆數會少算。這正是 r1 折入 `gate_classes` 要避免的。
  - 條件文字沒說要合併 `gate_classes` 一起數。
- **佐證**:引句:「連續六個月治理帳裡沒有任何一筆擋下代碼是 `uncovered-build-file` 的紀錄」
severity: minor
- blocking: 否。文字精度問題。

最嚴重 severity 是 major(z1),blocking 共 1 條。
