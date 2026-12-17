severity: major

我已逐節讀完整份 spec,也核對了程式與上游筆記。上游轉述大致屬實,但有兩處會讓實作做錯或讓既有綁定測試翻紅,另有幾處同步與落點的漏列。

**已讀、無 finding 的節**:名詞、為什麼、需求原話、現況表、不做、回退。核對屬實的有:十處呼叫點與別名 `_TEST_PAT` 的數量與函式名、`_stack_changed_ok` 兩個新增告警閘呼叫端、版型語料六十格與 13/5/9 的分佈、ComponentType.kt 的四個前綴、選擇點存活處置提速否決「看資料夾名 debug」的對照。

---

**zh1 `_arch_code_file` 改寬,會讓綁了合約條款的既有測試翻紅,spec 沒列、也沒說是翻案**
severity: major
blocking: 是。照字面實作,推送前掛鉤會因為 `t_arch_template_android_legacy_modes` 紅掉,而且會悄悄推翻代碼審 r1 的決定。
引句:「`_kt_sit_path_ok`(本體變成「不是 `_scan_test_path` 而且 `_stack_changed_ok`」)、`_arch_code_file`、`_pitfall_diff_collect` 的三處、`cmd_impact`」
引句:「其他直接拿 `_PITFALL_DIFF_TEST_PAT` 驗字面樣式的測試(`t_pitfalls_test_pat_js_conventions` 這一類)不動:常數本身沒改。」
- spec 在〈既有測試要跟著改的〉只列了 `t_android_layout_corpus` 與 `t_kt_situation_segments`。
- file: `scripts/test_lumos.py:121137` `t_arch_template_android_legacy_modes` 把 `feature/cart/src/androidTest/java/x/B.kt` 與 `feature/cart/src/testFixtures/java/x/F.kt` 手寫進期望清單。這兩條路徑都有 `java` 語言資料夾,改後 `_scan_test_path` 為真、`_arch_code_file` 回假,清單會少這兩支。
- file: `scripts/lumos:79523` `_arch_code_file` 同時管「架構對齊分目標」與「舊檔清單」。
- file: `docs/lumos-toolchain-knowledge/Projects/Android目標架構開關與舊檔畢業_計劃.md:86` 條款 S3 綁 `t_arch_template_android_legacy_modes`,明寫舊檔清單「含 androidTest、testFixtures」。
- file: `docs/lumos-toolchain-knowledge/Projects/Android目標架構開關與舊檔畢業_計劃.md:125` 代碼審 r1 把「androidTest、testFixtures 沒進清單」判為缺陷並修掉,spec 等於把它改回去。
- 該測試的「翻紅」說明正好列了這個缺陷:「清單改用自訂的測試目錄排除 → androidTest、testFixtures 那兩支漏掉」。
- 目標架構宣告(如 `app/**`)下,`androidTest` 與 `testFixtures` 的 Kotlin 檔也不再被分到目標節點。
- 分目標節點是這份計劃的行為變化,但 spec 的效果欄只寫「不做架構對齊」,沒提目標架構歸屬,也沒提舊檔清單。
- file: `docs/lumos-toolchain-knowledge/Systems/android-arch-template.md:45` 寫「含 xml、gradle 腳本、圖片、androidTest 與 testFixtures」,改後說錯話,同步清單沒列。

