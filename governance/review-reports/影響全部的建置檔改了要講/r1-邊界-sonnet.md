severity: major

我已逐節讀完整份 spec,並用 python3.14 把 `scripts/lumos` 當模組載入,對純函式做了實測。以下只列有具體輸入、具體錯誤結果的疑慮。

## b1:buildSrc(或平放的 build-logic)自己有設定檔時,buildSrc 裡的建置腳本被判成全域建置檔
severity: major
blocking: 是,照字面實作會做出跟 spec 自己宣稱相反的行為,而且〈擋下訊息〉教人用的補法對這批檔無效。
- 位置:〈推送前判定〉第 4 步的 buildSrc 條與全域建置檔條,以及預期值表 S3 倒數第二列。
- 輸入:`buildSrc/settings.gradle.kts` 加 `buildSrc/build.gradle.kts`,`non_app_dirs` 列 `buildSrc`,這次改 `buildSrc/build.gradle.kts`。
  - 這是常見形狀:buildSrc 常自己放 settings 檔,用來把根目錄的版本目錄接進來。
- 字面推演:
  - 檔的模組 m 是 `buildSrc`,不是空的,也不等於 P(根)。
  - buildSrc 那一條要求「m 是空的或正好是 P」,所以不成立。
  - m 底下有設定檔,於是 m 是建置根。
  - 檔名是建置類,所以走全域建置檔那一條。
  - 資料夾項不免除全域建置檔,於是擋下,`gate_code` 是 `uncovered-build-file`。
- 跟 spec 的衝突:
  - 引句:「這一條先判,所以 `buildSrc` 裡的建置腳本算 buildSrc 的檔,不算全域建置檔。」
  - 同一個資料夾裡的 `buildSrc/src/main/kotlin/Dep.kt` 走模組那一擋,會被 `buildSrc` 這一項免除,建置腳本卻不會。
  - 使用者照模組段訊息把 `buildSrc` 列進 `non_app_dirs`,仍被擋,得再逐檔寫。
  - S3 倒數第二列(「`buildSrc` 有自己的建置檔;改裡面的檔」→ `uncovered_modules` 是 `["buildSrc"]`)換成帶 settings 檔的 buildSrc 就不成立。
- 同根因:平放的 `build-logic/`(自己有 `settings.gradle.kts` 和 `build.gradle.kts`,外掛原始碼放 `build-logic/src/main/kotlin`)。資料夾項只免除原始碼,不免除它自己的兩支建置檔。
- 建議:規則要寫清楚「m 是 buildSrc 本身或在 buildSrc 底下時,一律歸 buildSrc 模組」。或者承認資料夾項對建置根自己的建置檔無效,並在訊息與表格寫明。
- 佐證:file: `/Users/enzo/harness/lumos-toolchain-root4/scripts/lumos:59563` 的 `_e2e_uncovered_modules` 只認模組資料夾,沒有任何 buildSrc 特例。

## b2:被刪掉的 buildSrc、換成符號連結的建置檔,以及根專案的子資料夾刪檔,答案不一致且表裡沒有列
severity: minor
blocking: 否,三種輸入都有出口(`non_app_dirs`、改名),只是答案不一致。
- 位置:〈推送前判定〉第 3、4 步的 `present`(只收「一般檔」),以及〈不做〉第 4 條。
- 輸入一,整個刪掉沒有建置檔的 `buildSrc`(遷到 build-logic 時很常見)。
  - buildSrc 那一條不查 `present`,P 是 git 根時永遠成立,所以擋下 `uncovered_modules=["buildSrc"]`。
  - 既有行為是整個模組連建置檔一起刪就不擋(現有測試「整個模組連建置檔一起刪」)。這兩者不一致,表裡也沒有這一列。
  - 補法也走不通:列進 `app_dirs` 會因「在提交樹裡不存在」被擋,見 `_e2e_fingerprint` 的 `gone` 檢查。
  - 使用者只剩 `non_app_dirs` 一條路,等於要聲明「刪掉 buildSrc 不影響 App」。
- 輸入二,`gradle.properties` 從一般檔改成指向 `../shared/gradle.properties` 的符號連結。
  - 它不在 `present` 裡(`present` 只收一般檔),被當成「刪掉的」而放行,跟〈不做〉的理由(刪掉)並不同,spec 沒提符號連結。
- 輸入三,`android/` 是建置根(有設定檔與建置檔),刪掉 `android/gradle.properties`。
  - 第 4 步說「其餘照舊」,字面是走模組那一擋,擋下 `uncovered_modules=["android"]`。
  - 但 git 根的 `gradle.properties` 被刪卻不擋(表 S2 倒數第四列)。同一件事因建置根在哪一層而答案不同,表裡沒有子資料夾版本。
