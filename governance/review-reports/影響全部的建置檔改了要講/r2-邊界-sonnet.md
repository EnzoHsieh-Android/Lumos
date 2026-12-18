severity: major

整份 spec 我逐節讀完。查證用 python3.14 載入 `scripts/lumos` 實測,並對照 `scripts/test_lumos.py`。我沒有改 repo,臨時目錄已刪。

## 逐條 finding

### b1
severity: major
blocking: 是。照字面實作,現在會擋的深路徑檔會變成不出聲,等於放寬,而 spec 自己說「沒有任何一處放寬」。

位置:〈推送前判定〉第 1 步,最後一句「資料夾層數超過 `E2E_PATH_DEPTH_MAX` 的檔不加進去、後面也不判(既有的模組認法對這種檔本來就回沒有模組…)」。

問題:括號裡的前提是錯的。既有認法只截斷層數,沒有回「沒有模組」。具體輸入:`a/build.gradle.kts` 存在,另有檔 `a/` 加 70 層 `d/` 再加 `X.kt`,`app_dirs` 只列 `app`。

佐證:
- file: `scripts/lumos:95443-95457` `_gradle_dir_prefixes` 只取前 64 層,`_gradle_module_of` 對這支檔回 `a`。
- 我實跑 `_gradle_build_dirs_at` 加 `_e2e_uncovered_modules`,結果是 `{'a': 'a/d/d/…/X.kt'}`,現況會擋模組 `a`。
- 照 spec「不加進去、後面也不判」實作,這支檔就消失,現況會擋的情形變成放行。
- 另外,若只是「不查詢」而「後面照判」,結果會取決於同一次推送有沒有別的檔剛好查到 `a`,不確定。
- 「超過」沒定義是 64 層資料夾還是 64 個斜線。實測 `_gradle_dir_prefixes` 在 64 層回 64 個資料夾、65 層截成 64 個,所以邊界是「資料夾 > 64」,也就是斜線 ≥ 65。預期值表只有「第 66 層」一列,沒有 64 與 65 層的列。

建議:改成「這種檔照舊用截斷後的前 64 層查表」。若確實要排除,要在第 1 步與〈不做〉寫明這是刻意放寬,並補 64、65 層兩列。

### b2
severity: major
blocking: 是。S6 要求既有測試「不改、必須過」,但依第 1 步實作會讓它紅,實作者只能違反「只問一次」或改掉要 keep 的測試。

位置:S6 `[test:t_e2e_gate_uncovered_module] [keeps]`,對照第 1 步「取代原本那一次」。

問題:`_e2e_gate_modules` 改成直接呼叫 `_gradle_tree_present` 之後,就不再呼叫 `_gradle_build_dirs_at`。

佐證:
- file: `scripts/test_lumos.py:24236-24239` 該測試最後一個案例把 `m2._gradle_build_dirs_at = lambda *a, **k: None`,期望 `status == "blocked"` 且 `"建置檔" in reason`。
- 改完後這個 monkeypatch 不再生效,實際走的是正常「模組沒涵蓋」的擋下。
- 該擋下的原因句,現況與 spec 新句子都不含「建置檔」,斷言會紅。
- 第 1 步新的原因句含「建置檔或設定檔」,但那個案例沒有 patch 到新函式。

建議:spec 要明講這個案例要改成 patch `_gradle_tree_present`(S6 的 keeps 要排除這一列),或改成 `_e2e_gate_modules` 仍經 `_gradle_build_dirs_at` 之類的包裝。

### b3
severity: minor
blocking: 否。只影響效能,不影響答案。

位置:第 1 步,`_gradle_tree_present` 的描述。

問題:spec 只說搬走「候選不多只查候選…」那一段,沒說路徑為空時不問 git。

