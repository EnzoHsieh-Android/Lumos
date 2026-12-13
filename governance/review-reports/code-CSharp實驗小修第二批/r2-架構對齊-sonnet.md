severity: minor

**1. 分層與依賴方向:對齊。**
- `_test_name_in_rev` 放在 `_test_exists_before` 正下方,舊函式改成轉呼叫它。對照 `scripts/lumos:15980` 附近,git 呼叫沿用原有的 `subprocess.run(["git","-C",...])` 寫法,沒有另外包 git 小工具。
- `_design_loop_cmd` 放在 `_nogo_light_cmd` 正下方,`_nogo_light_cmd` 和 `cmd_spec_gate` 都叫它。這是同一支檔裡「呼叫端往下叫小工具」的既有方向。
- `_bound_cs_name` 由 `_bound_cs_judge` 與 `_bt_cs_ran_count` 共用,對照 `scripts/lumos:80260` 與 `80297`。
- 判斷「算不算 C#」只呼叫 `_bound_is_cs`(`scripts/lumos:80252`),沒有另寫一份。
- 比對結果檔用 `_choice_cs_bound_hit`(`scripts/lumos:30018`),沒有另寫一份。
- 判斷「是不是代碼審迴圈」用 `startswith("code-")`,同檔另有多處這樣寫:`scripts/lumos:20575`、`20851`、`23007`、`23455`。
- 掃描器只動各自既有的常數與例外分支。

**2. 命名與錯誤處理:大致對齊,有一處不一致。**
- 新常數用 `_SG_NO_COUNT_WHY`、`_LENS_SLOT_*`,新函式用 `_lens_slot_topic`、`_design_loop_cmd`,都是檔裡慣用的底線前綴。
- `_kill_merge_off` 加的 `note=` 只接在印出那行(輸出到 stderr)。原因字串仍原樣記進 `mg.plats`,所以不影響既有判斷。
- `FileNotFoundError` 排在 `OSError` 之前、用 `entry.update(status=..., reason=...)`,跟同檔其他分支一致。
- 不一致:見下面 finding 1。

**3. 第二種做法:有一處輕微的。**
- `_spec_gate_judge_items` 裡用 `getattr(tails, "cs_ran", {})` 取值。這裡的 `tails` 一定是 `_BtTails`,同函式開頭 `scripts/lumos:16925` 是直接寫 `tails.noresult`。
- `getattr(..., None)` 的寫法只出現在 `_run_bound_tests`(`scripts/lumos:80736`),因為那裡的 `tails` 可能是一般 dict。judge 端不需要。
- 以 `why == _SG_NO_COUNT_WHY` 比對整句字串來決定要不要改寫原因,是新做法。既有做法是用 `_NAME_COLLISION_TAG`、`_BOUND_CS_TAG` 這類標記開頭,再用 `startswith` 判斷(`scripts/lumos:16876` 附近、`80238`)。
- 這個比對靠「一個固定句剛好沒被改過」運作,但結構上沒有分叉,所以只列 minor。
- 其餘沒有第二種做法:
  - 結果檔筆數沿用 `res["rows"]` 與 `NotExecuted`(`scripts/lumos:29964`)。
  - 新骨架用的是跟 `_ISSUE_BODY_SKELETON` 同一套常數與 `_write_lf`。
  - 測試裡沒有改模組全域變數的新手法。
  - 掃描器測試用 `subprocess.run([sys.executable, str(TOOL), ...])`,跟該檔既有測試一致。

**1. judge 端用 `getattr` 取旁路字典,同函式裡的 noresult 是直接取屬性**
severity: minor
blocking: no
佐證行:file: `scripts/lumos:16925`(對照 `scripts/lumos:16939` 新增的取法)
引句:「k = getattr(tails, "cs_ran", {}).get((node_id, plat, method))」

**2. 用整句字串相等判斷原因有沒有被改過,既有做法是標記開頭加 startswith**
severity: minor
blocking: no
佐證行:file: `scripts/lumos:80238`(`_BOUND_CS_TAG`,對照 `_spec_gate_verdict` 的 `startswith` 判法)
引句:「if n is None and k is not None and v in ("red", "green") and why == _SG_NO_COUNT_WHY:」

不對齊共 2 條,其中 major 0 條
