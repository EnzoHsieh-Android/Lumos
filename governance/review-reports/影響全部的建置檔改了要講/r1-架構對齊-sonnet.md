severity: major

我只讀程式與筆記、沒改任何檔。我沒有建臨時目錄,所以不需要跑席位的刪檔指令。

## 問 1:分層與依賴方向

結論:方向對齊,只有兩處細節不一致(j2、j4)。

- **整體方向**:
  - 認模組那組(`_gradle_*`)只呼叫 `_ls_tree_items`、`_e2e_prefixes`,不認識 e2e。
  - 沒涵蓋的模組那組(`_e2e_uncovered_modules`、`_e2e_gate_modules`)呼叫 `_gradle_build_dirs_at`、`_gradle_module_of`。
  - 設計把 `_gradle_buildish_name`、`_gradle_tree_present` 放在 gradle 組,把 `_e2e_uncovered_build` 放在 e2e 組,由 `_e2e_gate_modules` 呼叫。依賴方向與既有一致,也沒有跨層直呼。
  - 佐證 file: `scripts/lumos:59579`(`_e2e_gate_modules` 呼叫 `_gradle_build_dirs_at`)。
  - 佐證 file: `scripts/lumos:95460`(`_gradle_build_dirs_at` 只呼叫 `_ls_tree_items`)。
  - 佐證 file: `scripts/lumos:59563`(`_e2e_uncovered_modules` 是不碰 git 的純函式,新函式延用同形)。
- **純函式分工**:既有 `_e2e_uncovered_modules` 回一個 dict。新的 `_e2e_uncovered_build` 回兩樣東西(建置檔清單、要補進模組那一擋的 dict),形狀略不同,但結構沒錯。
- **建置根與 buildSrc 的判斷**:這是 Gradle 知識,卻寫在 e2e 層的 `_e2e_uncovered_build` 裡(見 j4)。
- **`_gradle_tree_present`**:
  - 問提交樹「哪些路徑是一般檔」,既有的做法有兩種。
  - 一是 `_gradle_build_dirs_at` 內聯的 `mode in ("100644","100755")`,新函式就是從它抽出來的。
  - 二是 `_cd_kind` 搭配常數 `_CD_REG_MODES`,另有數處直接寫模式字串。
  - 新函式沿用內聯寫法,等於在已有的兩種之外沒有收斂(見 j2)。
  - 佐證 file: `scripts/lumos:95475`、`scripts/lumos:67412`、`scripts/lumos:67841`、`scripts/lumos:32925`、`scripts/lumos:88494`。

## 問 2:命名與錯誤處理

結論:欄位與代碼對齊,函式名和 git 失敗句沒寫死(見 j3)。

- **欄位與代碼**:
  - `uncovered_build_files` 對 `uncovered_modules`,`uncovered-build-file` 對 `uncovered-module`,命名一致。
  - 兩類同時出現時 `gate_code` 維持 `uncovered-module`,這是合理的單值設計。
  - 佐證 file: `scripts/lumos:59606`。
  - `gate_code` 目前只有兩種用法:字串常值,以及 `accept_classes` 的類別。
  - 佐證 file: `scripts/lumos:59998`。
- **函式名**:既有是複數且指名對象(`_e2e_uncovered_modules`),新的是 `_e2e_uncovered_build`,沒指名對象,見 j3。
- **git 失敗句**:設計寫「git 失敗或逾時 → 擋(同既有那一句的寫法)」,卻沒給句子。
  - 既有那句是「查不出被推送提交裡哪些資料夾有建置檔(git 失敗或逾時)」,並帶 `commit=sha`。
  - 佐證 file: `scripts/lumos:59596`。
  - 第二次查的是「候選檔與設定檔是否存在」,語意不同,句子與 `commit=` 應寫明。
- **點名上限**:設計寫「最多 10 支」,既有常數是 `E2E_UNCOVERED_SHOW = 10`(`scripts/lumos:59560`)。沿用它即可,但設計沒寫明。
- **擋下訊息版面**:
  - 設計明講要把 `_cl_say_e2e_block` 與 `_cl_say_e2e_next` 的互斥 `elif` 改成兩類可同時印。
  - 既有版面是 `elif` 串,每支各自一串。
  - 佐證 file: `scripts/lumos:105593`、`scripts/lumos:105620`。
  - 這是明寫的結構改動,不算不一致。

## 問 3:第二種做法

- **① 名單(j1,major)**
  - 專案現有的名單是一串層層推導的,不是各寫各的:
    - `_KT_BUILD_FILES` 在 `scripts/lumos:49305`。
    - `_GRADLE_BUILD_NAMES` 由它推導,在 `scripts/lumos:95438`。
    - `_ANDROID_SCAN_NAMES` 也由它推導再加 `settings.gradle`、`settings.gradle.kts`,在 `scripts/lumos:50758`。
  - 設計卻在新函式裡另列「設定檔名兩個名字」,又用 `.gradle`、`.gradle.kts` 後綴規則另寫一套建置檔判斷。
  - 這是第二處獨立寫出 `settings.gradle(.kts)` 兩個名字。
  - 專案的慣例是共用一份分類、不各寫各的。
  - 佐證 file: `docs/lumos-toolchain-knowledge/Systems/gradle模組認法.md`(原始碼集那幾條 WHY:「不各自寫名單」)。
  - 設計沒說明為什麼不共用或推導。
