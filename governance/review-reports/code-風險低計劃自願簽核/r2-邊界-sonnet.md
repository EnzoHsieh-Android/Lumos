severity: major

鎖檔 `/Users/enzo/.cache/lumos/dispatch-lens/25e5b1bc….json.warming` 不存在，所以沒有鎖要處理。實驗放在 `/tmp/lumos-seat-work/code-風險低計劃自願簽核/r2/邊界-sonnet/`（沒用到備援目錄）。做完已照字面指令刪掉，沒留 `gctl-run-*`。`-k sgfix_` 跑出 70 支全綠，所以下面的 F1 是測試沒抓到的。

### F1 簽核事件裡的 `--note` 被「附註」蓋掉，必簽與自願簽都一樣
severity: major
blocking: 是
引句:「voluntary, data, probs, note = _expected_sign_table(env, rel, text)」
file: `scripts/lumos:18437`（寫入點在 `scripts/lumos:18455`）
歸因:有證據的修復回歸。

失敗場景：
1. `_cmd_signoff_expected(env, rel, note)` 的 `note` 是使用者給的 `--note`。
2. r2 修補把 `_expected_sign_table` 改成回傳第四個值，並接在同名的 `note` 上，蓋掉了參數。
3. 18455 行 `_gate_event(rr, "signoff", "expected-signed", note.strip()[:200], ...)` 寫進治理帳的就成了附註。
   - 自願簽：寫進去的是「自願簽也簽整張表…用一般簽核:lumos signoff '甲_計劃' --note …」這串提示。
   - 必簽：附註是空字串，`note` 與 `detail` 都是 `""`，使用者寫的核對說明整個沒了。
4. `--note` 是必填，用途是「給以後的人看」。必簽的既有行為也被弄壞了。

同一案例的前後對照：
- claim：簽核事件要帶使用者的 `--note`。
- input：`_hre_signoff(kg)`，帶 `--note "對過需求文件,折扣與畫面都對"`，分別簽風險低有表的計劃和風險高必簽的計劃。
- expected：事件 `note` 與 `detail` 都等於那句話。
- case_source：我自己造的，用 `test_lumos` 的 `_hre_repo`、`_sgfix_vol_low`、`_hre_signoff`，沒用作者的案例。
- before（`git show 81c83abc:scripts/lumos`）：兩種路徑的 `note` 都是「對過需求文件,折扣與畫面都對」。
- after（9bc83d60）：自願簽的 `note` 是上述提示字串，必簽的 `note` 是 `''`。
- comparison：修前正確、修後錯，這是修補自己帶進來的。
- 測試：`-k sgfix_` 全綠，沒有任何測試比對事件的 `note`。
- 改法：把回傳值改成別的名字，例如 `hint`，並補一條 `ev[0]["note"] == "對過需求文件,折扣與畫面都對"` 的斷言。

### F2 規格閘自願簽那一行的 NFC 比對沒有測試守
severity: minor
blocking: 否
引句:「isinstance(e.get("plan"), str) and nfc(e["plan"]) == nfc(rel)」
file: `scripts/lumos:16833`
歸因:有證據的原有漏查。這個測試缺口作者已記在 `Issues/自願簽比對缺兩個測試案例`，所以不重複算新發現。

失敗場景：
1. 帳上 `plan` 是 NFD 的 `Projects/café_計劃.md`，磁碟上的檔名是 NFC。
2. 把 `nfc(...)` 拿掉後，規格閘整行不印；原版會印「對得上」。
3. `-k sgfix_spec_gate_voluntary` 8 支照綠，因為測試的計劃名「甲」NFC 與 NFD 長一樣。
4. 我另外把 `_expected_sign_hits` 的 `nfc` 拿掉，`-k push_check_expected` 與 `-k sgfix_voluntary` 也都照綠。這處是從舊程式搬過來的，同屬原有漏查。

### F3 修補 G2（「N 處」不再多算一處）沒有新測試
severity: minor
blocking: 否
引句:「自願簽也簽整張表(每條新行為條款至少一列);只是要留業務簽核,用一般簽核」
file: `scripts/lumos:18405`
歸因:有證據的修復，缺回歸測試，不是修補回歸。

- 預期值表只有表頭沒有資料列時，修前印「(3 處)」，其中一條是提示；修後印「(2 處)」，只有真問題。這是我跑 `edges` 案例得到的。
- 把附註塞回問題清單，測試照綠。
- 這條只影響訊息措辭，所以降為 minor。

### F4 計劃筆記的成功訊息描述與程式已不一致
severity: minor
blocking: 否
引句:「成功訊息講「自願簽:推送閘不要求這份的簽核,指紋記在治理帳,之後改表看得出簽的是哪一版」」
file: `docs/lumos-toolchain-knowledge/Projects/規格閘四個卡點修補_計劃.md:108`
歸因:有證據的修復造成的文字漂移。

- 修補把程式的訊息改成「門判風險低的計劃,之後規格閘會印一行…」，計劃筆記沒跟著改。
- 測試只比對「推送閘不要求」，不會紅。

### 其他邊界案例（沒發現問題，附證據）
下面都在 9bc83d60 的本機副本跑過：
- 標題寫成「## 預期值表格」、表在程式圍欄裡：rc 2、沒寫事件，訊息講沒有預期值表並教一般簽核。
- 只有表頭、表只覆蓋 S1 沒覆蓋 S3、只有 keeps 的列、`## 預期值表` 出現兩次、全形 `｜`：都是 rc 2、沒寫事件。
- 計劃檔名是 NFD、用 NFC 的節點名簽：簽得成，規格閘對得上。帳上 `plan` 手改成 NFD 而檔名是 NFC：也對得上。
- 帳裡 `voluntary` 是 `"true"`、`1` 或 `null`：規格閘照印「對得上」，不崩；`gov --stats` 整筆跳過（既有的欄位型別規則）。
- 23MB 治理帳讀一次約 0.18 秒，不是效能問題。

### manifest 逐條判定
- RUF059（`p2`、`d2`、`p` 沒用到）：測試裡解包後沒用的變數，只是風格，不影響行為，誤報。
- DTZ005（`datetime.datetime.now()` 沒帶時區）：測試造帳的 `ts` 用法跟 `cmd_signoff` 的寫法一致，誤報。

### 圖譜鏡頭（固定席）
這次派工沒附固定席節點，也沒有殘留徽章段，所以沒有逐條要答的筆記。我另外對照了 diff 裡的筆記與程式：
- `Systems/規格閘`、`Systems/reversibility-governance-ledger`、`高風險測試證據加嚴_計劃` d14 與 S6 的宣稱，跟程式相符，唯一對不上的是 F4 那句。
- 計劃 S15（風險高沒簽照擋）沒被破壞：`_expected_push_one` 的判法沒變，只抽成 `_expected_sign_hits`。
- 規則密集（範圍 2）使用者已裁不做，不報。

### 三問
1. 原問題的修復效果：G2 的「N 處」修好了，證據在 F3。G1 的訊息改成只對門判低承諾，我只在程式裡看到措辭，沒另外造門判高的案例，所以未判定。
2. 修補處的相鄰路徑：自願簽的正常路徑、必簽路徑、表格式不過的路徑都還能簽、還能擋。但寫進帳的 `note` 壞了，見 F1。
3. 新發現同一案例的前後結果：F1 修前正確、修後錯誤，細節在上面。

未驗範圍：
- 沒造「門判高、生效日前」的自願簽。
- 沒做併發簽核。
- 沒驗 CI 環境。

最高嚴重度：major
