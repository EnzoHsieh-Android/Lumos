severity: clean

我把修補後的程式複製到臨時目錄,造 git 樹、替換 `_e2e_gate_block` 後直接跑 `_e2e_gate_modules`。三件事對照世界做法後,沒有造出會讓這份程式出錯的輸入。

- **派工詞的鎖檔**:`/Users/enzo/.cache/lumos/dispatch-lens/f7ee11dd35ffbca40ba11b254b5b411a66480959b61749fa5306914e30688fa3.json.warming` 不存在,沒有鎖可檢查,也沒刪任何鎖。
- **附加段**:沒有附加段。

## (1) 哪些檔算建置類檔

我拿官方列的檔名對 `_gradle_buildish_name` 實際跑:

- **判成真**:`settings.gradle(.kts)`、`build.gradle(.kts)`、`gradle.properties`、`gradle/wrapper/gradle-wrapper.properties`、`gradle/libs.versions.toml` 與任何 `*.versions.toml`、`gradle.lockfile`、`settings-gradle.lockfile`、`buildscript-gradle.lockfile`、`gradle/dependency-locks/*.lockfile`、`init.gradle`。
- **判成假**:`gradle/gradle-daemon-jvm.properties`、`gradle/verification-metadata.xml`、`gradle/verification-keyring.keys`、`gradlew`、`gradle-wrapper.jar`、`local.properties`。
- **歸類**:這幾個都已寫在計劃的〈不做〉與回頭看那行(計劃第 126、155、240 行),不算發現,放到最後的觀察段。

`buildSrc`、`includeBuild` 與慣例外掛跟 `_gradle_build_roots` 的三種認法對得上:
- 官方原文:`buildSrc` 是「essentially an included build that Gradle manages automatically」;被併入的建置必須指向含 `settings.gradle(.kts)` 的資料夾。
- 程式的對應:設定檔所在資料夾算建置根,`buildSrc` 要接在 git 根或建置根底下。

## (2) 清單一行、最多列幾個、超過註明總數

我拿 `_e2e_shown` 實跑:
- 0 項回空字串,呼叫端只在非空時才用它。
- 10 項不加註,11 項加「(共 11 支)」。
- 「共 N」是全部的數量,不是剩下的數量,語意明確,沒有歧義。
- 項目名帶「、」時(例:`a、b.gradle`)印出來看不出是一項還是兩項。這是命名歧義,不會導致錯誤行為。
- 官方網址我沒查到:我搜「and N more」的慣例,沒找到 git 或 cargo 的原文,只找到 npm 套件與 Metabase 命令列的用例,不能當佐證。

## (3) 檔名寫不進設定

我實際造 git 樹跑判定:
- `*.gradle`、`a[1].gradle`、`x<TAB>y.gradle` 都被列入 `unlistable_build_files`。
- `:x.gradle` 與 `:(top)x.gradle` 這類像 pathspec 魔法字首的名字會正常點名、不會讓 git 失敗,因為提交樹查詢用了 `--literal-pathspecs`。
- 路徑 62、63 層可列(`_e2e_unlistable` 回假)、64 層判寫不進(回真),跟 `E2E_PATH_DEPTH_MAX` 一致。
- 「把檔逐一寫進 non_app_dirs」對可列的名字都做得到。唯一的卡點是清單上限 `E2E_PATH_LIST_MAX = 200`。要超過它,得有超過 200 支建置檔的共同上層只剩 git 根,這種輸入我造不出實際的案例,放到觀察。

引句:「return _e2e_relpath_err(rel, "路徑") is not None or _e2e_norm(rel) != rel」
引句:「_GRADLE_SETTINGS_NAMES = ("settings.gradle.kts", "settings.gradle")」
引句:「if f not in present or not _gradle_buildish_name(f):」
引句:「or name == "gradle.lockfile" or name.endswith("-gradle.lockfile")」

file: `scripts/lumos:57969` `_e2e_relpath_err` 的規則(非空、不含控制字元、少於 64 層、無 `*?[`、無反斜線)與 `_e2e_unlistable` 一致。
file: `scripts/lumos:58014` `E2E_PATH_LIST_MAX = 200` 限制兩張清單的項數。
file: `scripts/lumos:58395` `_ls_tree_items` 在窄查詢時帶 `--literal-pathspecs`。
file: `scripts/lumos:27171` `_out_clean` 預設上限 4000 字,`_say_block` 取 2000 字。
file: `scripts/lumos:59410` `_e2e_gate_out` 清理結果裡的字串。

## 給編排者的觀察(都不算發現)

- 計劃已明寫不收的檔,我跑出來都是假:`gradle/gradle-daemon-jvm.properties`、`gradle/verification-metadata.xml`、`gradle-wrapper.jar`、`gradlew`、`local.properties`。
  - 官方來源:https://docs.gradle.org/current/userguide/gradle_daemon.html 說該檔「creates or updates the criteria in the `gradle/gradle-daemon-jvm.properties` file」,Daemon JVM 條件優先於 `JAVA_HOME`,並建議提交進版本控制。
  - 官方來源:https://docs.gradle.org/current/userguide/dependency_locking.html 的預設鎖定檔名是 `gradle.lockfile` 與 `buildscript-gradle.lockfile`。
  - 官方來源:https://docs.gradle.org/current/userguide/composite_builds.html 講 `buildSrc` 與被併入的建置。
- 擋下訊息的「擋下:」那一行由 `_say_block` 截在 2000 字。我造了 10 支路徑約 100 字元、檔名帶 `[` 的建置檔:
  - 「寫不進去」名單的尾端被截斷,末項斷在「nested/s…」。
  - 出口句在下方「接下來」另印一次,不受影響。
  - 實際的 Android 路徑長度(10 個模組加兩支建置檔,第一行 1688 字)不會截到。
- 同一支檔不論是 git 根的檔、或是 `app_dirs` 沒涵蓋的建置根裡的檔,逐檔清單上限是 200 項。一次改超過 200 支、共同上層只有 git 根的建置類檔(例如 `.gradle` 檔分散在各個沒有建置檔的資料夾),兩張清單都放不下。它們多半能用共同上層資料夾列進 `app_dirs` 化解。

最嚴重等級:clean,blocking 共 0 條。
