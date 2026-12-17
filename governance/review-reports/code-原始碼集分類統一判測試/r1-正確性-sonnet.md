severity: major

我讀完整份 diff,並在臨時複本上跑了變異。repo 內的檔我沒動。

## z1 實機驗收預設排除把「以 Test 結尾」的正式風味資料夾也排除,關卡跟著放鬆
severity: major
blocking: 是
依據: repro: 在 repo 內用 importlib 載入 `scripts/lumos`,直接呼叫 `_e2e_scope_hit`(下面是實際輸出)
file: `scripts/lumos:58141`(`_e2e_default_excluded`)、`scripts/lumos:59399`(`_e2e_gate_modules` 的 `no_excl and _e2e_default_excluded(f)`)
引句:「or _srcset_kind(p) in _SRCSET_TEST_KINDS)」
- 失敗場景:專案有產品風味 `abTest`。改 `app/src/abTest/kotlin/a/A.kt`,而且設定沒寫 `exclude`。`_e2e_scope_hit` 回 `('app', False)`,也就是不在指紋範圍。
  - 這一步走到的是 `_srcset_name_kind("abTest")`,它符合 `[a-z][A-Za-z0-9]*Test` 而回本機測試。
  - 結果是:這個風味的正式碼變更不算進指紋,推送前不要求重跑實機驗收。`smokeTest` 這類名字同樣。
  - `_e2e_gate_modules` 也把它當預設排除而略過,連「模組沒列進設定」的提醒都不出。
- 這與 diff 自己的設計不一致:`_SRCSET_TEST_NAME_RE` 上方的註解承認「以 Test 結尾那一半沒有官方保證」。因此風險型樣掃描刻意不用它,免得被誤認的正式碼讓分級掉下來。但 `_e2e_default_excluded` 也不是提問類,卻吃同一個名字規則。
- 後果是放寬把關(放行未驗證的碼),不只是多問一句題。設計只把 `src/loadTest/Runner.java` 列為已知例外,沒列這一類。
- 補充:舊的通過紀錄遇到新指紋會因範圍變動而不吻合,要重驗一次,方向是安全的。有逃生口(寫 `"exclude": []`),但預設行為是靜默放寬。
```
app/src/abTest/kotlin/a/A.kt ('app', False) True
app/src/smokeTest/kotlin/a/A.kt ('app', False) True
app/src/main/kotlin/a/A.kt ('app', True) False
```
- 建議:實機驗收排除只認 `test`、`androidTest` 加大寫變體、以及官方原始碼集名(commonTest、jvmTest、androidUnitTest、androidHostTest、androidInstrumentedTest、androidDeviceTest 等)。或者至少在文件寫明這個已知例外。

## z2 九個呼叫點裡七處改接,測試只有結構守衛,沒有行為對照
severity: major
blocking: 是
依據: repro: 在 `/tmp/lumos-seat-work/.../mut` 複本上,把七處 `_scan_test_path(x)` 換成 `re.search(r"(?:^|/)tests?/", x)`,再跑 `-k srcset`
file: `scripts/test_lumos.py`(`t_srcset_callers`、`t_srcset_single_source` 新增段)
引句:「check("S6 直接用字面樣式的正好是列名的四支", users == allowed, str(sorted(users ^ allowed)))」
- 失敗場景:被換掉的七處是 `_scan_diff_for_irreversible_hints`、`_impact_decision_rows`、`_stack_platform_excluded`、`_review_role_changed_files`、`_pitfall_diff_collect` 的第二與第三個迴圈、`cmd_impact`。換掉之後這些地方又認不出 `testDebug`、`commonTest`,等於改動被撤銷。結果仍是 `97 passed, 0 failed`。
- 為什麼漏掉:`t_srcset_single_source` 用 AST 找 `_PITFALL_DIFF_TEST_PAT` 這個名字,只擋「直接退回字面樣式」。換成別的弱判法就不會被抓到。行為斷言只涵蓋 `_kt_sit_path_ok` 和 `_pitfall_diff_collect` 的第一個迴圈。
- 單獨退回字面樣式時的結果如下:
  - 退回第一個迴圈(`for f in added`)會讓 `t_srcset_callers` 紅(「不出棧別題」)。
  - 退回其他六處,各自只被 AST 守衛抓到。
  - 也就是說,守衛抓到的是「寫法」,不是「行為」。
