severity: major

沒有收到固定席。附在派工詞尾端的是計劃連結節點,逐條判:
- `Systems/lumos-cli-lifecycle` 的 ★INVARIANT★(re-inject 只覆蓋 sentinel 之間的內容)不受影響。這份設計只在沒有 `.lumos/config.json` 時寫設定骨架,另加一段健檢,不碰 CLAUDE.md 的 sentinel 區。
- `Systems/test-profile-multiplatform`、`Systems/gradle模組認法`、那篇 Issue 沒有附合約行。設計沒有改它們宣稱的行為:模組認法「資料夾裡有建置檔」沿用,`module_cmds` 的載入規則沒動。

逐節:名詞、為什麼、現況、範圍、不做、回退、依據來源已讀,無 finding。我核對過引用的函式簽名與現況說法,都符合:`_gradle_has_settings(dirpath, filenames)`、`_stack_scan_skip` 含 `build` 與 `node_modules`、`warn_soft` 與 S22 的例外寫法、單平台根固定是 repo 根、底線開頭的鍵載入時不讀。

實驗都在臨時目錄裡,用 `python3.14 -B` 載入 `scripts/lumos` 唯讀呼叫,跑完已清掉。

---

**F1 健檢 a、b 對 `run_cmd` 缺值或非字串沒有規定,整段會當掉**
severity: major
blocking: 是,照字面實作,只要有一個 Kotlin/Java 平台沒寫 `run_cmd`,每次健檢(含每次推送前)這段都改印例外,其他平台的檢查也一起丟掉。
引句:「a. **佔位字沒換**:`run_cmd` 含 `YOUR_MODULE`」
- 實測:`load_platforms` 對 `run_cmd` 不驗型別,原樣放進平台資料。
  - 平台沒寫 `run_cmd`(缺或 null)→ 值是 `None`。
  - 寫成 `123` 或 `["YOUR_MODULE"]` → 原樣傳回,`module_cmds_error` 是 `None`。
- `"YOUR_MODULE" in None` 與 `"gradlew" in 123` 都丟 `TypeError`。`["YOUR_MODULE"]` 這種清單更糟:`in` 判成真,誤報佔位。
- 載入函式明講「缺=None」是合法狀態(只掃測試、不跑殺傷力的平台沒有 `run_cmd`),不是壞設定。
- 同類:`root` 寫成數字或 null 時,`load_platforms` 丟的是 `TypeError`,不是 `ValueError`。spec 只規定 `ValueError` 印「設定讀不了」,這條會落到「跑到一半出錯」,語意不同。
- spec 沒規定 `run_cmd` 不是字串時 a、b 怎麼辦,預期值表也沒有這種列。
- file: `scripts/lumos:7305` 的 `"run_cmd": _tcfg.get("run_cmd")`,與 `scripts/lumos:7336` 的 `"run_cmd": spec.get("run_cmd"),   # guard kill 用;缺=None`。

