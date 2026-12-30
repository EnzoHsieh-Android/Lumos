severity: major

我離線重跑了 `score.py`、`table.py`、`drift.py`、`selftest.py`、`perfect.py`、`crops.py`。指對、誤擋、改版漏列與多列、判定結論都跟宣稱一致,重算出的 `score.json` 除了入庫版沒有 `detail` 欄以外相同。問題在照文件重跑的步驟、蒐集端的靜默通過,以及幾處宣稱跟檔案對不上。

### F1 README 的重跑流程漏了 known.py,照做會得到不同分數
severity: major
blocking: 是
引句:「`table.py` → `run_android.sh`/`run_ios.sh` → `evaluate.py` → `score.py`」
依據: repro: 在已扣過的 Android 分數輸入上,每題補回一條正確版本來就有的紅,再跑 `python3.14 score.py questions/cases.json <改過的輸入> results/score-input-ios.json results/facts.json <輸出>`
```
android {'table': {'red': 28, 'right': 24, 'exact': 22, 'wrong': 8, 'wrong_pinned': 4}, ...
(入庫輸入:{'red': 23, 'right': 23, 'exact': 22, 'wrong': 1, 'wrong_pinned': 3})
```
file: `governance/eval/design-check-compare-2026-12/README.md:13`

- **漏的步驟**:README 全文沒提 `known.py`(`grep -c known` 是 0),流程裡也沒有 `crops.py`。
- **後果**:計劃筆記寫「照 README 的順序蒐集、判定、計分」。照做的人會把 `evaluate.py` 的輸出直接餵給 `score.py`。
- **差多少**:`CHANGES.md` 記載應扣掉 Android 39 條、iOS 360 條。不扣的話,對照表誤擋從 1 變成 8 左右,結果完全不同。
- **限制**:上面的重現是合成輸入,因為原始證據沒進 repo。

### F2 Android 標準圖缺檔時,非正確版靜默不判,裁圖全綠
severity: major
blocking: 是
引句:「if (!case.startsWith("BASE")) { crops.put(k, "新存"); continue }」
依據: repro: `python3.14 -c 'import judge; b={"crops":{"item0":{"0.01":"ok","0.005":"ok","0.001":"ok"}}}; e={"platform":"android","crops":{"item0":"新存"}}; print(judge.crop_check(e,b,{"item0":0}))'`
```
[]
```
file: `governance/eval/design-check-compare-2026-12/android/app/src/test/java/lab/CollectTest.kt:105`

- **被刪掉的行為**:封存版是 `check(case.startsWith("BASE"))`,缺標準圖就中斷。
- **現在**:蒐集端寫「新存」,`judge.py:48` 把它當成沒有差異。
- **會出錯的情況**:`-Pgolden` 給錯路徑、標準圖被刪掉一部分,或清單加長後沿用舊的標準圖夾而這次版本清單不含正確版。這些情況下 `evaluate.py` 照常出結果,裁圖不紅。`CHANGES.md` 第 10 點那次清單換版就屬於這類風險。
- **修法**:本意只放行「正確版看不到該元件」。判定端可以要求:版本回「新存」時,正確版的同一格必須是「缺」或「看不到」,否則停。

### F3 標準圖指紋還是舊清單那一批,跟計分用的標準圖不是同一套
severity: minor
blocking: 否
引句:「標準圖指紋在 `seals/3-base.json`」
依據: file: `governance/eval/design-check-compare-2026-12/seals/3-base.json:1`
file: `governance/eval/design-check-compare-2026-12/CHANGES.md:8`

`3-base.json` 的 `android_golden` 只有 48 項,沒有任何 `item0.check` 或 `item0.price`。它只在 255dc41eb 提交過一次。`CHANGES.md` 第 10 點說 Android 之後重新存了標準圖,計劃筆記寫實際存了 69 張。所以現在的 Android 裁圖分數沒有對應的標準圖指紋,文件也沒說明。

### F4 README 說 design/ 的指紋在 1-questions.json,第一版設計稿其實不在
severity: minor
blocking: 否
引句:「出題用的三支產生程式 | 結果就是」
依據: file: `governance/eval/design-check-compare-2026-12/seals/1-questions.json:1`
file: `governance/eval/design-check-compare-2026-12/README.md:45`

我逐檔算 SHA-256 比對:`questions/` 的題目與答案、`design/v2/` 在指紋裡。`design/v1/` 的 `design.json`、兩份 tokens 與全部 PNG 都不在,三個 seals 檔裡也找不到 `v1/design.json` 的指紋。同一份 README 說「封存指紋綁著原檔」,對第一版不成立。

