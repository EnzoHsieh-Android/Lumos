severity: major

整份 spec 已逐節讀完。〈名詞〉〈為什麼〉〈需求原話〉〈現況〉〈範圍〉〈不做〉〈依據來源〉〈回退〉各節除下列 finding 外已讀,無 finding。內部交叉引用的 11 篇筆記都存在。S4 的「二十八條路徑、七支判斷」與 `scripts/test_lumos.py` 的 `_ANDROID_LAYOUT_PATHS`(28 條)及 `judges`(7 支)相符。

### z1
severity: major
blocking: 是。照字面實作,合併進主線的那次推送在 CI 上會用「剛合進來的宣告」重算,宣告成 `main` 的檔會多出本機沒要求過的題與審查。

- 位置:〈讀哪一版〉第 110 行與〈名詞〉第 30 行。
- 問題:spec 讀「目前提交與主線的分叉點」。既有的目標架構宣告與略過資料夾讀的是範圍起點,也就是被審範圍的 `base`。spec 把兩者寫成同一版,實際不是。

引句:「可信版本:`_trusted_decl_ref`,起點給目前提交、`no_mainline_reads_base=False`」
引句:「目前提交與主線的分叉點那一版。目標架構宣告、選擇點的略過資料夾都讀這一版」

- 失敗輸入:
  - PR 在 `.lumos/config.json` 加 `{"dir":"app/src/main/java/com/x/test","kind":"main",…}`,同一個 PR 改了該資料夾裡的 `Foo.kt`。
  - 分支上的 pre-push 讀不到這份宣告,所以 `Foo.kt` 照舊被當測試:不掃風險型樣、不出棧別題、`_is_code_file` 為假而判 light。
  - PR 合進 main 後,CI 在 push 事件跑 `code-loop check --diff "$BEFORE..$SHA"`。此時 HEAD 就是主線頂端,`merge-base(HEAD, main)` 等於 HEAD 自己,讀到剛合進來的宣告。
  - `Foo.kt` 現在是正式碼,tier 若命中風險型樣就變 high,卻沒有審查留痕。若有棧別題命中,也會因為缺表態而 `blocked`。主線 CI 就紅了。
  - 閘擋的是已經審過、合併過的東西,而且分支上完全看不到這個結果。
- 與 spec 自己的說法也矛盾:「分支上新寫…的宣告,在合進主線之前都不生效」。對 CI 的那次推送而言,宣告在合併當下就生效。
- 佐證:
  - file: `scripts/lumos:81450` 目標架構用 `_diff_range_ends(repo_root, diff_range)` 取起點,再交給 `_trusted_decl_ref`。
  - file: `scripts/lumos:95388` 略過資料夾用 `_diff_range_ends` 的 `base`,再交給 `_trusted_decl_ref`。
  - file: `.github/workflows/ci.yml:6` CI 只在 push 到 main 時跑 code-loop gate。
  - file: `.github/workflows/ci.yml:426` 指令是 `code-loop check --diff "$BEFORE..$SHA" --at-sha "$SHA"`。
  - file: `scripts/lumos:79269` `_lens_trusted_ref` 的說明明寫「讀起點與主線的分叉點」,不是目前提交。
  - file: `scripts/lumos:81246` 說明範圍起點是 `a..b` 的 `a`。
- 修法方向:
  - 讀範圍起點(`_diff_range_ends` 的 base),與既有三處一致。
  - 起點拿不到的指令才退到 HEAD。
  - 這會牽動「install 只記專案根、第一次用才讀」的設計:讀取時要帶得到範圍。

### z2
severity: major
blocking: 是。照字面實作,〈不變的幾處〉與 S3 最後一句「略過資料夾設定的合法性不讀宣告」會被破壞。

- 位置:〈宣告在哪裡生效〉第 136 行。

引句:「為了不讓宣告改變那份設定合不合法,把 `_choice_is_test` 原本的內容搬成只看名字的內層 `_choice_is_test_by_name`,宣告只加在外層」

