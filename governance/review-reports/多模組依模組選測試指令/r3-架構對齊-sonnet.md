severity: major

沒有附加段以外的目標架構段;派工詞只有「lumos 自動附加(設計審)」的節點與落點資料,我逐條對照了。四問都附對照,結論在最後。

## 發現

### F1 合約測試閘外層:新標記是第二種「說明帶原因、不套通用句」的做法
severity: major
blocking: 是
引句:「認得這個標記的地方(都是既有的、認撞名標記的同一處或隔壁)」
file: `scripts/lumos:88137`(`_bound_tests_check` 組原因句)
file: `scripts/lumos:88140`(`_non_cs`)
file: `scripts/lumos:88096`(`_cs_why` 旁路字典)
file: `scripts/lumos:88354`(`_bound_unfilterable_generic`)
file: `scripts/lumos:87669`(`_run_bound_tests` 已有 `reasons` 參數)

設計說這一處是「認撞名標記的同一處或隔壁」,但查證不成立。

- 撞名標記 `_NAME_COLLISION_TAG` 在 `_bound_tests_check` 裡沒有任何認它的地方。它的 `撞名:` 說明被當一般證不出,套「這一支跑完回成功,但…」那句(`:88138`),`_non_cs` 為真,印通用那句。
- 這一處對「某些證不出有自己的原因與修法、不套通用句、不印通用句」的既有做法,是旁路字典 `_cs_why`(傳給 `_run_bound_tests(reasons=…)`)。組句時看 `(n,p,m) in _cs_why`,要不要印通用那句看 `non_cs_unproven` 與 `cs_reason_codes`。
- C# 判定表的 `_BOUND_CS_TAG` 在這一處同樣不是靠標記認,而是靠這條旁路。
- 新設計在同一支函式裡改用「說明字串開頭是標記」來判。同一處會同時有「旁路字典」與「字串開頭」兩種寫法,而設計沒說為什麼不走 `reasons`。
- 設計的理由(比照撞名)在這個位置是錯的。
- 建議二選一:
  - 讓 `_run_bound_tests` 對表有錯的測試也填 `reasons`(必要時把欄位名去掉 cs 專屬),外層沿用既有分支。
  - 或在設計與程式註解寫明為什麼不走旁路。

### F2 推送前重跑判「要不要記漏網」:開頭比對是第三種寫法,且和撞名的處理方向相反
severity: minor
blocking: 否
引句:「不自動記漏網(跟環境沒跑起來的那幾句同樣處理)」
file: `scripts/lumos:18483`(`why not in _ENV_MISSING_WHYS`)
file: `scripts/lumos:87188`(註解:整句常數才併進 `_ENV_MISSING_WHYS`)
file: `scripts/lumos:17227`(規格閘逐支判定認標記)
file: `scripts/lumos:17291`(同檔「標記開頭 + startswith」的慣例)

- `_ENV_MISSING_WHYS` 的明文規矩是只收「整句常數、不帶變數」。
- 新說明帶平台名與錯誤訊息,放不進去。設計改用開頭比對,理由站得住:這是變數句。「標記開頭 + startswith」在規格閘那一處(`:17227`、`:17291`)本來就是同檔慣例,所以這一處不算 major。
- 但這一處會多一個第三種判法,語意也不同。
  - 撞名與 C# 的變數句(`_BOUND_CS_TAG` 加變數)不在 `_ENV_MISSING_WHYS`,推送前會被當真漏網記帳(`real=True`)。
  - 新標記卻被排除,和設計自稱的「比照撞名」方向相反。
- 設計寫了理由(設定打錯字不是下游抓到的洞)。建議把這個理由與「為什麼不併進 `_ENV_MISSING_WHYS`」寫進該處程式註解。「跟環境沒跑起來的那幾句同樣處理」這句也不精確,實際機制不同,建議改措辭。

### F3 `_GRADLE_SETTINGS_NAMES` 重複列了既有的設定檔名,且超出 gradle模組認法 的負責範圍
severity: minor
blocking: 否
引句:「查設定檔用同一支 `_gradle_build_dirs_fs`,多帶一個選填參數換檔名清單」
file: `scripts/lumos:47388`(`_ANDROID_SCAN_NAMES` 已寫死 `settings.gradle`、`settings.gradle.kts`)
file: `scripts/lumos:91428`(`_GRADLE_BUILD_NAMES` 是從 `_KT_BUILD_FILES` 導出的)
file: `docs/lumos-toolchain-knowledge/Systems/gradle模組認法.md:7`(責任欄寫「不解析 settings 檔」)
file: `docs/lumos-toolchain-knowledge/Systems/gradle模組認法.md:13`(WHY 的代價欄:範例專案、子資料夾的 Gradle 專案根都算模組)

