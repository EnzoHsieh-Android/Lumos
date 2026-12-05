severity: minor

### F1 自願簽成功訊息承諾「之後改表看得出版本」,但門判高的不必簽計劃規格閘不印那一行
severity: minor
blocking: 否
引句:「自願簽:推送閘不要求這份的簽核,指紋記在治理帳,之後改表看得出簽的是哪一版」
file: `scripts/lumos:16795`(`if judged["door"] == "low":` 才呼叫 `_spec_gate_voluntary_sign_line`)

1. 輸入:門判高、但 `_expected_requirement` 回 None 的計劃(生效日前,或新行為條款都已人裁寫回),跑 `signoff --expected`。這個走法在 `_expected_sign_table` 裡一律當自願簽,自願簽能簽成。
2. 我在臨時 repo 重現:計劃 `created: 2020-01-01`、`LUMOS_HIGH_RISK_EVIDENCE_SINCE=9999-12-31`、門判高。簽核回 0,印出上面那句成功訊息,事件帶 voluntary。
3. 之後把表改一格(折扣 100 元 → 80 元),跑 `spec-gate --no-run`。「預期值表簽核」那一行完全沒印,輸出只有「計劃風險: 高…」。
4. 壞在哪:`03-寫回圖譜.md` 與 `reference.md` 寫「不需要必簽的計劃(風險低等)…之後規格閘印一行指紋對不對得上」。計劃〈做法〉範圍 3 寫的是「門判低時」才印。簽核指令的三種不必簽(門低、生效日前、人裁)卻都收自願簽並講同一句承諾。後兩種規格閘不會印,承諾落空。
5. 判級:只是訊息和文件寫得比行為寬,沒有資料損壞,所以 minor。

### F2 簽核比對的 NFC 正規化沒有任何測試守,拿掉兩處測試照綠
severity: minor
blocking: 否
引句:「plan(NFC 比)與 table_sha 都相符的;任一筆相符就算,不是只看最後一筆」
file: `scripts/lumos:17987`(`_expected_sign_hits`)、`scripts/lumos:16846`(`_spec_gate_voluntary_sign_line` 的 `nfc(e["plan"]) == nfc(rel)`)

1. 改壞:在一個 `--shared` 臨時 clone(`/tmp` 下我自己那層)把兩處 `nfc(e["plan"]) == nfc(...)` 換成 `e["plan"] == ...`。
2. 結果:`-k t_push_check_expected` 22 條、`-k t_sgfix_` 70 條全綠。
3. 原因:全部測試的計劃名都是 `甲_計劃`(CJK、NFC 與 NFD 長得一樣)。`t_push_check_expected*` 與 `t_sgfix_*` 沒有任何 NFD 的計劃路徑。
4. 失敗場景:帳上 `plan` 是 NFC(Linux CI、別台機器寫的),本機檔名是 NFD(含 é 之類的計劃名)。改壞後推送前與規格閘都會判「沒簽/表改過」。
5. 這個 nfc 比對在抽出前就沒測試守。但這次把它抽成共用函式,並在規格閘新增第二個呼叫點,守衛面變大了。所以判 minor。

### F3 自願簽擋下時,補的一般簽核提示被算進「N 處」問題數
severity: minor
blocking: 否
引句:「自願簽也簽整張表(每條新行為條款至少一列);只是要留業務簽核,用一般簽核」
file: `scripts/lumos:18421`(`probs = [*probs, f"自願簽也簽整張表…`)

1. 輸入:風險低計劃只覆蓋 S1、缺 S3 的表,跑 `signoff --expected`。
2. 實跑輸出「擋下:預期值表檢查不過,沒有簽(2 處):」。其中只有一處是真問題(S3 沒有任何一列),另一條是附加的教學句。
3. 重複「## 預期值表」節的例子印「(5 處)」,實際是 4 處問題加 1 句提示。
4. 因為 `_cmd_signoff_expected` 用 `len(probs)` 當計數。這只影響數字,不影響擋下與否,所以 minor。

