severity: minor

架構對齊審查,第二輪。我把整份當第一次讀,重點放在〈名詞〉建置根三條、〈推送前判定〉九步、預期值表 S2、S3、S7。這份設計沒有引入跨層直呼,也沒有明確的第二套做法。有 5 條 minor,其中 j1 到 j3 標 ⚠ 交編排者裁。

## 1. 分層與依賴方向:對齊

- 設計把新函式分兩組放。認建置根的 `_gradle_buildish_name`、`_gradle_tree_present`、`_gradle_build_roots`、`_gradle_root_of` 放認模組那一組。`_e2e_root_has_app`、`_e2e_uncovered_build_files` 放驗收那一組。
- 呼叫方向是驗收呼叫認模組,認模組那一組不回頭看 e2e 設定。這跟既有一致:
  - file: `scripts/lumos:59594`。`_e2e_gate_modules` 呼叫 `_gradle_build_dirs_at`。
  - file: `scripts/lumos:59563`。`_e2e_uncovered_modules` 是純函式,吃 `build_dirs`,不碰 git。
  - file: `scripts/lumos:95438`。`_GRADLE_BUILD_NAMES` 本來就是從 `_KT_BUILD_FILES` 組出來的。`_GRADLE_SETTINGS_NAMES` 放在 `_KT_BUILD_FILES` 旁邊,方向相同。
- 「問提交樹哪些路徑是一般檔」目前有幾處,抽出 `_gradle_tree_present` 沒有跟它們重疊:
  - file: `scripts/lumos:95460`。`_gradle_build_dirs_at` 自帶一段,就是要抽的那段。
  - file: `scripts/lumos:67846`。`_cd_kind` 吃現成的 `_ls_tree_items` 結果,用 `_CD_REG_MODES`(`scripts/lumos:67412`)判一般檔。它不負責發問,不能拿來共用。
  - file: `scripts/lumos:88721`。這是 `_lens_*` 那條路,自己用 `git ls-tree` 另寫。它用的是 `blob` 加模式判斷,跟 Gradle 認模組無關,不用併。
  - file: `scripts/lumos:67886`。這是第二個 `_ls_tree_items` 呼叫端,是給文件比對用的。
- 抽出時有個小地方要處理:既有的 `_gradle_build_dirs_at` 判一般檔寫的是字面量 `("100644", "100755")`(`scripts/lumos:95475`),設計說「用 `_CD_REG_MODES`」是對的。
- 外部呼叫端:file: `scripts/lumos:55858`。pitfalls 摘要也呼叫 `_gradle_build_dirs_at`,行為不變,沒有被影響。

## 2. 命名與錯誤處理:大致對齊,有 minor

- 對齊的部分:
  - `uncovered_build_files` 對應 `uncovered_modules`,`uncovered-build-file` 對應 `uncovered-module`(`scripts/lumos:59606`)。
  - 擋下句沿用既有的「查不出被推送提交裡哪些資料夾有…(git 失敗或逾時)」並帶 `commit=sha`,跟 `scripts/lumos:59596` 同一種寫法。
  - 最多列 `E2E_UNCOVERED_SHOW` 支加「(共 N 支)」,跟 `scripts/lumos:59601` 同一種寫法。
  - 清控制字元統一走 `_e2e_gate_out`(`scripts/lumos:59409`)。
  - 擋下用同一個 `_e2e_gate_block`。
- 不齊的部分見 j4(回傳形狀)、j5(`gate_classes` 規則)。

## 3. 第二種做法

- ① 建置類檔名清單:有部分重疊,見 j2。
- ② 「建置根」:專案裡沒有對應的「專案根、平台根」判法可以對齊。
  - 既有的 `proot` / `pentry["root"]` 是設定宣告的平台根,例如 `scripts/lumos:7309`、`7335`。
  - 計劃已經在〈同步清單〉明寫「建置根是從提交樹推出來的,跟設定宣告的平台根是兩回事」。
  - 這是鄰居本身沒有既有做法,不硬判。
  - 但是「模組」這個詞的定義跟推送前判定分岔了,見 j1。
- ③ `gate_classes` 跟 `accept_classes`:同形狀但多一個並行鍵,見 j5。
  - `accept_classes` 的寫法在 `scripts/lumos:59998` 和 `104939`。
- `non_app_dirs` 兩套免除規則:設計有寫理由,我判理由成立。
  - 理由在〈為什麼〉第一個相鄰的洞和依據表第 5 列。資料夾項免除建置根的建置檔,等於一次免除整個專案的建置邏輯。
  - 逐檔明列免除的實作,沿用既有的 `_e2e_prefixes`(含檔本身)那套前綴查表(`scripts/lumos:58374`、`59574`),只是不收上層資料夾。沒有另創比對機制。
  - 擋下訊息也直接寫「寫資料夾不算」,出口清楚。
- ④ 全域建置檔不進指紋、靠擋下逼人列進 `app_dirs`:跟既有模組那一擋是同一種做法。
  - file: `scripts/lumos:59563`、`59606`。既有做法就是不把沒涵蓋的檔算進指紋、擋下逼人歸類。
  - 〈不變的幾處〉和依據表第 2 列都寫明了。對齊。

## 4. 落點:大致合理,有 minor

- 主說明放對:
  - `_gradle_*` 那幾支(建置根三種認法、建置類檔名、`_gradle_tree_present`、`_gradle_build_roots`)寫進 `Systems/gradle模組認法`。
  - 擋下規則、`gate_classes`、擋下訊息寫進 `Systems/android-e2e-acceptance`。
  - 不用新開一篇。兩篇都已存在,about_code 都列了 `scripts/lumos`,也都有負責範圍。
- 兩處不齊,見 j3(改到卻沒列的守檔筆記)和 j1(`gradle模組認法` 的責任句會跟著變)。