- 專案裡已有一份列設定檔名的清單(`:47388`),新常數會變成第二份。
- `_GRADLE_BUILD_NAMES` 的先例是「從既有常數導出」。建議新常數照做:定義放前面,或讓 `_ANDROID_SCAN_NAMES` 改用它。
- 那一篇的負責範圍:
  - 只檢查設定檔存不存在,不算解析,和「不解析 settings 檔」不衝突。
  - 但「認另一個建置、把它裡面的測試檔丟掉」超出「認一支檔屬於哪個模組」。
  - 那一篇還明寫了相反的取捨:範例專案也算模組。
- 設計只說該篇記 `_gradle_build_dirs_fs`。建議同步改責任欄,或把「另一個建置」的判斷放在 test-profile-multiplatform 的主說明並連過去。

### F4 「講過了」集合:既有兩處靜音讀設定的呼叫端會把新警告吃掉
severity: minor
blocking: 否
引句:「寫法照平台根不存在的那一行警告(`_PLATFORM_ROOT_WARNED` 的作法,另開一個集合)」
file: `scripts/lumos:7031`、`scripts/lumos:7077`(原作法)
file: `scripts/lumos:99155`(靜音讀設定時備份、還原 `_PLATFORM_ROOT_WARNED`)
file: `scripts/lumos:29473`(`_kill_cfg_load` 把載入的警告接走)

- 照 `_PLATFORM_ROOT_WARNED` 的做法是對的,鄰居一致。
- 但這個集合有靜音呼叫端(`:99155`,把 stderr 導到 `StringIO` 並還原集合),否則靜音那一次會把警告「講完」。`_kill_cfg_load` 也會接走載入時的警告。
- 設計只說「另開一個集合」,沒提備份、還原。新集合若不併進 `:99155` 的備份與還原,會出現「警告被靜音吃掉、之後不再印」,和既有集合行為不一致。
- 建議設計補一句:新集合與 `_PLATFORM_ROOT_WARNED` 一起備份、還原。

