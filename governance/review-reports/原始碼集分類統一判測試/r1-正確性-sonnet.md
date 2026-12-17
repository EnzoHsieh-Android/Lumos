severity: major

沒有附到節點。〈名字規則〉、〈逐個呼叫點〉和預期值表 S1、S3、S5 我都照字面實作並實跑過。我在 repo 的臨時 clone 裡套上 spec 的全部改法,跑了 `-k` 子集。`nodehome`、`e2e`、`choice` 三組跑得太久,我中途停掉,沒有結果,所以那三塊的既有測試會不會紅沒驗到。

## 各節結果

- 名字規則:S1 預期值表每一列都跟我的實作一致,沒有不一樣的格子。
- 實機驗收預設排除:S3 的 `_e2e_scope_hit`、`_choice_skip_dir_ok`、`_choice_cov_test_srcset` 三列,以及 S4 的前兩組四檔答案,都跟實算相符。
- S5 預期值表:拿改之前的程式算,七條路徑乘五支判斷,答案都對得上。
- 語料:我實跑時 `t_android_layout_corpus` 清單裡的 45 格已答對、風險掃描 15 格還沒動,合起來 60,跟 spec 的算術相符。
- 新舊程式碼對照、`_PITFALL_DIFF_TEST_PAT` 的十處直接使用點、`_stack_changed_ok` 的呼叫端:都跟 spec 的宣稱一致。
- 效能:每次呼叫約 0.6 微秒,最壞情形(路徑裡有 200 個 `src`)約 70 微秒,不是問題。
- 交叉引用:都存在。「主線 1e7378ab1」是真提交,而且在本機 main 的前方。
- 計劃檔頂部 front matter 的 `lands_in`:五篇節點都存在,已讀,無 finding。

## Findings

**zq1**
`_arch_code_file` 被改成呼叫 `_scan_test_path`,但 spec 沒提到它也被舊檔清單產生器 `_arch_tpl_legacy_file` 呼叫。改後,`src/androidTest/java/…/B.kt`、`src/testFixtures/java/…/F.kt`、`src/integrationTest/java/…/I.kt` 會從 `lumos arch` 範本產生的舊檔清單掉出去。
- 我實跑:`_arch_tpl_legacy_file` 對這三支原本回真,改後回假。
- 既有測試 `t_arch_template_android_legacy_modes` 在我的實作下紅了 2 條斷言。它手寫的期望清單含 B.kt 與 F.kt,docstring 還說「漏掉 androidTest、testFixtures 就是壞」。
- spec 的〈既有測試要跟著改的〉只列了兩支測試,這支沒列。
引句:「每支檔有家經由測試地圖那一支跟著變寬。逐點的改法與效果見〈做法〉的〈逐個呼叫點〉。」
引句:「測試釘住直接用 `_PITFALL_DIFF_TEST_PAT` 的地方只剩列名的幾處」
file: `scripts/lumos:80505` 舊檔清單判法 `_arch_code_file(f) or (f.endswith(".kt") and not _arch_tpl_konsist_test(f))`
file: `scripts/test_lumos.py:121136` 這支測試手寫期望清單,含 androidTest 與 testFixtures
severity: major
blocking: 是。照 spec 字面實作會有一支既有測試紅,範本產生器的輸出也會改變,spec 沒寫這個後果,實作者會漏改測試與筆記。

**zq2**
〈逐個呼叫點〉最後一列和 PRIOR-ART 都宣稱順序 2、3 認的名字跟舊 `_CHOICE_COV_TEST_SRCSET_RE` 完全相同,所以 `_choice_cov_test_srcset` 的效果是「沒有」。這不成立。順序 1 排在最前面,名字以 `test` 或 `androidTest` 開頭、又以 `Main` 結尾的(例如 `testFooMain`、`androidTestDebugMain`)會先被判成正式碼。舊正規式認它是測試。
- 我窮舉比對 184 個組合名字,差異全部是這一類。
- 影響:這種資料夾在選擇點算覆蓋時,從「跳過」變成「納入」。
引句:「順序 2、3 合起來認的名字,跟現有的 `_CHOICE_COV_TEST_SRCSET_RE` 完全相同」
severity: minor
blocking: 否。真實專案幾乎不會出現這種名字,但寫「沒有」會讓 S3 的「認的名字不變」少一條要釘的反例。

**zq3**
spec 在名詞說變體的名字是「基本名後面接首字大寫的變體名」,但規則只讓 `test`、`androidTest` 兩個基本名可以接變體。Kotlin 跨平台的新舊版面變體資料夾沒被認得:`androidUnitTestDebug`、`androidInstrumentedTestDebug`、`androidAndroidTestDebug`。Kotlin 文件的命名規則是 `targetName` + `AndroidVariantType`,但我沒查到這幾個名字在文件裡的明文列舉,所以標 ⚠。
- 這些名字會回 None,維持現狀,不會答錯。
- 但〈實務隱患〉「認不出來的四種」沒列這一種。
引句:「名字是基本名後面接首字大寫的變體名(`testDemoDebug`、`androidTestDemo`)」
severity: minor
blocking: 否。方向是多問,不是少查,只是漏了一條已知限制。

**zq4**
`_srcset_kind` 從左到右「認到就停」,頂層資料夾叫 `src` 時,第一個 `src` 後面的模組資料夾名若剛好長得像測試,會被誤認。例如 `src/testApp/src/main/kotlin/X.kt` 的第一個 `src` 後面是 `testApp`,回本機測試,不會往右走到 `src/main`。
- 影響只在實機驗收預設排除這一格,因為它不要求語言資料夾。
- `_srcset_is_test_code` 有語言資料夾的條件擋著,不受影響。
- 同樣地,`app/src/demo/kotlin/a/src/test/kotlin/X.kt`(正式的 demo 風味裡有叫 `src.test` 的套件)會被 `_srcset_is_test_code` 判成測試。
- spec 只論證了 `src/app/src/test/…` 這一種。
引句:「頂層資料夾就叫 `src` 的專案(`src/app/src/test/…`)第一對的 `app` 不認得、繼續往右。」
severity: minor
blocking: 否。極少見的路徑形狀,而且是讓實機驗收少重跑的方向。

**zq5**
S6 的守衛只用語法樹找 `_PITFALL_DIFF_TEST_PAT.search(`。用 `.match(`、`.fullmatch(`,或再起一個別名(正是 `_TEST_PAT` 這次要拔掉的那種做法)都繞得過。spec 只禁了既有的那個別名。
引句:「`_TEST_PAT` 這個別名與 `_CHOICE_COV_TEST_SRCSET_RE` 在原始碼裡搜不到」
severity: minor
blocking: 否。守衛強度問題,不影響這次實作的正確性。

## 實務隱患逐類

- 效能:無。見上。〈效能〉節說「呼叫點原本就逐檔呼叫,不多開迴圈」不準確,`_pitfall_diff_collect` 其實逐行呼叫 `_stack_changed_ok`,但實測成本可忽略。
- 回退:`git revert` 即可。實機驗收指紋與測試地圖索引的一次性副作用 spec 已寫。
- 對既有專案升級當下的影響:實機驗收指紋變一次、`choice.skip_dirs` 變嚴,spec 都已寫。spec 漏寫的是 zq1 那一項,範本舊檔清單的輸出也會變。
- 碰到的風險類:守衛面,spec 已列。金流、對外送出、不可逆、併發都是「無」,理由成立。

最嚴重 major,blocking 共 1 條(zq1)。
