severity: major

我把全文逐節讀完,範圍、做法、驗收條款、預期值表、依據來源、回退、實務隱患都對過程式與筆記。名詞、為什麼、需求原話、效能、不做、審計與實作紀錄這幾節已讀,無 finding。

**g1 實機驗收的指紋範圍改靠主線宣告,撞到已記下的決定,「時間——無」也不成立**
severity: major
blocking: 是。字面實作後,主線每合進一次宣告,所有已驗過的分支紀錄都對不上,要重跑實機。
- 位置:〈宣告在哪裡生效〉的 `_e2e_default_excluded` 列、〈回退〉、〈實務隱患〉的資料狀態五問。
- spec 把「宣告成測試在實機驗收生效」寫成預設排除的一部分。排除會影響指紋選檔,而宣告讀的是主線與目前提交的分叉點那一版。
- 引句:「宣告成測試在實機驗收生效,是這個鍵唯一會放掉擋人判定的地方。」
- 引句:「時間——無;不可逆——無。」
- 佐證:
  - file: `docs/lumos-toolchain-knowledge/Projects/Android端到端驗收_計劃.md:46`。決定寫明「指紋用被推送提交自己的 `e2e` 段選檔」,理由是用主線版選檔會跟分支上驗收時算的對不上、永遠找不到紀錄;不選項寫著「兩邊都用主線版(改設定的分支永遠過不了)」。
  - file: `docs/lumos-toolchain-knowledge/Systems/android-e2e-acceptance.md:103`。規定選檔設定用被推送提交的 `e2e` 段。
  - spec 的〈依據來源〉沒引這條決定。
- 後果:
  - 分支驗收時算出的指紋用的是當時的主線宣告。主線之後有人合進或改了宣告,或分支 rebase,分叉點就變,推送時指紋範圍跟著變,原紀錄對不上。這不只發生在升版或退版。
  - 已有 `exclude` 的專案,宣告對實機驗收完全沒效果(`scripts/lumos:58000`、`scripts/lumos:59233` 的 `"exclude" not in e2e`),spec 也沒提醒使用者。
- 需要的處置:要嘛明講接受「主線宣告一變,開著的分支要重跑」並更正五問,要嘛改讓指紋選檔不依賴主線宣告。無論哪種,都要回應這條決定。

**g2 衍生資料漏列選擇點帳的測試雜湊與誠實層分類**
severity: minor
blocking: 否。後果只是多跑,方向是安全的,但同步清單與回退要補。
- 位置:〈範圍 3〉的 `_choice_is_test`、〈同步清單〉的規格閘一行、〈回退〉。
- 佐證:
  - file: `scripts/lumos:97507`。`_choice_test_blobs` 用 `_choice_is_test` 收「守的測試所在檔」,算出帳上的 `tests_sha`。
  - file: `scripts/lumos:103735`。誠實層「沒被看的檔」分成「測試/正式碼」也用它。
  - file: `docs/lumos-toolchain-knowledge/Systems/規格閘.md:88`、`docs/lumos-toolchain-knowledge/Systems/規格閘.md:93`。守的測試雜湊變了,存活的行一律重跑。
- 宣告改變 `_choice_is_test` 後,同一份程式與測試的 `tests_sha` 會隨主線宣告而變。退版時也會變。
- 規格閘的同步項只寫了 `_is_code_file` 的擴散判定,沒寫這條路。

**g3 略過資料夾設定的合法性,字面照做仍會被宣告改變**
severity: major
blocking: 是。字面實作會破壞 spec 自己的不變條款,而驗收案例抓不到。
- 位置:〈宣告在哪裡生效〉最後兩段、〈不變的幾處〉、預期值表 S3 的 `app/src/abTest` 那一列。
- 引句:「把 `_choice_is_test` 原本的內容搬成只看名字的內層 `_choice_is_test_by_name`,宣告只加在外層」
- 佐證:
  - file: `scripts/lumos:95301`。現行 `_choice_is_test` 第一句就呼叫 `_nodehome_is_test(rel, layout)`,而 spec 要讓 `_nodehome_is_test` 讀宣告。
  - file: `scripts/lumos:95342`。`_choice_skip_dir_ok` 靠 `_choice_is_test` 擋測試原始碼集。
- 原內容整段搬進內層後,內層仍會經 `_nodehome_is_test` 讀宣告。
- 例子:宣告 `app/src/debug`=test(合法)。原本合法的 `choice.skip_dirs` 項 `app/src/debug` 會因此變成不合法,整個鍵不用。
- S3 只釘了 `abTest`=main。`abTest` 以 `Test` 結尾,不論有沒有宣告都被擋,所以這條測試看不出破口。
- 需要的處置:內層連 `_nodehome_is_test` 那一步也要換成不讀宣告的版本,並補一條 kind=test 的反例。

