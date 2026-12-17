severity: major

這一席只看架構對齊。對照 `r2-pack-code.patch` 和 repo 頭提交 `b970ff0b` 的實碼後,有 1 條 major、3 條 minor。

### j1 同一個「是不是測試原始碼集」的問題有兩種強度,只有一部分呼叫點照「放鬆把關就用有保證那一半」的準則選
severity: major
blocking: 是
引句:「if cur_file and _scan_test_path(cur_file):   # 跟推送前分級的提問類共用同一個測試檔判定(字面樣式加 Gradle 測試原始碼集)」
對照位置:
- file: `scripts/lumos:95012`(`_srcset_sure_test`)
- file: `scripts/lumos:58141`(`_e2e_default_excluded`)
- file: `scripts/lumos:7559`(`_scan_diff_for_irreversible_hints`)
- file: `scripts/lumos:49437`(`_review_role_changed_files`)
- file: `scripts/lumos:50230`(`_scan_test_path`)

說明:
- 修補後有兩套強度:「有保證前綴那一半」(`_srcset_sure_test`)和「含以 Test 結尾那一半」(`_srcset_name_kind` / `_srcset_is_test_code`)。
- 選哪一套的準則是「認錯會不會放鬆把關」。程式裡只在兩處寫了這條準則:`_e2e_default_excluded` 的 docstring,和 `_scan_test_path` 的 docstring(只講風險型樣掃描)。
- 準則沒有套到同樣會因認錯而放鬆的兩處:
  - `_scan_diff_for_irreversible_hints` 把「被認成測試的檔」整支跳過,不再出不可逆提示。
  - `_review_role_changed_files` 把這種檔從角色鏡頭的改動檔清單剔掉。
- 具體會分歧的輸入:產品風味叫 `abTest` 的正式碼 `app/src/abTest/kotlin/a/Pay.kt`,內含 `db.execSQL("DELETE FROM t")`。
  - 字面樣式 `_PITFALL_DIFF_TEST_PAT` 對它是 None,我實跑過。
  - 所以改前會出不可逆提示、會進角色鏡頭。
  - 改後 `_srcset_is_test_code` 回 True(種類是本機測試、副檔名 `.kt`、下一段是 `kotlin`),兩邊都被靜默跳過。
  - 同一個路徑,`_e2e_default_excluded` 為了避免這種誤放鬆,刻意回 False。
- 維護風險:往後新增呼叫點的人只能靠「哪一邊看起來對」去猜該用哪一套,沒有單一規則。
- 修法方向:把「放鬆把關的呼叫點一律用 sure 版」寫成一條,並在 `_scan_test_path` 與這兩處說明;或承認這兩處接受誤認,寫理由並加一支測試釘住。

歸因:有證據的原有漏查。
- 查法:`git show 7d982dd64:scripts/lumos | grep -n 'cur_file and _scan_test_path\|if not _scan_test_path(path)'`,結果 7559 與 49437 兩行在修前版本就存在。
- 對 `1ea1e041d` 跑同一條指令,結果相同。
- 修補只動了 `_e2e_default_excluded` 與 `_srcset_sure_test`,沒有把準則套到這兩處。
- 修補確實新增了第二套強度(`_srcset_sure_test`),讓這個不一致第一次可見。

### j2 選擇點的測試判法在同一個函式裡疊了新舊兩種規則,同區另一支判法又取窄的那一種
severity: minor
blocking: 否
引句:「if ss.endswith("Test") or ss.startswith("test") or ss == "sharedTest" or _srcset_name_kind(ss) in _SRCSET_TEST_KINDS:」
對照位置:
- file: `scripts/lumos:95452`(`_choice_is_test`)
- file: `scripts/lumos:98044`(`_choice_cov_test_srcset`)

說明:
- 新加的 `_srcset_name_kind` 只多認 `androidTest[A-Z]…` 這類變體,前面三個舊的行內條件原封不動。
- 舊條件比共用規則寬:`tests`、`testing`、`testutil` 在 `_choice_is_test` 是測試,共用規則回 None。
- `_srcset_name_kind` 已認得的名字,舊條件幾乎都已涵蓋。所以這一行是「新舊併用」,不是「改問共用規則」。
- 同一個選擇點區域的 `_choice_cov_test_srcset` 已完全改成窄的共用正規式。測試 `got == {... "testing": False, "tests": False ...}` 把窄的那邊釘死。
- 結果:`src/testing/` 在「改到的行算不算測試」是測試,在「掃覆蓋時跳不跳」不是,兩邊會各自演化。
- diff 沒有說明為什麼留寬的那一半。

歸因:有證據的原有漏查。`git show 7d982dd64:scripts/lumos | grep -n 'ss.endswith("Test")'` 在修前版本就有同一行(95452),修補沒碰這個函式。

### j3 允許直接讀字面樣式的四支函式,只有三支在 docstring 說明理由,`_arch_alignment_hints` 沒有說明也沒有答案釘
severity: minor
blocking: 否
引句:「允許直接用字面樣式的函式由 t_srcset_single_source 列名釘住。」
對照位置:
- file: `scripts/lumos:80797`(`_arch_alignment_hints` 的 `_PITFALL_DIFF_TEST_PAT.search(p.name)`)
- file: `scripts/test_lumos.py:22818`(allowed 集合)
- file: `scripts/test_lumos.py:22750`(`t_srcset_untouched_same`)

