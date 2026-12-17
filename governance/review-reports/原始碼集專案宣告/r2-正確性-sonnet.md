severity: major

我把 `scripts/lumos` 當模組載入,實測了預期值表 S1 最後一列和 S3 各列,也逐一核對了〈逐個入口〉每個入口的呼叫端。S1 最後一列的十二個答案與現況逐格相同。S3 的「沒宣告時」括號說法也都成立。S3 全表與 S2 逐列只推演、沒有逐列實測;S2 的說法依 `_lens_trusted_ref` 的程式碼判斷。

## z1 `_review_role_changed_files` 的另一組呼叫端會讓宣告漏進目標架構

severity: major
blocking: 是。照字面實作,〈不變的幾處〉的「架構對齊不讀宣告」會變成假的,而且 S4 抓不到。

- 位置:〈逐個入口〉表第三列、〈不變的幾處〉第一條、〈不做〉的「架構對齊與舊檔清單不跟」。
- 問題:計劃把 `_review_role_changed_files` 當成讀宣告的入口,在函式裡用 `_scan_test_path(…, decl)` 濾檔。但這支清單函式不只給角色鏡頭用。`_arch_target_changed_files` 也呼叫它,而 `_arch_target_changed_files` 有三個呼叫端:推送前分級、`_pitfall_diff_collect` 裡的目標架構段、派工鏡頭。所以宣告會改變「哪些檔進目標架構(`arch_targets`)比對」。
- 具體輸入:
  - 宣告 `benchmark`=test:benchmark 模組的檔本來進目標架構比對,實作後被濾掉。
  - 宣告 `app/src/abTest`=main:它本來被當測試濾掉,實作後進比對。
- 為什麼 S4 抓不到:S4 對 `_arch_code_file` 只比簽名有沒有 `decl` 參數,不比端到端的檔清單。
- 佐證:
  - file: `scripts/lumos:79439-79444` `_arch_target_changed_files` 直接 `return` 取自 `_review_role_changed_files` 的清單。
  - file: `scripts/lumos:79648`、`scripts/lumos:81455`、`scripts/lumos:87639` 是三個呼叫端。
  - file: `scripts/lumos:49229-49260` `_review_role_changed_files` 內部用 `_scan_test_path(path)` 濾檔。
- 修法方向:宣告改由角色鏡頭那個呼叫端(`scripts/lumos:49286` 一帶)讀並傳進去,清單函式只收選填參數,`_arch_target_changed_files` 不傳。或者明寫目標架構也跟著宣告走,並改〈不變的幾處〉與 S4。

引句:「| `_review_role_changed_files(root, base, head)` | `base` | `_scan_test_path` |」
引句:「架構對齊與舊檔清單(`_arch_code_file`)、測試防竄改與 Room 守衛的寬判法、共用分類四支:都不讀宣告。」

## z2 提交前路由證據那一路拿不到宣告,提交前會擋、推送前放行

severity: major
blocking: 是。照字面實作會讓提交前與推送前對同一份內容答案相反,而且是提交前擋人。

- 位置:〈逐個入口〉表 `cmd_home_check`(提交前)那一列,以及〈宣告怎麼答〉第三格從 `cfg` 取。
- 問題:`_nodehome_staged_route_tests(repo_root, B, N, changed_paths, tree, vault_rel)` 沒有 `cfg` 參數,也沒有宣告參數。它在函式裡用 `_nodehome_config(...)` 自己從快照重建兩份 `cfg`(新側與舊側),再傳給 `_nodehome_route_tests`,另外還建兩份版面。計劃說「放進既有的 `cfg` 字典」,但那是 `cmd_home_check` 手上那份,傳不進這個函式。照字面做,提交前路徑的版面和 `cfg` 都沒有宣告,而推送前路徑(經 `_nodehome_mark_note_content(route_cfg=cfg)` → `_nodehome_group_route_tests`)有。
- 具體輸入:
  - 主線宣告 `benchmark`=test。`benchmark/src/main/kotlin/B.kt` 是節點 N 的 `about_code` 裡唯一的檔。
  - 一次提交同時改了 `B.kt`、N,以及另一支一般程式檔。
  - 推送前:`B.kt` 靠宣告被認成測試,進路由證據,N 是改動檔的家,通過。
  - 提交前:`B.kt` 沒進路由證據(版面沒有宣告),所以 `routed[N]` 只有那支一般程式檔,與 N 管的檔交集是空的,於是出 `route` 擋。
  - 宣告之前 `B.kt` 是需要家的程式檔,這個提交本來不會被擋,所以這是宣告造成的退步。