- 問題:`_choice_is_test` 原本的第一行是 `if _nodehome_is_test(rel, layout): return True`(`scripts/lumos:95305`)。照〈宣告在哪裡生效〉表,`_nodehome_is_test` 本身會讀宣告。「原封搬出去的內層」因此仍經由 `_nodehome_is_test` 讀宣告,不是「只看名字」。
- 失敗輸入:
  - 宣告 `{"dir":"benchmark","kind":"test",…}`,略過資料夾設定寫 `benchmark/src/debug`。
  - 沒宣告時:`_choice_skip_dir_ok("benchmark/src/debug")` 實測回 `('benchmark','src','debug')`,合法。
  - 有宣告後:內層呼叫 `_nodehome_is_test("benchmark/src/debug/X.kt")`,宣告成測試回真,所以該項被判不合法。整個 `choice.skip_dirs` 被丟掉,警告也印出來。
  - 宣告會改變略過資料夾設定的合法性,與 spec 宣稱的相反。
- 預期值表 S3 第 213 列用的是 `app/src/abTest`=main。該路徑因為 `ss.endswith("Test")` 本來就不合法,所以測不出這個洞。必須補一列宣告成 `test`、略過資料夾是同模組 `debug` 的案例。
- 修法方向:內層要連 `_nodehome_is_test` 的宣告判斷一起繞過。例如給 `_nodehome_is_test` 一個「不看宣告」的參數,或讓內層自己重寫名字判斷。

### z3
severity: minor
blocking: 否。只影響沒用這個功能的專案的輸出,判定答案不變。

- 位置:〈讀哪一版〉第 114 行與第 82 行。

引句:「git 失敗或逾時、沒有共同祖先 → 印一行提醒」
引句:「沒宣告時不變:沒有 `source_sets`、鍵寫壞、讀不到可信版本時,每支判斷的答案跟改之前相同」

- 問題:
  - 同節對「找不到主線」與「讀不懂」都寫了「工作目錄原文有 `source_sets` 才印」。「git 失敗、沒有共同祖先」卻是無條件印。
  - 既有的 `_choice_skip_dirs_at` 對所有讀不到可信版本的原因都先看工作目錄有沒有提到該鍵(`scripts/lumos:95396-95397`)。spec 說要「同略過資料夾設定的做法」,在這兩種原因上卻不同。
  - 淺層複製加 `git fetch --depth 1 origin main:main` 時,`merge-base` 回 1,等於沒有共同祖先。每個沒用這功能的專案,每次指令都會多一行提醒。
  - spec 沒寫提醒走 stdout 還是 stderr。`ci.yml:93` 會解析 `pitfalls --json` 的 stdout,印到 stdout 會讓 JSON 解析失敗。
- 修法方向:所有讀不到的原因一律先看工作目錄原文;提醒寫明走 stderr。

### z4
severity: minor
blocking: 否。影響的是測試與行程內重入,不是正式單次執行。

- 位置:〈讀哪一版〉第 107 行與〈實務隱患〉第 246 行。

引句:「沒經過指令入口的呼叫(測試總檔在同一個行程裡直接呼叫函式)沒有專案根,當作沒有宣告」
引句:「裝了宣告的案例一律走附帶的還原寫法(`with` 區塊:裝上、跑、離開時還原成空),不直接改那個變數」

- 問題:
  - 測試總檔大量在同一行程內呼叫 `main()`,並共用單例模組 `_load_lumos_inproc`。
  - spec 只處理「測試直接改 `_SRCSET_DECL`」。`main()` 裡 `_srcset_decl_install` 記下的專案根,以及上一次已讀好的 `_SRCSET_DECL` 快取,都會留到後面的測試。
  - 結果是「沒記下專案根就問宣告 → 不跑 git、沒有提醒」(S2 第 203 列)會看測試順序。若前面某個 `m.main()` 案例已經裝過,就會去讀一個可能已被刪的臨時專案,觸發 z3 的提醒或讀到別的專案。
  - spec 也沒寫 `install` 要把 `_SRCSET_DECL` 重設為「未讀」。
