severity: major

### F1 簽核事件的 note 欄被覆寫:必簽記成空字串,自願簽記成系統提示句
severity: major
blocking: 是
引句:「voluntary, data, probs, note = _expected_sign_table(env, rel, text)」
file: `scripts/lumos:18437`(同函式 `_cmd_signoff_expected` 的 `_gate_event(rr, "signoff", "expected-signed", note.strip()[:200], ...)` 在 18455 行)

1. 修補把 `_expected_sign_table` 的回傳從 3 項擴成 4 項,第 4 項取名 `note`(附註)。這個名字跟 `_cmd_signoff_expected(env, rel, note)` 的參數 `note`(使用者的 `--note`)同名,解包時把使用者的 note 蓋掉了。
2. 後面寫治理帳的 `note.strip()[:200]` 就不是使用者原文:
   - 必簽路徑的附註是 `""`,事件 `note` 變成空字串,`detail` 也是空的。
   - 自願簽路徑的附註是 `自願簽也簽整張表...用一般簽核:lumos signoff '甲_計劃' --note "<確認了什麼>"`,事件 `note` 被寫成這句系統提示。
3. 可以直接重現。我在臨時目錄複製 9bc83d60 的 `scripts/`,加一支探針測試。探針沿用現有 `_hre_repo`、`_hre_signoff`,呼叫 `signoff --expected --note "對過需求文件,折扣與畫面都對"`,再讀治理帳。
   - 修後 9bc83d60:兩條都紅。必簽的事件 `'note': ''`,自願簽的事件 `'note': '自願簽也簽整張表(每條新行為條款至少一列);只是要留業務簽核,用一般簽核:lumos signoff \'甲_計劃\' --note "<確認了什麼>"'`。
   - 修前 81c83abc:兩條都綠,note 是使用者原文。
4. 會做出錯的行為:
   - 簽核留痕(誰確認了什麼)是這個功能的目的。必簽簽核的「確認了什麼」全部丟失,自願簽的「確認了什麼」被換成無關文字,使用者的說明不見了。
   - `note` 是 `_gate_event` 的第 3 個參數,寫進帳,不能事後補。
   - 必簽路徑原本 r1 就有的行為也被這次修補弄壞。
5. 現有測試抓不到。S6、S11 到 S14、S20 都不檢查事件的 `note` 欄,所以 `-k voluntary` 的 25 項全綠,我自己在 repo 跑過。這是修補自己引入的洞,同時也是測試缺口。
6. 歸因:有證據的修復回歸。
   - 修前 81c83abc 解包是 `voluntary, data, probs = _expected_sign_table(...)`,`note` 沒被動到,探針綠。
   - 修後 9bc83d60 改成四元組並重用 `note`,探針紅。
   - 兩版用同一支探針、同一條件。探針測試名 `t_zz_note_recorded`,在臨時副本裡跑 `python3.14 scripts/test_lumos.py -k zz_note`。
7. 最小修法是把附註取別的名字,例如 `hint`,並讓 `_expected_print_probs(probs, hint)` 接它。測試要在 S6 或 S11 加一句 `ev[0]["note"] == <傳入的 --note>`。

### 固定席與鏡頭答覆

**manifest 5 條**(全是 `test_lumos.py` 的 ruff 告警)
- RUF059 的 `p2`、`d2`、`p` 未使用:這幾處是測試裡的解包。例如 `d2, kg2, p2 = _hre_repo(...)` 之後沒用 `p2`。誤報等級,不影響行為。我看到的是 diff 內的使用情形,沒有逐行對 163826、163903、163944 這幾個行號。
- DTZ005 `datetime.datetime.now()`:在 S20 的 `ts = datetime.datetime.now().isoformat(...)`,用來造測試帳的時間戳。誤報等級,不影響行為。
- 這五條都不是真隱患。

**圖譜鏡頭**:這次沒附固定席節點,只有「這次沒附固定席節點」的備援說明,沒有合約行可逐條答。我另外確認了 diff 自己改動的合約與條款:
- 預期值表簽核推送閘,「高風險測試證據加嚴_計劃」的 S6 條款:翻案是計劃自己寫明的(d14),推送閘仍只認 `expected-signed`,不影響。
- 範圍 2(規則密集)已確認使用者裁定不做,我沒有報它沒實作。

**角度 3 到 8 的結果**
- 推送前的簽核判定與規格閘那一行共用 `_expected_sign_hits`,兩邊判定一致。
- `_spec_gate_voluntary_sign_line` 對每次風險低的 spec-gate 都讀整本治理帳(23MB,127k 行)。我用 `_gov_vc_gate_events` 實測約 0.19 秒,沒有造成失敗,不報。
- 其餘文件(兩份指令參考、手冊、Systems 筆記、計劃)與程式行為一致。我沒找到會誤導操作的地方。

**三問**
1. 原問題的修復效果(自願簽成功訊息、表格檢查「N 處」不多算、help 補自願簽):
   - 證據:`-k voluntary` 25 項全綠;「N 處」的計數與提示行分開,我讀過 `_expected_print_probs`,附註不計入 `len(probs)`。
   - 未驗:門判高但不需要必簽的計劃沒有自動測試(`r2-behavior-cases.md` 的 G1 已列為未覆蓋),我沒另外補案例,所以這條是未判定。
2. 修補處的正常、錯誤與相鄰路徑:
   - 錯誤路徑(表格式不過、沒表、沒新行為條款)的訊息與 rc 都還成立。
   - 正常路徑(簽成功)的 rc、`voluntary` 旗標、`table_sha` 都對,但事件 `note` 欄壞了,見 F1。
3. 新發現的同一案例在修前、修後:見 F1 第 6 點。修前 `note` 是使用者原文,修後必簽是空字串、自願簽是提示句。

**清理**
- 臨時目錄 `/tmp/lumos-seat-work/code-風險低計劃自願簽核/r2/通才-sonnet` 已照派工詞的字面指令刪除。
- 我跑 `-k zz_note` 時測試紅,留下一個現場 `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-czn73yex`,已用字面路徑刪掉,沒有殘留。在 repo 跑的 `-k voluntary` 全綠,沒有留下現場。
- 鎖檔 `25e5b1bc...json.warming` 不存在,沒有處理。

最高嚴重度:major