- 同類小洞:`_nodehome_required` 的其他呼叫端(`scripts/lumos:71757` 傳 `{"ignore": []}`,健檢傳 `_nodehome_config` 的結果)沒有 `source_sets` 鍵。計劃只寫「從 cfg 取」,沒說用 `.get`。直接取鍵會 `KeyError`。
- 佐證:
  - file: `scripts/lumos:61259-61302` `_nodehome_staged_route_tests` 內部兩次 `_nodehome_config(...)` 與兩次 `_nodehome_route_tests`。
  - file: `scripts/lumos:61503-61504` 提交前走 `g_paths & staged_route_tests`。
  - file: `scripts/lumos:61515-61521`([S13])`mine & routed` 為空就出 `route` 擋。
  - file: `scripts/lumos:61243-61256` `_nodehome_route_tests` 用 `_nodehome_layout(all_paths)` 建版面。
- 修法方向:`_nodehome_staged_route_tests` 要加宣告參數,兩份 `cfg` 與兩份版面都帶它。表上也要寫明這件事。

引句:同上;`_nodehome_staged_route_tests` 的兩份版面也帶

## z3 `_unseen_prep` 的簽名寫錯,`decl` 這個名字已被占用,而且它同時餵到測試防竄改與放行小結

severity: minor
blocking: 否。實作者看程式碼就會發現簽名不對。但名字衝突與接到的範圍是計劃沒講到的。

- 位置:〈逐個入口〉表 `_unseen_prep(rr, rng)` 那一列,以及〈不做〉第十條的「測試防竄改照舊不當測試」。
- 問題一:實際簽名是 `_unseen_prep(rr, rng, deadline, decl)`。`decl` 已經是「宣告的程式語言副檔名」,回傳 dict 的 `"decl"` 鍵也是它。計劃把「專案宣告」也叫 `decl`,在 `_unseen_prep` 和 `_unseen_files`(裡面有 `decl, tree, vend = pr["decl"], …`)會撞名。
- 問題二:`_unseen_files` 有四個呼叫端:`scripts/lumos:50833`(`cmd_test_guard`)、`scripts/lumos:69548`、`scripts/lumos:96597`(choice-points)、`scripts/lumos:103843`(放行小結的三格)。在 `_unseen_prep` 帶宣告後,test-guard 的沒看提醒也會把宣告成測試的檔標成「測試檔」。這和〈不做〉寫的「測試防竄改照舊不當測試」字面上不一致。影響只在標籤,不改 rc。
- 佐證:`scripts/lumos:103673`(簽名)、`scripts/lumos:103703`(`"layout": _nodehome_layout(...)`)、`scripts/lumos:103735`(`"test" if _choice_is_test(...)`)、`scripts/lumos:103794-103811`(`_unseen_guard_lines` 依 kind 分「測試檔/正式碼」)。

引句:「| `_unseen_prep(rr, rng)` | 範圍起點 | 版面第四格(`_unseen_files` 把沒被看的檔分成測試與正式碼) |」
引句:「宣告成測試的檔(例如測試專用模組的 `src/main`)測試防竄改照舊不當測試,所以保護不到它們。」

## z4 `main` 宣告「連字面樣式命中也蓋掉」只在判斷函式層成立,端到端只通一半

severity: minor
blocking: 否。S3 與 S5 都沒有這個輸入,影響窄,但表上的字面說法會讓人以為整條都通。

- 位置:〈宣告怎麼答〉表 `main` 欄的第一列,和 S3 第三條預期值(`app/src/main/java/com/x/test/Foo.kt` 宣告 main)。
- 問題:`_kt_sit_path_ok`(提問類與選擇點共用)是 `not _scan_test_path(rel, decl) and _stack_changed_ok(rel, skip)`。後者靠字面樣式,不讀宣告。對 `…/x/test/Foo.kt` 這種路徑,宣告 main 之後只有「每支檔有家」真的放行。情境題和選擇點仍然排除它。
- `_pitfall_diff_collect` 裡還有一個半生效的狀況:`stack_qs` 迴圈走的是 `added`,不經 `_stack_changed_ok`,所以宣告 main 後會多出「整棧題組」。`stack_questions_applicable` 與情境題卻因為 `changed_lines` 不含這支檔而是空的。
- 實測(現況):
  - `_scan_test_path('app/src/main/java/com/x/test/Foo.kt')` 為 True。
  - `_stack_changed_ok(同路徑)` 為 False。
- 〈不做〉第三條有講這個既有問題,但 S3 第三條預期值與表上「蓋掉」的說法沒有加限定。
- 佐證:`scripts/lumos:49689-49693`、`scripts/lumos:81385`、`scripts/lumos:81394`、`scripts/lumos:81401`、`scripts/lumos:81417-81420`。

引句:| `_scan_test_path(rel, decl)` | 真(不限副檔名) | 假,連字面樣式命中也蓋掉 |
引句:要動 `_stack_changed_ok` 與 `_is_code_file`,會改分級,另立 Issue。