### F5 seal.py check 對入庫的指紋檔一律回「指紋不同」
severity: minor
blocking: 否
引句:「json.dump(now, open(sys.argv[3], "w"), indent=0, sort_keys=True)」
依據: repro: `python3.14 seal.py check questions seals/1-questions.json`
```
指紋不同
rc 1
```
file: `governance/eval/design-check-compare-2026-12/seal.py:43`

`write` 寫出的格式是「路徑對指紋」的字典。入庫的 `1-questions.json` 是 `{date, files, sha256: [...], all}`,兩種格式永遠不相等。想核對封存的人會誤以為題目被改過;實際上逐檔比指紋,題目與答案是吻合的。

### F6 計劃筆記說對照表卡在兩處,實際還有第三項沒過
severity: minor
blocking: 否
引句:「對照表卡在兩處:iOS 誤擋合計 3,超過上限 2」
依據: file: `governance/eval/design-check-compare-2026-12/results/score.json:506`
file: `docs/lumos-toolchain-knowledge/Projects/設計稿驗收兩法比較_計劃.md:96`

封存五項裡的「比現況多抓至少 4 種」也是 `false`,原因是 iOS 對照表紅 22 題、現況紅 19 題,只多 3 題。同一段接著說誤擋全當 0「結論也一樣」,結論確實不變。但在那個假設下對照表變成可用,擋住它的正是這兩項,讀者會以為只剩裁圖差距那一項。

### F7 iOS 蒐集遇到已有的 nodes.json 就跳過,重跑會沿用舊證據
severity: minor
blocking: 否
引句:「appendingPathComponent("nodes.json").path) { continue }」
依據: file: `governance/eval/design-check-compare-2026-12/ios/UITests/CollectTests.swift:15`
file: `governance/eval/design-check-compare-2026-12/ios/UITests/CollectTests.swift:15`

改了畫面程式或換了對照表(`CHANGES.md` 第 8 點就發生過)之後,若用同一個輸出資料夾重跑 `run_ios.sh`,測試會通過但什麼都沒重拍。`evaluate.py` 只檢查檔案存在,擋不住,分數是舊畫面的。`run_ios.sh` 的說明沒提要先清輸出。未能重現(需要模擬器)。

### 證據包逐條
- **E8f021075630f**(`lint-waivers.json:5906`):誤報。該處是告警豁免項目的指紋 `"key": "13b8c054b96e24fa"`,規則是 C901,不是金鑰。
- **E83c9e6102e86**(`3-base.json:54`):誤報。`android/java/lab/Tokens.kt` 這個檔的 SHA-256,鍵名含 Tokens 才命中。
- **E242fb9301625**(`3-base.json:57`):誤報。`ios/Tokens.swift` 的 SHA-256,理由同上。
- **pitfalls「資源」類**(Ec6833d3ff3e3 到 E16e85d367f13):誤報: Ec6833d3ff3e3, E93a9ae810207, Eb41d0ad3e0b6, E16450ffceeef, Ec048aa81c992, E1fa8126716e9, E2da2e1374eb8, E914b36a7ea52, E969b8eaa623e, E00312ef59301, Ed8cb70319386, Ee04fd1b6eb8f, E60c4e531608b, E0b137b80ff3f, E277b4e72df22, E1bd24bd1a11e, E4c29f073ff30, E1998c4c3148b, E7cf08ebd1f33, Edb70edd01d88, E24594ee8c1a8, Eed1d1371ea3f, E8e0c40317249, E73a523aa3ba3, E9932b3b6ec8d, E33e00717d88d, E7fe0c4a3bfea, E586465163c0b, E16e85d367f13 理由:都是跑一次就結束的短命腳本,沒關的檔案由程序結束回收,寫出的內容在本程序內沒有先讀後寫的依賴。
- **棧別題**(E0f0c12916df8 到 E0538c3c2876d):表態紀錄裡我抽查的部分沒有反證。`run_android.sh`、`run_ios.sh`、`build_ios.sh` 都走同一把 `lockf` 鎖。`build_ios.sh` 相對封存版拿掉了「負載高就等」那一行,不影響分數。

### 固定席筆記
| 筆記 | 判定 |
|---|---|
| Android 資安靜態檢查補齊第三批 | 不影響。diff 只新增實驗資料夾、兩篇筆記和豁免項目,沒有碰資安檢查程式。 |
| guard-kill | 不影響。兩條合約講 `guard kill` 的回傳碼與 JSON 輸出,diff 沒改 `scripts/`。 |
| lumos-cli-lifecycle | 不影響。沒改重新注入的程式,也沒改 `CLAUDE.md`。 |
| lumos-cli-read | 不影響。沒改 `search` 的過濾邏輯。 |

八個角度裡,重用、簡化、效率、慣例沒有找到值得列的項目。

我的臨時目錄 `/tmp/lumos-seat-work/code-設計稿驗收試驗/通才-sonnet` 已刪除,repo 沒有改任何檔。

最高等級:major(F1、F2)。