佐證:
- file: `scripts/lumos:58394-58397` `_ls_tree_items` 用 `if spec` 判斷,空清單會列整棵樹。
- 我實跑 `_ls_tree_items(root, sha, [])` 回整棵樹。
- 現況的保護 `if not dirs: return set()`(`scripts/lumos:95462-95463`)留在 `_gradle_build_dirs_at`。
- 新的呼叫端在「只改 `README.md` 這類根目錄、非建置類檔」時,若實作者沒帶這個保護,每次推送都會列整棵樹。
- 既有測試 `scripts/test_lumos.py:22353` 的「候選是空的不問 git」只守 `_gradle_build_dirs_at`,守不到新函式。

建議:在第 1 步寫「路徑為空回空集合、不問 git」,並補一條對應測試。

### b4
severity: minor
blocking: 否。這是預期值表本身的可測性問題。

位置:預期值表 S2 的 1200 個資料夾那一列「整個判定只列一次提交樹」,以及〈效能〉。

問題:
- 同一次判定裡,`_e2e_fingerprint` 本來就對分岔點與被推送提交各呼叫一次 `_ls_tree_items`(帶 pathspec)。
- file: `scripts/lumos:59788-59789`、`scripts/lumos:58449`。
- 字面的「列一次」量不出來,斷言怎麼寫沒說。
- 候選數(1200 個資料夾 × 4 個名字加候選檔,約 6000)遠超 1000,必定改列整棵樹。這點算得出,但列內容無法在表裡量。
- 4 個名字讓「只查候選」的門檻從約 500 個資料夾降到約 250 個,大改動更常改列整棵樹。這是效能上的小退步,〈效能〉節沒提。

建議:寫成「`_ls_tree_items` 以 `spec=None` 被呼叫的次數是 1,且 `_gradle_tree_present` 只被呼叫一次」。

### b5
severity: minor
blocking: 否。條款第 8 步內容沒錯,但預期值表缺列,測試作者得自己猜答案。

位置:〈推送前判定〉第 3 步與第 9 步,以及表 S2、S3。

問題:使用者點名的「設定檔這次新增、這次被刪、從一般檔變符號連結」,表裡一列都沒有。

具體輸入:`server/` 只有設定檔與 `gradle.properties`,`non_app_dirs` 列了 `server`。這次推送刪掉 `server/settings.gradle` 並改 `server/gradle.properties`。
- 依第 3 步,`server` 在被推送提交裡不再是建置根。
- 最近的建置根變成 git 根,屬於帶 App 的建置根,`gradle.properties` 成為全域建置檔。
- 資料夾項 `server` 不免除,所以改判成擋下(`uncovered_build_files`)。這個答案可以接受,但 spec 沒列。

另一個缺列的情形:`buildSrc` 沒有建置檔也沒有設定檔,這次只刪 `buildSrc/Dep.kt`、別的檔還在。
- `Dep.kt` 不在 present 裡,`buildSrc` 不成為建置根。
- 結果是不出聲,但「改它」會擋。
- 表 S3 只有「底下的檔全部刪掉」那一列,〈不做〉也只寫「整個被刪掉的 `buildSrc`」。
- 刪掉共用的建置邏輯檔與修改同樣會改變每個模組的建置結果。

建議:補上述兩列(以及設定檔換成符號連結),並在〈不做〉明寫「單支刪除不出聲」。

### b6
severity: minor
blocking: 否。

位置:〈推送前判定〉第 6 步與預期值表。

問題:`non_app_dirs` 寫法對全域建置檔的答案只覆蓋四種(`./`、結尾斜線、資料夾項、逐檔);對不帶 App 的建置根缺案例。
- 建置根的上層資料夾是否免除:`non_app_dirs` 列 `tools`、改 `tools/gen/README.md`,答案是擋(`_e2e_uncovered_modules` 只在「項目等於模組或在模組底下」時免除)。這與第 7 步「一項只管到下一個模組資料夾為止」相符,但表裡沒有。
- 結尾斜線、`./` 與大小寫不同(`Gradle.properties`、`BuildSrc`)對模組那一擋的案例也沒有。
- 還有一個極端邊界:正好 64 層資料夾的全域建置檔。第 1 步會判它,但 `scripts/lumos:57986` 的 `_e2e_relpath_err` 以 `count("/") >= 64` 拒絕,所以那支檔寫不進 `non_app_dirs`。訊息卻叫人「逐一寫進 non_app_dirs」,出口只剩 `app_dirs` 列資料夾。〈實務隱患〉只寫了「超過上限」,沒提「正好 64 層」。