### F5 `load_platforms` 往下呼叫 e2e 專屬的路徑檢查,且要改寫它回的句子
severity: minor
blocking: 否
引句:「每個鍵過既有的相對路徑規則(`_e2e_relpath_err`:非空、相對、不含 `..`」
file: `scripts/lumos:54538`(`_e2e_relpath_err` 的 docstring 與回句寫「相對專案根」)
file: `scripts/lumos:54538` 之後的呼叫端(grep 約 46 處全在 54xxx–56xxx 的 e2e 區;`load_platforms`(`:7040`)會是第一個 e2e 區以外的呼叫端)
file: `scripts/lumos:24225-24228`(`_out_clean` 的 docstring:原本 e2e 專屬、因 macrobench 往上呼叫而改成「底層共用」)

- 「不另寫第二套路徑檢查」的理由成立,我查過,全檔沒有更中性的相對路徑檢查。
- 但這會讓設定層的 `load_platforms` 依賴 e2e 區的函式,並要把它回的「相對專案根」改寫成「相對平台根」。
- 專案處理過同樣的跨區共用:`_out_clean` 就是改成「底層共用」。
- 建議在程式註解寫明這個跨區依賴與句子改寫的理由,或把函式搬、改名成中性名。我歸為 minor,因為結構方向沒有倒置,只是命名與歸屬。

### F6 殺傷力驗證「同名多模組」專用組的鍵,設計沒寫怎麼表示
severity: minor
blocking: 否
引句:「迴圈輪到這一組、記完起點記號之後逐條記一列錯誤,不開隔離樹、不量基準」
file: `scripts/lumos:31709`(`groups.setdefault(...)` 以平台名分組)
file: `scripts/lumos:31720-31725`(迴圈內 `marks.append`、`_kill_err_all`)
file: `scripts/lumos:29535`(`_kill_err_all(results, plist, plat, detail)`)

- 錯誤列放迴圈裡、起點記號之後記,和「平台不在設定裡」「`nw_why`」同位置,同用 `_kill_err_all`,一致。
- 同一個平台根只查一次未提交變更用 set 去重,也一致。
- 未對齊的只有分組鍵:一般組是 `(平台, 模組或 None)`,專用組要有第三種值。設計只說「專用的一組」,沒說用哪個哨兵,也沒說結果列的 `module` 欄在這一組填什麼。
- 實作者可能自己發明第二種表示。建議設計明寫,例如 `(平台, "<同名多模組>")`,並要求它不進 `marks` 的模組欄。

### F7 落點:lands_in 少了兩篇要新增 WHY 的節點
severity: minor
blocking: 否
引句:「[[Systems/代碼審修正關卡]]:同樣沒有講這個判斷的段落,新增一行 WHY」
file: `docs/lumos-toolchain-knowledge/Projects/多模組依模組選測試指令_計劃.md:10-14`(`lands_in` 只列 test-profile-multiplatform、bound-tests-gate、guard-kill、gradle模組認法)
file: `docs/lumos-toolchain-knowledge/Systems/規格閘.md:7`(責任欄含「綁的測試真跑、相依回歸」)
file: `docs/lumos-toolchain-knowledge/Systems/代碼審修正關卡.md:6`(責任欄含「紀錄裡的測試在修正後是綠的、受波及合約測試全綠」)

- 落點的選擇本身合理:這兩篇的負責範圍收得下「逐支看實際指令」的 WHY。
- 但〈筆記與說明同步清單〉要在這兩篇新增 WHY,`lands_in` 沒列。專案規矩是計劃寫 `lands_in`(現況落在哪幾篇)。

## 四問

1. **分層與依賴方向**:大致對齊,有兩處需注意。
   - 對齊:共用查法放在 `_run_bound_tests`、`cmd_guard_kill` 底下,依賴方向是閘呼叫共用函式,沒有倒置。`_gradle_build_dirs_fs` 抽自 `_gradle_module_candidate`,和 `_gradle_build_dirs_at`(`:91433`)形成檔案系統對提交樹的成對結構,一致。
   - 不對齊:`load_platforms` 呼叫 e2e 專屬的路徑檢查(F5),新「講過了」集合與靜音呼叫端的互動(F4)。
   - ⚠ 交編排者:鍵大小寫要比對磁碟實際名字,全檔沒有可重用的函式。`samefile`(`:18059`)只判兩條路徑是不是同一個檔;`_plan_tree_resolve` 的 fold 比對的是 HEAD 樹,不是磁碟。這一條沒有既有做法可對,不判不一致。

2. **命名與錯誤處理**:大致對齊。
   - 對齊:
     - `_platform_*` 前綴有鄰居(`_platform_cov_flag`、`_platform_compile_flag`、`_platform_name_files`、`_platform_profile_of`)。
     - `(清單, 錯誤)` 與 `_kill_cfg_load` 的 `(資料, 原因)`、`_run_bound_tests` 的 `(results, err)` 同形。
     - 具名排序表照 `_PLUGIN_RANK`、`_SECEV_RANK` 這類的寫法。
     - 空窗期提示接在「基準不綠」那一列說明尾端,和 `cr_red` 的 `"".join(f";{w}" …)`(`:31811` 附近)同形。
     - 查不到就吞例外與 `_bound_cs_hints`(`:88380` 一帶)同做法。
     - 提示常數建議用 `_…_HINT` 命名,和 `_CHOICE_TREAT_NO_TESTS_HINT`(`:31187`)一致。
   - 不對齊:F3(常數重複)、F2(標記判法)。
   - 表有錯記進平台資料、不丟例外,是設計自己承認的「第二種做法」。我查證理由成立:`_run_bound_tests` 對 `ValueError` 回 `None, "config platforms 壞"`(`:87686`),外層當作沒有設定。不算 major,建議照設計寫的把理由放進 `load_platforms` 的註解。

3. **有沒有引入第二種做法**:有一處。
   - F1 是 major:`_bound_tests_check` 的原因句與通用句判斷,已有旁路字典做法,設計另用標記字串,且「比照撞名」的理由在該處不成立。
   - 其餘有第二種做法跡象的(F2、F5、F6)設計寫了理由或理由站得住,列 minor。
   - 規格閘逐支判定多認一個標記(`:17227`)是照既有寫法,對齊。

4. **落點合不合理**:大致合理,有兩處小缺口。
   - test-profile-multiplatform(沒寫負責範圍,設計順手補):合理。
   - 規格閘、代碼審修正關卡各新增 WHY:責任欄收得下。
   - gradle模組認法只記 `_gradle_build_dirs_fs` 的新參數:要同步改責任欄(F3)。
   - `lands_in` 少列兩篇(F7)。
   - 不需要另開新篇。

不對齊共 7 條,其中 major 1 條。
