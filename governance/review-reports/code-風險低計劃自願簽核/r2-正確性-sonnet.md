severity: major

### F1 簽核事件的 note 被一般簽核提示洗掉
severity: major
blocking: 是
引句:「voluntary, data, probs, note = _expected_sign_table(env, rel, text)」
file: `scripts/lumos:18436`(commit 9bc83d60 的 `_cmd_signoff_expected`;原文在 snapshot patch 第 587 行)

失敗場景:
1. `_cmd_signoff_expected(env, rel, note)` 的第三個參數 `note` 是使用者的 `--note "對過需求文件,折扣與畫面都對"`。
2. 修補後那一行把 `note` 當解包目標,覆蓋成 `_expected_sign_table` 回的第四個值,也就是自願簽的「一般簽核提示」附註。必簽時附註是 `""`。
3. 後面的 `_gate_event(rr, "signoff", "expected-signed", note.strip()[:200], ...)` 寫進治理帳的是附註,不是使用者的話。
   - 自願簽:帳上 note 變成「自願簽也簽整張表(每條新行為條款至少一列);只是要留業務簽核,用一般簽核:lumos signoff '甲_計劃' --note "<確認了什麼>"」。
   - 必簽:帳上 note 變成空字串。
4. `--note` 在 argparse 是必填(「確認了什麼,給未來的人看」),計劃 S5 也規定事件帶 `note`。這個稽核欄位現在全部寫錯,必簽的舊路徑也一起壞。
5. 測試抓不到:所有 voluntary、expected 相關測試都只查 rc、voluntary、table_sha、origin,沒有一條斷言事件的 `note`。

最小重現:在 `git clone` 出來的臨時副本(checkout 9bc83d60)的 `t_sgfix_signoff_expected_voluntary_low` 加一行 print,印出事件的 note。
- 修後(9bc83d60):
  - 自願簽:`PROBE_NOTE_VOL '自願簽也簽整張表(每條新行為條款至少一列);只是要留業務簽核,用一般簽核:lumos signoff \'甲_計劃\' --note "<確認了什麼>"'`
  - 必簽:`PROBE_NOTE_REQ ''`
  - `-k sgfix_signoff_expected_voluntary_low` 結果 8 passed, 0 failed。
- 修前(81c83abc):在 `t_signoff_expected_table` 前插同樣的探針,必簽事件 note 是 `'對過需求文件,折扣與畫面都對'`,rc 0。
- 修後同一探針的 note 是 `''`,rc 0,`-k signoff_expected_table` 仍是 9 passed, 0 failed。

歸因:有證據的修復回歸。修前版本 `_expected_sign_table` 回 3 個值,沒有 `note` 被覆蓋。修補把附註獨立成第四個回傳值,並用同名變數接,才讓 note 被洗掉。
建議的最小改法:把解包出來的附註改名(例如 `hint`),`_expected_print_probs(probs, hint)` 同步改。
測試缺口:修好前,把這行改回去,所有現有測試照綠。這是必要稽核欄位的唯一保護,所以歸類為 major。修好時要補一條斷言事件 note 等於傳入 note 的測試。

### 其他鏡頭(都未發現問題)
- **`_expected_sign_hits`**
  - 輸入:`evs` 含非 dict 行、`plan` 或 `table_sha` 型別錯、`sha` 為 None。
  - 結果:`_gov_vc_gate_events` 已濾掉非 dict,新函式又有 `isinstance` 與型別判斷,三種輸入都回 `[]`。
  - 推送前原本的 `hits[-1]` 取法不變。
- **`_spec_gate_voluntary_sign_line`**
  - 輸入:`gerr` 非空、沒有簽、表格式不過、簽過 A 與 B 兩版後表改回 A。
  - 結果:分別是不印、不印、印「算不出指紋」、印「對得上」。
  - 只在 `door == "low"` 且在 `_spec_gate_print_rejections` 之前,所以 `--no-run` 與各提早出口都照計劃印。
  - 只 print、不改 rc、不寫帳。
  - 唯一的 `rr` 取值路徑是 `_vault_repo_root`,永遠回 Path。
- **gov 統計與欄位登記**
  - 輸入:`voluntary` 為 true、缺欄位、字串 "yes"。
  - 結果:`_gov_row` 用 `is True`,`exp` 與 `vol` 互斥;型別表 `(bool,)` 讓字串 "yes" 整行被跳過,有測試。
  - 舊版 lumos 讀新帳:修前版本沒有 `voluntary` 欄位的任何使用,所以其他帳沒有同名異型的衝突。
  - 沒有碰到共用型別表的 PITFALL。
- **自願簽與必簽分流**
  - `_expected_requirement` 回 None 的三種情況都一樣走 `_expected_voluntary_table`。
  - 沒有新行為條款、沒有表節、表沒覆蓋全部條款都回 2 並教一般簽核。
  - 事件的 voluntary 與 origin 正交。
  - 推送前 `_expected_push_one` 判法未動,之後升成風險高時指紋相同照認。
- **nfc 比較**:`_expected_sign_hits` 保留 NFC 比較。該處沒有測試守衛,已被 `Issues/自願簽比對缺兩個測試案例.md` 登記,不重報。

### manifest 判定
- `RUF059`(`p2`、`d2`、`p` 解包後沒用):誤報,只是測試裡的未用變數,不影響行為。
- `DTZ005`(`datetime.datetime.now()` 沒帶 tz,`test_lumos.py` 的 `t_sgfix_gov_stats_voluntary_separate`):誤報。那個 ts 只用來落在 90 天窗口內,沒有跨日邊界問題。

### 圖譜鏡頭
派工尾端沒有附固定席節點(鏡頭計算逾時),所以沒有逐條必答的筆記。
我自己對照了本案牽連的 `Systems/reversibility-governance-ledger` 與 `Systems/規格閘`。diff 沒有破壞它們宣稱的欄位登記(voluntary 進型別表與 `_gov_row`)與「推送前只認 kind=expected-signed」的合約。
事件的 note 欄在 `Projects/高風險測試證據加嚴_計劃` S5 有寫,F1 破壞了它。

### 修補鏡頭三問
①原問題的修復效果:
- 附註不再混進問題數,有程式依據。
- 但同一次修補引入 F1。
- 自願簽正常路徑(`-k sgfix_signoff_expected_voluntary_low`、`sgfix_spec_gate_voluntary`、`sgfix_voluntary_sign`、`sgfix_gov_stats_voluntary`、`sgfix_signoff_expected_low`、`signoff_expected_refuse`)在修後全綠,在修後版本核對過。

②修補處的正常、錯誤與相鄰呼叫路徑:
- 表格式不過的錯誤路徑(`_expected_print_probs`)仍成立。
- 必簽正常路徑(`t_signoff_expected_table`、rc 0)仍成立,但事件 note 被洗掉。

③新發現的同一案例修前、修後:見 F1。修前 note 是使用者的話,修後必簽為 `''`、自願簽為提示文字。

未驗範圍:沒跑全套(派工禁止);時鐘倒退、兩台機器時間不一致不適用本 diff。

### 暫存
- 我留下的 `gctl-run-*` 現場:無。
- 我自己那一層 `/tmp/lumos-seat-work/code-風險低計劃自願簽核/r2/正確性-sonnet` 已照字面指令刪除,沒有動上層。

最高嚴重度:major