- 佐證:
  - file: `scripts/test_lumos.py:292` `_load_lumos_inproc` 是單例。
  - file: `scripts/test_lumos.py:63983` 該測試的說明提到「十幾處行程內 m.main()」,並要執行器存回入口改的環境變數。
  - file: `scripts/test_lumos.py:63974-64000` 有現成的「入口改什麼就存回什麼」守衛。
- 修法方向:明寫 install 必須同時清掉已讀快取;並把專案根與快取納入執行器每支測試前後的存回(同 `_keep_lumos_entry_env`)。

### z5
severity: minor
blocking: 否。這是一句不實的說明,但同節其他處已寫明實際範圍。

- 位置:〈宣告在哪裡生效〉第 137 行。

引句:「宣告成測試在實機驗收生效,是這個鍵唯一會放掉擋人判定的地方」

- 問題:這句不成立。
  - 宣告成測試讓 `_nodehome_is_test` 直接為真、不用旁證。被宣告的檔因此不再「要有家」,而每支檔有家是會擋 commit 與 push 的閘。
  - `_choice_is_test` 為真後,選擇點不再挑那些檔的行。
  - 實機驗收也不只一處:`_e2e_default_excluded` 還在 `_e2e_gate_modules`(`scripts/lumos:59233`)用於「改到驗收沒涵蓋的模組就擋」。宣告成測試的模組會因此繞過這道擋人判定。這一處的 `_e2e_default_excluded` 效果,〈回退〉與〈實務隱患〉都沒提。
- 影響:〈實務隱患〉REVISIT 的檢查條件(只看「底下有沒有套 application 外掛的建置檔」)是依「唯一」這句設計的,涵蓋面會偏窄。
- 佐證:
  - file: `scripts/lumos:60909` `_nodehome_required` 在判斷時略過測試檔。
  - file: `scripts/lumos:61972` 每支檔有家的 `blocked = bool(res["blocks"])`。
- 修法方向:刪掉「唯一」,列出每支檔有家、選擇點、實機驗收(含 `_e2e_gate_modules`)三處。

### z6
severity: minor
blocking: 否。只有作者寫錯宣告時才出事。

- 位置:〈設定鍵〉第 100 行。

引句:「建置外掛保證那不是正式碼,寫了就是寫錯」
引句:「`dir` 的最後兩段不能是 `src/` 加上 `test` 或 `androidTest` 開頭的名字」

- 問題:
  - 驗證只看 `dir` 的最後兩段。`{"dir":"app","kind":"main"}`、`app/src/test/kotlin` 這類包住或深入有保證前綴原始碼集的 `main` 宣告都合法。
  - 照〈宣告在哪裡生效〉表,`app/src/test/kotlin/FooTest.kt` 因此變成:提問類會出題、要有家、`_e2e_default_excluded` 為假而要重跑實機、選擇點會去挑測試碼的行。
  - spec 自己立的不變式,也就是「有官方保證的前綴一定不是正式碼」,對祖先或更深的 `dir` 沒被強制。
- 修法方向:對 `kind` 為 `main` 的項,`dir` 的任何一段落在 `src/` 後面且名字符合 `_SRCSET_SURE_TEST_NAME_RE`,就算寫壞。

### z7
severity: minor
blocking: 否。這是實作者照字面寫測試會寫出一支紅的測試。

- 位置:預期值表 S5(第 216 列)。

引句:「`pitfalls --diff` 的輸出沒有棧別題;主線拿掉宣告後重跑,有」

- 問題:可信版本是 `merge-base(HEAD, main)`。分支一旦分岔,之後在主線新增「拿掉宣告」的提交,分叉點不會動,重跑仍讀到有宣告的那一版,仍然沒有棧別題。
- 要讓「拿掉後有題」成立,測試必須在拿掉宣告之後重新建分支,或把主線合進分支。這正是〈讀哪一版〉的設計後果,但 S5 的步驟沒寫。

