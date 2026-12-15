severity: minor

整份 diff 讀完,我只找到一個顯示面的小問題:非台北時區的機器會把切點日期印成前一天。回傳碼、數字和分段都沒受影響。

### 切點與起訖日期用本機時區換算,非台北時區的機器會印成前一天
severity: minor
blocking: 否
引句:「return _dtm.datetime.fromtimestamp(k).astimezone().date().isoformat()」
依據: repro: `TZ=UTC LUMOS_REVIEW_BASIS_SINCE=2026-06-01 python3.14 -I rep.py`(`rep.py` 載入 scripts/lumos 的副本後直接呼叫 `_render_gov_seat_tokens([], root)`)
```
TZ=Asia/Taipei
  每席 token 與折入數(只算代碼審的輪;切點 2026-06-01,...
    上線前(2026-03-03 到 2026-06-01,不含切點):...
TZ=UTC
  每席 token 與折入數(只算代碼審的輪;切點 2026-05-31,...
    上線前(2026-03-02 到 2026-05-31,不含切點):...
    上線後(2026-05-31 到今天,只算有證據包的輪):...
```
- **成因:** 純日期在 `_review_basis_since_key` 裡被當成台北 00:00。`day()` 把那一刻換成本機時區的日期再印出,所以在 UTC 或其他比台北晚的時區,標題與兩段起訖日都少一天。
- **影響:** 只有顯示日期錯。分段用的是秒數比較,和時區無關,中位數與樣本數都沒錯。
- **測試:** 五支測試只比數字,沒有任何一支檢查日期字串,所以抓不到這件事。
- **計劃:** 〈審計修正紀錄〉的「實作訂正」三處偏離都沒提到這個。
- **建議:** 用固定的 `+08:00` 換算日期,或在日期後標明時區。

## 其他鏡頭逐項走過,判定沒有問題
- **只印不擋,回傳碼不變:**
  - `_lens_full_sha`、`_lens_git`、`_trusted_decl_ref` 內部都吞掉 `OSError`、`ValueError`、逾時,回 `None`。
  - 空 `.git` 資料夾、亂碼的 `.git` 檔、設定檔壞掉或 `evidence_pack` 不是物件,我實跑都照常印完。警告文字有過 `_esc_clean`。
  - `cmd_gov` 前面有 `--nags` 的提前 return,但它在 stats 之前。「窗口內無資料」的提前結束只發生在 `_render_gov_stats` 內部,新段另外呼叫,不受影響。
- **型別:**
  - `_GOV_FIELD_TYPES` 已限定 `loop`、`auditor`、`report_sha256` 是字串或 None,`ts` 是字串,`round` 是字串、整數或 None,`evidence_path` 是字串或 None。
  - 去重鍵與 `_roster_kind` 不會遇到不可雜湊或非字串的值。
  - 我手造 `auditor` 是 list 時確實會當掉,但 gov 讀帳時那一列已被整列跳過,走不到這裡。
- **時間:**
  - 邊界和 diff 裡寫的一致:切點前 90 天整算上線前,再早一秒不算,切點本身歸上線後,「到今天」的上界是 `now`。
  - ts 缺、壞字串或沒帶時區的輪被略過。
  - 切點設成 9999 年或 0001 年時,`day()` 會接住例外印「?」。
  - `_loop_ts_key`、`_review_basis_since_key`、`time.time()` 都是 UTC 秒數,單位一致。
- **讀帳映射:**
  - 只多帶 `tokens` 與 `evidence_path` 兩欄,沒有登記型別。
  - `canary_all` 的位置在型別驗證之後、`--since` 篩選之前。
  - 治理帳裡 `gate=="canary"` 的事件沒有 `loop`,會被 `_seat_tokens_rounds` 略過。
  - `findings`、`reported` 等舊帳缺欄時 `_cap_hint_round` 不會丟例外。
- **衍生資料:** 先挑有效 tokens 再去重,同鍵取第一筆有效值。折入數沿用 `_cap_hint_round`,乾淨輪回 0,沒載體也不是乾淨輪回 None。
- **效能:** 20 萬列各自成輪,約 0.67 秒;20 萬席擠在同一輪,約 0.31 秒,沒有平方級行為。
- **外來字串:** 迴圈名與席名不會被印出,設定檔警告有消毒。
- **測試:**
  - 五支新測試加映射測試,`-k seat_tokens` 與 `-k gov_canary_mapper_tokens` 共 5 個子集,實跑全綠。
  - 切點固定在過去,邊界用固定偏移的 `timedelta` 算,不依賴今天日期,也不依賴 DST。
  - 測試裡替換掉的 `m._render_gov_seat_tokens` 作用在每次重新載入的新模組上,不會漏到別的測試。
  - 其餘替換都有還原。
- **計劃對照:** 範圍 1 到 5 與 S1 到 S5 的字面和程式行為一致。實作訂正寫的三處偏離合理,除了上面那個沒寫的時區問題,我沒看到別的。
- **圖譜鏡頭:** 沒有收到固定席筆記。這份 diff 沒改任何閘、合約或回傳碼,唯一多出的行為是 `gov --stats` 末尾多印一段。`Systems/loop-convergence-recording` 新增的 WHY 行已綁測試 `t_seat_tokens_ignores_since`,內容與程式一致。
- **秘密掃描:** 證據包說這輪沒跑。我讀過的內容裡沒有密鑰或憑證形狀的字串。

臨時目錄已用編排者給的整行字面指令刪除。

severity: minor
