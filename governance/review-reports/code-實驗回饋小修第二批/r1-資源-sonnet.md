severity: minor

說明:鎖 `/Users/enzo/.cache/lumos/dispatch-lens/37b25ab6….json.warming` 我只看沒動。鎖內 PID 62533 當時還在跑(`lumos dispatch-lens … --deadline 42`,存活 8 秒),是正在暖鏡頭的程序,不是殘鎖。所有量測都在 `git clone --shared` 複本和合成的消費專案裡做。

量測基準是 34 支工具檔(`_VENDORED_ALL`),合成的消費專案有完整指紋清單,改動範圍是「改 `scripts/hooks/pre-push` 加 `app.txt`」。

**R1 重複算工具副本狀態**
severity: minor
blocking: 否
- `scripts/lumos` 的 `_small_change_check`:先呼叫 `_vendored_skip`,同一範圍接著又在 `_sc_judge` 裡算 `_vendored_state(rr, end)` 與 `_vendored_state(rr, start)`。兩邊算的是同一對狀態,沒有共用。
- 實測:
  - `_vendored_skip` 一次 70 次 git(每個版本 34 次 `git show` 加 1 次讀指紋清單,兩個版本)、1.34 秒。
  - `_sc_judge` 在改動碰到 `scripts/hooks/` 或錨點檔時又是 70 次、1.39 秒。
  - 兩者相加 140 次、2.86 秒,後 1.3 秒是白算。
- 影響只有 1 到 3 秒的推送前延遲,不影響正確性。
- 引句:「new_intact = _vendored_state(rr, end)[0] - (_vendored_state(rr, start)[1] if start else frozenset())」
- 「沒有工具檔名就不算」捷徑判得對:
  - 刪除的工具檔在 `_sc_changed_files` 裡路徑還在,會被判到。
  - `_lint_new_changed_files` 本來就不收刪除檔,所以不影響。
  - 改名只看新路徑,和「只看新路徑」的規則一致。
- 範圍寫成三點(`A...B`)時,`_diff_range_ends` 每次多跑一次 `git merge-base`,沒有快取。
- 新增告警閘多出的 1.3 秒落在 `budget_end` 起算之前,所以沒有 deadline 時不吃檢查命令的預算。

**R2 `t_small_change_skips_vendored` 單支 46 秒,餘裕只有 4 倍**
severity: minor
blocking: 否
- 在 `-k small_change_skips_vendored` 單獨跑,最慢那支是它,46.2 秒(執行器上限 180 秒,顯示餘裕 4x)。
- 原因:每個情境都真跑 70 到 140 次 git。
- 推送前的閘會切四片同時跑,負載高時可能逼近上限。
- 同樣是新測試的 `t_seat_check_reads_seats_array` 12.9 秒、`t_seat_check_seats_unmatched_rc2` 10.9 秒,都在 15 秒 timeout 之外的整體上限內,沒有問題。
- 引句:「def t_small_change_skips_vendored():」

**其他項目,無問題**
- `t_lint_new_includes_test_guard` 只剩 2 秒餘裕:
  - 這 2 秒來自測試自己設的 `budget_sec=32`、`floor=30` 和注入的 3 秒 sleep,與本 diff 無關。
  - 該測試的改動不含工具檔名,捷徑讓 `_vendored_skip` 不執行,不吃這 2 秒。
  - 該測試實測 19.7 秒通過。
- `@Config` 兩步判斷確實線性。對 `_TG_SKIP_ANN_RE` 與 `_tg_config_range_skip` 量測:
  - 32000 個 `@Config(` 接成一行,0.004 秒。
  - 1MB 單行(空白、`@a.` 重複、`@x` 重複再接 `@Config(`)全部 0.01 到 0.04 秒。
  - 2MB 單行 `@Config(` 加長字串,0.014 秒。
  - 規格 S6 要求「32000 個 `@Config(` 一秒內判完」,實測 0.004 秒。
- `seat-check` 材料讀取:
  - 派工單、報告、每份材料各讀一次;相對路徑讀不到才多試一次派工單目錄。
  - 10 萬席(8.4MB 派工單)加 29MB 材料:`--seat` 挑席 1.28 秒、RSS 667MB。
  - 29MB 材料加 300 句不在材料裡的引句:12.87 秒,基準版(`a6074273`)12.98 秒、620MB,沒有退步。
  - 引句在每份材料上做 `h.replace(" ","")`,所以越界引句數乘上材料大小成平方成本。這是舊寫法,本 diff 沒有加重,屬範圍外,我只附數字。
- 暫存與子程序:
  - 被審程式碼沒有新增暫存檔或子程序。
  - 新測試用的 `mkdtemp` 在執行器的 `gctl-run-*` 隔離根底下,跑完收乾淨(實測 TMPDIR 空)。
  - 我自己的臨時目錄已用字面絕對路徑刪除,沒有留下背景程序。

最嚴重 severity:minor;blocking 共 0 條
