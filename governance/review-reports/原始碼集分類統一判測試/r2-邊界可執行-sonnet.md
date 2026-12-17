severity: major

## 逐節讀完的結果

- 〈名詞〉〈為什麼〉〈PRIOR-ART〉〈現況〉〈範圍〉:已讀,只有下面的 finding。
- 〈名字規則〉:已讀,無 finding。我用 python3.14 實算了預期值表 S1 的名字分類,跟正規式一致。
- 〈逐個呼叫點〉〈不變的幾處怎麼釘〉:有 2bj1 到 2bj6。
- 〈同步清單〉〈不做〉〈回退〉:已讀,無 finding。
- 〈實務隱患〉:有 2bj1、2bj3。
- 預期值表:S1、S5 的數字我實算過,都對。S2 的格子數也對:28×7+6+6+12+7+2+28=257。S3、S4、S6、S8 的問題見下面各條。

## findings

### 2bj1 風險分級會從 high 掉到 standard,「代碼審席照派」不成立
severity: major
blocking: 是。〈實務隱患〉第一條接受 `abTest` 這類誤認的理由建立在一句不實的話上,實作者和日後審查者都會照這句話判斷。

引句:「風險分級不會因此變成 light(分級看的「有沒有程式檔」沒改),代碼審席照派,審查席照樣看得到這支檔的差異。」

我造了一個暫存 git 專案來重現。

- 輸入:新分支只新增 `app/src/abTest/kotlin/a/B.kt`,內容是 `db.execSQL("INSERT INTO t VALUES (1)")`。
- 現況:`_pitfall_diff_collect` 回 `tier=high`,理由是「命中風險型樣或新告警」,`claims` 帶這支檔。
- 照新規則:`abTest` 被認成本機測試,`scan_ok` 讓 `claims` 變空。`_pitfall_tier` 只剩 `_is_code_file` 那一關。`_is_code_file` 不帶版面資訊,所以仍判成程式檔,分級掉到 `standard`。
- 沒掉到 light 這點,spec 說對了。
- 但推送閘只對 `high` 要求代碼審留痕,`standard` 直接放行。
- `_TIER_ROSTER` 的編制也不同:high 是五鏡頭的小組(panel),standard 是單一審查員(single)。
- 所以「照派」是錯的:誤認發生時,這支檔原本會擋推送的代碼審關卡整個消失。
- spec 的 S3、S5 都沒有測分級。
- 修法:把後果改寫成「high 可能降成 standard,推送閘不再要求代碼審」,重新裁一次接受與否。或者讓 `claims` 的掃描對「只靠名字認出的測試」不跳過。

file: `scripts/lumos:80972-80986` `_pitfall_tier` 先判 claims 再判 `_is_code_file`
file: `scripts/lumos:104263` `if tier != "high" or mech_only:` 非 high 直接回「不擋」
file: `scripts/lumos:28047` `_TIER_ROSTER` 的 `("code","high")` 與 `("code","standard")` 席位不同

### 2bj2 S3 的 `_pitfall_diff_collect` 那一列,`claims` 欄位永遠是空的,三處 `scan_ok` 沒有紅燈
severity: major
blocking: 是。實作者漏換任何一處,預期值表照樣全綠,而風險型樣照掃正是這份計劃的主要目的。

引句:「回傳的 `situation_segments` 沒有任何一段的檔是這支;`claims` 裡沒有這支檔;`stack_questions` 是空的」

- 該列的輸入是 `GlobalScope.launch { }`,它不在 `_PITFALL_DIFF_PATTERNS` 裡。
- 我實跑確認:改之前 `commonMain` 和 `commonTest` 兩個提交的 `claims` 都是 `[]`。所以「`claims` 裡沒有這支檔」改前改後都成立,這個斷言紅不起來。
- 有效的只有 `situation_segments`(經 `_kt_sit_path_ok` 的呼叫端)和 `stack_questions`(經 `for f in added` 那個迴圈)。
- 原本逐行呼叫 `_stack_changed_ok` 的三處,只有第三處(掃 claims 的那個條件)是直接影響 `claims` 的唯一一處。
  - 第一處(刪除行收進 `changed_lines`)與第二處(新增行收進 `changed_lines`、`added_lines`)被後面兩個迴圈擋掉。
  - 但 `added_lines` 還會直接餵給 `_tension_candidates_into`,那條路上沒有第二道過濾。
