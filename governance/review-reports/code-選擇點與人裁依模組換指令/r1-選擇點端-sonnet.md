severity: minor

整份 diff 沒有找到會把存活或跑不出結果的行記成殺掉的路徑。pre 錯誤列與引擎交回的列分得開：只有 `pre` 帶 `_MODULE_CMDS_TAG` 的列會擋依覆蓋判的存活捷徑，`_choice_kill_cross_left` 只認不帶 `pre` 的列。我另外做了突變實驗。在複製出來的 repo 上改壞程式，再跑新測試，被改壞的點都被新測試抓到：
- 拿掉 `on_row` 的分組核對，`t_choice_kill_module_cmd` 紅。
- 拿掉 `cov_judge` 的 pre 判斷，`t_choice_kill_module_cmd` 紅四條。
- 跨組行數放寬，`t_choice_kill_module_state` 紅。
- `on_swap` 改成只比平台名清列，`t_choice_kill_module_state` 紅。

只跑完這四個突變；`merge_kind` 過濾、覆蓋與合批編譯開關、`killing_module`、solo 提示、`gone` 規則、`mods_same` 這幾個改壞點沒跑到。

另外，`t_choice_kill_no_table_same` 在 `/tmp/...` 這種有符號連結的 TMPDIR 下會紅在人裁輸出的相對路徑，改用 `/private/tmp/...` 就 33 條全綠。這是環境造成的，不屬於這一包。

## xd1 已完成計劃殺掉的行，會被 `gone` 規則重跑
severity: minor
blocking: 否
依據: rule: `Projects/選擇點與人裁依模組換指令_計劃#S4`
引句:「        gone = (disp == "killed" and mods_of is not None and evs and isinstance(evs[-1].get("killing_module"), str)」

具體輸入與執行路徑：
1. 某行 L 先前由計劃 P1 的測試 T1（在模組 m1）殺掉，帳上記了 `killing_module = m1`。
2. 之後 P1 完成，同一範圍裡改由進行中計劃 P2 守這行，P2 的測試在模組 m2。
3. `_choice_disposition` 認 P1 的殺掉，因為它的條件是 `killing_test in bound`，而 `bound` 含所有計劃，不論進行中或已完成。
4. `gone` 是拿 `mods_of(x)` 比對。`mods_of` 走 `_choice_test_order`，取的是 `guard["tests"]`，也就是只含進行中計劃綁的測試。
5. 這樣算出來是 `[[m2, …]]`，m1 不在裡面，`gone` 為真，這行被重跑。重跑只用 P2 的測試判；若 P2 的測試沒殺掉就寫成存活，原本「已完成計劃殺掉的行仍算已處置」的語意就丟了。

規格列的觸發條件只有三種：表被拿掉、測試搬到別的模組、測試同名被拒。「殺掉它的測試所屬計劃已完成」不在其中。我沒有做端到端重現，只確認了程式路徑：`_choice_guard` 的 `tests` 只迴圈 `live` 計劃，`_choice_bound_names` 掃全部 `Projects/`。

## xd2 `mods_of` 沒有照檔快取，每行都重算守衛測試排序
severity: minor
blocking: 否
依據: file: `scripts/lumos:96333`
引句:「                              mods_of=lambda x: _choice_line_modules(guard, [(t["plat"], t["name"]) for t in _choice_test_order(guard, x["file"])]))」

`_ChoiceKillRun.add` 與 `_choice_kill_group_say` 都用 `orders[file]` 快取排序，這個 lambda 沒有。`_choice_test_order` 每次對每個進行中計劃讀整份文字並跑 `_plan_system_links`。我量到 115KB 的計劃每次約 9 毫秒。只有「殺掉且帶 `killing_module`」或「存活且 `tests_sha` 相同」的行才會呼叫它，所以是時間乘行數的線性成本，不是爆炸。例如 10 個進行中計劃乘 500 行，大約多花十幾秒，發生在任何壞法開跑之前。在 lambda 裡加一個以檔為鍵的字典就能消掉。

## 固定席（圖譜鏡頭）
這次沒附固定席節點，也沒有「這次新增的殘留」段，所以這裡只依 diff 本身判斷。
- 這一包沒有新增殘留決策。依據：diff 裡沒有新的 `REVISIT:` 或 `RETIRE-IF:` 行，規格的〈實務隱患〉也沒被這一包的程式碼改動。
- 空窗期提示（`_SITUATION_RULE_MODULE_GAP_*`、`_situation_rule_module_gap`）已拿掉，`scripts/lumos` 裡也沒有殘留引用。這與計劃筆記的人裁一節一致；`多模組依模組選測試指令_計劃`、`規格閘` 這類舊筆記裡的空窗期字樣，我沒逐篇核對有沒有過期。
- 合約測試閘、規格閘、一般殺傷力驗證等其他節點：這一包沒有改它們的行為，只新增選填參數和組鍵，沒寫表的專案輸出不變，判不影響。

共 2 條，blocking 0 條，max severity minor
