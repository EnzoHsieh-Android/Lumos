severity: minor

## F1 剛好六支的排序邊界沒有測試守著
severity: minor
blocking: no
引句:「order = each[cid] if len(each[cid]) <= _SPEC_GATE_RUN_SHOWN else sorted(each[cid], key=lambda t: t[1] == "green")」
歸因:有證據的原有漏查。這是本輪新增的程式與測試,修前版本(938b5de)沒有這段邏輯,所以不是修復造成的回歸;對應的測試缺口在這一版才出現。
依據: file: `scripts/lumos:17660`(修後 2bd40aa 的 `_spec_gate_run_clauses`)
失敗場景:有人把 `<=` 改成 `<`,一條剛好綁六支、其中一支是紅的,紅的那支就會被排到最前面,跟「列得完就照綁定順序」不符。`t_spec_gate_lists_every_bound_test` 只測了兩支、八支、九支,沒有剛好六支,所以測試照綠。被保護的只是顯示順序,不影響判定,所以只算 minor。

兩版查證:
- 修後:我在複製出來的 2bd40aa 上把 `<=` 改成 `<`,跑 `python3.14 scripts/test_lumos.py -k spec_gate_lists`,結果 `9 passed, 0 failed`。測試沒有翻紅。
- 修前:沒有這段邏輯,無法比較,未判定。
- 另外直接跑 `_spec_gate_run_clauses`:六支全綠印 `T0 綠…T5 綠` 沒有「另有」,七支全綠印 `…T5 綠;另有 1 支:綠 1`。實作本身的邊界是對的。

## 三問回答

**① 原問題的修復效果有什麼行為證據?**
- 主張:一條綁多支測試時,每支各印名字與結果。
- 輸入:餵 `_spec_gate_judge_items` 的假逐支結果,S1 為六或七支綠,或六綠加一紅,另加含「)、;」和換行的說明。
- 預期與實際:
  - 一綠一紅的那條印出 `S1 紅(R 紅、T0 綠…;另有 1 支:綠 1)`,紅的排最前。
  - 七支全綠印 `另有 1 支:綠 1`。
  - 只綁一支的那行格式沒變。
- 案例來源:2bd40aa 的 `scripts/lumos` 與 `t_spec_gate_lists_every_bound_test`。
- 命令:`python3.14 scripts/test_lumos.py -k spec_gate_lists`,結果 9 passed、0 failed。
- 修前版本的行為(一條只印一支)我沒有實跑,只看了 diff 的減號行,所以這條只算「修後行為成立」。

**② 修補處的正常、錯誤與相鄰呼叫路徑是否仍成立?**
- 成立,新程式碼沒有讓 rc2 擋下變成例外:
  - `_finding_flag_fill_hint` 對中文 id、含空白、含單引號的 id,以及同時有真 ESC 和字面 `\u001b` 的 id 都能印出。
  - 三個旗標的擋下路徑都保留 rc2。
  - 相關測試通過:`canary_record_finding_seat` 48 passed、`finding_kind_ledger` 9 passed、`escape_auto_code_finding_severity` 7 passed、`spec_gate_run_summary` 1 passed。
- 舊字面比對:我 grep 過「還沒標的」和「[spec-gate] 跑:」。除了本次新增的測試,沒有其他程式、測試或手冊在比對出處席位那段舊訊息;`跑:` 這行只有 `scripts/lumos:17666` 一處印出。
- `_kill_esc(hidden=True, wide=True)` 不動中文、引號、空白、尖括號,只換控制字元和隱形字元。照貼回 shell 這件事對正常 id 成立。
- 兩個只是顯示上的小事,沒有實際誤導,所以不列為發現:
  - id 含真控制字元時,補齊提示的字面是 `\u001b`,照貼回去會變成不同的 id,同樣會被擋。
  - 真 ESC 與字面 `\u001b` 在提示裡分不出來。
  - 多支的綠說明若含換行,會把「跑:」那一行拆成兩行。單支綠說明在修前就會這樣,所以不是新增問題。

**③ 新發現在修前、修後各是什麼結果?**
- F1 只在修後版本存在,修前沒有對應程式,修前結果未判定(無適用)。

## 查了什麼與未驗範圍
- 手冊與筆記:code-loop 與 design-loop 兩份手冊的新句「給了就要每條都標,少標會被擋並印出補齊後的寫法」與程式行為一致。兩張問題單、`Systems/規格閘`、`Systems/canary-audit` 的新增行也與程式一致。
- 沒有動帳的格式與寫入,新舊互讀、冪等、寫一半這幾類不適用。
- 沒跑不帶 `-k` 的全套,也沒做效能與大輸入檢查。
- 圖譜鏡頭:這次沒附固定席節點(鏡頭計算超時),我沒有逐條判節點合約,這部分未判定。
- 角色卡:沒附。
- 證據包和 `r2-behavior-cases.json` 我沒有讀,所以修復與保留案例是自己造的最小輸入,不是配對案例。

## 清理
已跑 `rm -rf /tmp/lumos-seat-work/code-規格閘逐支印與記帳補齊提示/正確性-sonnet`,確認該資料夾已不在。本次測試沒有留下 `gctl-run-*` 暫存現場,所以沒有另外刪除。