**zh2 每支檔有家「測試資料夾豁免要有旁證」的決定被繞過,spec 還說「原本的旁證規則不動」**
severity: major
blocking: 是。照字面實作,每支檔有家會在沒有 `src/main` 旁證的情況下放掉變體與跨平台測試碼,而舊決定寫明「寧可過嚴」。spec 沒把這件事當翻案處理。
引句:「每支檔有家經由測試地圖那一支跟著變寬。」
引句:「2026-09-12 每支檔有家代碼審連三輪被「業務資料夾被當成測試」的反例打穿([[Systems/每支檔有家]]);只多認結構完全符合預設版面的,原本的旁證規則不動」
- 實際路徑:`_nodehome_is_test` 第一步就問 `_testmap_is_test`(file: `scripts/lumos:60745`)。spec 把共用分類接在 `_testmap_is_test` 上,所以每支檔有家不經過 `_nodehome_in_stack_test_dir` 的旁證就放行。spec 預期值表 S3 也寫「不需要 `src/main` 的旁證」,與「旁證規則不動」自相矛盾。
- file: `docs/lumos-toolchain-knowledge/Issues/各棧測試資料夾被當成要家.md:14` DECISION 寫「不動測試地圖的判定規格(那份是設計審定過、有導入專案實測的)」,走的是測試棧對照表的路。
- 同一篇的「沒涵蓋」段寫 commonTest、testFixtures 的處置是「補進測試棧對照表」或 `node_home.ignore`,spec 完全沒走這條路,也沒更新那篇。
- file: `docs/lumos-toolchain-knowledge/Projects/每支檔有家_計劃.md:240` 寫「測試地圖自己的判定不動(它的規格設計審定過,放寬會動到它的配對)」。
- file: `docs/lumos-toolchain-knowledge/Systems/每支檔有家.md:26` KEY 寫「測試地圖自己的判定不動」,綁 `t_nodehome_required_files_definition`、`t_nodehome_stack_test_dirs_not_required`。
- file: `docs/lumos-toolchain-knowledge/Systems/每支檔有家.md:37` KEY 寫豁免「是從 TEST_PROFILES 推出來的」。改後多了一條不從對照表推的路,兩行都會說錯話。spec 只說「補一句」,沒說要刪「測試地圖不動」。
- file: `scripts/test_lumos.py` 的 `t_nodehome_stack_test_dirs_not_required` 檢查 ④f4 的理由是「旁邊要有同一種檔的程式目標」,但它用的路徑 `lonely/src/androidTest/Orphan.kt` 沒有語言資料夾。
- 同一情境加上語言資料夾(`lonely/src/androidTest/kotlin/Orphan.kt`)後,舊判法要家,新判法不要家。現有測試與 spec 的 S5 都沒有這一格,翻案不會被任何測試抓到。
- 要把「無旁證放行」寫成有意識的翻案,附理由與不選項。這與 zh7 的 `abTest` 類誤認屬同一類風險。

**zh3 pitfalls-code-loop 的「認測試路徑四處,用途不同、不共用」裁定被改變,spec 沒交代**
severity: minor
blocking: 否。四支函式各自保留,實作不會做錯,但程式註解與裁定紀錄會失真。
- file: `scripts/lumos:50224` 註解:「認 e2e、測試路徑的有四處,用途不同、不共用(代碼審 r2 架1,編排者裁放行)」。
- spec 讓 `_PITFALL_DIFF_TEST_PAT`、`_testmap_is_test`、`_nodehome_is_test` 三處改為「原判法或共用的 `_srcset_*`」,等於加了共用底層。spec 沒提這段註解與裁定,也沒說是補充還是翻案。
- 同一段註解稱 `_PITFALL_DIFF_TEST_PAT` 是「把測試檔整支排除」的樣式,實作後要改成指向 `_scan_test_path`。
- file: `docs/lumos-toolchain-knowledge/Systems/pitfalls-code-loop.md:355` 與 `:366` 講「共用的測試檔判定(`_PITFALL_DIFF_TEST_PAT`)」與「沒被 `_PITFALL_DIFF_TEST_PAT` 擋」。spec 只說該篇補一段,沒說這兩處要改。

**zh4 `_is_code_file` 的另外兩個消費者(小改動閘、推送前測試範圍)漏列**
severity: minor
blocking: 否。行為與現有 `src/test` 的待遇一致,實作不會做錯,但已登記的借用沒被想到。
- file: `scripts/lumos:18164` `_is_code_file` 呼叫 `_nodehome_is_test`。消費者有 `:18251` 小改動閘的擴散與落點、`:80982` 風險分級 light、`:81415` 推送前測試範圍。
- file: `docs/lumos-toolchain-knowledge/Systems/每支檔有家.md:38` 的 KEY 寫「判定改了要一起想這兩處(小改動閘的擴散/落點與風險分級的 light)」。
- spec 的〈實務隱患〉只提風險分級變輕。小改動閘會悄悄把這類測試檔排出「程式檔數 ≤5 / 落點」的計算,spec 沒提,也沒測試釘。
- `light_ok` 的比較式 `len(code) == len(non_docs)` 也會因此改變,spec 同樣沒提。

