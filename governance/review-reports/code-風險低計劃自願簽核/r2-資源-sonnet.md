severity: major

我在臨時目錄跑了修前後對照,找到一個修補引入的 major。其餘 hunk 沒找到會出錯的路徑。

### F1 簽核指令把使用者的 `--note` 蓋掉,事件的 note 變成空字串或一般簽核提示
severity: major
blocking: 是
引句:「voluntary, data, probs, note = _expected_sign_table(env, rel, text)」
file: `scripts/lumos:18437`(函式 `_cmd_signoff_expected(env, rel, note)`,參數 `note` 是使用者給的 `--note`)
歸因:有證據的修復回歸。r1 修補才加進這一行,修前版本沒有。

1. 輸入:`lumos signoff 甲_計劃 --expected --note "對過需求文件,折扣與畫面都對"`,不管必簽或自願簽都一樣。
2. 走到 `scripts/lumos:18437`,參數 `note` 被改綁成 `_expected_sign_table` 回傳的第四個值。必簽路徑回 `""`,自願簽路徑回「自願簽也簽整張表…用一般簽核…」那段提示。
3. 再走到 `scripts/lumos:18455` 的 `_gate_event(..., note.strip()[:200], ...)`,寫進治理帳的 `note` 就是被蓋掉的那個值。使用者的原話整個丟了。
4. 這違反高風險測試證據加嚴計劃做法 4 的事件欄位規格(`note`(截到 200 字))。`--note` 是必填、「給未來的人看」的簽核理由。
5. 測試抓不到:`t_signoff_expected_table`、`t_signoff_expected_refuse`、`t_sgfix_signoff_expected_voluntary_low` 沒有一條檢查事件的 note。`-k signoff_expected` 27 支全綠,`-k sgfix_spec_gate_voluntary` 8 支全綠。

最小重現:用測試助手 `_hre_repo`、`_hre_signoff` 把 `GRAPHCTL` 換成兩版,先簽一次必簽,再改成風險低計劃簽一次自願簽,讀治理帳 `note`。

| 版本 | 必簽事件 note | 自願簽事件 note |
|---|---|---|
| 修前 81c83abc | `'對過需求文件,折扣與畫面都對'` | `'對過需求文件,折扣與畫面都對'`,voluntary=True |
| 修後 9bc83d60 | `''` | `'自願簽也簽整張表(每條新行為條款至少一列);只是要留業務簽核,用一般簽核:lumos signoff \'甲_計劃\' --note "<確認了什麼>"'`,voluntary=True |

最小改法(我沒動 repo):把回傳的第四個值改叫別的名字,例如 `hint`,`_expected_print_probs(probs, hint)` 跟著改。

### 其餘審查結論
- **manifest 5 條**:`test_lumos.py:163826`、`163903`、`163944` 的 RUF059(未使用的解包變數 `p2`、`d2`、`p`)是測試助手回傳多值,沒有行為影響,判誤報。`163946` 的 DTZ005(`datetime.now()` 沒帶時區)只用來產測試帳的 `ts` 字串,不影響行為,判誤報。
- **資源鏡頭(本案特定鏡頭 4)**:規格閘對門判低的計劃每跑一次,多讀一次整本版控治理帳(本機 23MB、127k 行),實測約 0.17 秒。治理帳內容只在含 `signoff` 的 84 行才做 JSON 解析,記憶體只多一份位元組。本案只有 `cmd_spec_gate` 一個呼叫點,沒有迴圈重讀,所以不報。
  - 但 `_expected_requirement` 的說明寫著「風險低…不為它們讀帳」,這句現在對規格閘不再成立。這是文件精度問題,minor,我沒標成 finding。
- **子程序、終端與暫存**:`_hre_signoff` 的 `openpty` 在 `finally` 關閉,互動等待 300 秒沿用既有的 `_waive_origin_tty`。我跑的測試全綠,沒留下 `gctl-run-*`。
- **已知缺口**:`Issues/自願簽比對缺兩個測試案例` 已記錄 NFC 與別份計劃預篩兩個測試缺口。我沒另報。
- **同一案例的修前修後**:G2 的錯誤計數,用風險低計劃、表只有 S1 一列、缺 S3,跑 `signoff --expected`。
  - 修前:「沒有簽(2 處)」,第二條是一般簽核提示,多算一處。
  - 修後:「(1 處)」,提示另起一行、不算進處數。
  - rc 兩版都是 2,事件都沒寫。修補有效。

### 三問回答
1. **原問題的修復效果**:G2(處數多算一處)已確認修好,見上面對照。G1(成功訊息只對門判低計劃承諾規格閘那一行)只讀到程式碼已改,沒獨立跑案例,未判定。G3 的 help 與說明字句只能人讀。
2. **修補處的正常、錯誤與相鄰路徑**:
   - 沒有新行為條款、沒有預期值表兩個提早出口,以及自願簽 y/n/無終端(`-k signoff_expected`、`-k sgfix_spec_gate_voluntary`)這幾條路徑測試綠。
   - 相鄰路徑出問題:必簽與自願簽成功寫帳時,`note` 被蓋掉(F1)。
3. **新發現的同一案例修前修後**:F1 修前 note 正確,修後 note 錯,見上表。

未驗範圍:G1 沒獨立驗(只讀了碼)。門判高、生效日前的自願簽沒有自動測試。沒有做整體無回歸保證。

臨時目錄:用的是 `/tmp/lumos-seat-work/code-風險低計劃自願簽核/r2/資源-sonnet/`,沒有用備援路徑。完成後已刪,測試沒有留下 `gctl-run-*`。

最高嚴重度:major