---

### manifest 5 條逐條判定
- `test_lumos.py:163826`(`p2`)、`163903`(`d2`、`p2`)、`163944`(`p`):RUF059 未用的解包變數。都是 `_hre_repo` 回傳三元組的慣用解包,沒用到的那幾個不影響行為。誤報。
- `test_lumos.py:163946` DTZ005:S20 造帳用 `datetime.datetime.now()`。`cmd_gov` 的截止日用 `datetime.date.today()`(也是本地日期),兩邊同一個基準,測試本身不跨時區比較。誤報。

### 圖譜鏡頭固定席答覆
- `lumos-cli-read`(search 預設排除 superseded):diff 沒碰 search 與節點狀態濾網。不影響。
- `design-loop`(處置閘第五步,設計審材要 `.md` 計劃、`[SN]` 條款要有綁定測試):
  - 改到的計劃是 `規格閘四個卡點修補_計劃`(S11–S15、S20 都有 `[test:]`)與 `高風險測試證據加嚴_計劃`(S6 改寫後仍綁 `t_signoff_expected_refuse`)。
  - 條款綁定沒被破壞。不影響。
- `bound-tests-gate`(固定席合約綁的測試逐支真跑):
  - 這次改測試的只有 `t_signoff_expected_refuse` 那一個子斷言,另加 5 支 `t_sgfix_*`。
  - 我真跑 `-k t_signoff_expected`(15 條)、`-k t_sgfix_`(70 條)、`-k t_gov_`(226 條)、`-k t_push_check_expected`(22 條),全綠。不影響。
- `測試假綠形態`(還原翻紅釘要配前置斷言證明現場成立):新測試 S11、S13、S14 都帶「★前置★」斷言(門判低、先簽成自願簽、加金流詞後門判高)。S6 子斷言用 `len(ev) == 1`。沒走進假綠第④型。不影響。
- `guard-kill`(rc 優先序、`--json` 純度):diff 沒碰 guard kill。不影響。
- `reversibility-governance-ledger`(治理帳欄位型別表與 `_gov_row`):新增 `voluntary: (bool,)`。
  - 型別錯的整行被 `_gov_event_types_ok` 跳過,與 `origin` 同路徑。
  - 我實測帳尾附 `voluntary:"true"`、`voluntary:1`、非物件行、`plan` 為陣列的行,spec-gate 與 `gov --stats` 都沒丟例外,也不影響必簽統計。
  - 一個副作用:型別錯的 `voluntary` 事件整筆從 `gov --stats` 消失(含它的 origin),與其他欄位型別錯的既有行為一致。不影響合約。
- `pitfalls-code-loop`、`loop-convergence-recording`:diff 沒碰 pitfalls 判級與收斂記帳。不影響。
- 其餘「超出上限、只列名」的節點:未逐篇讀,沒有判斷。

### 其他邊界檢查結果
- 治理帳 23MB:規格閘新增的整本讀帳在本機實測 0.18 秒。
- 部分覆蓋、重複標題、沒有表、全 keeps、一條都沒有:都回 2 且不寫事件。
- `voluntary:1`、`voluntary:"true"`、壞行、`plan` 型別錯:都被正確跳過。
- 自願 AI 簽之後計劃升成風險高:推送前照認(S14 所守),但 `gov --stats` 的 AI 簽數不含它。這是計劃 d14 明文的取捨,不報。
- 規則「全部新行為條款都已人裁寫回」那一支自願簽沒有測試。計劃寫的是三種不必簽一律同樣處理,測試只守了風險低那一種。講不出具體改壞才會被誤放行,所以不報成 finding。

臨時目錄:我留下的 `gctl-run-*` 暫存目錄 0 個(測試全綠)。我自己那層 `/tmp/lumos-seat-work/code-風險低計劃自願簽核/r1/邊界-sonnet` 已用字面指令刪除。沒有改 repo 任何檔、沒有推送。

最高嚴重度:minor