**F2 骨架的鍵與說明欄直接放資料夾名,名字含非法 UTF-8 時 `lumos init` 寫檔崩潰**
severity: major
blocking: 是,照字面實作,`lumos init` 在沒有設定檔時會在建好 `.lumos` 資料夾之後丟 `UnicodeEncodeError`,骨架沒寫成、init 半途中止。
引句:「鍵是各個模組資料夾(相對平台根,照字串排序)」
- Linux 或 CI 上資料夾名可以含非法 UTF-8 位元組,`os.walk` 以 surrogateescape 回傳。`json.dumps(ensure_ascii=False)` 照放,`_write_lf` 轉 UTF-8 時丟例外。
- 實測輸出:`UnicodeEncodeError 'utf-8' codec can't encode character '\udcff' in position 33: surrogates not allowed`。
- spec 另有 `_ANDROID_ROOTS_NOTE` 列候選建置根的名字,走同一條路。
- 現有 C# 那條同類路徑(`_init_cs_note`)已對檔名套 `_kill_esc` 避開。這份計劃只在健檢段提到「當成外來文字處理」,init 骨架沒有。
- 另一類:鍵含 `*`、`[`、`\`、換行、控制字元或冒號的資料夾名,會原樣進骨架。使用者照說明搬進 `module_cmds` 後,`_e2e_relpath_err` 與冒號檢查會把整張表打成 `module_cmds_error`,整張不生效。骨架本身沒有任何提示。實測 `a*`、`a[1]`、`a\b`、`x\ny`、`a:b` 都被拒。
- file: `scripts/lumos:44866` 的 `_write_lf(cfg_path, _j.dumps(body, ensure_ascii=False, indent=2) + "\n")`;`scripts/lumos:44742` 的 `_init_cs_note` 對檔名用 `_kill_esc`。

**F3 深度上限從 repo 根起算,Gradle 專案在子資料夾時,init 與健檢看到的模組數不同**
severity: minor
blocking: 否,影響限於骨架少列模組;spec 已承認「超過層數的不講」,只是沒講基準不一致。
引句:「離 `root` 的層數到 `max_depth` 就不再往下」
- init 對 repo 根掃,`max_depth=6` 的額度先被 `apps/mobile/android` 吃掉 3 層。
- 該建置根底下的 `features/cart/ui/impl/x`(相對建置根 5 層、離 repo 根 8 層)不會被列進骨架。
- 健檢 c 對平台根掃(`_gradle_tree_scan(平台根)`),同一個模組看得到。
- 若剩下的模組少於 2 個,骨架整個不出現,也沒有「超過層數」提示。
- 上限 200 是對所有建置根合計後再截。平台根自己的模組沒超過 200 時,截斷提示也可能出現。

**F4 大小寫不分的檔案系統上,`buildSrc` 與設定檔的判法跟建置檔不一致**
severity: minor
blocking: 否,只有名字大小寫寫歪的資料夾受影響,結果是骨架多列或少列。
引句:「名字正好是 `buildSrc` 的資料夾與它底下全部不列」
- 在這台 macOS 實測:`BuildSrc/build.gradle` 被列成模組 `BuildSrc`。Gradle 在不分大小寫的檔案系統上會把它當 `buildSrc`。
- `Build.gradle` 與 `BUILD.GRADLE.KTS` 被 `_gradle_has_build` 判有(`os.path.isfile` 不分大小寫)。
- `Settings.gradle` 被 `_gradle_has_settings` 判沒有(拿磁碟檔名去比 `_GRADLE_SETTINGS_NAMES`,分大小寫)。
- 同一棵樹在 macOS 與 Linux 列出的結果不同,spec 沒規定比對方式。
- 重現:照 spec 規則寫的參考走訪對該目錄回 `([], ['m1', 'BuildSrc', 'm2'])`,而 `_gradle_has_settings('ci', ['Settings.gradle'])` 是 `False`。

**F5 健檢 b 對「指令自己會換資料夾」的 `run_cmd` 誤報成「跑不起來」**
severity: minor
blocking: 否,只多一行提醒、不計問題數,但訊息語氣是斷定。
引句:「`run_cmd` 裡有 `gradlew` 這個字、平台根資料夾存在、而平台根既沒有設定檔也沒有名叫 `gradlew` 的檔」
- `run_cmd` 是 `shell=True` 跑的。`cd android && ./gradlew :app:test --tests '*{method}'`、`./android/gradlew …`、`gradlew -p android …` 都能跑。這正是骨架平台根 `.` 對不上時,使用者常見的手動繞法。
- 這些寫法都含 `gradlew`、平台根又沒有設定檔,b 會印「測試指令會在這裡執行、跑不起來」,而且沒有免除寫法。
- 同類:`settings.gradle` 是符號連結時,`_gradle_has_settings` 判沒有,也會被講成「沒有 settings」。
- 〈不做〉只說 b 是推測,沒給免除條件。
- file: `scripts/lumos:34333` 的 `subprocess.Popen(cmd, shell=True, cwd=str(cwd)…`。

**F6 健檢 c 的判準讓「照骨架只搬了一列」這個最可能的錯永遠不被點名**
severity: minor
blocking: 否,spec 是明講的取捨(S5 有一列固定它),但它跟動機的落差要由編排者裁。⚠
引句:「同 c 成立那一列,但已寫 `test.module_cmds`(一列,合法)」
- 〈為什麼〉第一點與 Issue 標題「只列一個模組時別的模組安靜漏掉」說的正是「只有一個模組跑得對」。
- 骨架說明叫人「有測試的模組各搬一列」。只搬一列再刪骨架鍵,表合法、c 閉嘴,其餘有單元測試的模組仍用同一條 `run_cmd`,健檢綠勾。
- 判準只看「有沒有表」,不看「有單元測試的模組是否都在表裡」。

**F7 健檢 c 的「單元測試資料夾」會把 `testFixtures`、`integrationTest` 算進去**
severity: minor
blocking: 否,c 本來就是提醒,後果是數字偏大、點名的模組可能沒有單元測試。
引句:「`src` 底下有一個資料夾的名字被 `_srcset_name_kind` 分成本機測試」
- 實測 `_srcset_name_kind` 回「本機測試」的名字有 `testFixtures`、`integrationTest`、`loadTest`、`abTest`(A/B flavor)、`sharedTest`。
- 兩個只有 `src/testFixtures` 的模組加一個有 `src/test` 的模組,c 就印「有 3 個模組有單元測試資料夾」。前兩個沒有 `testDebugUnitTest` 會跑的測試。
- file: `scripts/lumos:95614` 的 `_SRCSET_TEST_NAME_RE = re.compile(_SRCSET_SURE_TEST_PAT + r"|[a-z][A-Za-z0-9]*Test")`。

**F8 預期值表缺上限邊界列(正好 200、正好 201)**
severity: minor
blocking: 否,是測試覆蓋的洞,不影響設計方向。
引句:「根有設定檔;`m000` 到 `m204` 共 205 個資料夾各有 `build.gradle`,`max_modules` 用預設」
- 截斷只用 205 個測。`>` 與 `>=` 寫反時,200 個誤報截斷、201 個漏報,這張表都抓不到。
- 層數那組有 6 與 7 兩列,模組數沒有對應的 200 與 201。
- 截斷時說明欄的「N 個模組資料夾」,N 是 200 還是總數,spec 沒定。

---

實務隱患逐類:
- **併發**:無。init 本來就是「檔不存在才寫」(既有行為),健檢只讀。
- **效能**:有量。
  - 我照 spec 規則 1 到 4 寫的參考走訪,4 萬個資料夾(200×200)約 3 秒,`/Users/enzo` 約 3.4 秒。
  - 健檢每次收工與推送前都會跑,走訪沒有「拜訪資料夾數」上限,只有「列出模組數」上限 200。
  - `load_platforms` 實測放行絕對路徑與 `..` 當平台根,b 與 c 會對那棵樹走到第 6 層。這是單人信賴範圍內的風險,不另列 finding。
- **資源**:無。走訪只用 `stat` 與 `scandir`,記憶體是路徑字串;c 對每個模組多一次 `scandir src`,最多 200 次。
- **回滾**:無。spec 的回退節與實際相符,骨架多的鍵不生效,revert 不留殘值。
- **符號連結、權限、迴圈**:`os.walk(followlinks=False)` 不進符號連結資料夾,指向樹外、迴圈、斷掉的都不會被走進。沒有讀取權限的資料夾整個被略過,連它自己的建置檔都不判,這是「沒列出」,不是錯。
- **壞 JSON**:`load_platforms` 讀不了時退回 C# 預設,c 段會印「不適用(沒有宣告 Kotlin、Java 的測試平台)」,語氣像沒宣告,實際是設定壞了。別的段會報壞檔,只算措辭問題,未列 finding。
- **平台根不存在**:spec 規定 b 不印、c 掃出空結果,與實測一致。
- **專案根或掃描根本身叫 `build`**:`os.walk` 對起點不套名字過濾,無影響。

blocking 共 2 條