- 這三處任何一處忘了改成 `scan_ok`,S3 都不會紅。
- 修法:這一列改用會中型樣的行,例如 `db.execSQL("INSERT INTO t VALUES (1)")`。改前 `claims` 有這支檔(我實測,tier=high),改後為空。另補一列驗 `_tension_candidates_into` 的輸入。

file: `scripts/lumos:81518`, `scripts/lumos:81527`, `scripts/lumos:81534` 三處呼叫 `_stack_changed_ok(cur_file, vend_skip)`
file: `scripts/lumos:81551-81570` 後面的三個迴圈,已有測試樣式過濾

### 2bj3 實機驗收是唯一不要求語言資料夾、不限副檔名的一支,擴散面比〈實務隱患〉寫的大
severity: minor
blocking: 否。已承認並附回頭條件;這條只是補充承認得不夠具體的地方。

引句:「實機驗收(沒寫 `exclude` 的專案):改它不要求重跑實機;它所在的模組沒列進 `app_dirs` 時,漏列模組檢查也略過它。」

- 我驗了:`app/src/abTest/res/layout/a.xml` 與 `app/src/abTest/AndroidManifest.xml` 現在 `_e2e_scope_hit` 都回 `('app', True)`,也就是在範圍內。
- 新規則下兩者都會被排除。以 Test 結尾的風味,它的 res、assets、manifest 是 App 真的會打包的 UI 變動,而這正是實機驗收要擋的東西。
- 〈實務隱患〉第一條的敘述以 Kotlin 檔為主,沒講這一支把資源也排掉。
- 逃生口 `exclude` 的描述是對的。我在 `scripts/lumos:58152` 確認 `"exclude" not in e2e` 才用預設排除。
- 建議補一句,說明這一支排掉的是整個資料夾。

file: `scripts/lumos:58129-58132` 現行 `_e2e_default_excluded`
file: `scripts/lumos:59385` `_e2e_gate_modules` 的第二個呼叫端

### 2bj4 每支檔有家的旁證不看語言資料夾,傳統 Java 版面會把 spec 自己舉的反例認成測試
severity: minor
blocking: 否。需要的版面少見,放著只是多漏一個提醒。

引句:「傳統 Java 版面把 `src` 當原始碼根、頂層套件直接放底下(`src/loadTest/Runner.java` 是套件 `loadTest` 的正式碼)」

- 風險掃描那一家靠語言資料夾擋掉這個反例。每支檔有家照 spec 字面不要求語言資料夾,只靠旁證。
- 旁證成立的條件是:同模組 `src/` 底下有名字規則認的正式碼原始碼集含 `.java`。
- 輸入:`src/main/Main.java`(套件叫 `main`,簡單專案或教學專案常見)加 `src/loadTest/Runner.java`。
- 照字面算:`main` 是正式碼、`loadTest` 是本機測試,`.java` 在聯集內,模組 `src` 有同副檔名的正式碼,所以 `Runner.java` 被認成測試而不要求有家。
- 〈名字規則〉為這種版面專門加了第三條件,每支檔有家那條路卻沒有同等保護,〈實務隱患〉也沒列。
- 要補:承認並附回頭條件,或在旁證裡加「該路徑的下一段是語言資料夾,或同模組正式碼也在語言資料夾下」。

### 2bj5 S4「函式本體逐字相同加雜湊」做得出來,但釘在會一直被合理修改的函式上
severity: minor
blocking: 否。可做,只是日後維護成本高,而且釘不到真正的依賴。

