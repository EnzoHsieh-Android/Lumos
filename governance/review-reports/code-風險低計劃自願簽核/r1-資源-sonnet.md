severity: minor

### F1 規格閘每次對風險低計劃整本讀一次治理帳,沒簽也讀
severity: minor
blocking: 否
引句:「evs, gerr = _gov_vc_gate_events(rr, "signoff")」
file: `scripts/lumos:16829`

1. 輸入:任何門判低的計劃跑 `lumos spec-gate`(含 `--no-run`),而且它從沒簽過。
2. 走到 `_spec_gate_front` 的 `if judged["door"] == "low"`,再進 `_spec_gate_voluntary_sign_line`。這裡先讀帳、後判有沒有簽。`_gov_vc_gate_events` 用 `_retro_read_bytes(limit=None)` 把整本帳讀進記憶體再逐行篩。
3. 我拿本 repo 的帳實測(23MB、127025 行,只有 56 筆 signoff 事件),在我自己複製出來的 `lumos` 副本上直接呼叫那個函式。一次耗時 0.45 秒,tracemalloc 尖峰約 52MB,而且是在規格閘既有的帳讀取之外多出來的一次。
4. 影響是帳越長、每次風險低規格閘越慢。沒有逾時或擋下的場景,所以只記 minor。要降成本,可以改成「這份計劃有簽才讀」,或沿用規格閘已讀的那一份。

### manifest 命中判定
- `test_lumos.py:163826`、`163903`、`163944`:RUF059 未使用的解構變數(`p2`、`d2`、`p`)。測試裡只取用要的回傳值,沒有行為影響,判誤報。
- `test_lumos.py:163946`:DTZ005 `datetime.datetime.now()` 沒帶 tz。它只用來造假帳行的 `ts` 字串(`isoformat(timespec="seconds")`)。`gov --stats` 在這支測試裡跑成功,四個子斷言都過,判誤報。

### 本鏡頭其他檢查(沒有發現)
- **子程序與逾時**:這次沒新增子程序或執行緒。簽核互動仍走既有的 `_waive_origin_tty(timeout=300)`,沒有新的等待路徑。
- **`_expected_table` 回傳形狀**:`data` 只在 `probs` 為空時非 None。`_spec_gate_voluntary_sign_line` 在 `probs` 為空後才呼叫 `_expected_table_sha(data)`,不會把 None 傳進去。我讀了原碼,沒有再構造其他輸入驗證。
- **NFC**:`mine` 預篩和 `_expected_sign_hits` 都用 NFC 比 plan。
- **同計劃多筆簽核**:任一筆相符就算,測試 ④ 涵蓋「簽 A、B 兩版後表改回 A」。
- **`gov --stats`**:新增的篩選是對已載入的 `ded` 做一次線性掃,沒有新增讀帳。`voluntary` 不是布林的行,在 `_GOV_FIELD_TYPES` 登記為 `(bool,)` 之後被整行跳過,測試 ③ 的 `"yes"` 案例有驗。
- **簽核事件重跑**:重跑會多寫一筆事件。推送前與規格閘都以「任一筆相符」判斷,所以多筆是無害的。
- **測試實跑(`-k` 子集,都在 repo 根)**:全綠。涵蓋 `sgfix_signoff_expected`(12)、`nogo_skip_logic_version_pin`(1)、`sgfix_voluntary`(5)、`sgfix_gov_stats`(4)、`sgfix_spec_gate_voluntary`(8)、`signoff_expected_refuse`(6)。沒有紅燈,所以沒有留下 `gctl-run-*`。
- **測試抓錯能力**:S11 的 table_sha 是獨立算法另算。S13 有「只看最後一筆」「印在測試之後」「風險高也印」的對照。S14 有沒簽的對照組。

### 圖譜鏡頭固定席答覆
- **lumos-cli-read(search 預設排除 superseded 的 INVARIANT)**:不影響。diff 沒碰 search 與讀取路徑。
- **design-loop(處置閘第五步)**:不影響。diff 沒碰處置閘,也沒動 loop 與審材判定,只動簽核與規格閘的一行輸出。
- **pitfalls-code-loop、loop-convergence-recording、reversibility-governance-ledger(RISK)**:不影響合約。ledger 這一篇多了 `voluntary` 欄位登記與 WHY 行。`gov --stats` 的人簽/AI 簽改成只數必簽,與該篇原有說法一致。舊事件沒有 voluntary,仍算必簽。
- **bound-tests-gate(固定席綁定測試必須真跑)**:不影響。S6 綁定的 `t_signoff_expected_refuse` 還在,我實跑是綠的,新增的測試名也都存在。
- **測試假綠形態(修 bug 要有前置斷言)**:不影響。新測試有 `★前置★` 斷言,例如先確認門判風險低、風險高對照組、先確認簽成自願簽。
- **guard-kill**:不影響,diff 沒碰 guard kill 的 rc 與 JSON 輸出。

最高嚴重度:minor
