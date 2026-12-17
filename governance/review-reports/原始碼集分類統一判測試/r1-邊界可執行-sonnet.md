severity: major

我逐節讀完 spec,對照程式現況查證,另以 python3.14 載入 `scripts/lumos` 實算,並在 `/tmp/lumos-seat-work/原始碼集分類統一判測試/邊界可執行-sonnet/` 的臨時 git repo 跑了 `_pitfall_diff_collect`。

**各節結果**
- 〈名詞〉〈為什麼〉〈需求原話〉:已讀,無 finding。
- 〈現況〉:七列判法與新增告警閘的現況描述屬實。
- 〈範圍〉〈做法〉:原則「原本的答案,或共用分類說是測試」成立,但有 bj1、bj3、bj5。
- 〈新增告警閘不變怎麼釘〉:S4 四組答案以現行程式實算屬實(假、真、真、真),只有 bj9 的小處。
- 〈回退〉〈實務隱患〉:有 bj1、bj2、bj6、bj10、bj11。
- 預期值表與驗收條款:S2 的 13/5/9 計數屬實,S5 的七路徑五判斷與「三十四格」屬實,有 bj4、bj7、bj8。

**查證後沒有問題的項目**
- S5 九處加別名一處,共十處改叫新函式,函式名與語法樹實測一致。
- `_rg_is_test_path` 與 `_tg_kind` 的認定範圍確實包住 `_srcset_is_test_code`。
- 其他語言(Python、TypeScript、Swift、C#、Go):新規則的測試碼判定要求 `.kt` 或 `.java`、`kotlin` 或 `java` 語言資料夾,所以這些專案不受影響。
- Windows 路徑與大小寫不分:git 路徑一律用 `/`,`_e2e_norm` 不動斜線方向,無額外洞。
- 效能:四十萬次呼叫 0.29 秒,五萬層 `src` 路徑 0.02 秒,兩百萬字的單段名稱 0.01 秒,不是問題。
- 對 spec 說「不改」的五支:測試防竄改、Room 守衛、測試骨架、架構測試範本、測試品質掃描,都不經過被改的四支判法,沒有間接變動。

**bj1** 產品風味名剛好以 `Test` 結尾(例如 `abTest`)的實務隱患,後果列得不完整,而且除實機驗收外沒有逃生口。
- 輸入:只改 `app/src/abTest/kotlin/…`(這是正式碼)的提交。
- 路徑:新規則把它判成本機測試,於是
  - `_pitfall_tier` 的「沒有程式檔」成立,分級判成 light;
  - light 的代碼審編制只有「架構對齊」一席,standard 多一席「單reviewer」(`_TIER_ROSTER`);
  - 小改動閘的 `_sc_diffusion` 不計它的檔數、目錄數,也不查落點;
  - `_test_suite_for_range` 的 `light_ok` 跟著變;
  - `_e2e_gate_modules` 對「沒列進 `app_dirs` 的模組」裡這類檔不再擋。
- 壞在哪:spec 只列「風險掃描、棧別題、每支檔有家、實機驗收預設排除」。「少一席單reviewer、小改動閘放寬、漏列模組檢查放行」都沒寫,處置只講實機驗收的 `exclude`。
引句:「風險掃描、棧別題、每支檔有家、實機驗收預設排除都會跳過它。」
file: `scripts/lumos:80982` `_pitfall_tier` 用 `_is_code_file` 判「沒有程式檔」就回 light。
file: `scripts/lumos:28067` `_TIER_ROSTER` 的 light 只有「架構對齊」一席。
file: `scripts/lumos:18248` `_sc_diffusion` 的檔數與落點只算 `_is_code_file` 為真的檔。
file: `scripts/lumos:59385` `_e2e_gate_modules` 對沒寫 `exclude` 的設定,預設排除的檔直接略過。
severity: major
blocking: 是,不補全後果與逃生口,實作者會照一份不完整的隱患清單做決定,正式碼改動被降成沒有代碼審席。

**bj2** RETIRE-IF 的觸發條件在這種失敗下不可能被觸發。
- 輸入:風味 `abTest` 被安靜跳過。
- 壞在哪:條件要「治理帳與問題單連續出現兩筆回報」,但安靜少查沒有訊息可供回報。唯一可依賴的是 2027-03-31 的 REVISIT。
引句:「RETIRE-IF: 這支共用分類在治理帳與問題單裡連續出現兩筆」
severity: minor
blocking: 否,不影響實作,只是回頭條件形同虛設。

**bj3** 實機驗收的逃生口是全有或全無。
- 輸入:專案為了讓 `abTest` 被算進指紋而寫 `exclude`。
- 路徑:`_e2e_scope_hit` 與 `_e2e_gate_modules` 都是 `"exclude" not in e2e` 才用預設排除。一寫 `exclude`,`src/test`、`src/androidTest` 與所有變體測試資料夾的預設排除一起消失。
- 壞在哪:專案得把每個測試資料夾手列進 `exclude`(前綴比對,沒有萬用字元)。spec 沒講這個代價。
引句:「實機驗收可以用 `exclude` 自己列」
file: `scripts/lumos:58152` 預設排除只在 `"exclude" not in e2e` 時生效。
severity: minor
blocking: 否,有逃生口只是代價沒講。

**bj4** S3 第一列在預期值表裡的預期無法成立。
- 輸入:`commonMain` 與 `commonTest` 各新增一行 `GlobalScope.launch { }`。
- 我實跑(現行程式):`claims` 兩種情況都是空的,`stack_questions` 以棧(`kt`)為鍵、看不出檔案。只有 `situation_segments` 帶 `file` 欄(同時含兩支檔)。
- 壞在哪:照字面斷言 `claims` 指到 `commonMain`,改前改後都不成立;斷言 `claims` 為空則改前就是綠的。要紅綠分明,應只提交測試檔那一支,並斷言 `situation_segments` 與分級。
引句:「風險型樣與棧別題只指到 `commonMain` 那支;`commonTest` 那支不出現」
severity: minor
blocking: 否,測試作者一跑就會發現並改寫。

**bj5** 「認的名字完全相同」這句不精確。
- 輸入:`testMain`、`androidTestMain`。
- 路徑:`_srcset_name_kind` 的順序 1(以 `Main` 結尾)先於測試規則,回正式碼。舊的 `_CHOICE_COV_TEST_SRCSET_RE` 對它們 `fullmatch` 成功。
- 壞在哪:`_choice_cov_test_srcset` 對這兩個名字從真變假,也就是更動了「算覆蓋時跳過的資料夾」。S1 沒列這兩個名字。實務上少見,但 spec 自稱答案不變。
引句:「認的名字跟舊正規式完全相同,只是不再自己留一份」
file: `scripts/lumos:97942` 舊正規式 `(?:test|androidTest)(?:[A-Z]\w*)?|[a-z][A-Za-z0-9]*Test`。
severity: minor
blocking: 否。

**bj6** `choice.skip_dirs` 的補救說明漏了一個前提。
- 路徑:`_choice_skip_dirs_at` 讀的是範圍起點與主線分叉點那一版的設定。
- 壞在哪:在分支上刪掉那一項沒有用,要先合進主線。在那之前,每個分支的推送都「全部照挑」並印警告。
引句:「那個鍵會被判不合法、這次不用(全部照挑,訊息會講原因);把那一項刪掉就好」
file: `scripts/lumos:95460` `_choice_skip_dirs_at` 只讀可信版本。
severity: minor
blocking: 否。

**bj7** S8 的實跑步驟照字面做不出來。
- 輸入:`/Users/enzo/harness/lumos-android-lab-multimodule`。
- 現況:該專案有 `app/src/demo`、`app/src/testDemo` 等資料夾,但沒有 `.lumos/`,所以沒有 e2e 設定、沒有圖譜。
- 壞在哪:實機驗收那一項沒有 e2e 段時新舊兩版都回 not-required,「不因它要求重跑」會空洞通過。每支檔有家也需要先建圖譜。spec 沒寫前置設定。
引句:「同一個副本用改之前的工具跑,三者至少有一項會點到它」
severity: minor
blocking: 否。

**bj8** S5 第二列的寫法與規格的測試品質要求衝突,理由段也落空。
- 壞在哪:要求把改之前的判法「寫成測試裡的對照函式」。這等於在測試裡重抄 `_testmap_is_test`、`_nodehome_is_test`、`_choice_is_test` 與 e2e 排除的舊實作,是把實作重寫一次的測試。改成像第一列那樣把改之前的答案凍成表即可。
- 另外,〈做法〉說「由左到右認到就停」可避免 `main/java/a/src/test/…` 被認成測試,但因為是「原本的答案或新分類」,S5 第六條仍是全真,這個好處在結果上落空。
引句:「改之前的判法(字面樣式、舊的排除條件,寫成測試裡的對照函式)說是測試的」
severity: minor
blocking: 否。

**bj9** 效能段的前提不成立,但數字無害。
- 壞在哪:`_stack_changed_ok` 在 `_pitfall_diff_collect` 裡逐「差異行」呼叫(每行三次),不是逐檔。預計的「十萬條路徑」量法量不到這個乘數。我實測四十萬次呼叫 0.29 秒,所以無害,只是描述要改。
引句:「呼叫點原本就逐檔呼叫,不多開迴圈」
file: `scripts/lumos:81518` 加 `:81527`、`:81534` 逐行呼叫 `_stack_changed_ok`。
severity: minor
blocking: 否。

**bj10** 升級當下的一次性影響,測試地圖索引沒有機械提醒。
- 路徑:`.lumos/testmap.json` 只認 `version == 1` 並以提交先後判陳舊。升級後舊索引仍被當有效,裡面把變體測試檔當正式碼的邊不會失效。
- 壞在哪:spec 只寫「重建一次」,沒有偵測也沒有提示。
- 其他升級影響我查到的:實機驗收指紋與 `choice.skip_dirs` 已寫。守的測試所在檔的雜湊在 `androidTest*` 裡會從「?」變成真值,但舊的「?」本來就一律當過期,所以不算新風險。
引句:「測試地圖的索引是建出來的檔,升或退之後重建一次」
file: `scripts/lumos:82789` 陳舊判定只看提交祖先,沒有索引版本與判法版本。
severity: minor
blocking: 否。

**bj11** 〈不做〉與〈實務隱患〉漏列幾種「其實是測試、卻仍被當正式碼」的常見長相。
- 輸入(這裡的語言資料夾與連字號名稱無法確認是否屬實,故標 ⚠):
  - `src/integrationTest/groovy/…` 與 `src/it/scala/…`:語言資料夾不是 `kotlin` 或 `java`。
  - `src/integration-test/java/…`:連字號名稱。
  - 舊版面的 KMP/Android 變體名如 `androidUnitTestDebug`:⚠ 我抓 Kotlin 官方文件確認不了有沒有這種名字。
- 壞在哪:這幾種改後仍判正式碼。spec 的「四種」清單只有一句「語言資料夾不是 kotlin 或 java」而且例子只舉「直接放在原始碼集底下」。
引句:「認不出來、照原本判法(多問,不少查)的四種」
severity: minor
blocking: 否。

**圖譜節點逐條判**(只有計劃連結的五個)
- `Systems/gradle模組認法`:不影響,`_gradle_module_of` 與模組認法沒被改,只多新增共用分類。
- `Systems/pitfalls-code-loop`:會影響。對正式碼被誤認成測試的專案,代碼審分級可能降為 light(見 bj1)。
- `Systems/每支檔有家`:行為按 spec 所述變寬,方向是不要求測試檔有家,與節點宣稱相符。
- `Systems/android-e2e-acceptance`:會影響。預設排除變寬,漏列模組檢查也跟著放行(見 bj1、bj3),節點要補。
- `Systems/規格閘`:會影響。小改動閘的擴散與落點判定經 `_is_code_file` 受牽動(見 bj1),選擇點判法補一句不夠。

最嚴重 major,blocking 共 1 條(bj1)。
