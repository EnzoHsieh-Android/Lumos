severity: minor

我在複本(已刪)裡造了 git 樹,直接呼叫 `_e2e_gate_modules`、`_gradle_buildish_name`、`_e2e_paths_err` 實跑。結論:判定主路徑沒找到會做出錯行為的輸入,只有兩條 minor。

**沒有附加段**:派工詞寫明這次沒附固定席節點(鏡頭計算超時),所以沒有圖譜節點可逐條判。

## F1
severity: minor
blocking: 否 判準:只有檔名帶 `[` `*` `?` `\` 或超過 64 層的建置類檔會卡死,屬罕見輸入。

- 位置:`scripts/lumos` 的 `_e2e_gate_uncovered_block`(原因句)與 `_cl_say_e2e_uncovered`(接下來)。
- 問題:訊息只對控制字元講「兩張清單都寫不進去,先改檔名」。`_e2e_relpath_err` 另外會拒絕萬用字元(`*?[`)、反斜線、超過 64 層的路徑。這些檔名同樣寫不進 `app_dirs` 或 `non_app_dirs`,訊息卻叫人「逐一寫進 non_app_dirs」。
- 重現:
  1. 樹裡有 `ci/x[1].gradle`,改它。
  2. 判定擋下,`uncovered_build_files` 點名它。
  3. 照訊息把它寫進 `non_app_dirs` 或 `app_dirs`,`_e2e_paths_err` 回「要寫成正規的相對路徑(不要 //、/./ 或萬用字元…)」。設定不合格,補法走不通。`a\b.gradle`、`ci/q?.gradle` 同樣。
- 佐證:file: `scripts/lumos:57989` 與 `scripts/lumos:57985`,萬用字元與反斜線的拒收條件。
- 引句:「檔名帶控制字元或看不見的字元時兩張清單都寫不進去,先改檔名再推」

## F2
severity: minor
blocking: 否 判準:建置類檔名清單漏列依賴鎖定檔,判定結果與計劃宣稱的範圍一致,屬覆蓋不全而非實作錯。

- 位置:`_gradle_buildish_name`。
- 問題:清單只有五條。Gradle 相依鎖定會產出 `gradle.lockfile`(根)與 `gradle/dependency-locks/*.lockfile`,它們決定每個相依實際解析到哪個版本,影響 App 的程度跟版本目錄同級,卻回 False。
- 重現:跑 `_gradle_buildish_name` 代入 `gradle.lockfile`、`gradle/dependency-locks/x.lockfile`、`gradlew`、`gradle/wrapper/gradle-wrapper.jar`、`versions.properties`,結果全是 False。
- 實際影響:根的 `gradle.lockfile` 改了,判定回 not-required,安靜放行。
- 佐證:計劃〈不做〉只明寫 `gradlew`、`gradle-wrapper.jar`、`verification-metadata.xml` 不管。`lockfile` 與 `versions.properties` 在計劃與預期值表都沒出現,是漏想而不是決定不管。
- 引句:「gradle.properties;gradle-wrapper.properties;結尾 .versions.toml;上一層正好叫 gradle 的 .toml」

## 查證過、沒問題
- **建置類檔名**:大小寫(`Gradle.properties`、`x.GRADLE` 皆 False)、`local.properties`、`.bak` 結尾、`gradle/x/y.toml`(兩層)都判對。`gradle/other.toml` 與 `.versions.toml` 開頭的怪名算 True,屬計劃規則。
- **判定結果**:根的 `gradle.properties`、版本目錄、根建置檔、根設定檔、`buildSrc`(有無建置檔)各擋對。`non_app_dirs` 逐檔明列、`./` 開頭、結尾斜線都能免除。刪除根建置檔回 not-required,與計劃〈推送前判定〉第 9 步一致。
- **外來字串**:`\x1b[31m`、U+202E、空白與引號的檔名,結果與訊息裡都已清掉控制字元。
- **規模**:改 1.2 萬支檔加 300 個模組建置檔,整道約 14 秒,其中大半是我造提交的時間。路徑 200 層不崩。
- **`_gradle_build_dirs_at` 回歸**:唯一另一個呼叫端 `_lint_new_report_only_modules` 的行為跟範圍起點一致:空候選不問 git,只收一般檔。
- **治理帳**:`gate_classes` 是新鍵,`grep gate_classes` 沒有舊讀者讀它,不會壞。
- **`_ANDROID_SCAN_NAMES`**:內容不變,與測試一致。
- **測試品質**:我挑的改壞點(去掉 `present` 判斷、`has_app` 方向、`found` 扣除、`gate_code` 取第一類、`non` 正規化、`asks` 裡的 buildSrc 路徑)都有對應的列或斷言會翻紅。只有 `sorted(out)` 拿掉測試不會紅,但 git 的 `--name-only` 輸出本來就依路徑排序,所以是等價變異,不算漏測。我沒實際跑這幾支測試,是讀測試列推出來的。

最嚴重等級:minor,blocking 共 0 條。
