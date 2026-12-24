severity: minor
審材:r3-repair.patch

## F1 護欄筆記讀不出來時,改印「一條資安護欄都沒登記」
severity: minor
blocking: 否
依據: repro: 臨時 repo 只有一篇生效護欄節點 `docs/x-knowledge/Systems/Home.md`,尾端加一個 `\xe9` 位元組(非 UTF-8),下一個提交在 `src/A.cs` 加 `[Authorize]`,跑 `python3.14 scripts/lumos pitfalls --diff <base>..HEAD --repo <repo>` 與 `code-loop check --security-only`
```
before _secgap_registry → broken(不印)
after  _secgap_registry → none   greptrace=True
after pitfalls 輸出:
提醒:資安證據檢查這次沒有判——碰到登入或權限(src/A.cs),專案一條資安護欄都沒登記
after code-loop --security-only rc=0(無輸出)
```
引句:「★沒有登記痕跡時不管盤點有沒有錯都算 none★」
歸因:有證據的修復回歸(只回歸在措辭)。修前不印,修後印出與事實不符的原因。
失敗場景:有人把護欄筆記存成 Big5 或貼進壞位元組。提醒說「沒登記」,實際是登記了但讀不出來,使用者可能以為要重新登記。
- 「這次沒有判」本身是對的,那道檢查同樣靜默放行。修前是兩邊都不出聲,所以整體比修前好。
- `_secev_grep_trace` 對同一版回 True,跟 `_secev_trace_in` 的答案不一致。
建議修法:`trace_in` 為否、但 `_secev_grep_trace` 為 True 時回 `unknown`(算不出來),不要講「沒登記」。

## F2 D-61 收窄具名引數後,漏掉原本認得的寫法,又多收一種沒傳進去的寫法
severity: minor
blocking: 否
依據: file: `skills/kotlin-idioms/checks-catalog.md:809`
引句:「^\s*(?:crypto\s*=\s*)?\w*(?i:crypto)\w*\s*,?\s*$」
歸因:有證據的修復回歸。兩版樣式逐行實跑:
```
                                               before  after
cryptoObject = cryptoObject,                   True    False
crypto = BiometricPrompt.CryptoObject(c)       False   True
saved = cryptoObject                           True    False
crypto = cryptoObject,                         True    True
```
失敗場景:
- 自家 Kotlin 包裝函式的參數叫 `cryptoObject`,換行寫 `cryptoObject = cryptoObject,`,現在對不上。
- 欄位叫 `crypto` 時,單獨一行 `crypto = BiometricPrompt.CryptoObject(c)`、下面卻呼叫 `authenticate(info)`,現在會被當成對得上。測試的反例只用了 `cryptoObject =`,抓不到這個。

建議修法:前綴改成 `(?:crypto(?:Object)?\s*=\s*)?`。賦值那一型在單行樣式下分不出來,寫進已知限制即可。

## F3 Stripe 加了 get、create、use 前綴後,條紋樣式的函式會被叫成付款
severity: minor
blocking: 否
依據: file: `scripts/lumos:89130`
引句:「(?<![a-z])(?:(?:load|use|get|create|new|init)_?)?stripe(?![ds])」
歸因:有證據的修復回歸。`getStripeColor(row)`、`createStripePattern(ctx)`、`useStripeBackground()` 修前不中,修後都中。
失敗場景:表格斑馬紋或畫布條紋的程式改到這類函式,會印「碰到付款」。計劃表格寫的是條紋不算。這只是提醒,不擋。
建議修法:接受並在計劃註明單數 `Stripe` 的條紋函式會誤叫,或把 get、create 限定接 `Client`、`Js` 這類尾字。

## F4 create、new、init 三個前綴沒有任何測試
severity: minor
blocking: 否
依據: repro: 把複本裡的 `(?:load|use|get|create|new|init)_?` 改成 `(?:load|use|get)_?`,再跑 `python3.14 scripts/test_lumos.py -k t_secgap_diff_quiet`
```
14 passed, 0 failed
```
引句:「"const p = loadStripe(key)", "const s = useStripe();", "await getStripe().checkout"],」
歸因:有證據的修復回歸(修補帶進來的新分支缺案例)。修前沒有這些前綴。
失敗場景:有人刪掉 `init`,React Native 的 `initStripe(` 就不再提醒,測試照綠。我沒標更高,是因為它只影響一行不擋人的提醒。
建議修法:該中清單補 `initStripe(k)` 與 `createStripeClient()`。

## F5 筆記說提醒不走預檢,但多個筆記庫時它就是呼叫同一支預檢
severity: minor
blocking: 否
依據: file: `scripts/lumos:89177`
引句:「命中的篇章再照盤點的嚴格圍欄讀法判,沒有真圍欄閘就不建快照」
歸因:有證據的修復回歸。這次修補同時加了呼叫,也加了筆記裡「提醒不走這道預檢」那句括號(`docs/lumos-toolchain-knowledge/Systems/安全證據閘.md:57`)。
失敗場景:下一個人照筆記認定改 `_secev_grep_trace` 不影響提醒,實際上多筆記庫那條路會跟著變。
建議修法:括號改成「提醒只在不只一個筆記庫時用這道預檢」。

## 修補鏡頭三問

**① 原問題的修復有沒有行為證據?**
- **有**:`-k t_secgap` 在修後版本跑出 79 passed, 0 failed。
- **Stripe**:兩版實跑,`loadStripe(k)`、`useStripe()` 修前不中、修後中。
- **D-61 具名引數**:有新案例覆蓋。但 `androidx.biometric` 若是 Java 實作,Kotlin 不能對它用具名引數,那段樣本就只代表包裝函式。這點我沒查證。
- **計劃側改用 `_secinv_build`**:它建的是同一個 env,我讀碼沒看出行為差異。新增的計劃側案例我沒有在修前版本跑。

**② 正常、錯誤與相鄰路徑是否仍成立?**
- 無筆記庫、多筆記庫(有登記與沒登記)、無關壞筆記、登記寫壞、刪除或降級生效護欄,這些由子集測試覆蓋且全綠。
- 讀碼看,拿掉 `rep is None` 的新分支或 `rep["errors"]` 那支,都有對應案例會紅。這兩個改壞我沒實跑。
- 相鄰的 `code-loop check --security-only` 在 F1 的場景兩版都是 rc=0。
- 沒跑的:`A..` 範圍、從空樹算的新分支、`spec-gate` 與 `code-loop check` 全流程的 `--json`、樣式的耗時壓測。新增的正規式片段都是有界的可選前綴,讀起來不會造成平方時間。

**③ 同一案例修前、修後的結果?**
見 F1 到 F4 的對照。F5 是文件與程式的比對,沒有執行結果可比。

我自己的臨時目錄已刪除,repo 內沒有改動任何檔案。
