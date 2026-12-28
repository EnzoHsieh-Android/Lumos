severity: minor

我沒找到會擋下這次變更的資源問題;四條都是「中斷或失敗後,壞的或缺的證據被當成好的」。XCTest 與 Gradle 沒有實跑,規則禁止建置與模擬器。

下列路徑都在 `governance/eval/design-check-compare-2026-12/` 底下。

### F1 Android 缺標準圖時,裁圖比靜靜放行
severity: minor
依據: repro: `python3.14 -B r.py`,用假資料呼叫 `judge.crop_check`;正確版該元件有比對結果,受測版是「新存」
```
A crop_check: []
```
blocking: 否
引句:「if (!case.startsWith("BASE")) { crops.put(k, "新存"); continue }」
file: `governance/eval/design-check-compare-2026-12/judge.py:48`

`judge.py` 把「新存」一律當沒事,不核對正確版那邊到底有沒有標準圖,也不回報略過了幾張。

- **觸發情況**:`-Pgolden` 指錯資料夾,或正確版蒐集中斷後只跑受測版。此時缺圖的元件全部算通過,裁圖的指出數與誤擋數都會偏低。
- **另一個中斷風險**:標準圖直接寫到最終檔名,寫到一半中斷會留下壞圖。下次 `g.exists()` 成立,不會重存;這種壞圖比對時會怎樣,我沒驗。
- **對本次分數**:沒看到這次跑中招的跡象。

### F2 iOS 蒐集步驟失敗後仍寫出 nodes.json,續跑直接跳過
severity: minor
依據: file: `governance/eval/design-check-compare-2026-12/ios/UITests/CollectTests.swift:19`
blocking: 否
引句:「沒跑成的留給 evaluate.py 擋,不在這裡重試」
file: `governance/eval/design-check-compare-2026-12/run_ios.sh:3`

⚠ 未能重現(不准跑模擬器),原本的 major 降一級。

- **失敗仍往下寫**:程式沒有設 `continueAfterFailure = false`,XCTest 預設失敗後繼續。
- **慢機器**:`screen` 30 秒內沒出現,照樣寫出截圖與 `nodes.json`。
- **按鈕沒按到**:`app.buttons[tap[1]].tap()` 失敗後,寫出的是沒按過的畫面。
- **後果**:`evaluate.py` 只看 `nodes.json` 在不在,所以擋不住。同一輸出資料夾續跑時,第 15 行又把它跳過。沒按到按鈕的那種會一路當好證據判分。缺 `screen` 的那種,會在 `now_check` 丟 `KeyError`。
- **腳本回傳值**:`run_ios.sh` 最後一個指令是 `echo`,各版本都失敗時腳本仍回 0。我用同形的小迴圈試過,`rc 1` 有印出,腳本結束碼是 0。

修法方向:失敗就不寫 `nodes.json`。

### F3 舊證據沒有綁輸入,換表或換畫面後重跑會沿用
severity: minor
依據: file: `governance/eval/design-check-compare-2026-12/ios/UITests/CollectTests.swift:15`
blocking: 否
引句:「if FileManager.default.fileExists(atPath: dir.appendingPathComponent("nodes.json").path) { continue }」
file: `governance/eval/design-check-compare-2026-12/ios/UITests/CollectTests.swift:15`

- **iOS**:跳過條件不看對照表、畫面程式或按鈕參數。`CHANGES.md` 第 8 點記了一次帶錯表;若改用正確的表、但沿用同一個輸出資料夾,會全部跳過,留下用舊表量的文字框。
- **Android**:開跑前不清輸出資料夾。重跑中途失敗時,後面版本的舊 `nodes.json` 還在,`evaluate.py` 分不出新舊。
- **是否重現**:只讀程式推得,沒有實跑蒐集。

### F4 整個版本沒有任何證據時,evaluate.py 默默少判
severity: minor
依據: repro: `python3.14 -B r.py`,呼叫 `evaluate.main`,只判 `K01,K02`,證據資料夾是空的
```
B result: {}
```
blocking: 否
引句:「raise SystemExit(f"證據不齊,不計分: {lost[:9]}")」
file: `governance/eval/design-check-compare-2026-12/evaluate.py:47`

版本清單取自現有的資料夾,再和指定清單取交集。某版本九個情境一個資料夾都沒建出來(例如 xcodebuild 啟動就失敗),就不在清單裡,「證據不齊」那道不會響。40 題計分時 `score.py` 會因缺鍵而中斷;其他直接看判定輸出的用法(例如澆水畫面)不會發現。

### 資源面其他項目
- **記憶體與二次方工作**:沒有發現。四個程序各只持有當前的幾張圖;`table_check` 的平方級迴圈,節點數只有百級。
- **Ctrl-C 與子程序**:沒有找到會遺留子程序的具體路徑。信號行為沒有實測。
- **表態記錄**:`py-memory`、`py-parallel`、`infra-timeout` 三項,我沒找到可反駁處。

### 密鑰命中逐條
- 誤報: E8f021075630f 理由:`lint-waivers.json` 該處的 `key` 是告警放行項的識別指紋,旁邊是規則 `C901` 與檔名。
- 誤報: E83c9e6102e86 理由:`seals/3-base.json` 第 54 行是 `android/java/lab/Tokens.kt` 的檔案內容指紋。
- 誤報: E242fb9301625 理由:同檔第 57 行是 `ios/Tokens.swift` 的檔案內容指紋。

### 其他證據
- 誤報: Ec6833d3ff3e3, E93a9ae810207, Eb41d0ad3e0b6, E16450ffceeef, Ec048aa81c992, E1fa8126716e9, E2da2e1374eb8, E914b36a7ea52, E969b8eaa623e, E00312ef59301, Ed8cb70319386, Ee04fd1b6eb8f, E60c4e531608b, E0b137b80ff3f, E277b4e72df22, E1bd24bd1a11e, E4c29f073ff30, E1998c4c3148b, E7cf08ebd1f33, Edb70edd01d88, E24594ee8c1a8, Eed1d1371ea3f, E8e0c40317249, E73a523aa3ba3, E9932b3b6ec8d, E33e00717d88d, E7fe0c4a3bfea, E586465163c0b, E16e85d367f13 理由:以資源角度看,這些是一次性短命腳本裡的小檔讀寫,程序結束即釋放。`water_convert.py` 那三筆我只按同類判,沒有開檔細讀。
- `pitfalls-stack` 的十一題是檢核題目,不是缺陷位置;和本席有關的已併入上面。

### 固定席筆記
- **`guard-kill`、`lumos-cli-lifecycle`、`lumos-cli-read`**:不影響。diff 沒有改 `scripts/`,三條合約描述的行為不在改動範圍。
- **`Android資安靜態檢查補齊第三批_計劃`**:不影響。這次的 Android 檔案只在實驗資料夾裡,沒有碰它的檢查程式。

我自己的臨時目錄已刪除。
