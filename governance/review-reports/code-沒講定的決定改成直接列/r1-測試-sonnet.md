severity: minor

這份測試整體守得住。我只找到一處改壞後測試照綠。

**驗證範圍**
- 讀完整份 diff,對照計劃 S1 到 S11 與預期值表。
- 逐行讀了 `_sd_` 函式本體,還跟舊版同名測試比對過。
- 在 `--shared` clone 上不改測試、只改 `scripts/lumos`,各自跑 `-k t_spec_decisions`:
  - 基線:339 個全綠。
  - 我試了 6 種改壞,其中 4 種有紅:
    - 兩個排序名次對調:1 個紅。
    - 拿掉「清單是別份計劃的」那一擋:2 個紅。
    - 收件時不查 `same_as` 的型別:3 個紅。
    - 選擇點那一份少收「答過照這樣」:5 個紅。
  - 其中 1 種(材料分份時,保留舊清單的條件多加 `made` 相等)其實不改變行為,同一份清單的 `made` 本來就相同,不算漏。
  - 剩下 1 種(情況欄放寬)測試照綠,見下面唯一的 finding。
- 計時:`t_spec_decisions_units_cover_large` 的 3 秒上限,實測約 0.4 秒,有約 7 倍餘裕,依我實測的 0.4 秒看,不會在別台機器變不穩。
- 條款對測試:S1 到 S11 與預期值表每一列都找到對應的斷言。
- 舊斷言:被拿掉的「反例、誰說的」逐筆核對測試,對應的行為已經一併從程式移除,沒有把還有效的行為一起丟掉。

severity: minor
blocking: 否
判準:只有 `situation` 一欄的「純標點視為沒寫」沒被測試釘住,其他兩個主欄都有,屬覆蓋可以更完整,而且我講不出會造成實際傷害的情境。
依據: rule: Projects/沒講定的決定改成直接列_計劃#S4
檔案位置: file: `scripts/test_lumos.py:218180` 一帶的 `t_spec_decisions_units_rows`
引句:「({**bef, "situation": 1}, "situation 要寫"), ({**bef, "now": None}, "now 要寫"), ({**bef, "alt": " 。"}, "alt 要寫")」
重現:把 `_sd_shape` 裡對 `situation` 的檢查從 `_real_chars(it[k])` 放寬成 `it[k].strip()`(`situation` 為 `" 。"` 這類純標點就能過),重跑後 `-k t_spec_decisions` 的結果是 339 個全過、0 個失敗。
原因:`situation` 只測了非字串(`1`),沒測純標點。`now` 與 `alt` 有測 `" 。"`,所以這兩欄放寬會紅。建議補一條 `{**bef, "situation": " 。"}`。

**清理**
我的臨時目錄 `/tmp/lumos-seat-work/code-沒講定的決定改成直接列/測試-sonnet` 和跑出來的 4 份 `gctl-run-*` 現場都已刪除。刪完後 shell 的工作目錄已不存在,所以出現了一則 `getcwd` 警告,不影響結果。
