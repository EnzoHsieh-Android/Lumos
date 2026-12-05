severity: major

審查範圍是 67cf80d5..9bc83d60,正文逐 hunk 讀完,修補差異也核對過。

### F1 規格閘自願簽那一行的「只認這份計劃」預篩,拿掉後測試照綠
severity: major
blocking: 是
引句:「`_spec_gate_voluntary_sign_line` 先把治理帳的簽核篩成「這份計劃的」(判沒簽不印)」
file: `scripts/lumos:16832`(`mine = [...]`)、`scripts/test_lumos.py:163900`(`t_sgfix_spec_gate_voluntary_sign_line`)
1. 要保護的行為:計劃範圍 3 寫「沒有任何簽就不印」,Systems/規格閘 寫「沒簽或治理帳讀不到不印」。
2. 具體改壞:把 `mine` 的 `nfc(e["plan"]) == nfc(rel)` 拿掉。我在臨時 clone 實際做了這個改動。
3. 測試照綠:`-k voluntary` 25 通過 0 失敗,`-k expected` 132 通過,`-k sgfix` 70 通過。
4. 缺口:S13 的所有子斷言都只用單一計劃的帳,沒有「別份計劃有簽、這份沒簽」的案例。
5. 改壞後的輸出:我用甲(已自願簽)和乙(沒簽)兩份風險低計劃跑 `spec-gate 乙 --no-run`。正常版沒有自願簽那一行;改壞版多印「預期值表簽核(自願,不擋):表改過、跟簽的那一版不同(現在指紋 751ca268ca07);要記新版:lumos signoff '乙_計劃' --expected …」。
6. 實際影響:真實治理帳已有 56 筆簽核事件。改壞後每份沒簽過的風險低計劃都會被誤報成「表改過」,而且 rc 不變,沒有東西會擋。
7. 歸因:有證據的原有漏查,修補沒碰它。修補範圍的 `scripts/lumos` 差異不含這個函式,`r2-repair-review.patch` 也沒有測試檔變更。
8. 作者已把它記成 Issue `自願簽比對缺兩個測試案例`(status open),補測試要先走 anchor approve,等使用者簽。
9. ⚠ 交編排者:按我給的判準,守衛類行為加上具體可重現的改壞,所以標 major。要不要降成 minor 由你裁。

### F2 推送前簽核比對的 NFC 正規化,拿掉後測試照綠
severity: minor
blocking: 否
引句:「`_expected_sign_hits` 比計劃時先做 NFC 正規化。代碼審 r1 在副本把這兩處各拿掉,本分支的測試全綠」
file: `scripts/lumos:17989`
1. 改壞:把 `nfc(e["plan"]) == nfc(prel)` 換成 `e["plan"] == prel`。
2. 我跑 `-k expected`(132)、`-k voluntary`(25)、`-k push_check`(23),全綠。
3. 失敗場景:帳是在別台機器(NFC 檔名)寫的,這台(NFD 檔名)比對。推送前會誤判成「還沒簽」而擋下。
4. 這個場景需要跨機器,不常見,所以只標 minor。
5. 歸因:原有漏查,但現在更重要。原本寫在 `_expected_push_one` 裡的 NFC 比對,被抽到新共用函式 `_expected_sign_hits`,抽出後仍沒有測試守。
6. 這也是同一份 Issue 記的缺口。

### F3 計劃筆記裡 S5–S8 四條條款綁了不存在的測試
severity: minor
blocking: 否
引句:「S5(第 141 行)t_sgfix_dense_low_plan_needs_full_review:寫錯:程式碼裡完全找不到這個名字」
file: `docs/lumos-toolchain-knowledge/Projects/規格閘四個卡點修補_計劃.md:141-144`
1. 輸入:`lumos spec-gate Projects/規格閘四個卡點修補_計劃 --no-run`,印「條款綁定: ⚠ … 懸空 4 只提醒不擋」。`lumos spec-trace` 同樣列出「懸空 4(寫錯 4)」。
2. 範圍 2 已裁定不做,這四條條款還留在驗收條款裡,計劃 status 是 doing。三個月後的人讀 spec-trace 會以為少了四支測試。
3. `lumos lint` 對這篇是 0 問題,所以沒有任何東西會擋。
4. 這條只談壞引用,不談範圍 2 沒實作。你說過不報範圍 2,覺得重複就丟掉。

