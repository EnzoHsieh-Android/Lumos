severity: minor

我在複本上改壞 40 處判斷分支各跑一次對應測試:36 處測試轉紅,3 處存活,1 處沒套上(第一輪的 `W_waived` 字串出現兩次,第二輪重寫後被殺)。存活的 3 處都不到 major。邊界輸入我另外實跑過,程式行為都正常。沒有 blocker 或 major。

### 密鑰去向「還有幾筆沒寫進證據包」的門檻沒驗到邊界
severity: minor
blocking: 否
引句:「ev, byf = setup(lid, rows=[{"source": s, "state": "checked", "detail": "", "omitted": (2 if s == "secret-scan" else 0)} for s, _x in _RBJ_ROWS])」
依據: repro: 把 `_review_basis_secrets` 的 `elif row["omitted"] > 0:` 改成 `elif row["omitted"] > 1:`,跑 `t_secret_hits_without_disposition_listed`
```
V2_omitted rc 0 SURVIVED
```
- 測試只用 `omitted=2`。`omitted=1` 時該印「密鑰去向沒核完」卻不印,測試照綠。
- 預期值表 S11 沒有明講這個數字,所以只算次要子情境沒驗。
- 歸因:未判定。修前版本我沒另外跑。

### 處理提示用完整判讀結果,不受 200 筆上限影響:這點沒有測試守
severity: minor
blocking: 否
引句:「check("S8 處理提示列到第 230 條(一行)", len(hint) == 1 and "230" in hint[0], r.stderr[-500:])」
依據: repro: 把 `_review_basis_after` 的 `_review_basis_hint_lines(res["items"], sevs, show)` 改成 `_review_basis_hint_lines(_review_basis_capped(res["items"]), sevs, show)`,跑 `t_basis_items_cap`
```
J_hint_all_items_capped rc 0 SURVIVED
```
- 程式裡的說明寫著「不受 200 筆上限影響」,測試只驗第 230 條在提示裡。第 230 條本來就是 major,會被優先留進記下的 200 筆。
- 被上限擠掉的 minor(例如第 253 條)有沒有列進提示,沒有任何斷言。
- 測試的說明寫「應抓到提示只看記下的那批」,這句話實際上沒被守住。
- 歸因:有證據的原有漏查。這個測試在這一輪沒有改這處。

### 兩支測試的時間門檻在機器負載高時可能誤紅
severity: minor
blocking: 否
引句:「check("丁 六萬條 repro:20 秒內全部判有、沒有條目因預算用完記 budget", states == {"has": n} and secs < 20, f"{states} {secs:.1f}s")」
依據: repro: 同時 5 個程序跑變異測試時,`t_basis_budget_and_cache` 實測 55 秒、`t_basis_since_and_off` 40 秒、`t_secret_hits_without_disposition_listed` 50 秒;單支的超時上限是 180 秒
```
最慢 5 支(超時上限 180s;餘裕 = 上限 / 最慢):
    55.1s  t_basis_budget_and_cache  (餘裕 3x)
```
- `t_basis_repro_scale_and_budget` 用 `secs < 20` 對 20 秒預算。`t_basis_budget_and_cache` 用 3 秒預算加 `secs < 6`。
- 這兩條是掛鐘時間比較,CPU 搶不到時會假紅。正常負載下是否穩定,我沒有量。
- 歸因:未判定。

### 邊界輸入沒有測試,但程式行為正常
- 沒涵蓋的輸入:空報告、只有 clean、沒有 severity 行、依據行在最後一行沒換行、CRLF、5 MB 超長行、`~~~` 圍欄、縮排圍欄、帶語言標記的圍欄、BOM、全形冒號的 `repro：`、粗體 `**依據**:`。
- 我直接呼叫 `_review_basis_judge` 實跑,都沒丟例外,判讀結果也合理:
  - 空報告得 0 筆。
  - 只有 clean 得 0 筆。
  - 沒有 severity 行得 0 筆。
  - 沒換行的最後一行,repro 判有。
  - CRLF 的 repro 判有,誤報行也認得。
  - 5 MB 的行 0.84 秒。
- 所以沒有程式缺陷,只是這些輸入靠程式碰巧對,沒有測試守。
- 證據包 `items` 為空的情況沒單獨跑,S6 的 `bad_shape` 案例沒涵蓋它。
- 這幾項不列嚴重度。

### 另外兩處存活的改壞:程式上等價,不算發現
- 拿掉 `_review_basis_repro_ok` 的 `min(..., end)` 或把 `j < end` 改成 `j < len(lines)`,測試照綠。
- 原因:圍欄內看不到下一條的 severity 行,而下一條區塊總是以 severity 行開頭,所以這兩處在目前的切法下不會產生不同結果。

### 假綠與資源檢查
- 環境變數 `LUMOS_REVIEW_BASIS_SINCE` 在 `_rbj_since.__exit__` 還原。`_lens_git`、`_REVIEW_BASIS_*`、`_evidence_pack_hash`、`_review_basis_pack` 都在 `finally` 還原。搬走的 git 物件也在 `finally` 搬回。我沒看到污染別的測試的路徑。
- 這幾支測試都用 `try/finally` 加 `rmtree` 清臨時專案。
- 紅燈時留下的 `gctl-run-*` 是測試執行器的行為,不是這批測試的問題。
- 沒有開了不收的子程序。

### 改壞結果表
所有改壞都在 `scripts/lumos` 複本上做,變異前清過 `__pycache__`。

