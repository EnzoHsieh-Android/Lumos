severity: major

我只讀、沒改任何檔,也沒跑測試。鎖檔 `…7ec9056d….json.warming` 不存在,所以沒有鎖要處理。我對照過 fd39e07f 的真實程式碼與 r3 的修補差異。

### j1 架構對齊的提問走字面樣式,準則和說明文字都對不上
severity: major
blocking: 是
引句:「架構對齊找對照檔(_arch_alignment_hints)也直接用字面樣式」
對照位置:
- file: `scripts/lumos:80790`,`_arch_alignment_hints` 的入口是 `if not _arch_code_file(f): continue`。
- file: `scripts/lumos:79549`,`_arch_code_file` 用 `_PITFALL_DIFF_TEST_PAT.search(f)`,吃整條路徑。
- file: `scripts/lumos:80801`,只有同層鄰居過濾那一行 `_PITFALL_DIFF_TEST_PAT.search(p.name)` 是只看檔名。

說明:
- `_scan_test_path` 的準則是「認錯只會少掉提問或提示的呼叫點,問整條名字規則」。架構對齊三問(對照組、`idiom_skills`、三問)就是這一類,認錯只會少問。
- 修補新增的理由是「它只看檔名、不看路徑」。這只對 80801 的鄰居過濾成立。決定「這支改動檔要不要進架構對齊」的是 80790 的 `_arch_code_file(f)`,它吃的是整條路徑,原始碼集規則套得上。
- 具體分歧:同一個提交加了 `shared/src/commonTest/kotlin/a/Helpers.kt`(檔名不帶 Test)。
  - 棧別題、情境題、決策列、角色鏡頭、不可逆提示、平台排除都把它當測試,不出題。
  - 架構對齊仍把它當程式檔,找鄰居、掛 `idiom_skills`、出三問。
- 這支檔又判成「不是測試」,在同一份風險報告裡出現兩種答案。這正是「同一件事只有一個判法」要避免的第二種做法。
- `_arch_code_file` 同時被舊檔清單(80534、80540)共用。那邊刻意留字面樣式有理由:Konsist 會掃 testFixtures。所以要拆成「提問用」和「舊檔清單用」兩路,不能整支換掉。
- S4 測試把 `_arch_code_file(.../androidTest/...)` 釘成 True,說這是「照舊」。這只是釘住現況,不是在說明為什麼該保留。
- 結論:要嘛讓 `_arch_alignment_hints` 入口改問 `_scan_test_path`,要嘛把理由改成真正成立的那句,並在準則裡列為例外。

歸因:有證據的修復回歸,但只限那句錯誤的說明文字;那個行為本身是原有漏查。
- `git show b970ff0b:scripts/lumos | grep -n "_arch_alignment_hints)也直接"` 沒有輸出,表示修前版本沒有這句。
- r3-repair-code.patch 第 17 行才新增這句。
- 80790 的 `_arch_code_file` 入口兩版相同,r3-repair 沒動它,所以分歧在修前就存在。
- 這句話是修補為了讓「直接用字面樣式」的名單看起來自洽而加的,但和實際程式碼對不上。

### j2 選擇點的測試判法在同一個函式裡留著兩套
severity: minor
blocking: 否
引句:「ss == "sharedTest" or _srcset_name_kind(ss) in _SRCSET_TEST_KINDS:」
對照位置:
- file: `scripts/lumos:95470`,`_choice_is_test`。
- file: `scripts/lumos:95488` 附近,`_choice_cov_test_srcset` 改問 `_SRCSET_TEST_NAME_RE.fullmatch`。

說明:
- 摘要寫「選擇點改問名字規則」,但 `_choice_is_test` 還留著 `ss.endswith("Test") or ss.startswith("test")` 的鬆判法,只在後面多加一個 OR。
- 新分支實際只新增 `androidTestDemo`、`androidTestDebug` 這類名字,其餘早被舊的兩個前後綴判法吃掉。
- 具體分歧:`app/src/testing/…` 或 `src/tests/…` 在 `_choice_is_test` 判成測試,在 `_srcset_name_kind`、`_choice_cov_test_srcset`、每支檔有家都判成不是。同一個選擇點模組內兩個函式答案不同。
- 這兩個鬆判法修前就在,文件只說是已知代價,沒說為什麼選擇點要比名字規則更鬆。

