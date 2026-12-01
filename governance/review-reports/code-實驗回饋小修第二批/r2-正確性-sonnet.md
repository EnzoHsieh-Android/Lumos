severity: major

我逐條對照了〈修補配對案例〉。G1、G2、G3、G5、G6、G7 的 repair 與 preserve 都對得上,各自的測試(`t_roster_flat_without_auditor_skipped`、`t_small_change_vendored_state_once`、`t_seat_check_pick_error_only`、`t_tq_config_sdk_not_skip`、`t_lint_waive_choice_with_diff_on_main`、`t_lint_new_diff_accepts_empty_tree`)我都跑過,全過。G4 的 repair 沒做完,見 C1。

1. C1:`--ledger` 加上含孤立代理字元的席名,`seat-check` 會噴 traceback
severity: major
blocking: 是
file: `scripts/lumos:40012-40016`(`cmd_seat_check` 寫越界帳那段)。
失敗場景:
- 派工單 `{"round":"r1","seats":[{"seat":"q\udc80","materials":["m.txt"]}]}`,報告裡有一句引句不在 `m.txt` 裡。
- 執行 `lumos seat-check r1-x.md --dispatch d.json --seat $'q\x80' --ledger L.jsonl`,走到寫帳那行時丟出 `UnicodeEncodeError: 'utf-8' codec can't encode character '\udc80'`。
- 這個例外不在 `except OSError` 的範圍裡,所以不會變成 rc2,而是 traceback。`L.jsonl` 已被 `open("a")` 建成空檔。
- G4 宣稱「席名含孤立代理字元時印出不崩潰」,只修了 stdout,漏了這條同樣會用到席名的路徑。
- 最小重現就是上面那條指令。
- 我沒有確認主線是否也會崩,但這次修補宣稱的就是這個保證。
引句:「f.write(json.dumps({"round": rnd, "seat": out["seat"],」

2. C2:測試沒涵蓋 C1 的路徑
severity: major
blocking: 是
file: `scripts/test_lumos.py:50983`(`t_seat_check_lone_surrogate`)。
失敗場景:
- 這支測試的五段都沒帶 `--ledger`,也沒有「席名含孤立代理字元、同時有出界引句」的案例。
- 所以 `ensure_ascii=False` 的寫帳那段不管怎麼改壞,測試都照綠(C1 就是例子)。
- 修法有兩種,擇一:帳也用 `ensure_ascii=True` 寫,或把 `UnicodeEncodeError` 一併接成 rc2。測試補一個帶 `--ledger` 的案例。
引句:「check(f"E2 席名含孤立代理字元({label})rc 不是 1、沒有 traceback", r.returncode in (0, 2) and "Traceback" not in se」

其餘逐項檢查的結論,都不報:
- roster 判形狀:`seats` 優先、flat 沒有 auditor 照舊跳過、`seats` 是空陣列算 0 席,都符合計劃範圍 2 與 S10。
- `_vendored_range_states`、`_vendored_skip`、`_sc_judge`:起點、終點狀態只算一次,「新增的原封不動」判法(終點原封不動且不在起點存在集合)邏輯一致。
- `_small_change_check` 只在改動裡有工具檔名時才算工具副本清單,這條捷徑合理。
- `_range_start_sha`、`_choice_range` 的前綴空樹處理合理;`_lint_new_verdict` 改寫範圍字串時有 `head_ref` 守著。
- `_seat_check_pick` 和 `_SeatPickError` 的流程走得通,`seat_mats` 沒有未定義路徑。

臨時目錄 `/tmp/lumos-seat-work/code-實驗回饋小修第二批/r2-正確性-sonnet` 已刪。

最嚴重 severity:major;blocking 共 2 條