| 改壞處 | 對應測試 | 結果 |
|---|---|---|
| 拿掉 file: 的絕對路徑與 `..` 檢查 | `t_basis_file_uses_head_tree` | 殺掉 |
| 行號改收 0 | `t_basis_file_uses_head_tree` | 殺掉 |
| 行號超出檔長的門檻放寬一行 | `t_basis_file_uses_head_tree` | 殺掉 |
| 檔大小上限放大 100 倍 | `t_basis_file_uses_head_tree` | 殺掉 |
| 狀態優先序換成 沒依據 優先於 判不了 | `t_basis_item_block_bounds` | 殺掉 |
| E 編號去掉 `-2` 尾碼再比 | `t_basis_unknown_evidence_id` | 殺掉 |
| 證據包 head 比對拿掉 | `t_basis_no_evidence_not_blocking` | 殺掉 |
| 證據包 base 等於 head 的檢查拿掉 | `t_basis_no_evidence_not_blocking` | 殺掉 |
| 祖先判定的回傳碼 1 與其他值併成同一類 | `t_basis_no_evidence_not_blocking` | 殺掉 |
| repro 的圍欄內容取到區塊結尾的 `min` 拿掉 | `t_basis_repro_needs_output` | 存活(等價) |
| repro 找圍欄跨出區塊 | `t_basis_repro_needs_output` | 存活(等價) |
| 上限只認 blocker 優先 | `t_basis_items_cap` | 殺掉 |
| `basis_total` 截到 200 | `t_basis_items_cap` | 殺掉 |
| why 不截 200 字 | `t_basis_items_cap` | 殺掉 |
| 提示改用上限截過的清單 | `t_basis_items_cap` | 存活(見發現 2) |
| 提示判 minor 時的席位等級:拿掉本筆等級 | `t_basis_hints_printed` | 殺掉 |
| 提示判 minor 時的席位等級:不限同一輪 | `t_basis_hints_printed` | 殺掉 |
| 誤報行取編號時連理由裡的編號也收 | `t_false_positive_logged` | 殺掉 |
| 誤報筆數上限 500 放寬 | `t_false_positive_logged` | 殺掉 |
| 誤報 source 不截 200 字 | `t_basis_pack_strings_sanitized` | 殺掉 |
| 已放行(waived)的命中也列進清單 | `t_secret_hits_without_disposition_listed` | 殺掉 |
| secret-scan 狀態不是 checked 時不印沒核完 | `t_secret_hits_without_disposition_listed` | 殺掉 |
| 本筆報告的誤報行與依據行不算去向 | `t_secret_hits_without_disposition_listed` | 殺掉 |
| 報告 sha256 對不上時不跳過 | `t_secret_hits_without_disposition_listed` | 殺掉 |
| 事件編號清單不限 20 個 | `t_secret_hits_without_disposition_listed` | 殺掉 |
| 只有沒核完(清單空)時不留事件 | `t_secret_hits_without_disposition_listed` | 殺掉 |
| omitted 門檻 0 改 1 | `t_secret_hits_without_disposition_listed` | 存活(見發現 1) |
| 誤報統計去重鍵去掉席名 | `t_gov_stats_false_positive_dedupe` | 殺掉 |
| 誤報統計去重鍵去掉報告 sha256 | `t_gov_stats_false_positive_dedupe` | 殺掉 |
| 誤報統計不看 90 天窗 | `t_gov_stats_false_positive_dedupe` | 殺掉 |
| 生效日首筆取最大值 | `t_basis_since_and_off` | 殺掉 |
| 帳上有列但全讀不出時間不當生效前 | `t_basis_since_and_off` | 殺掉 |
| 推遲生效日不留事件 | `t_basis_since_and_off` | 殺掉 |
| off 不留事件 | `t_basis_since_and_off` | 殺掉 |
| gate 看不懂時當 off | `t_basis_since_and_off` | 殺掉 |
| 證據包關掉時還印說明 | `t_basis_since_and_off` | 殺掉 |
| repro 判讀不看預算 | `t_basis_repro_scale_and_budget` | 殺掉 |
| 找圍欄改回逐條掃 | `t_basis_repro_scale_and_budget` | 殺掉 |
| 改動差異不快取 | `t_basis_budget_and_cache` | 殺掉 |
| ls-tree 不快取 | `t_basis_budget_and_cache` | 殺掉 |
| 讀 blob 大小不快取 | `t_basis_budget_and_cache` | 殺掉 |

**兩處原有漏查(minor)加一處時間門檻風險(minor);對預期值表的子情境,邊界與環境變數的主要分支都有驗到。**

**三問**
1. 原問題的修復效果:修補差異的內容我沒逐項比對。我只在 6d81748 的複本上,對 `t_basis_*`、`t_false_positive_logged`、`t_secret_hits_without_disposition_listed`、`t_gov_stats_false_positive_dedupe` 各跑了一輪;被殺的案例是在修後版本上由改壞轉紅,不代表修前也成立。
2. 修補處的正常、錯誤與相鄰路徑:發現 1、2 是修後版本的測試縫隙,修前版本我沒跑,歸因未判定或原有漏查如各條所述。
3. 新發現同一案例在修前、修後:都沒有取得修前結果,所以不寫整體無回歸保證。

未驗範圍:不帶 `-k` 的全套;`items` 為空的證據包的專屬案例;`omitted=1` 邊界;被上限擠掉的 minor 是否列進提示。

審查材料與複本放在 `/tmp/lumos-seat-work/code-記帳依據判讀/邊界-sonnet/`,已照指定指令刪除,repo 內沒有任何改動。