**g4 行程層狀態會漏進測試總檔的行程內指令呼叫,且沒有守衛**
severity: major
blocking: 是。其他測試會被上一個案例的專案狀態影響,時紅時綠。
- 位置:〈讀哪一版〉第一條與放行程層的理由、〈實務隱患〉第四條。
- 引句:「沒經過指令入口的呼叫(測試總檔在同一個行程裡直接呼叫函式)沒有專案根,當作沒有宣告。」
- 引句:「沒有守衛測試檢查這一點。」
- 佐證:
  - file: `scripts/test_lumos.py:200077`。`_cli_inproc` 只還原環境變數、`sys.argv`、工作目錄,不還原模組層變數。
  - file: `scripts/test_lumos.py:176`。`run_inproc` 走 `_cli_inproc`。
  - file: `scripts/test_lumos.py:63983`。測試自己的說明寫「十幾處行程內 m.main()」。
  - file: `scripts/test_lumos.py:292`。`_load_lumos_inproc` 是單例,所有案例共用同一個模組。
- 缺口:
  - 行程內跑過 `main()` 或 `_cli()` 的案例,會把專案根留在行程層。
  - spec 沒說 `_srcset_decl_install` 要不要清掉已讀的 `_SRCSET_DECL`。
  - 後面直接呼叫判斷函式的案例(`t_srcset_untouched_same`、`t_android_layout_corpus` 這類),會從上一案例的(可能已刪的)暫存專案讀宣告、跑 git、印警告。
- 第二個缺口:「`with` 區塊還原成空」跟「第一次要用才讀」需要「未讀」與「讀過是空」兩種狀態,spec 沒區分。
- 需要的處置:install 要重設快取;執行器要像 `_keep_lumos_entry_env` 那樣在每個案例前後存回這兩個變數;補一條守衛。

**g5 總路線後一半與前一半留下的項目,〈不做〉沒逐項交代去向**
severity: minor
blocking: 否。總路線標完成時會有孤兒項目,不影響程式行為。
- 位置:〈不做〉、〈同步清單〉的總路線一行。
- 引句:「第二批後一半標完成,沒做的項目各寫去向。」
- 〈不做〉有交代的:測試地圖、架構對齊與舊檔清單、測試原始碼集的風險型樣、三支寬判法、規則包樣式與新增告警閘、舊跨平台版面。
- 沒交代的:
  - 總路線 `docs/lumos-toolchain-knowledge/Projects/Android多模組支援總路線_計劃.md:96` 末句,版型語料計劃留給第二批的「測試輔助模組、建置邏輯」兩類。前一半 `docs/lumos-toolchain-knowledge/Projects/原始碼集分類統一判測試_計劃.md:192` 也寫了歸後一半。spec 的 `kind` 只有 `main`、`test` 兩值,建置邏輯(`build-logic`、`buildSrc`)既非測試也非進 App 的正式碼,去向要明講。
  - 自訂測試套件名(`uiTests`、`e2e`)。宣告其實能蓋,但全文沒提。
  - 前一半 `docs/lumos-toolchain-knowledge/Projects/原始碼集分類統一判測試_計劃.md:395`,選擇點行內、略過資料夾設定、實機驗收三處並排的較寬判法「留給後一半一起收」。
  - 前一半 `docs/lumos-toolchain-knowledge/Projects/原始碼集分類統一判測試_計劃.md:365`,版面資訊兩格統一形狀留給後一半。
  - 前一半 `docs/lumos-toolchain-knowledge/Projects/原始碼集分類統一判測試_計劃.md:301` 的 REVISIT 另要裁「以 Test 結尾規則要不要收成固定名單」。spec 只寫「改寫成已上線」,沒有裁。
  - 前一半 `docs/lumos-toolchain-knowledge/Projects/原始碼集分類統一判測試_計劃.md:57` 的 RETIRE-IF 條件是「宣告涵蓋了這裡的每個呼叫點」才撤名字規則。spec 刻意不涵蓋測試地圖、架構對齊與兩支寬判法,該條件不會成立,應明講名字規則保留。