- **② 建置根**
  - 專案裡沒有現成的「Gradle 建置根」判斷。
  - 最接近的「平台根」(proot)是設定宣告的根,不是看 `settings.gradle` 在不在。
  - 佐證 file: `scripts/lumos:95490`(`_gradle_build_dirs_fs` 的鍵用平台根)。
  - 所以不算違反既有做法,屬於新概念。
  - 只是它與既有「不解析 settings 檔、不認放在子資料夾的 Gradle 專案的根」那條 WHY 要同步改寫(見 j4)。
- **③ `non_app_dirs` 兩套免除規則**
  - 設計寫了理由:資料夾項若能免除全域建置檔,會把整個建置根的建置檔一次免除。
  - 佐證 file: 計劃〈為什麼〉第一個相鄰的洞,以及〈依據來源〉末列。
  - 這個理由成立,與既有「一項只管到下一個建置檔資料夾」的規則也不衝突,因為全域建置檔本來就不屬於任何模組。
  - 規則差異會讓使用者面對同一個鍵兩種寫法。設計已在擋下句分兩段講明,所以我判為對齊。
- **④ 不進指紋、靠擋下逼人列進 `app_dirs`**:與既有模組那一擋是同一種做法。
  - 佐證 file: `scripts/lumos:59579`。
  - 佐證 file: `docs/lumos-toolchain-knowledge/Systems/android-e2e-acceptance.md:93`。
  - 該條 WHY 的因:「沒涵蓋的模組本來就不在指紋裡,不擋就是安靜漏掉」。

## 問 4:落點

- **`Systems/gradle模組認法`**:合適。
  - 它的 about_code 與負責範圍已涵蓋 `_gradle_module_of`、`_gradle_build_dirs_at`、`_gradle_build_dirs_fs`。
  - 但它的 `responsibility` 寫「不解析 settings 檔」。新增建置根(看設定檔在不在)與 `_gradle_buildish_name`、`_gradle_tree_present` 時,這一句要一併修。
- **`Systems/android-e2e-acceptance`**:合適。
  - 它第 93 行的 WHY 正是「沒涵蓋的模組就擋」的主說明。
  - `uncovered_build_files` 與 `_e2e_uncovered_build` 應寫進這一條或緊接它新增一條。
  - 佐證 file: `docs/lumos-toolchain-knowledge/Systems/android-e2e-acceptance.md:93`。
- **新開一篇**:不需要。
- **漏列的守檔筆記**:
  - 我 grep 筆記,找到 `_ls_tree_items` 或 `_e2e_gate_modules` 的提及只在 Projects 與 `Systems/guard-kill`,沒有第三篇守檔 Systems 筆記管這幾支函式所在段落。
  - 要補的是 skill 檔 `skills/lumos-android-evidence/SKILL.md`。設計的同步清單已列,而且它掛在 `android-e2e-acceptance` 的 about_code 底下。
  - 同步清單列了 Issue 與兩份計劃,沒有漏列。

## Findings

**j1**:建置類檔名與設定檔名另立兩份名單,專案已有推導鏈。
- 佐證 file: `scripts/lumos:49305`、`scripts/lumos:95438`、`scripts/lumos:50758`。
- 引句:「正好是 `gradle.properties`;正好是 `gradle-wrapper.properties`;結尾是 `.versions.toml`;副檔名是 `.toml` 而且上一層資料夾正好叫 `gradle`」
- 建議:抽出一個共用的設定檔名常數,讓 `_ANDROID_SCAN_NAMES` 與新函式都由它推導。再補一條守衛測試,釘住 `_GRADLE_BUILD_NAMES` 與設定檔名都必須被 `_gradle_buildish_name` 認得。
severity: major
blocking: 是

**j2**:`_gradle_tree_present` 只是把內聯的 `("100644","100755")` 搬家,沒對齊既有的 `_CD_REG_MODES`,也沒說明為什麼不對齊。
- 佐證 file: `scripts/lumos:95475`、`scripts/lumos:67412`。
- 這會讓「問提交樹哪些是一般檔」多一份寫法,但結構沒錯。
severity: minor
blocking: 否

**j3**:命名與錯誤處理沒寫死。
- 函式名 `_e2e_uncovered_build` 沒指名對象,建議對齊 `_e2e_uncovered_modules` 的複數,例如 `_e2e_uncovered_build_files`。
- 第二次問提交樹失敗時的擋下句與 `commit=sha` 要寫明,不要只寫「同既有那一句」。
- 點名上限要明寫沿用 `E2E_UNCOVERED_SHOW`。
- 佐證 file: `scripts/lumos:59596`、`scripts/lumos:59560`。
- 引句:「git 失敗或逾時 → 擋(同既有那一句的寫法)」
severity: minor
blocking: 否

**j4**:建置根的判斷(設定檔在不在)與 buildSrc 的上層判斷寫在 e2e 層的純函式裡。
- Gradle 知識應放在 gradle 組,例如一支 `_gradle_is_build_root`。
- 這能讓 `Systems/gradle模組認法` 成為「怎麼認」的單一來源,也能讓之後的根因七(後半)重用。
- ⚠ 專案目前沒有既有的「建置根」判法可對照,最接近的是設定宣告的平台根,屬於不同概念。這一點交編排者決定是否要求統一,我不硬判。
- 佐證 file: `scripts/lumos:95490`、`docs/lumos-toolchain-knowledge/Systems/gradle模組認法.md`。
severity: minor
blocking: 否

不對齊共 4 條,其中 major 1 條