說明:
- `_scan_test_path` 的 docstring 只解釋了 `_stack_changed_ok` 與 `_arch_code_file` 不改接的理由。
- `t_srcset_untouched_same` 也只釘了這兩支加 `_nodehome_is_test`、`_testmap_is_test` 的答案。
- `_arch_alignment_hints` 在 allowed 集合裡,卻沒有任何一處說明為什麼是刻意不同。
- 實際上它只看 `p.name`(檔名,不是路徑),所以原始碼集規則本來就套不上,理由其實成立,但沒寫。
- 護欄用「列名單」釘死函式名,不釘行為。有人把這支改成 `_scan_test_path`,護欄會報名單不符,但沒有說明「刻意不同」的依據可查。

歸因:未判定。這四支函式的名單是整包新增的,我沒對修前與修後兩版逐一比對這支函式的說明。

### j4 測試輔助的快取與替換寫法跟測試總檔慣例略有出入
severity: minor
blocking: 否
引句:「_SRCSET_REPO_CACHE["兩支檔"] = ("", _srcset_pair_results(m, root))」
對照位置:
- file: `scripts/test_lumos.py:142611`(同檔既有的 `orig = m._KT_DT_ROWS` … 在 finally 還原)
- file: `scripts/test_lumos.py:120926`(`t_stack_min_lines_default_unchanged` 的 S42 斷言「全表只有 react-parallel 帶 min_lines」)

說明:
- 慣例是「存 orig、finally 還原 orig」。這裡的 `_KT_DT_ROWS` 有照做。
- 但 `spec["min_lines"] = 2` 還原時用 `spec.pop("min_lines", None)`,沒存原值。現在剛好沒有這個鍵所以安全,但 S42 依賴這一點,而兩者靠註解維繫。
- `_WORKTREE_TEXT_CACHE.clear()` 與 `_KT_BUILD_VERDICT_CACHE.clear()` 是清除共用單例上的快取,沒有還原。
- `_SRCSET_REPO_CACHE` 是邊建邊填的模組級快取:`_srcset_pair_results` 若丟例外,字典已非空,下一個呼叫的測試會拿到缺 `"兩支檔"` 的殘缺快取而 KeyError。
- 同一個字典混放兩種值形狀:`(rel, dict)` 和 `("", dict)`。

歸因:有證據的修復回歸。`_srcset_pair_results`、`_SRCSET_PAIR_*`、`_srcset_impact_json` 在 `r2-repair-code.patch` 才新增(修前版本不存在),所以這些寫法是修補帶進來的。`_SRCSET_REPO_CACHE` 本身是修前就有。

## 核對過的主張
1. 放置位置:`_srcset_*` 一組放在 `_gradle_test_module` 與 `_gradle_module_parts` 之間,和 `_gradle_*` 同區,命名與常數風格一致。
   - 但它把 `_gradle_test_module` 和它呼叫的 `_gradle_module_parts` 隔開了,距離主要呼叫端約 4.5 萬行。
   - `_scan_test_path` 放在 `_PITFALL_DIFF_TEST_PAT` 旁邊,位置合理。這一點我只當風格,沒列 finding。
2. 單源:舊別名 `_TEST_PAT` 與 `_CHOICE_COV_TEST_SRCSET_RE` 已收掉。
   - 我用 AST 掃過,直接讀 `_PITFALL_DIFF_TEST_PAT` 的函式就是 `_scan_test_path`、`_arch_code_file`、`_arch_alignment_hints`、`_stack_changed_ok` 四支,和測試的 allowed 集合一致。
   - `_rg_is_test_path`(64936)與 `_tg_kind` 仍各自內嵌一份「以 test/androidTest 開頭或 Test 結尾」的名字規則。
   - 它們不是第二種做法的新增。S6 用「共用分類說是測試的,它們也一定說是」單向釘住,我認為夠用。
3. 修補新增寫法:`_srcset_sure_test` 與 `_e2e_default_excluded` 的改法,與 `_srcset_hit` / `_SRCSET_*` 同風格。
   - `_SRCSET_SURE_TEST_PAT` 是字串常數,組成 `_SRCSET_TEST_NAME_RE`,不是複製兩份正規式。
   - 測試端 `_SRCSET_NAME_RE_PATTERN` 是刻意逐字釘死。
4. 跨層直呼:沒發現繞過入口。九處提問類呼叫點都改問 `_scan_test_path`。

## 沒核對的範圍
- 沒讀 `docs/` 筆記與計劃,所以「Systems/gradle模組認法」的內容沒對照。
- 沒跑任何測試,也沒驗證測試是否真的紅過。
- 沒逐一檢查 `_nodehome_*` 內部改寫的邊界行為,那屬於正確性席。
- 沒查 `TEST_PROFILES` 與 `_nodehome_stack_test_dirs` 的漂移守衛細節。

## 鎖檔
指定的 `…/21cfebaf….json.warming` 在檔案系統上不存在,`ls` 回「no matches」,所以沒有鎖可檢查或清理。