建議:補上述兩三列;邊界值寫進〈實務隱患〉。

### b7
severity: minor
blocking: 否。

位置:驗收條款 S7 與預期值表 S7。

問題:預期值的第三次寫成「`build-logic` 擋,但那個專案的 `non_app_dirs` 已列 `build-logic` 時是不擋」。實驗專案目前的設定狀態沒寫,預期值取決於它,條款無法判對錯。該實驗專案的位置也沒寫。

建議:寫明實驗專案設定的初始狀態,或把這個括號改成固定一種。

### b8
severity: minor
blocking: 否。

位置:RETIRE-IF 與 REVISIT。

問題:兩類同時擋下時 `gate_code` 只記 `uncovered-module`。撤除條件寫「擋下代碼是 `uncovered-build-file` 的紀錄」,只數 `gate_code` 會少算。治理帳雖然會記 `gate_classes`,但條文沒說要數它。

建議:撤除條件改成「`gate_code` 或 `gate_classes` 含 `uncovered-build-file`」。另外,`scripts/lumos:104939` 既有欄位叫 `accept_classes`,spec 另取名 `gate_classes`,與「照既有寫法」略有出入,但這是命名而非行為問題。

## 逐項已查證

- **buildSrc 規則**:`a/buildSrc/b/buildSrc/X.kt` 只有 `a` 本身是建置根(有設定檔)時,第一個 `buildSrc` 才成建置根;第二個的上一層 `a/buildSrc/b` 不是,所以不成立。`buildSrc` 的上一層是不帶 App 的建置根(例:`tools` 有設定檔)時,`tools/buildSrc` 是獨立的模組資料夾,`non_app_dirs: tools` 不免除。`buildSrc` 自己有設定檔時,兩條規則都認,結果是同一個集合,沒有衝突。`buildSrc` 是子模組(mode 160000)或符號連結時,底下不會出現被列出的檔,所以不成建置根。這幾條都沒有答案矛盾。
- **`_gradle_tree_present` 抽出**:`_gradle_build_dirs_at` 的另一個呼叫端是 `scripts/lumos:55858`(新增告警閘,只讀不擋)。只要保留「資料夾不是空的才收」與空候選保護,行為不變。既有測試 `scripts/test_lumos.py:22348-22379` 全部是直接對 `_gradle_build_dirs_at` 的,不受影響。
- **S1 與 S2 逐列**:S1 五種建置類檔名與假的案例,和 `_GRADLE_BUILD_NAMES` 對得上;`pom.xml` 在 `_ANDROID_SCAN_NAMES` 裡,改成「從 `_GRADLE_SETTINGS_NAMES` 組出來」時要保留它。S2 其餘列(含 12 支與 1201 支)我逐列推演過規則,答案都對得上規則文字。
- **建置檔名單常數、同步清單、回退節**:已讀,無 finding。

## 實務隱患鏡頭

- **併發**:無。判定只讀被推送提交的快照(固定 sha 的 `git ls-tree` 與 `git diff`),不寫任何檔。
- **效能與資源**:新增的建置根判定逐檔最多走 64 段加集合查表,逐檔量級與既有模組那一擋相同。唯一退步是 b4 提的門檻減半。超大 diff 的新迴圈沒有截止時間檢查,但與既有 `_e2e_uncovered_modules` 同樣的處理,不另算 finding。
- **回滾**:整個提交 revert 即可,spec 的〈回退〉成立。
- **金流、對外送出、不可逆**:無。spec 已排除,我同意。

最嚴重 severity:major,blocking 共 2 條(b1、b2)。
