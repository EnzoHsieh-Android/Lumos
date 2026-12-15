severity: major

### 第二種中位數 `_int_median`
severity: major
blocking: 是
引句:「不用 statistics.median(浮點遇大整數會溢位)。」
依據: file: `scripts/lumos:19551`(`_render_gov_choice` 用 `import statistics` 和 `statistics.median`,同一份 `gov --stats` 報表)

- 同一份報表的選擇點段已經用 `statistics.median` 算中位數(`scripts/lumos:19557`)。新碼另寫了一套 `_int_median`(diff 的 `scripts/lumos` 新增段),同時多了一個區域函式 `med`。
- 作者的理由是「浮點遇大整數會溢位」,這個理由不成立。`_seat_tokens_valid` 把 tokens 限在 0 到 10 億,折入數是條數,兩邊都是小整數。`statistics.median` 算 `(a+b)/2` 在這個範圍內不會溢位,也不會失精度(遠小於 2^53)。
- 同一個理由也寫進了圖譜的 `WHY:` 行,放在 `[不選:…浮點中位數(大整數溢位)…]`(`Systems/loop-convergence-recording.md`),所以筆記裡的因果跟著錯。
- 真正有道理的差別是輸出格式。鄰居的 `med` 用 `:g`,會把 1234567 印成 `1.23457e+06`。這可以靠 `statistics.median` 加上 `str(int(...))` 或 `median_low`/`median_high` 解決,不需要自己造一個。
- ⚠ 判斷:我把它判成「引入第二種做法」(major)。如果編排者認為「整數輸出且偶數筆整除」是專案應有的新慣例,這條可以降成 minor,但那要改掉錯的理由。

### 三問

**1. 分層與依賴方向:對齊,有一點偏差**
- 新函式放在 `_render_gov_false_positives` 後面、`_render_gov_stats` 前面,鄰居的段落也是這個位置(`scripts/lumos:19783` 一帶)。
- 它呼叫的都是既有函式:`_roster_kind`(`scripts/lumos:25198`)、`_loop_ts_key`(`scripts/lumos:23634`)、`_cap_hint_round`(`scripts/lumos:21026`)、`_review_basis_since_key`(`scripts/lumos:21584`)、`_evidence_pack_config` 和 `_review_basis_config`。沒有跨層直呼。
- 鄰居的各段(`scripts/lumos:19989` 的誤報段、`scripts/lumos:20049` 的選擇點段)都從 `_render_gov_stats` 內部呼叫。新段改由 `cmd_gov` 在 `_render_gov_stats` 之後呼叫(diff 的 `scripts/lumos` 約 20611-20614 行)。這個偏差有理由。`_render_gov_stats` 在窗口內無資料時會提前結束(`scripts/lumos:19940`),新段不吃 `--since`,放在裡面會被一起跳過。`cmd_gov` 呼叫 `_render_gov_nags` 的先例也在同一處(`scripts/lumos:20497`),所以結構上對齊。
- 節點縮限在新函式裡判,不在 `cmd_gov` 判。`_render_gov_stats` 本身也收 `node` 自己判(`scripts/lumos:19980` 一帶),所以一致。
- 讀帳映射多帶 `tokens` 和 `evidence_path` 兩欄,另外在 `cmd_gov` 留一份 `canary_all`。這跟映射裡既有的 `report_sha256` 等欄位寫法相同。
- 分輪是自己用 `(loop, round)` 當鍵做的(`_seat_tokens_rounds`)。鄰居 `scripts/lumos:20054` 也是這樣內聯分組。另一支 `_disposal_round_groups`(`scripts/lumos:43037`)是單一迴圈用的,遇到不合形的輪會回錯誤,不適合跨迴圈,所以這裡另寫不算第二種做法。

**2. 命名與錯誤處理:對齊**
- 命名:`_SEAT_TOKENS_*`、`_seat_tokens_*`、`_render_gov_seat_tokens` 跟 `_SEAT_NOISE_*`、`_seat_noise_*`、`_render_gov_*` 的前綴風格一致。
- 訊息開頭:用「提醒:」,跟 `scripts/lumos:6284`、`scripts/lumos:12641` 一致。
- 日期換算:`day()` 接 `(ValueError, OverflowError, OSError)`。鄰居 `_seat_noise_window_start`(`scripts/lumos:19725`)只接 `ValueError`。新碼多接兩種,是因為切點可以被環境變數設成 9999 年或 0001 年,理由寫在註解裡。
- 現在時間:新碼用 `time.time()`。鄰居 `_seat_noise_window_start` 用 `datetime.now().astimezone().timestamp()`。兩者等價,檔頭已有 `import time`,不列。

**3. 第二種做法:一處,就是上面那條**
- `_int_median` 是第二種做法。
- 設定讀法重用了 `_evidence_pack_config`、`_review_basis_config`、`_lens_full_sha`,沒有另寫。
- 消毒重用了 `_esc_clean`。
- 時間鍵重用了 `_loop_ts_key`。
- 折入數重用了 `_cap_hint_round`。
- 併筆重用了 `_review_yield_round` 的鍵。
- 日期格式化只有 `day()` 一份,檔內沒有同功能的既有函式。
- 判 git 專案用 `(root / ".git").exists()`,全檔有十幾處同寫法。
- 測試輔助 `_stk_write`、`_stk_row`、`_stk_carrier` 是新寫的造帳函式。鄰居也有直接寫 `.canary-log.jsonl` 的先例(`scripts/test_lumos.py:9192`、`scripts/test_lumos.py:33465`、`scripts/test_lumos.py:41043`),而且要造「只帶 tokens、載體欄位」的原始帳列,用真的 `canary record` 做不到。不列。

**文件:對齊**
- 圖譜 `WHY:` 行有 `[出處:]`、`[因:]`、`[不選:]`、`[test:]`,位置在 `loop-convergence-recording.md` 同組 `WHY:` 的最後,句式與相鄰條目一致。唯一問題是 `[不選:]` 裡「浮點中位數(大整數溢位)」引用了上面那個站不住的理由。
- `06-代碼審與推送.md` 把新說明併進既有的「記帳時讓工具核對每條發現有沒有寫依據」那一列,沒有新開列。這跟誤報段在同一列的處理方式一致,但那一格現在很長,只是版面問題,不列。
- `Systems/loop-convergence-recording.md` 那條「逐席段自帶 56 天窗口…」已經補上新段不吃 `--since` 的說明。

不對齊共 1 條,其中 major 1 條

沒有「lumos 自動附加」的固定席(證據包也沒附上)。