引句:「讀主程式原始碼(語法樹):`_stack_changed_ok` 的函式本體跟主線 `1e7378ab1` 那一版逐字相同(測試裡留那一版本體的雜湊)。」

- `1e7378ab1` 是這個分支的祖先,而且 `scripts/lumos` 自那版起沒變,所以雜湊能算出來。
- 這支函式的說明文字帶著 2026-08-05、08-11、09-10、11-05 四個日期,表示它幾個月就被合理改一次。改了就要重算雜湊、改測試總檔(測試總檔改動要先簽名)。
- 同一份 spec 已經用「四支路徑乘兩種保留集合」釘住行為,逐字比對的雜湊是多餘的一層。
- 這個雜湊也釘不到真正決定「送檢範圍不變」的依賴:`_PITFALL_DIFF_TEST_PAT`、`_PITFALL_DIFF_SKIP_EXT`、`_RULEPACK_SAMPLE_RE`,它們都在函式本體外面。
- 建議:拿掉雜湊,只留行為斷言。要留就寫明雜湊算的是 `ast.get_source_segment` 還是 `ast.unparse`,以及誰、何時可以更新它。

### 2bj6 S6 的守衛有三個缺口
severity: minor
blocking: 否。守衛能用,但字面寫的比實際抓得到的多。

引句:「`_TEST_PAT` 與 `_CHOICE_COV_TEST_SRCSET_RE` 這兩個名字 不應 還在」

- **子字串**:`_PITFALL_DIFF_TEST_PAT` 裡就含有 `_TEST_PAT`,目前原始碼裡有 16 處。預期值表寫「在原始碼裡搜不到」,用文字搜尋永遠不成立。只有用語法樹的 Name 節點才成立,要寫明。
- **模組層級別名**:語法樹只收「函式本體裡出現名字」的函式。我實跑確認現在 10 個函式有用到,改完剩 4 個,這部分可行。但模組層級的 `_X = _PITFALL_DIFF_TEST_PAT` 不在任何函式裡,守衛抓不到。這正是「另起別名」最自然的寫法,而 spec 的反例只測函式內的。
- **成本**:`ast.parse(scripts/lumos)` 我實測約 7 秒。S6 在記憶體裡改兩種寫法再各跑一次,若各自重新解析是三次約 20 秒。解析一次再在樹上改就好。

另外,S6 第三小列寫「`dirs` 列的資料夾名」,沒講要不要含排除清單。目前 Kotlin、Java 兩棧的排除清單都是空的,所以現在沒影響。

### 2bj7 S8 照字面缺實驗專案副本是哪一份、新舊工具怎麼跑
severity: minor
blocking: 否。補上就能跑。

引句:「第一批實跑用的實驗專案副本(已有工具設定與圖譜)」

- `/Users/enzo/harness/lumos-android-lab-multimodule` 沒有 `.lumos/` 也沒有 `docs/`。
- 有工具設定與圖譜的是 `/Users/enzo/harness/lumos-android-lab-multimodule-s9`。它的 `app/src/testDemo/kotlin/lab/mm/app/DemoCouponTest.kt` 已經存在。
- 這個 lab 本來就有一支 `testDemo` 的檔,舊版 doctor 的「沒家」清單可能已點名它,「點名它」會分不清是新增的還是原有的。
- spec 沒寫「用哪個副本」,也沒寫「新版、舊版各用什麼指令對這個副本跑」。
- 要寫明:`python3.14 <改後的 repo>/scripts/lumos`,以及在 `1e7378ab1` 開的工作樹的 `scripts/lumos`,各自在副本裡當 cwd 跑。
- 「點名」應該改成對新增那支檔的路徑逐字比對,不要只看有沒有出現在輸出裡。

## 逐項查證的結論