**g6 〈同步清單〉漏列會變錯的既有句子**
severity: minor
blocking: 否。這些筆記沒有合約行,但會讓人照舊說法做錯判斷。
- 位置:〈同步清單〉。
- 引句:「〈實務隱患〉的回頭條件(2027-01-31 那一條)改寫成已上線、指到這份。」
- 這個同步項只動前一半計劃的一條 REVISIT。以下仍會變錯,清單沒列:
  - file: `docs/lumos-toolchain-knowledge/Systems/gradle模組認法.md:63`。「刻意不問這支分類的:…新增告警閘與風險分級共用的送檢範圍判斷…」,`_stack_changed_ok` 會讀宣告後不成立。
  - file: `docs/lumos-toolchain-knowledge/Systems/pitfalls-code-loop.md:367`。「`_stack_changed_ok` 本體照舊用字面樣式」。
  - file: `docs/lumos-toolchain-knowledge/Systems/pitfalls-code-loop.md:368`。「規則包樣式…後一半改樣式時一起收」。spec 決定不收。
  - file: `docs/lumos-toolchain-knowledge/Projects/原始碼集分類統一判測試_計劃.md:299`、`docs/lumos-toolchain-knowledge/Projects/原始碼集分類統一判測試_計劃.md:300`。「等後一半的專案宣告」與「這一半沒有讓專案宣告例外的地方」。
  - file: `docs/lumos-toolchain-knowledge/Projects/原始碼集分類統一判測試_計劃.md:308`。新增告警閘「後一半改規則包樣式時一起收」。
  - file: `docs/lumos-toolchain-knowledge/Systems/每支檔有家.md:38` 與 `docs/lumos-toolchain-knowledge/Systems/規格閘.md:35`。兩處都說 `_is_code_file` 跟每支檔有家「同一套」。加了 `grading` 參數後,宣告成測試的檔每支檔有家不要求有家、`_is_code_file` 卻照算程式檔,這句不再成立。
  - file: `scripts/lumos:18164`。`_is_code_file` 的說明寫「豁免層也同一套」。
  - file: `docs/lumos-toolchain-knowledge/Systems/棧別提問表態閘.md:83`。「『測試檔』含 Gradle 預設版面的測試原始碼集」要補宣告。
- 規格閘在同步清單裡,卻不在 spec 的 `lands_in`,兩邊不一致。
- 〈同步清單〉的做法是「各補一行」,不夠。要改的是既有的錯句。

**g7 〈不做〉的一個理由,在宣告存在時不成立**
severity: minor
blocking: 否。只影響宣告成測試的檔,並且不會出現在沒宣告的專案。
- 位置:〈不做〉第六條。
- 引句:「它們認的範圍包住共用分類,併進去只會讓原本認得的變不認得」
- 佐證:
  - file: `scripts/test_lumos.py:22838`。`t_srcset_single_source` 釘「共用分類說是測試碼的,回頭重讀與測試防竄改也說是」,並無宣告。
  - file: `scripts/lumos:94866`。`_srcset_is_test_code` 說明寫了同一個保證。
- 宣告 `benchmark`=test 後,`_srcset_is_test_code` 與 `_scan_test_path` 對 `benchmark/src/main/kotlin/a/B.kt` 說是測試,`_tg_kind`、`_rg_is_test_path` 仍判正式碼。包含關係被破壞,測試防竄改保護不到這類檔。
- 預期值表 S4 只比測試地圖與 `_arch_code_file`,沒比這兩支。
- 需要的處置:在〈不做〉寫明這個後果,並讓守衛測試在裝上宣告時也有交代。

**g8 讀不到可信版本時的提醒,對沒用這個功能的專案也會出聲**
severity: minor
blocking: 否。多印幾行警告,不影響判定。
- 位置:〈讀哪一版〉各種讀不到的第三條與預期值表 S2 的兩列。
- 引句:「git 失敗或逾時、沒有共同祖先 → 印一行提醒。」
- 這一條沒有「原文有 `source_sets`」的條件,跟 spec 自己的「沒用這個功能的專案不出聲」原則不一致。S2 的「不出聲」那一列也沒列這兩種情形。
- 佐證:
  - file: `scripts/lumos:95386`。先例 `_choice_skip_dirs_at` 把這三種(沒有共同祖先、算不出分叉點、找不到主線)的提醒都綁在 `_choice_skip_dirs_in_worktree`。
  - 另外,新 repo 第一次提交沒有 HEAD,spec 也沒說「目前提交」怎麼取。

**g9 `main` 項的 `dir` 檢查比 spec 宣稱的保證弱**
severity: minor
blocking: 否。只會往嚴的方向偏。
- 位置:〈設定鍵〉第三條與預期值表 S1。
- 引句:「`dir` 的最後兩段不能是 `src/` 加上 `test` 或 `androidTest` 開頭的名字」
- 例子:`app/src/test/kotlin` 或 `app`(模組根)標 main,最後兩段不是 `src/<名>`,檢查放行。
- 宣告優先於名字規則,所以:
  - 這些模組的單元測試變成正式碼,要求有家。
  - `_e2e_default_excluded` 對 `app/src/test/...` 回「不排除」,單元測試進實機指紋。
  - 這違背「建置外掛保證那不是正式碼,寫了就是寫錯」的理由。