## z5 預期值表 S2 與〈讀哪一版〉的警告規則矛盾

severity: minor
blocking: 否。表與規則兩處各寫一套,實作者要猜以哪個為準。

- 位置:預期值表 S2「範圍起點是空樹;是四十個零;範圍字串解不出起點」那列,對照〈讀哪一版〉第四條。
- 問題:表上說「範圍字串解不出起點」→ 沒有警告。〈讀哪一版〉的規則是:找不到主線、沒有共同祖先、git 失敗或逾時,而且工作目錄的設定原文有 `source_sets`,才回一行警告。
- 具體輸入:`_srcset_decl_at(root, "deadbeef..HEAD")`,起點在本機不存在,而工作目錄的設定檔有 `source_sets` 這個字。
  - 這時 `_lens_trusted_ref` 的 `git merge-base deadbeef <main>` 會回 128。
  - 128 不是 1,所以被歸成 `git-failed`,規則要出警告。
  - 表卻說沒警告。
- 「解不出起點」若指起點字串是空的(`_diff_range_ends` 回空),才會真的靜默。這需要寫清楚是哪一種。
- 佐證:`scripts/lumos:79288-79290` 的 `merge-base` 回傳碼處理,和 `scripts/lumos:95392-95396`(`_choice_skip_dirs_at` 先擋空與全零,其他走 `_trusted_decl_ref`)。

引句:「| S2 | 範圍起點是空樹;是四十個零;範圍字串解不出起點 | 空的宣告、沒有警告 | 〈讀哪一版〉各種讀不到第一條 |」
引句:「找不到主線、沒有共同祖先、git 失敗或逾時 → 工作目錄那份設定檔的原文有 `source_sets` 才回一行警告」

## 各節與固定席

已讀,無 finding:名詞、為什麼、需求原話、現況、〈做法〉設定鍵、效能、同步清單、不做的其餘各條、驗收條款、依據來源、回退。

- 設定鍵:`_glob_first_match("benchmark", ["benchmark/**"])` 回 None,「路徑剛好等於 dir 不算」成立。「多項命中取段數最多」與「`main` 命中遇有保證測試時直接回 None」,在 S3 各列都推得出表上的答案。
- 引用:文件內的交叉引用與 `[[…]]` 目標都存在。`t_android_layout_corpus`、`t_srcset_callers`、`t_srcset_single_source` 也都存在。

固定席逐條:

- `Systems/gradle模組認法`:不影響。共用分類四支不改、不讀宣告,「只做字串運算」那句照舊成立。
- `Systems/pitfalls-code-loop`:不影響它宣稱的行為。風險型樣與分級只用字面樣式,宣告碰不到。但要連同 z1、z4 改寫說明裡「提問類」的範圍。
- `Systems/棧別提問表態閘`:不影響。只有提問類讀宣告。z4 的半生效狀況要在那一篇的說明裡寫清楚。
- `Systems/每支檔有家`:受 z2 影響。提交前路由證據拿不到宣告,會與推送前不一致。
- `Systems/test-guard`:受 z3 影響。測試防竄改本身不讀宣告,但它的沒看提醒會標籤改變。
- `Systems/規格閘`:不影響。`_is_code_file` 的說明例外已寫在〈同步清單〉。
- `Systems/android-e2e-acceptance`:不影響。實機驗收的 `_e2e_default_excluded` 只問 `_srcset_sure_test`,不讀宣告,簽名也沒有 `decl`。

## 實務隱患鏡頭

- 併發:無。只讀 git 與設定檔,沒有共用寫入。
- 效能(實測):
  - 50 項宣告、5 萬條路徑不命中,逐項 `fnmatch` 一輪約 1.2 秒。每支檔有家對新舊兩側各問一輪,約 2.4 秒。
  - 沒用宣告的專案每個入口仍多三次 git,而且 `pitfalls --diff` 實際經過 `_pitfall_diff_collect`、`_kt_situation_segments`、`_review_role_changed_files` 至少三個入口,「五到六個入口」低估。合計仍在秒級,不構成 blocking。
- 資源:無。沒有長駐程序,也沒有暫存檔。
- 回滾:無。revert 後鍵被忽略;計劃寫的升版與退版副作用是對的。
- 時區/淺層複製/worktree/分離 HEAD:
  - 沒有問題。這幾種情況都落到「讀不到可信版本 → 回空宣告、照名字規則」,且有警告。
  - 本倉庫的 `.github/workflows/ci.yml` 用 `fetch-depth: 0` 並補本機 `main`。消費專案的 CI 若沒這樣設,宣告只在本機有效、CI 不生效。計劃的警告規則涵蓋這種情況,所以不列 finding。

最嚴重 severity 是 major,blocking 共 2 條(z1、z2)。