### 固定席逐條判
- `Systems/gradle模組認法`:0 條合約,不破壞。z2 是該節點「略過資料夾認測試原始碼集」行為被宣告意外改變。
- `Systems/pitfalls-code-loop`:
  - 「_pitfall_tier 維持 vault-free」不破壞,讀宣告只用 git。
  - 「過濾繼承 Check H」不破壞。
  - 分級單一算法受 z1 影響:主線 CI 重算的 tier 可能高於分支上算的。
- `Systems/每支檔有家`:
  - KEY 38 要求改 `_is_code_file` 時一起想到小改動閘與風險分級兩個消費者,spec 有想到,不破壞。
  - KEY 32「設定從同一個版本讀」的精神與 spec 一致。
  - 但宣告成測試不用旁證會放寬這道擋人閘(z5)。
- `Systems/棧別提問表態閘`:KEY 35 的適用範圍算在 `merge-base(主線, at_sha)..at_sha`。宣告卻讀 HEAD 的分叉點,兩者在 `--at-sha` 不等於 HEAD 時會錯位。CI 上相等,所以主要風險仍是 z1。
- `Systems/android-e2e-acceptance`:宣告成測試放寬 e2e 的範圍與未涵蓋模組擋,是 spec 承認的後果,見 z5 補充。
- `Systems/test-guard`:`_tg_kind` 不讀宣告,不影響。
- `Systems/規格閘`:小改動閘的擴散判定經 `_is_code_file`,宣告成正式碼會多算程式檔。spec 已列入同步清單,不破壞。

### 預期值表 S3 逐列核對
我用 `python3.14` 載入 `scripts/lumos`,實測了「沒宣告時」的每一格。

- 第 206、207、208、209、210、211、212、214、215 列:照〈宣告在哪裡生效〉表與〈設定鍵〉推一遍,答案都對。
- 第 209 列「沒宣告時本機測試、真、真、真、真、假」六格都對。
- 第 210 列「沒宣告時三格是真、假、真」對。實測 `_scan_test_path` 為真、`_stack_changed_ok` 為假、`_nodehome_is_test` 為真。
- 第 213 列的答案本身是對的,但如 z2 所述,選的輸入測不出洞。

### 宣告成測試「不改風險分級」
我逐一查過 `_scan_test_path` 的九處呼叫端與 `_nodehome_is_test` 的所有呼叫端。

- 分級只經 `claims`(`_stack_changed_ok`)與 `_is_code_file`。
- `_scan_test_path` 的九處呼叫端只影響題目、提示與角色,不進 `_pitfall_tier`。
- 照表加 `grading` 參數後,這句話成立。
- 新增的路徑:`_stack_platform_excluded`(`scripts/lumos:49101`)會因 `_scan_test_path` 把宣告成測試的 `.kt` 檔排除,可能讓「全是伺服端 Kotlin」的判斷改變而拿掉 Android 題。這只是題目變化,不是分級。

### 風險類逐類
- 併發:無。只讀 git 與設定檔,沒有共用寫入。同時兩個指令各讀各的。唯一的行程內共享狀態見 z4。
- 效能:
  - 我用「200 項宣告、5 萬條路徑、逐項比段」的最直白寫法測,一遍約 1.15 秒。
  - `_nodehome_required`、存量漂移的 `corpus` 與 `names_in` 會多遍呼叫 `_nodehome_is_test`,spec 沒寫逐路徑記憶化。
  - 實務上宣告只有個位數,影響小,不列為 finding,但實作時建議記憶化。
  - 第一次讀宣告的 git 成本,我實測為 78 毫秒。
- 資源:無。三秒上限有明寫,不產生暫存檔、不開長駐程序。
- 回滾:無新問題。revert 後鍵被忽略,指紋範圍的一次性副作用已寫。補充:退版後被宣告成 `main` 的檔恢復成被誤當測試,回到 z1 說的那個方向的反面,屬寬鬆,不會擋人。

最嚴重 severity 是 major,blocking 共 2 條(z1、z2)。