- 佐證:file: `/Users/enzo/harness/lumos-toolchain-root4/scripts/lumos:59551` 的 `_e2e_gate_changed` 用 `git diff --name-only --no-renames`,刪除與型別變更都列入。file: `/Users/enzo/harness/lumos-toolchain-root4/scripts/lumos:58452` 附近 `gone and not allow_missing` 會回錯誤。

## b3:全域建置檔的檔名帶控制字元或零寬字元時,擋下後沒有任何合法的補法
severity: minor
blocking: 否,有改名與整道略過兩個出口,但訊息沒講,使用者會卡住。
- 位置:〈推送前判定〉第 5 步與表 S4 第三列(`a\x1b[31m.gradle`)。
- 輸入:根目錄的 `a\x1b[31m.gradle`,或 `a\u200b.gradle`。兩者結尾都是 `.gradle`,屬於建置類。
- 結果:
  - 擋下訊息教人把檔逐一寫進 `non_app_dirs` 或 `app_dirs`。
  - 但 `_e2e_relpath_err` 會拒收含控制字元、看不見字元的路徑。
  - 訊息裡印的是清過的名字,跟真檔名也對不上。
  - 這一擋「不因檔名擋」,卻變成永遠擋、只能改名。
- 建議:訊息要加一句「檔名帶控制字元要先改名」。表 S4 第三列補預期的補法。
- 佐證:file: `/Users/enzo/harness/lumos-toolchain-root4/scripts/lumos:57968` 的 `_e2e_relpath_err` 有 `_path_special_chars` 檢查。

## b4:路徑深度達上限的模組自己的建置檔會被誤判成全域建置檔
severity: minor
blocking: 否,輸入極端,但答案一定是錯桶。
- 位置:〈名詞〉全域建置檔「它不屬於任何模組」,與第 4 步「m 是空的」。
- 輸入:模組在第 66 層(`d0/…/d65/build.gradle.kts`,該資料夾有建置檔),改它的 `build.gradle.kts`。
- 實測:`_gradle_module_of({"d0/…/d65"}, "d0/…/d65/build.gradle.kts")` 回 `None`,因為 `_gradle_dir_prefixes` 只看前 `E2E_PATH_DEPTH_MAX=64` 層。
  - 照規則「m 是空的」,它被歸為全域建置檔。
  - 補法也走不通,`_e2e_relpath_err` 拒收 64 層以上的路徑。
- 建議:候選的 m 為空且路徑深度達上限時,spec 要明講怎麼答。
- 佐證:file: `/Users/enzo/harness/lumos-toolchain-root4/scripts/lumos:95443` 的 `_gradle_dir_prefixes`。

## b5:buildSrc 條沒講「多段 buildSrc」、檔名叫 buildSrc、大小寫三種輸入
severity: minor
blocking: 否,三種都是罕見輸入,各種實作答案都不至於壞掉系統。
- 位置:第 2 步「路徑裡有一段正好叫 `buildSrc`」,與第 4 步 buildSrc 條的「上一層 P」。
- 輸入一:`buildSrc/buildSrc/X.kt`。
  - 取第一段時 P 是根,擋下 `buildSrc`。
  - 取最後一段時 P 是 `buildSrc`,它沒有設定檔,不是建置根,於是放行。
  - spec 沒說取哪一段。
- 輸入二:git 根的符號連結或一般檔就叫 `buildSrc`(單一段)。
  - 它是「一段」,所以被記成模組 `buildSrc`,但不是資料夾。
  - 這種情況 spec 沒講答案,也不查 `present`。
- 輸入三:`buildsrc/X.kt`(小寫)。
  - 大小寫比對只在建置類檔名那條寫了,buildSrc 這一條沒寫。
  - macOS 預設不分大小寫,實作者會自己決定。
- 建議:在 spec 寫死「只認第一段、只認資料夾(不是最後一段)、區分大小寫」,並各補一列表。

## b6:資料夾項不再免除建置根自己的建置檔,對無關 App 的兄弟 Gradle 專案很不方便
severity: minor
blocking: 否,有出口但維護成本高,是設計取捨而非錯誤。
- 位置:第 4 步「只是包住它的資料夾項不算」與表 S2 倒數第七列。
- 輸入:`server/`(Kotlin 後端,自己有 `settings.gradle.kts`、`build.gradle.kts`、`gradle.properties`、`gradle/libs.versions.toml`、`gradle/wrapper/gradle-wrapper.properties`),`non_app_dirs` 列 `server`。
- 結果:
  - 以前一行 `server` 就全免除。
  - 現在這五支檔每支都要逐檔寫進 `non_app_dirs`。
  - 之後新增任何建置類檔名(例如 `server/gradle/foo.versions.toml`)又擋一次。
  - 工具分不出 `server`(與 App 無關)和 `android`(就是 App),只能一律逐檔。
- 〈回退〉節只提到「放行變擋下」,沒有給這類專案一條出路。

