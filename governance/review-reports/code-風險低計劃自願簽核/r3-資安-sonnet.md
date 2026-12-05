severity: minor

我只看了這次修補和自願簽的攻擊面,沒有發現可直接利用的洞。資安席能下的結論是 minor,不是 clean。

我用 `python3.14 scripts/test_lumos.py -k sgfix_signoff_expected` 和 `-k sgfix_spec_gate_voluntary` 各跑一次,都全過(14 passed、11 passed)。我只跑了這兩個子集,沒有跑全套,也沒有改 repo 裡的檔。

### F1 規格閘與簽核提示把檔名只用 shlex.quote 後原樣印出,沒清控制字元
severity: minor
blocking: 否
引句:「要記新版:lumos signoff {_sh_quote(Path(rel).stem)} --expected --note」
file: `scripts/lumos:16844`

這條是推論,四件裡「誰」和「拿到什麼」我沒能實際重現。
1. 攻擊者是惡意 repo 的作者,送進來的是帶 ESC 或換行的計劃檔名,入口是使用者或 AI 在那個 repo 裡跑 `lumos spec-gate`。
2. 這次新增了兩處原樣印出:
   - 規格閘的 `_spec_gate_voluntary_sign_line`(16844 行)
   - `_expected_voluntary_table` 的 `plain`(18393 行)
3. `shlex.quote` 只處理 shell 引號,不清控制字元。同檔其他處,例如擋下訊息裡的檔名,用的是 `_out_clean` 或 `_esc_clean`。
4. 可能的結果是終端被注入逃逸碼,或在輸出裡偽造一行 `[spec-gate]` 字樣給讀輸出的 AI 看。
5. 我沒驗證檔名能不能帶控制字元走到這裡,因為 `env.notes` 可能已經擋掉。
6. 只有 `_sh_quote(Path(...).stem)` 這個寫法本身有據可查,同樣的原樣印出在修前就有,例如 16864、17879 行。

歸因:有證據的原有漏查。修前版本 9bc83d60 的 `scripts/lumos` 同樣有 `_sh_quote(Path(prel).stem)` 的原樣印出(我用 grep 看過 67cf80d5 版有 2 處,新增的兩處照同一慣例寫)。這次修補沒有引入新的原樣印出點,因為修補只把變數 `note` 改名成 `hint`。

### 各鏡頭答覆
- ①提示注入:已看,無可利用。治理帳的 `plan` 欄位只用來比對(`nfc` 後和 `rel` 比相等),沒有印出來進 AI 輸出。席報告、筆記內文也沒有新增拼進指令的路徑。唯一原樣印出的是上面的 F1。
- ②讀寫與執行越界:已看,無。新增的讀帳走既有的 `_gov_vc_gate_events`,它有 `_retro_gov_path_err` 路徑守衛。這次沒有新寫檔路徑、沒有 shell 插值、沒有下載、沒有密鑰或信箱。
- ③非刻意走過守衛:已看,無。這項我只分析了程式,沒有實際跑案例驗證:
  - **NFD 帳**:`_expected_sign_hits` 對 `plan` 做 NFC 比對,所以 NFD 寫入的帳照認。案例 ⑨ 通過。
  - **別份計劃的簽**:規格閘那一行先篩出「這份計劃的」簽,別份的不會被誤算成這份對得上。案例 ⑧ 通過。
  - **自願簽之後計劃升成高風險**:`table_sha` 只綁表,推送前仍用同一支 `_expected_sign_hits`。若人裁條款集合不同,指紋對不上,結果是照擋,是失效保守的方向。
  - **無終端記 AI 簽**:這條路徑修前就存在,origin 照舊記錄。自願簽新增的只有 `voluntary: true`,`gov --stats` 的必簽人簽/AI 簽只數 `voluntary` 不為真的,所以自願簽不會稀釋撤除條件看的數字。

### 修補鏡頭三問
1. **原問題的修復效果**
   - 問題是附註蓋掉使用者的 `--note`(r2 發現)。
   - claim:簽核事件的 `note` 等於使用者給的 `--note`,必簽與自願簽都是。
   - input:`signoff --expected --note "對過需求文件,折扣與畫面都對"`。
   - expected:事件 `note` 等於該字串。
   - case_source:r3-behavior-cases G1 與新斷言 ⑧。
   - after:aaaa08bc 的 `t_sgfix_signoff_expected_voluntary_low` 通過。
   - before:我讀修前程式推測 note 會被附註蓋掉,沒有實際跑修前版本。
   - 歸因:修復效果有證據(after 通過),before 重現未判定。
2. **修補處的正常、錯誤與相鄰路徑**
   - 正常路徑:必簽的簽核事件 `note` 仍是使用者的 `--note`(斷言 ⑧ 的必簽那一筆)。
   - 錯誤路徑:缺 S3 時印「沒有簽(1 處)」,提示另起一行、不帶條列記號(斷言 ③b 通過)。
   - 相鄰路徑:`_expected_push_one` 與規格閘共用 `_expected_sign_hits`,斷言 ⑧、⑨ 及 S13 的七個既有子斷言全過。
3. **新發現同一案例的修前修後**
   - F1 兩版行為相同(修前就有),歸因為原有漏查,不是修復回歸。
   - 我沒有在修前版本跑重現,這部分未判定。

未驗範圍:
- `--note` 超過 200 字截斷沒有新測試。
- 推送前那一路的 NFD 案例,我沒補。
- 控制字元檔名能不能走進 `rel`,我沒驗證。

最高嚴重度:minor

我沒有留下任何暫存目錄。這次只在 `/tmp/lumos-seat-work/...` 以外用 repo 內建的測試暫存,`/tmp/gctl-run-*` 查過沒有殘留,所以沒有可列的 gctl-run 路徑。我也沒建立也沒需要刪 `/tmp/lumos-seat-work/code-風險低計劃自願簽核/r3/資安-sonnet`,這次沒用到那個目錄。