- 限制:我只跑了 `-k srcset`,沒有跑全套。其他既有測試可能另外覆蓋其中幾處。
- 建議:至少各補一條行為斷言,都用 `testDebug` 或 `commonTest` 路徑:
  - 不可逆提示是否略過。
  - `_impact_decision_rows` 是否回 None。
  - `_stack_platform_excluded` 是否不把該檔算進去。
  - `_review_role_changed_files` 是否剔除。
  - `cmd_impact` 是否不帶 `stack_questions`。
  - 風險掃描的 added_by_stack 迴圈是否剔除。

## z3 「每支檔有家」把以 Test 結尾的正式風味 .kt 或 .java 免家
severity: minor
blocking: 否
依據: file: `scripts/lumos:60739`
引句:「if ext in main_exts.get("/".join(parts[:i]), ()) and _srcset_name_kind(parts[i]) in _SRCSET_TEST_KINDS:」
- 場景:`app/src/abTest/kotlin/a/B.kt`,同模組有 `src/main/kotlin/*.kt`。`_nodehome_in_stack_test_dir` 回 True,不再要求有家。
- 這是只多認、不少認,是設計接受的取捨,也有同模組有正式碼當旁證;影響只是治理約束放寬。與 z1 同根,一併列出。

## (a)(b)(c) 本案特定鏡頭
- (a) 順序沒有誤分。`_SRCSET_TEST_NAME_RE`、`_SRCSET_DEVICE_NAME_RE`、`_SRCSET_MAIN_NAME_RE` 的名字集合只在 `testMain` 重疊,而它依設計歸測試。
  - 我實測 `androidTestMain`(裝置)、`testMain`(本機)、`Test`(None)、`test_x`(None)、`test\n`(None)。
  - 本機與裝置的區別在所有呼叫端都不影響結果,因為都用 `_SRCSET_TEST_KINDS`。
- (b) `_choice_skip_dir_ok`:既有設定裡的 `app/src/androidTestDemo` 這類變體裝置測試資料夾,以前合法、現在回 None。
  - 後果是整個 `choice.skip_dirs` 鍵不用、全部照挑,是失敗安全的方向,只會多跑。
  - 訊息「不能是……測試 source set」夠清楚。實務上跳過測試資料夾本來就沒意義,不另報。
- (c) 指紋:新碼對含 `testDemo` 之類資料夾的專案會算出不同指紋,舊通過紀錄失效、要重驗一次。這是安全方向,另一個方向是 z1 的放寬。

## 其餘逐項查證(無問題)
- 邊界:空字串、`src`、`src/test`、`src/test/`、反斜線路徑都回 None 或與舊行為一致。5 萬層 `src/` 路徑 0.04 秒,20 萬字元名字約 1 毫秒,正規式沒有爆炸。
- `_srcset_hit` 回 `(None, parts, -1)` 時,`_srcset_is_test_code` 已用 `kind in TEST_KINDS` 先擋,不會拿 -1 去索引。
- `_nodehome_layout` 去掉 `break`、改用 `_srcset_name_kind == MAIN`,鍵一定以 `src` 結尾。`_nodehome_in_stack_test_dir` 不再另查 `parts[i-1]=="src"`,結果仍等價。讀取者(61055、61398、61420、71284、74509、97633、103849)都只是把 layout 傳給 `_nodehome_is_test`。
- `under_src` 的聯集:舊碼 test 與 androidTest 兩個名字都對應 `{.kt, .java}`,所以聯集與舊行為相同,沒有少認。
- 「只多認」:`_scan_test_path`、`_e2e_default_excluded`、`_choice_is_test` 都是舊判法 OR 新判法,沒有少認。
- 漏改的呼叫點:`_PITFALL_DIFF_TEST_PAT` 剩下 `_stack_changed_ok`、`_arch_code_file`、`_arch_alignment_hints`、`_pitfall_diff_collect` 的逐行掃段。
  - `_pitfall_diff_collect` 不在 AST 守衛的白名單,因為它那一處在逐行掃段之後有 `_scan_test_path` 與字面樣式混用。
  - `t_srcset_single_source` 的 `allowed` 只列四支,通過是因為該函式已把直接使用的位置改成 `_scan_test_path`。第 80904 行那一段實測沒被抓到,待確認;我讀到它是刻意保留的掃風險型樣段。
- 實測 `-k srcset` 在原 repo 為 97 passed, 0 failed。
- 衍生說明:`_srcset_is_test_code` 說「是」時,`_rg_is_test_path` 與 `_tg_kind` 也都說是。我用 test、androidTest、testDemo、commonTest、abTest、loadTest、androidInstrumentedTest、testFixtures、jvmTest 逐個驗過。

## 固定席逐條判定
派工單這次沒附固定席筆記(鏡頭計算超時)。這份 diff 沒動殘留索引。圖譜鏡頭無可逐條判的節點。

總結:max severity = major