## b7:大量候選時的效能與細節沒帶到新函式
severity: minor
blocking: 否,上限由 git 逾時擋下,不會壞;但〈效能〉節的前提與事實不符。
- 位置:〈效能〉節「候選只有……通常個位數」,與第 3 步。
- 事實:候選包含所有模組自己的建置檔(`core/x/build.gradle.kts` 檔名是建置類)。
  - 一次推送把 `compileSdk` 用 sed 改遍 3000 支模組腳本很常見。
  - 這時候選是 3000,加每個模組兩個設定檔路徑,一共約 9000 條,超過 `GRADLE_SPEC_MAX=1000`。
- 結果:
  - 同一次推送會對提交樹做兩次整棵 `ls-tree`:第 1 步的 `_gradle_build_dirs_at` 一次,第 3 步的 `_gradle_tree_present` 一次。
  - 每次都把整棵樹解析成 dict。
  - spec 沒說兩次能不能合併成一次。
  - spec 沒說新迴圈要不要每 1000 支查一次截止時間(現有 `_e2e_gate_modules` 篩選迴圈有)。
  - 「超過 10 支」的呈現格式沒寫,只寫「超過加總數」。
  - 也沒說 `uncovered_build_files` 是完整清單還是只放前 10。現有 `uncovered_modules` 是完整清單。
- 佐證:file: `/Users/enzo/harness/lumos-toolchain-root4/scripts/lumos:95460` 的 `_gradle_build_dirs_at` 有 `GRADLE_SPEC_MAX` 與 `GRADLE_SPEC_BYTES_MAX` 兩道門檻;file: `/Users/enzo/harness/lumos-toolchain-root4/scripts/lumos:59579` 的 `_e2e_gate_modules` 篩選迴圈有每 1000 次查截止時間。

## b8:預期值表缺列,而且 buildSrc 虛擬模組怎麼交給模組那一擋沒有講
severity: minor
blocking: 否,測試寫得出來,但漏列的行為會由實作者各自決定。
- 缺的列:
  - 全域建置檔超過 10 支(模組那邊有「十一個模組」列,建置檔沒有)。
  - 兩類同時擋下時 `uncovered_build_files` 的欄位內容。
  - 上面 b2 到 b5 的各輸入。
  - `non_app_dirs` 列 `gradle.properties/`(結尾斜線)。經 `_e2e_norm` 會等於 `gradle.properties`,但表上只列了 `./` 一種寫法。
  - 表 S2 第 4 列「另一列寫成 `./gradle.properties`」不清楚是同一份設定的兩項,還是兩個測試。
- 機制不清:`_e2e_uncovered_build` 回傳「要補進模組那一擋的 {模組資料夾: 例檔}」,但 `_e2e_uncovered_modules(files, e2e, build_dirs)` 自己從 `build_dirs` 算模組,收不進虛擬的 `P/buildSrc`。
  - 一種寫法是 `P/buildSrc` 被塞進 `build_dirs`,另一種是改簽名。
  - 還有「補進」之後誰套 `non_app_dirs` 免除,spec 沒寫。S3 第二列(列了 `buildSrc` 就不擋)取決於這一步。
- 測試造得出來:`_e2eg_commit` 可以寫任意檔,「有設定檔沒建置檔」只要提交 `android2/settings.gradle.kts` 而不放建置檔。這點沒有問題。

## 沒有 finding 的節
- 〈名詞〉的建置類檔名五條:已讀,逐字比對。
  - `.gradle`、`.gradle.kts`、`.versions.toml` 本身、`x.GRADLE`、`gradle/x.TOML`、上一層 `Gradle` 都明確判假或真,沒有歧義。
  - 空字串與結尾斜線不會從呼叫端傳入,不列。
- 〈為什麼〉〈PRIOR-ART〉〈需求原話〉〈依據來源〉:已讀,無 finding。
- 〈範圍〉〈不變的幾處〉〈同步清單〉〈回退〉:已讀,無 finding。
  - 表 S6 列的既有測試「兩個鍵都包住時 app_dirs 贏」,實測符合:`_MMG_TREE` 的 `android` 沒有設定檔,不是建置根,走模組規則被 `android` 免除。
- 〈實務隱患〉:已讀,無 finding。
  - 併發:無,本機單次判定、無共享寫入。
  - 資源:見 b7。
  - 回滾:無新資料格式,退版後 `uncovered-build-file` 無人讀。
  - 守衛類:都是多擋,沒有放寬,但 b2 的符號連結是漏擋。

固定席節點判讀:
- `Systems/android-e2e-acceptance`:不影響既有「改到沒涵蓋的模組就擋」那條合約。這份只多一種擋下,指紋與 `non_app_dirs` 不算進設定比對都不動。
- `Systems/gradle模組認法`:不影響。`_gradle_module_of` 不改,只多一支純函式與一個抽出的列樹函式。
- `Issues/多模組專案設定只列一個模組時別的模組安靜漏掉`:這份就是在補它留下的那一項,不衝突。

最嚴重 severity 是 major,blocking 共 1 條(b1)。