## Findings

### j1 ⚠ 「模組」在推送前判定裡的定義比共用函式寬,其他呼叫端不跟著變
- 設計把「模組資料夾」定成「有建置檔的資料夾 ∪ 不帶 App 的建置根」。這個集合只在 `_e2e_gate_modules` 組出來,`_gradle_module_of`(`scripts/lumos:95451`)不改。
- 結果有三處:
  - 結果欄位 `uncovered_modules` 會裝進沒有建置檔的資料夾,例如 S3 的 `["buildSrc"]`、`["tools/gen"]`。
  - 其他呼叫端沒變。`scripts/lumos:55858`(pitfalls 摘要)與 `scripts/lumos:95519`(`_gradle_module_candidate`)仍只認有建置檔的資料夾。同一支 `buildSrc/X.kt` 在兩個地方答案不同。
  - `Systems/gradle模組認法` 責任句寫的是「往上找最近一層有建置檔的資料夾」。實作後這句只描述其中一半。
- 設計沒有寫「這個放寬只給 e2e 用」,也沒有寫 pitfalls 摘要為什麼不跟。
- 這是我讀到最接近「接手的人要猜」的點,但設計把建置根放在認模組那組、union 放在驗收那組,層次是清楚的,所以判 minor。
- 建議:
  - 在 `Systems/gradle模組認法` 明寫兩種「模組」的差別。
  - 或把 union 這步也抽進認模組那組。
severity: minor
- blocking: 否

### j2 ⚠ 建置類檔名名單,只有設定檔名真正共用
- 設計說「不另寫一份名單」,但只有 `_GRADLE_SETTINGS_NAMES`(`_ANDROID_SCAN_NAMES` 改從它組,`scripts/lumos:50758`)和 `_GRADLE_BUILD_NAMES` 受守衛測試釘住。
- 其餘幾個名字在 `_gradle_buildish_name` 裡是新寫的字面規則:
  - `gradle.properties`
  - `gradle-wrapper.properties`
  - `.versions.toml`
  - `gradle/*.toml`
- 專案裡已有另一處各寫各的:
  - file: `scripts/lumos:50784`。`_android_build_texts` 把 `rp == "gradle/libs.versions.toml"` 寫成字面量。
  - file: `scripts/lumos:68222`。`_tg_kind` 自己用 `.gradle`、`.gradle.kts` 結尾與 `buildSrc/`、`build-logic/` 路徑判建置檔。
  - file: `scripts/lumos:44491`。既有註解裡也出現同一組建置腳本判斷。
- 這幾處本來就各寫各的,設計沒有讓它更亂,守衛測試也比鄰居更嚴。
- 但設計宣稱的「不另寫一份」只對設定檔名成立,版本目錄與 wrapper 名字另成一份。
- 建議:至少在 `Systems/gradle模組認法` 寫一句「這是推送前判定用的名單,`_android_build_texts` 的版本目錄字面量不跟」。
severity: minor
- blocking: 否

### j3 ⚠ 動到的 `_KT_BUILD_FILES` 一帶與 `_ANDROID_SCAN_NAMES`,守檔筆記沒進同步清單
- 設計改了兩處既有常數:
  - 在 `_KT_BUILD_FILES` 旁(`scripts/lumos:49305`)新增 `_GRADLE_SETTINGS_NAMES`。
  - 把 `_ANDROID_SCAN_NAMES`(`scripts/lumos:50758`)改成從它組出來。
- 這兩段實際歸別的筆記管:
  - `_kt_build_verdict` 一帶的說明在 `Systems/pitfalls-code-loop`(約第 357 行與 d2 決策)。
  - Android 現成檢查的掃描在 `Systems/linter精選目錄` 一帶。具體是哪一篇我沒逐篇對到,grep 只確認了 Systems 底下沒有 `_android_build_texts` 的字面提及。
- 計劃的 lands_in 與〈同步清單〉都沒列這兩篇。
- 依 CLAUDE.md 的「每支檔有家、改到的守檔筆記要寫說明」,這兩篇至少該加一行「`_ANDROID_SCAN_NAMES` 現在從 `_GRADLE_SETTINGS_NAMES` 組出」。或者在實作紀錄寫明為什麼不用動。
severity: minor
- blocking: 否

### j4 `_e2e_uncovered_build_files` 的回傳形狀跟鄰居不同
- 既有的 `_e2e_uncovered_modules`(`scripts/lumos:59563`)回 `{模組: 第一支命中的檔}`,擋下訊息帶「(例:檔)」。
- 新函式回「(排序清單, 集合)」,訊息只列檔名。
- 這差異有理由:全域建置檔本身就是檔,不需要「例」。但設計沒有講。
- 另外回傳的第二個元素(被認成全域建置檔的集合)只用來扣掉,可以寫在說明文字裡。
severity: minor
- blocking: 否

### j5 `gate_classes` 與 `accept_classes` 記法不一致
- `accept_classes` 是只要新規則擋下就帶(單類也帶,`scripts/lumos:59998`),治理帳那段是 `if rep.get("accept_classes")`(`scripts/lumos:104939`)。
- `gate_classes` 只在兩類同時成立才帶,單類時沒有。S2 第一列也明寫「`gate_classes` 沒有」。
- 結果是兩個意義相同的欄位記法不同。治理帳讀的人要記住兩套規則。
- 多一個並行鍵也代表未來第三種擋下又要再開一個鍵。
- 建議:要嘛單類也帶 `gate_classes`,要嘛併回一個通用鍵。如果維持現狀,在 `Systems/android-e2e-acceptance` 寫明為什麼不同。
severity: minor
- blocking: 否

不對齊共 5 條,其中 major 0 條