### manifest 命中(5 條 ruff 全是誤報)
- RUF059 `p2`(163826,S11 的 `_hre_repo("sgfix11b")`):只用到 `d2, kg2`,是測試取用慣例,不是隱患。
- RUF059 `d2`、`p2`(163903,S13 的 `sgfix13b`):同上。
- RUF059 `p`(163944,S20 的 `_hre_repo("sgfix20")`):同上。
- DTZ005 `datetime.datetime.now()`(163946):只用來造假帳的 `ts` 字串。`cmd_signoff` 本來就用沒帶時區的 now,誤報。

### 圖譜鏡頭
- 這次派工沒附固定席節點(LUMOS-LENS 只說「鎖狀態未知」)。
- 你提到的鎖檔 `…25e5b1bc….json.warming` 不存在,我沒做任何刪除。
- 我另外核對了這次會碰到的合約與計劃:
  - 高風險測試證據加嚴 的 S5、S6、S8、S9 與決策 d9、d10、d14:不衝突。
    - S9「風險低不要求表與簽」:推送閘仍不查自願簽,成立。
    - d14 翻案了 S6 的「不需要簽就拒簽」那一個子斷言,同條款其餘三個子斷言行為不變。
    - S8 的 gov 人簽/AI 簽統計現在只數必簽,對必簽來說仍成立。
  - 治理帳欄位型別表與統計列:不影響其他事件。
    - `voluntary` 只加進 `expected-signed`。
    - 全 repo 只有兩處消費 `expected-signed`,一處是推送前、一處是統計,都已同步改。
  - `_expected_push_one` 判簽邏輯:行為不變,只是把比對抽成共用函式。

### 四條本案特定鏡頭
- 全 repo 沒有殘留舊說法「不需要預期值表簽核」。
- 兩份指令參考、兩份手冊、05 設計審手冊、Systems/規格閘、Systems/reversibility-governance-ledger、高風險測試證據加嚴 S6 與 d14,說法都和程式一致。
- 設計審派工範本(templates.md)、`HELP_WHEN["spec-gate"]` 沒提自願簽那一行,但不影響照做,不報。
- 規格閘那一行嚴格說是印在門那一行與輕量審提示行之後,不算「緊接」,措辭層級,不報。

### 修補三問(修前 81c83abc,修後 9bc83d60,都在臨時 clone 跑)
**① 原問題的修復效果**
- claim:自願簽表格檢查不過時,「N 處」只算真問題,一般簽核提示另印一行。
- input:風險低計劃,表只有 S1 兩列,缺 S3,跑 `signoff --expected`。
- case_source:`r2-behavior-cases.md` 的 G2。
- 修前:`沒有簽(2 處)`,第二條是「自願簽也簽整張表…」,提示被算進問題數。
- 修後:`沒有簽(1 處)`,提示另起一行縮排印在後面。
- 歸因:有證據的修復效果。

**② 修補處的正常、錯誤與相鄰呼叫路徑**
- claim:自願簽成功訊息只對門判風險低的計劃承諾規格閘會印那一行。
- input:門判風險高、但生效日在未來(不需必簽)的計劃,自願簽後再跑 `spec-gate --no-run`。
- case_source:G1。
- 修前:訊息承諾「之後改表看得出簽的是哪一版」,但規格閘對風險高計劃不印那一行,承諾落空。
- 修後:訊息改成限定「門判風險低的計劃,之後規格閘會印一行…」,規格閘對風險高仍不印,兩者一致。
- 相鄰路徑:必簽的簽核仍是「;簽核事件在治理帳,跟功能一起提交」,沒有被誤改。
- 相鄰路徑:修補後 `-k sgfix`(70)、`-k expected`(132)全綠。
- 沒有自動測試覆蓋「門判高、不需必簽的自願簽訊息」,只有我這次手跑。

**③ 新發現的同一案例,修前修後各是什麼**
- F1:`_spec_gate_voluntary_sign_line` 在修前修後逐字相同,測試檔也沒動,所以修前同樣缺口,不是修補造成。
- F2:兩版都有同樣的缺口。
- F3:`規格閘四個卡點修補_計劃.md` 的 S5–S8 懸空條款不是這次修補引入的。我沒跑修前那版,歸因判定為未判定。

### 未驗範圍
- 全套測試(照規定不跑)。
- 多人同時寫治理帳的併發情況(範圍外)。
- 人裁寫回的條款(situation-rule)與自願簽「不扣人裁」集合的互動:只讀了程式,沒造案例跑。
- 跨機器 NFC/NFD 的實機情境(F2 只推論,沒實測)。

我做的 clone 和 `$TMPDIR` 下探針用的臨時目錄,都已用字面絕對路徑刪除。測試全程綠,沒有留下 `gctl-run-*`。`$TMPDIR` 底下有一個 `gctl-run-h_xh4i_b`(19:40 建立),不是我造的,我沒碰。

最高嚴重度:major
