severity: major

審查範圍:這包測試與筆記的 diff 讀完整份;7 支新測試在原 repo 各跑一次,全綠(21、29、8、5、13、16、8 條斷言)。另在複製品裡對 `scripts/lumos` 做了一次改壞實驗。

### Finding 1:`t_guard_kill_abort_prints_excerpt` 抓不到「不同摘錄也被印成『摘錄同上』」

severity: major
blocking: 是
file: `scripts/test_lumos.py`(新增的 `t_guard_kill_abort_prints_excerpt`);被守的程式在 `scripts/lumos:35575-35586`

這支測試只造兩條配方,它們共用同一個壞基準,所以兩列的 `fail_excerpt` 一字不差。因此「摘錄只在一字不差時才印『摘錄同上』」這個條件沒有被測到。

- 改壞:把 `if r["fail_excerpt"] in _shown_ex:` 改成 `if _shown_ex:`。這樣第二個 abort 之後的列一律印「摘錄同上」,哪怕那一列的原因完全不同,例如另一個模組的指令寫壞、或另一種 Gradle 錯誤。
- 影響:這正是本次改動要讓使用者看到的資訊(基準為什麼不綠)。改壞後第二個不同原因會被吞掉。
- 結果:測試仍是 8 passed、0 failed,照綠。
- 被守的行為:計劃預期值表 S3 第三列「摘錄一字不差,第二列後只印『摘錄同上』」,以及條款 S3「同一段摘錄只印一次」。
- 缺的案例:再加一條摘錄不同的 abort 列(例如第二條配方走另一個壞指令),斷言它的摘錄有完整印出。
- 同一個 diff 裡,「一行跨組、原因各異」的對照只在選擇點那側測過(`t_choice_kill_base_red_why_each_group`),guard kill 這側沒有。

引句:「同一次指令裡摘錄跟前面某一列一字不差時只印「摘錄同上」;不是 abort 的列不印」

依據: repro: 在複製品把 `scripts/lumos` 的 `if r["fail_excerpt"] in _shown_ex:` 改成 `if _shown_ex:`,清掉 `__pycache__` 後執行 `python3.14 -B scripts/test_lumos.py -k t_guard_kill_abort_prints_excerpt`
```
    11.1s  t_guard_kill_abort_prints_excerpt  (餘裕 16x)
────────────────────────────────────────
8 passed, 0 failed
```

### 各鏡頭結論

**(a) 其餘新測試的殺傷力**:沒找到具體的改壞而照綠。
- `t_bound_tests_red_why_excerpt` 用了 120 字外、200 行雜訊、色碼、Go 輸出、空輸出、巨量輸出等邊界,並先驗前置條件確實成立。
- `t_run_no_result_gradle` 涵蓋混合輸出(一紅一空)、整行與夾在行中間的差別、Python 與其他平台不受影響。
- `t_bound_tests_report_module_cmd` 涵蓋同名多模組各記一項、紅時各項判定不同、沒有表時沒有新欄位、50 項上限與 4096 位元組截斷。
- `t_bound_tests_module_table_error_says_truth` 驗了硬擋欄在會擋時記真、只提醒時記假。
- `t_push_gates_say_one_line_each` 直接從 `pre-push` 讀轉印樣式,用 `grep -E` 實跑。
- 測試裡改動的 `os.environ` 與 monkeypatch(`_choice_since`、`_bound_tests_check` 等)都在 `finally` 還原。

**(b) 改掉的兩處舊期望**:沒有放掉原本要守的行為。
- `t_cs_choice_requirement` 從 `out == ""` 改成「恰好一行以『[spec-gate 推送前] 選擇點:這次不用處置(』開頭」,反而更嚴。
- `_MCN_EXPECT_*` 只新增 `base_red_why` 欄與一行原因,並把兩平台的原因改成各一段。這跟計劃〈實務隱患〉事先寫明的一致,附了註解,其餘期望沒動。

**(c) 筆記與程式對照**:抽查的以下幾項都對得上,沒找到「照筆記操作會做錯事」的地方。
- 常數:`_KILL_WHY_HEAD_MAX`=300、`_KILL_WHY_MAX`=600、`_KILL_WHY_TAIL`=120、`_BOUND_MODULE_RUNS_MAX`=50。
- 掛鉤轉印樣式含「新增告警閘」。
- 判紅說明欄是「rc= 加 `_kill_fail_why_line`」。
- `_BOUND_QUIET_REASONS` 三種狀態。
- `base_red_why` 已登記在讀帳欄位型別表。

**(d) 條款綁的測試名**:S1 到 S7 綁的 7 個測試名都存在於 `scripts/test_lumos.py`,內容各自測的是那條條款。S4 的測試只直接驗 `_choice_base_red_why`,終端多印一行與治理帳 `base_red_why` 的接線靠既有的 `_MCN_EXPECT_*` 釘住,可接受。

**manifest 命中**:落在改動行上的條目,我判為誤報或與本次無關(併發類題目依派工詞標誤報)。沒有真隱患需要逐條展開。

**圖譜鏡頭**:這次沒有固定席節點(鏡頭計算超時)。我自己讀了 `bound-tests-gate`、`guard-kill`、`規格閘`、`pitfalls-code-loop` 幾篇的改動,沒有破壞它們宣稱的合約。
- `_run_bound_tests` 簽名與 `_choice_kill_judge` 回傳形狀都沒動。
- 說明欄仍以 `rc=` 開頭、單獨一行。
- 選擇點原因冒號前段仍是「基準不綠沒跑」。

總結:本報告最高嚴重度 major