**不改的函式有沒有被間接影響。**
- `_stack_changed_ok`、`_arch_code_file`、`_testmap_is_test` 的本體與它們用到的名字都沒變。`_is_code_file` 不帶版面資訊,旁證條件不成立,答案與改前相同。S4 的幾組輸入我在現況程式上實算:`_stack_changed_ok` 回 [假,真,真,真],保留集合含 kt 時全真;`_arch_code_file` 回 [真,真];`_nodehome_is_test` 不帶版面回 [假,假,假,真]。這幾組與 spec 寫的一致。
- `_nodehome_layout` 的共用呼叫端(每支檔有家、路由證據、重讀補測試檔、存量漂移、選擇點)都只把結果傳給 `_nodehome_is_test`,沒人直接讀第二格,所以改語意不會出事。
- `_e2e_default_excluded` 的兩個呼叫端,範圍判斷與漏列模組檢查,spec 都提到了。算指紋也走 `_e2e_scope_hit`,沒有第二套。
- `_stack_platform_excluded` 與 `_impact_decision_rows` 改用 `_scan_test_path` 後方向一致。

**「原本的答案或新分類」是否真的只會多認。**
- 每支檔有家的第二條:名字集合是超集,副檔名聯集等於原本兩棧各自的 `{.kt,.java}`,旁證從 `src/main` 擴成所有正式碼原始碼集,也是超集。
- e2e 與 `_choice_is_test` 用 OR,也是超集。
- 實質多認的名字:選擇點只多 `androidTest[A-Z]*`。

**反方向(其實是測試、仍被當正式碼)。**
- spec 的〈不做〉與〈實務隱患〉已列:`uiTests`、`smokeTests`、`it`、`e2e`、`integration-test`、`androidUnitTestDebug`、`screenshotTestDebug`、非 `kotlin`/`java` 的語言資料夾、測試專用模組、自改位置的原始碼資料夾。
- 我想到的常見長相都在上面,沒有額外的。

**歷史反例的變形。**
- `LoadTests/` 的變形 `src/loadTest/helper.py` 靠副檔名聯集擋掉。
- `src/androidTest/*.py` 靠副檔名擋掉,S3 有一列。
- A/B 測試模組 `ABTests/` 的變形就是 `abTest` 風味,已承認但後果不完整(2bj1、2bj3)。
- `scriptsTests/*.cs` 不經 `src/` 這條,不受影響。
- 傳統 Java 版面的變形見 2bj4。

**升級當下的一次性影響。**
- 實機驗收指紋、`choice.skip_dirs` 設定檢查,spec 都寫了,我檢查後覺得完整。
- 每支檔有家:升級後原本已有家的 `commonTest` 等檔變成不用家。我查了 doctor 的 S8 到 S11,沒有「列了不需要家的檔」之類的多餘或失效點名,所以舊筆記不會被點名。
- 另外會變的是存量漂移的測試語料與重讀筆記補進來的測試檔。spec 在逐個呼叫點的表格裡提到,但沒放進〈回退〉的一次性清單。這不影響結果,只是清單不完整。

**效能與資源。**
- 新函式全是線性字串運算。`_nodehome_layout` 多的是只在 `src` 位置呼叫一次名字規則。十萬條路徑、兩百層 `src`、十萬層 `src` 都是線性。
- 名字規則的正規式在超長名字上也是線性回溯,沒有 ReDoS。
- 逐行問 `scan_ok` 會對同一支檔重算。spec 已排量測,可以順便改成每檔算一次,不是缺陷。
- 資源、金流、對外送出、不可逆:無,新函式不碰檔案、設定或帳本。

**Windows 路徑與大小寫不分的檔案系統。**
- 無。git 路徑一律用 `/`。大小寫有別是刻意的,認不出時方向是多查而不是少查。

**回退。**
- 整個提交 revert 沒問題。只是 2bj1 的分級降級是靜默的,不留帳。

最嚴重的 severity:major;blocking 共 2 條(2bj1、2bj2)。