**zh5 同步清單要改的「android-e2e-acceptance 預設排除說明」那一行不存在,真正的描述沒列**
severity: minor
blocking: 否。S7 的 manual 核對會找不到對象。
引句:「[[Systems/android-e2e-acceptance]]:預設排除的說明改成新範圍,補「升級後指紋會變一次」。」
- file: `docs/lumos-toolchain-knowledge/Systems/android-e2e-acceptance.md` 沒有任何一行描述 `src/test` 與 `androidTest` 的預設排除,只有第 93 行提到「沿用 exclude(一寫這個鍵預設的單元測試排除就失效)」。
- 真正的描述在 file: `docs/lumos-toolchain-knowledge/Projects/Android端到端驗收_計劃.md:57`,寫「預設排除每個模組的 `src/test/` 與 `src/androidTest/`」,條款 S2 與 `:289` 的 S8 也提到預設排除的單元測試。
- 還有 file: `docs/lumos-toolchain-knowledge/Projects/多模組設定漏列模組要講_計劃.md:30` 與 `:56`。
- spec 為了「每次建置都要帶」那種小措辭會去改選擇點與人裁依模組換指令_計劃,卻不處理這幾處,標準前後不一。
- 程式內的 docstring `scripts/lumos:58130`、`:60708`、`:95375`、`:97961` 也會過期,同步清單沒提。

**zh6 其他實作後會說錯話、同步清單沒列的筆記**
severity: minor
blocking: 否。
- file: `docs/lumos-toolchain-knowledge/Systems/doctor-irreversible-hint.md:63` 寫「跳測試檔(`test_|_test.|.spec.|/tests?/`)」,不可逆提示改用 `_scan_test_path` 後不完整。
- file: `docs/lumos-toolchain-knowledge/Systems/棧別提問表態閘.md:83` 與 `:214` 講「不是測試檔」。
- file: `docs/lumos-toolchain-knowledge/Projects/檔案測試依賴地圖_計劃.md:62` 把測試檔判定定義為「路徑段、stem、多段檔名三者聯集」。這條規格是 status done 的計劃,spec 加了第四個訊號卻沒提它。
- file: `docs/lumos-toolchain-knowledge/Issues/各棧測試資料夾被當成要家.md` 的「沒涵蓋」段(commonTest、testFixtures)在實作後變成過期。
- 版型語料計劃的「七支判斷」措辭與 RETIRE-IF「併成一支共用分類後拿掉逐支那一維」沒被處理。spec 保留七欄並加一欄,沒說這個撤除條件算成立還是不成立。

**zh7 「認的名字跟舊正規式完全相同」對 `testMain` 不成立**
severity: minor
blocking: 否。只影響手寫的原始碼集名,實際風味名被建置外掛禁止。
引句:「順序 2、3 合起來認的名字,跟現有的 `_CHOICE_COV_TEST_SRCSET_RE` 完全相同」
- 順序 1 排在前面,以 `Main` 結尾的小寫英數名先回正式碼。
- 舊正規式 `test` 加 `[A-Z]\w*` 對 `testMain` 與 `androidTestMain` 完整比對為真(file: `scripts/lumos:97942`)。新規則把它們判成正式碼。
- `_choice_cov_test_srcset` 是替換而非「原判法或新分類」,所以這兩個名字答案會變。
- S5「原本說是測試的仍說是測試」與預期值表 S1 都沒有這一格。

**zh8 落點:新增三支共用函式歸 gradle模組認法不合適,多個被改函式的家沒進 lands_in**
severity: minor
blocking: 否。不改的話實作不會壞,但會留下沒家的說明。
- file: `docs/lumos-toolchain-knowledge/Systems/gradle模組認法.md:6` 的 responsibility 只有「認一支檔屬於哪個 Gradle 模組」,明寫不負責擋什麼。「原始碼集名 → 種類」是另一個問題,spec 沒說要改 responsibility。
- 該篇內文開頭列的「管這幾支函式」也沒有提到新函式。
- 測試地圖(`_testmap_is_test`)沒有任何 Systems 家,只有 done 狀態的計劃。spec 把它的改動說明塞進每支檔有家。
- file: `Systems/arch-alignment-lens`、`Systems/棧別提問表態閘`、`Systems/doctor-irreversible-hint` 各自管被改的函式或描述,卻不在 lands_in。
- 三支共用函式有獨立守衛(S6)與撤除條件(RETIRE-IF 整支分類),另開一篇更符合「每支函式有家」。

