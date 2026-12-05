severity: minor

沒有 major 或 blocker。我在兩個 NFC 比對點和一條型別守衛上各做了一次變異,測試都照綠;這是測試缺口,產品行為本身沒壞。實驗全在臨時目錄(用複本改壞,沒動 repo),結束時已用字面指令刪掉。派工詞點名的鎖檔 `.warming` 不存在,所以沒有鎖要處理。

### F1 規格閘自願簽那一行的「非字串 plan」守衛沒有測試
severity: minor
blocking: 否
引句:「mine = [e for e in evs if e.get("kind") == "expected-signed" and isinstance(e.get("plan"), str) and nfc(e["plan"]) == nfc(rel)]」
file: `scripts/lumos:16832`
1. 變異:在 `scripts/lumos` 的複本拿掉 `isinstance(e.get("plan"), str) and`。跑 `python3.14 scripts/test_lumos.py -k sgfix_`,結果是 75 passed、0 failed,照綠。
2. 重現:先對風險低計劃簽一筆自願簽,再往治理帳追加 `{"gate":"signoff","kind":"expected-signed","plan":123,"table_sha":"ff…","token":"EXP-1"}`,然後跑 `lumos spec-gate Projects/甲_計劃 --no-run`。變異版在 `_spec_gate_voluntary_sign_line` 丟 `TypeError: normalize() argument 2 must be str, not int`,rc 1,後面的條款綁定全沒印。plan 換成 `["x"]`、`None` 同樣會壞(我只實際跑了整數 123)。
3. 原版(未改)同一帳:spec-gate 正常印完,沒有 traceback。所以守衛本身是對的,只是沒有任何測試守它。
4. 這行現在放在每個風險低計劃的規格閘前面,帳裡一行型別錯就會讓整個規格閘當掉。推送前那一路有自己的守衛,這一路沒有對應的壞帳案例。
5. 歸因:有證據的原有漏查。修前 9bc83d60 的 `scripts/lumos:16832` 是同一行,兩版都沒有測試。

### F2 NFC 測試的註解說「拿掉任一處 nfc 這條就紅」,實際只有一處會紅
severity: minor
blocking: 否
引句:「計劃路徑比對要先 NFC:帳在別台機器寫成 NFD、這台檔名是 NFC 時照認(拿掉任一處 nfc 這條就紅)」
file: `scripts/test_lumos.py:163903`(`t_sgfix_spec_gate_voluntary_sign_line` 裡 ⑨ 前面的註解)
1. 三處變異,各自只跑 `-k sgfix_spec_gate_voluntary` 或 `-k sgfix_`:
   - 拿掉 `scripts/lumos:16832` 的 `nfc(rel)`:11 passed、0 failed,照綠。
   - 拿掉 `scripts/lumos:17989` 的 `nfc(prel)`:11 passed、0 failed,照綠。
   - 只有拿掉 `scripts/lumos:17989` 的 `nfc(e["plan"])` 才紅(⑨ 失敗,74 passed、1 failed)。
2. 原因:測試只造了「帳是 NFD、檔名是 NFC」。檔名這邊已經是 NFC,所以拿掉 `nfc(rel)` 或 `nfc(prel)` 都不影響結果。要抓到這兩處,得造「檔名是 NFD、帳是 NFC」。
3. 推送前那一路(同一支 `_expected_sign_hits`)沒有任何 NFC/NFD 案例。程式本身是對的,所以只是註解說過頭、測試覆蓋不到。
4. 歸因:修補新加的測試,作者的聲明比測試實際守的範圍大。修前沒有這個測試,所以沒有可比的修前結果(未判定)。

### manifest 逐條判定
- `test_lumos.py:163826` 的 `p2`、`:163903` 的 `d2`/`p2`、`:163944` 的 `p`(RUF059):都是 `_hre_repo` 解包後沒用到的變數,不影響行為。誤報。
- `:163946` 的 DTZ005(`datetime.datetime.now()`):只用來造測試帳的 `ts`,`gov --stats` 的 S20 ① 到 ④ 在實測中通過。誤報。

### 三個問題的回答
- **① 原問題的修復效果:**
  - claim:r2 修補的三件事有效:`note` 不再被附註蓋掉、問題數不多算、規格閘只認「這份計劃」的簽。
  - input:`-k sgfix_`。
  - expected 與實際:75 passed、0 failed。
  - case_source:作者自己的 ⑧ 與 ③b。我另外確認修補只改了 `hint` 變數名、`_expected_print_probs`、文件與測試,沒有動邏輯。
  - 比較:沒有另跑 9bc83d60 的版本,所以說不出這些測試在修前紅不紅。修前版本的代碼行存在(F1 第 5 點)。
  - attribution:未判定。
- **② 修補處相鄰路徑:**
  - 必簽路徑:S11 ⑦ 通過,事件 voluntary 不為真,note 是使用者給的 `--note`。
  - 風險高升級路徑:S14 通過。
  - 風險高計劃不印那一行:S13 ⑦ 通過。
  - 帳裡只有別份計劃的簽:S13 ⑧ 通過。
  - 型別錯的帳行:原版不會當掉(F1 第 3 點),但測試沒覆蓋(F1)。
- **③ 新發現的修前修後:** F1 兩版同一行代碼,屬原有漏查。F2 的測試是修後才有,修前無對照,未判定。

### 圖譜鏡頭固定席答覆
這次沒附固定席節點,也沒有「圖譜沒有釘到節點」的備援段,不必逐條答。我順手對照了這份 diff 改動的筆記:
- `Systems/規格閘.md`、`Systems/reversibility-governance-ledger.md`:兩篇寫的「推送前判法不改」「沒簽或治理帳讀不到不印」「voluntary 進欄位型別表」,都跟程式一致。
- `Projects/高風險測試證據加嚴_計劃` 的 S6 子斷言:已明寫翻案。

### 已驗與未驗範圍
- **已驗:**
  - 帳讀取效能:`_gov_vc_gate_events` 讀 23MB、12.7 萬行的治理帳,篩出 56 筆 signoff,約 0.18 秒。
  - 其餘邊界:表空、全 keeps、部分覆蓋、多筆簽核、表改回舊版,測試覆蓋且通過。
- **未驗:**
  - 檔名在磁碟上是 NFD 的真實路徑。
  - 「風險高時簽了必簽、之後降成風險低」時,規格閘那一行仍標「自願」的標示是否誤導。
  - 帳型別錯在 `gov --stats` 的處理,只看測試 ③。

最高嚴重度:minor
