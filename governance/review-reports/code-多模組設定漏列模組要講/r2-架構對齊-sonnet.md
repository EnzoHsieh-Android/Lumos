severity: minor

**1. 分層與依賴方向:對齊。**
- `_gradle_build_dirs_at` 收回 `_ls_tree_items` 的結果時,只收路徑正好是候選的項目(`want = set(cands)`)。鄰居也是在 `_ls_tree_items` 回來之後自己再篩一次。`_e2e_fingerprint` 給了 pathspec,回來的仍多於所要,所以它在 `scripts/lumos:54146` 後面接著用 `_e2e_scope_hit` 篩。
- `_cd_kind` 的呼叫端(`scripts/lumos:63543` 起)也是用 `p.encode()` 對 key 精確查表。
- 所以「`_ls_tree_items` 回傳是超集合,由呼叫端自己收斂」是既有做法。修補沒有改 `_ls_tree_items`,也沒有新增跨層呼叫。
- `_e2e_gate_modules` 現在是 `app, inside = _e2e_scope_hit(f, e2e, dirs)`,`dirs` 來自 `_e2e_scope_dirs(e2e)`。這跟 `scripts/lumos:54146`(`_e2e_fingerprint`)和 `scripts/lumos:56057`(`_e2e_coverage_report`)的寫法一樣。
- `scripts/lumos:54672` 和 `scripts/lumos:55325` 只取 `[1]`,那是因為它們用不到第一格,所以不算不一致。
- 修補同時拿掉原本自己拼的 `apps` 集合與 `_e2e_prefixes` 查表。這就是上一輪那條「重拼範圍判斷」被收回,現在只剩一種做法。

**2. 命名與錯誤處理:大致對齊,有一處殘骸(F1)。**
- 擋下與回 None 的處理沒變:`_gradle_build_dirs_at` 在 git 失敗時回 None,`_e2e_gate_modules` 照舊用 `_e2e_gate_block` 擋。
- 新變數 `want`、`p` 的命名沒問題。
- 說明文字(`_gradle_dir_prefixes`、`_lint_new_out`)寫「跟另一支的差別」「哪條路不填這欄」,這個寫法在檔內有先例。例如 `_e2e_scope_dirs` 的「兩邊共用這一支」、`_lint_new_out` 本來就有的「回合結束檢查那條路兩個恆為空」。
- `_gradle_dir_prefixes` 說明裡提到的 `_kt_build_candidates` 確實存在(`scripts/lumos:45166`)。`report_only_modules` 只在推送路徑填,這點對照 `scripts/lumos:51279` 也屬實。

**3. 第二種做法與殘骸:沒有第二種做法,但有一處殘骸(F1)。**
- 測試 `t_gradle_module_of` 改成 `_load_lumos()`,理由是它要替換 `_ls_tree_items` 與兩個上限。這跟 `_e2eg_eval` 說明所寫的做法同一類。
- `test_lumos.py:13267` 的 `_load_lumos` 每次載入新的一份,`_load_lumos_inproc`(`test_lumos.py:277`)是單例。這個測試要替換內部函式,不能改到單例,所以用 `_load_lumos` 是對的。
- 檔內其他地方也有同樣的取法(`_lng_module` 那一類)。
- 這個測試函式後面(`test_lumos.py` 約 22159 行)另一支測試仍用 `_load_lumos_inproc()`。該處不在本次修補範圍內,我也沒看到它替換內部函式,所以不列。

### F1 收回候選後 `name` 變成沒用到的變數,`d and` 也多餘
severity: minor
blocking: 否
引句:「d, _, name = p.rpartition("/")」
對照位置:同檔鄰居對不用的拆包值一律用 `_`、`_typ`、`_oid`,例如 ``scripts/lumos: `54097` 起 `_ls_tree_items` 內的 `mode, _typ, oid` ``,以及本函式同一個迴圈裡的 `for pb, (mode, _oid)`。
為什麼算不一致:改成 `p in want` 之後,`name` 不再被讀。原本靠 `name in _GRADLE_BUILD_NAMES` 判斷,現在這個分支已經死了。`d and p in want` 裡的 `d and` 也跟著多餘,因為 `want` 裡的候選都是 `f"{d}/{n}"`,`d` 必定非空,所以 `p in want` 成立時 `d` 必定為真。
歸因:修補帶進來的。
建議怎麼對齊:改成 `d = p.rpartition("/")[0]`,或 `d, _, _name = ...`。`if d and` 可以保留當防呆,也可以刪;兩種都不影響結構。

不對齊共 1 條,其中 major 0 條
