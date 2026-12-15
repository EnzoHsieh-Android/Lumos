severity: minor

這輪只找到一條不一致,而且結構是對的。

### 日期固定換成 UTC+8,跟同一份報表其他段用本機時區不同
severity: minor
blocking: 否
引句:「return _dtm.datetime.fromtimestamp(k, _dtm.timezone(_dtm.timedelta(hours=8))).date().isoformat()」
依據: file: `scripts/lumos:19728`(`_seat_noise_window_start` 與 `_render_gov_false_positives` 同一份 `gov --stats`,都用 `_dtm.datetime.now().astimezone()`、`fromisoformat(...).astimezone()` 的本機時區)
- 專案裡 `+08:00` 的寫法都是字串常數(`_REVIEW_BASIS_SINCE`、`_FINDING_SEAT_SINCE`、`_SECURITY_SEAT_SINCE` 等)。我沒找到別處用 `timezone(timedelta(hours=8))` 建時區物件來印日期。
- 這是專案內第一個「固定台北時區印日期」的點,但同一份報表其他段仍照本機時區,所以兩邊可能差一天。
- 計劃〈依據來源〉有補理由:純日期的切點是台北 00:00,用本機時區換會印成前一天。這個理由成立,我沒當成 major。
- 歸因:有證據的修復造成。修前 `76e0250e` 用 `.astimezone()`,跟鄰居一致;修後 `47b65bf7` 才改成固定 UTC+8。兩版差異在 `r2-repair-review.patch`,新增的 UTC 時區測試也印證了這個改動。
- 性質上是為了修另一個缺陷而換的取捨,不是另寫一套。

### 三問

1. **分層與依賴方向:對齊。**
   - 新函式放在 `_render_gov_false_positives` 與 `_render_gov_stats` 之間(`scripts/lumos:19887`),比照鄰居 `_render_gov_*` 的位置。
   - `cmd_gov` 讀帳映射多帶 `tokens` 與 `evidence_path` 兩欄,跟 `false_positives`、`report_sha256` 同一種寫法。
   - 呼叫點在 `_render_gov_stats` 之後,節點縮限在新函式裡判,計劃寫明理由(`_render_gov_stats` 窗口內無資料會提前結束)。
   - 重用 `_roster_kind`、`_cap_hint_round`、`_loop_ts_key`、`_review_basis_since_key`、`_evidence_pack_config`、`_review_basis_config`、`_lens_full_sha`、`_esc_clean`。沒有跨層直呼。

2. **命名與錯誤處理:大致對齊,有上面那一條 minor。**
   - `_SEAT_TOKENS_*`、`_seat_tokens_*` 比照 `_SEAT_NOISE_*`、`_seat_noise_*`。
   - 「提醒:」開頭跟 `scripts/lumos:6284`、`12468` 同。
   - `(root / ".git").exists()` 是專案常見的判 git 寫法(`scripts/lumos:7991`、`21281`)。
   - 取現在時間用 `time.time()`,專案裡有 41 處,另一種寫法 `datetime.now().astimezone().timestamp()` 數值等價,不列。
   - 例外處理的寬度與位置:`day()` 只接 `ValueError`、`OverflowError`、`OSError`,不是裸 `except`,位置在換日期處。
   - `tokens` 不登記進 `_GOV_FIELD_TYPES`,有註解與計劃條款說明理由。
   - 修補把自寫的 `_int_median` 換成 `statistics.median`,這部分比修前更對齊(鄰居 `_render_gov_choice` 在 `scripts/lumos:19549` 起已有 `statistics.median`)。
   - 鄰居用 `:g` 印,這裡改成 `int()`,計劃寫了理由(大數會印成科學記號)。

3. **第二種做法:沒有。**
   - 一輪的併筆與折入數重用 `_review_yield_round` 的鍵和 `_cap_hint_round`。
   - 輪的歸段新寫的是 `_seat_tokens_segments`,但它是「依時間歸前後段」,專案沒有同功能的函式,不算另寫一套。
   - 時間鍵用 `_loop_ts_key`,切點用 `_review_basis_since_key`,設定讀法用既有的 `_evidence_pack_config`、`_review_basis_config`,消毒用 `_esc_clean`。
   - 測試的造帳輔助 `_stk_*` 是新寫的,但測試檔本來就一功能一套造帳輔助(`_clp_ledger`、`_fc_ledger`、`_tqg_ledger` 等),且重用了 `_lng_module`、`_nh_repo`、`mkvault`、`run`,所以不是第二種做法。
   - 測試裡改 `TZ` 並呼叫 `tzset`(`r2-repair-review.patch` 的新增段)有 `finally` 還原,不算不一致。

### 文件部分
- 圖譜摘要行的 `WHY:` 帶 `[出處:]` `[因:]` `[不選:]` `[test:]`,跟鄰居一致。
- 那一行比鄰居多縮排兩格,落點在最後一條 `WHY:` 之後,這個不列。
- 逐席段那條說明已補上「每席 token 段不吃 `--since`」,手冊表格列也有改(我只讀了 diff)。

### 行為證據
- 主張:修補後正常路徑仍成立。輸入是帶台北切點的造帳,預期是上線前後兩段中位數與樣本數正確。
- 命令 `python3.14 scripts/test_lumos.py -k seat_tokens` 在分支頂端(修後 `47b65bf7`)跑,20 passed、0 failed。
- 修前我沒跑,只讀了差異,所以「修前同案例結果」留未判定,原因是只能比較程式碼差異。
- 這只證明修後測試通過,不是整體無回歸保證。
- 沒驗到的範圍:`gov` 全流程在非台北時區下的整頁輸出、手冊表格列的實際文字。

不對齊共 1 條,其中 major 0 條

沒有 lumos 自動附加的固定席。