歸因:有證據的原有漏查。`startswith("test")` 與 `endswith("Test")` 在 r3-pack 第 542 行是舊行(以減號行出現);修補差異沒有碰 `_choice_is_test`。

### j3 暫存專案的快取半成品會被當成完整結果回傳
severity: minor
blocking: 否
引句:「_SRCSET_REPO_CACHE["兩支檔"] = ("", _srcset_pair_results(m, root))」
對照位置:
- file: `scripts/test_lumos.py`,`_srcset_scan_results` 開頭的 `if _SRCSET_REPO_CACHE: return`,位置在新增的 `_SRCSET_REPO_CACHE = {}` 之後。
- 其他 `t_` 測試的快取慣例我沒逐一比對,所以這條只講程式碼本身的行為。

說明:
- 快取只要有任何一個鍵(例如 `commonTest`)就視為完整。
- 若中途炸掉(git 或子程序失敗),後面的 `t_srcset_callers`、`t_srcset_untouched_same` 再呼叫時會直接拿到缺 `"兩支檔"` 鍵的字典,連鎖 KeyError。
- 測試輔助函式的狀態還原做得對:`min_lines`、`_KT_DT_ROWS`、`_KT_DT_ERR` 都在 finally 還原。修補新增的 `no_min` 哨兵也照這個慣例。

歸因:未判定。我沒有對兩個提交各跑一次比對這段測試程式的差異。

### 核對過的主張
- 新函式位置與命名一致:
  - `_srcset_*` 一族緊貼 `_gradle_test_module`、`_gradle_module_parts` 與 `_gradle_module_of`(`scripts/lumos:95074`)。
  - `_scan_test_path` 放在 `_PITFALL_DIFF_TEST_PAT` 旁邊(`scripts/lumos:50230`)。
  - 回傳形狀:判斷類回 bool,`_srcset_hit` 回三元組並以 `_srcset_kind` 包薄一層。
  引句:「_SRCSET_MAIN, _SRCSET_UNIT, _SRCSET_DEVICE = "正式碼", "本機測試", "裝置測試"」
- 準則逐點對照,除 j1、j2 外都對得上:
  - `_e2e_default_excluded` 只問 `_srcset_sure_test`,並保留舊的任一位置比對。
  - 風險型樣掃描的三處(`_stack_changed_ok`、79551、80910)仍用字面樣式,分級不受影響。
  - 提問類九處都問 `_scan_test_path`。
  引句:「or _srcset_sure_test(p))」
- 沒有複製常數:
  - 舊的 `_CHOICE_COV_TEST_SRCSET_RE` 已刪,`_choice_cov_test_srcset` 改問 `_SRCSET_TEST_NAME_RE`。
  - `_TEST_PAT` 區域別名已刪。
  - `t_srcset_single_source` 用語法樹釘住字面樣式只准四支函式讀。
  引句:「return bool(_PITFALL_DIFF_TEST_PAT.search(rel)) or _srcset_is_test_code(rel)」
- 測試慣例:`t_` 開頭;`_srcset_` 開頭的輔助函式;`t_android_layout_corpus` 與新測試共用 `_ANDROID_LAYOUT_PATHS`。
  引句:「_ANDROID_LAYOUT_PATHS = [」
- `_nodehome_layout` 拿掉 `break` 是刻意的,說明有交代。我推演鍵都以 `src` 結尾,所以 `_nodehome_in_stack_test_dir` 裡「查得到就代表前一段是 src」的註解成立。
  引句:「版面的鍵一定以 src 結尾(_nodehome_layout 只在「src 加正式碼名」的位置記)」

未發現跨層直呼或繞過既有入口(`_gradle_module_of` 一族、`_scan_test_path` 都走原有路徑)。