- S1 只測了 `app/src/test` 與 `app/src/androidTestDemo` 兩例。

**g10 設定鍵的說明位置與使用者可見度**
severity: minor
blocking: 否。位置對得上先例,只是沒指名檔案。
- 位置:〈同步清單〉最後兩項。
- 佐證:
  - 既有鍵 `choice.skip_dirs`、`review_roles`、`arch_targets` 只寫在 `skills/lumos-project-notes/commands/06-代碼審與推送.md` 的第 22、54、55 列。
  - 消費專案的總表是 `docs/指令參考.md` 的「專案開關」節(`docs/指令參考.md:162`),README 也指向它。這三個鍵都不在那張表,表頭卻說「這張表是各開關的彙整」。
- spec 只寫「lumos-project-notes 的指令說明:加一列」,沒說是 06 還是別的檔。
- 要在設計裡決定:要不要補總表,還是明文沿用先例。
- 另外,`docs/command-reference.md` 若是英文對照,也要同步。
- 預設不會告知使用者「合進主線才生效」與「有 `exclude` 時宣告對實機驗收無效」這兩件事,只靠守檔筆記。

**g11 信任錨的退路與舊決定的取捨沒對照**
severity: minor
blocking: 否。跟既有的 `choice.skip_dirs` 同一處理,而且專案已定單人威脅模型。
- 位置:〈實務隱患〉第三條。
- 引句:「沒有設上游的本機 main 會讀到自己,這時宣告等於即時生效」
- 引句:「本工具的合併一律走 PR,所以只記在這裡。」
- 佐證:
  - file: `scripts/lumos:85782`。`_mainline_ref` 沒設上游時退到本機 `main`。
  - file: `docs/lumos-toolchain-knowledge/Systems/test-guard.md`。其 WHY 記下「本機 main 上還沒推出去的提交…回頭重讀的分岔點同一個理由不收本機主線」(代碼審 r2 資安席)。
- 「合併一律走 PR」只對本 repo 成立,這個鍵的使用者是消費專案。
- 〈依據來源〉也沒引這條決定。
- 另外 PRIOR-ART 沒比較既有的 `node_home.ignore`(見 `docs/lumos-toolchain-knowledge/Issues/各棧測試資料夾被當成要家.md:18`「急用可先加進專案設定 node_home.ignore」),它已能讓測試專用模組免家。

**g12 效能只談成本上限,沒有大專案的量測,逾時退路也偏向放鬆**
severity: minor
blocking: 否。宣告空時完全不影響,有宣告才會用到。
- 位置:〈效能〉與〈讀哪一版〉的三秒上限。
- 佐證:
  - file: `scripts/lumos:60909`、`scripts/lumos:74244`、`scripts/lumos:74273`。`_nodehome_is_test` 對每支檔逐一呼叫,存量漂移還要掃兩邊的整棵樹。
  - spec 的做法是每條路徑對最多 200 項逐項比段。大型專案、深層路徑下的耗時沒有量。
- 三秒逾時就當沒宣告。這剛好讓「宣告成正式碼」那種收緊用的宣告在機器忙時失效,方向是放鬆,而且只印一行提醒。

**固定席逐條判**
- `Systems/gradle模組認法`:會受影響。第 63 行與第 72 行的「會認錯」清單需要改寫(見 g6)。無合約行被破壞。
- `Systems/pitfalls-code-loop`:會受影響,第 367、368 行會變成錯的(見 g6)。無合約行被破壞。
- `Systems/棧別提問表態閘`:行為不被破壞。`_kt_sit_path_ok` 那一行的釘死字串不變(`scripts/test_lumos.py:142222`)。第 83 行「測試檔」的說法要補宣告。
- `Systems/每支檔有家`:無合約行(0 條),行為不被破壞。第 38 行「同一套」的說法會變成錯的(見 g6)。
- `Systems/android-e2e-acceptance`:會受影響,指紋選檔依賴主線宣告,與其上游決定衝突(見 g1)。
- `Systems/test-guard`:行為不被破壞,測試防竄改不讀宣告,不影響判定(見 g7、g11)。

實務隱患鏡頭:
- 回滾:設定檔的未知鍵會被忽略,這點成立。退版後實機指紋與選擇點的測試雜湊也會變(見 g1、g2)。
- 升級順序:舊版工具不認這個鍵,新舊工具混用時,同一份宣告在不同機器答案不同,實機驗收紀錄也對不上(見 g1)。spec 對此沒討論。
- 金流、對外送出、不可逆:無。理由是只讀本機 git 與設定檔,不寫帳也不呼叫外部,這三項排除成立。

最嚴重 severity:major;blocking 共 3 條(g1、g3、g4)。