**zh9 後一半計劃的回頭條件與總路線接不上,有東西兩邊都沒人管**
severity: minor
blocking: 否。
- 同步清單只說總路線第二批「拆前後兩半、前一半標完成」,沒寫後一半要涵蓋什麼。
- 實際上被推到後一半的有:規則包檔案樣式、專案宣告(含「Test 結尾」逃生口)、新增告警閘不一致的收尾,以及舊跨平台版面歧義的處理。
- 這份計劃的 REVISIT 條件是 `[when-status:Projects/Android多模組支援總路線_計劃=done][by:2027-03-31]`,與總路線自己的 `REVISIT:2027-03-15`(file: `docs/lumos-toolchain-knowledge/Projects/Android多模組支援總路線_計劃.md:142`,只看「六批各自的狀態」)是兩條互不引用的線。
- 〈實務隱患〉的「新增告警閘刻意不一致……後一半計劃改規則包樣式時一起收」與「風險分級變輕」都只是散文,沒有各自的 REVISIT。
- 版型語料計劃的「不進表的兩類輸入(測試輔助模組、建置邏輯)留給第二批裁」,spec 只處理其中一部分(測試專用模組推給專案宣告),沒回頭說明另一類。
- 總路線 d1 的建議原文是「一張名單,便宜」。spec 改用名字形狀規則,只在 PRIOR-ART 說明,總路線的決策與〈待使用者裁決〉沒有對應更新。

**zh10 S3 的兩列測試無法抓到 `_choice_is_test` 自己新增的那一項被拿掉**
severity: minor
blocking: 否。
引句:「`_choice_is_test` 收 `app/src/androidTestDemo/kotlin/a/T.kt`,版面資訊給空的」
- 該路徑有 `kotlin` 語言資料夾,經過 `_nodehome_is_test` 加上 `_testmap_is_test` 改寬後本來就為真,拿掉 `_choice_is_test` 自己新增的 `_srcset_name_kind` 判斷,測試照綠。
- 要抓到那一項,輸入要用沒有語言資料夾的路徑,例如 `app/src/androidTestDemo/res/raw/x.json`。

**zh11 條款〈來源〉欄:大致屬實,有兩點出入**
severity: minor
blocking: 否。
- 已核對屬實:ComponentType.kt 定義 `androidTest`、`test`、`testFixtures`、`screenshotTest` 四個前綴。選擇點存活處置提速的否決對照屬實(file: `docs/lumos-toolchain-knowledge/Projects/選擇點存活處置提速_計劃.md:29`)。
- 未能核對:`AbstractVariantInputManager.checkName` 禁止以 `test`、`androidTest` 開頭的那條。spec 自己承認只有轉述、沒取得整檔,這條是名字規則「不會誤認正式碼」的唯一依據,卻只放在依據來源表,條款來源欄寫成已確定。
- 選擇點與人裁依模組換指令_計劃裡「每次建置都要帶」出現三處,不是兩處:`:624`、`:710`、`:974`。第三處在 r2 修補紀錄裡,可視為歷史紀錄不改。另外那段字句記在 r2 世界席名下,與 spec 說的「第三輪放行」對不上,我只在 r3 報告資料夾找到相關檔案,沒打開核對。

---

**實務隱患逐類**
- 金流、對外送出、不可逆:無。只改路徑判斷,不碰金額或外送或資料格式,同意 spec 的排除理由。
- 併發與資源:無。三支新函式是純字串運算,不讀檔。效能實測是 spec 自己承諾要補進實作紀錄,尚未量。
- 守衛面:有。多跳過測試碼的風險有 zh2、zh7 兩個具體例子,S5 與 S6 沒涵蓋。
- 帳與狀態:實機驗收指紋變一次,spec 已寫進回退,同意。
- 「少查」類:`abTest` 風味被誤認的風險 spec 已明講,但每支檔有家這條路沒有逃生口,理由與 zh2 相同。

**節點判讀**(附到的是 spec 的計劃連結節點,逐條判)
- `Systems/gradle模組認法`:不影響它宣稱的模組歸屬行為,但 responsibility 不涵蓋新函式(見 zh8)。
- `Systems/pitfalls-code-loop`:會影響。第 355 行與第 366 行的描述,以及 `_TEST_INFRA_PATH_RE` 上方「四處不共用」的註解,都會過時(見 zh3)。
- `Systems/每支檔有家`:會影響。KEY 26、KEY 37 與綁的測試所宣稱的旁證與「測試地圖不動」被繞過(見 zh2)。
- `Systems/android-e2e-acceptance`:不破壞既有合約。預設排除變寬,指紋會變一次,spec 已寫回退。
- `Systems/規格閘`:不影響。`_choice_cov_test_srcset` 的行為除 zh7 的邊角外不變,選擇點掃套件那行 WHY 仍成立。

最嚴重 major,blocking 共 2 條(zh1、zh2)。
