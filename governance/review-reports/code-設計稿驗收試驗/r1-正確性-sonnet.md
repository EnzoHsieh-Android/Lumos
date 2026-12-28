severity: major

我逐段讀了判定、計分、蒐集與比對改版的程式,也實跑了離線部分。照 README 指令重算,`score.py` 的各項分數、結論與提交的 `results/score.json` 相同。唯一差別是提交檔沒有 `detail` 欄。
- **結果表**:計劃筆記〈結果〉表格裡的指對、誤擋、合起來 26 題、99% 與 99.9% 的增減,逐項對得上。
- **門檻**:`hit`、`platform`、`decide` 與〈判定門檻〉一致。
- **改版比對**:重跑得到漏 0、多列 1。
- **其他**:`selftest.py` 全過,`perfect.py` 全綠,裁圖清單合計 71。

下面是找到的洞。

### F1 Android 缺標準圖時一律當通過,不管正確版看不看得到那個元件
severity: major
blocking: 是
引句:「elif r == "新存":」
依據: repro: `python3.14 -c 'import judge;print(judge.crop_check({"platform":"android","crops":{"item0":"新存"}},{"platform":"android","crops":{"item0":{"0.005":"ok"}}},{"item0":0}))'`
```
[]
```
file: `governance/eval/design-check-compare-2026-12/judge.py:48`

- **原意**:CHANGES 第 5 點要的是「正確版在這個情境看不到它,才不判」。
- **實際行為**:蒐集端只要非 BASE 版本找不到標準圖檔,就寫 `新存`(`CollectTest.kt:103-105`)。判定端看到 `新存` 直接放過,沒有查 `base["crops"][k]`。上面的例子裡正確版明明看得到 item0,結果仍是綠燈。
- **會出事的輸入**:裁圖清單加長後,沿用舊的標準圖資料夾只重跑錯誤版。新增的每一張都是 `新存`,全部悄悄通過。`evaluate.py` 新加的清單比對擋不到,因為清單本身是一致的。標準圖路徑打錯也一樣。這正是 CHANGES 第 10 點那類事故的另一面。
- **對現有分數**:第 10 點寫明標準圖重存過、41 版全部重跑,我沒有看到現有分數受影響的證據。原始蒐集資料不在 repo,也無法驗。
- **修法方向**:`r == "新存"` 時,只有 `base["crops"].get(k)` 是 `缺` 或 `看不到` 才放過,否則中止。

### F2 iOS 蒐集遇到舊證據就跳過,重跑會拿舊畫面計分
severity: minor
blocking: 否
引句:「fileExists(atPath: dir.appendingPathComponent("nodes.json").path) { continue }」
依據: file: `governance/eval/design-check-compare-2026-12/ios/UITests/CollectTests.swift:15`
file: `governance/eval/design-check-compare-2026-12/ios/UITests/CollectTests.swift:15`

- **會出事的輸入**:改了畫面程式或對照表(文字框量法用的是表裡的字級),再用同一個輸出資料夾跑 `run_ios.sh`。
- **結果**:每一格都被跳過,指令仍印 `rc 0`。`evaluate.py` 只檢查 `nodes.json` 在不在,所以照舊證據計分。
- **相關說法**:`run_ios.sh` 開頭寫的「沒跑成的留給 evaluate.py 擋」在重跑時不成立。
- **驗證狀態**:⚠ 未能重現(不准跑模擬器),只讀碼判定,因此降一級。

### F3 `drift.py` 對好幾種會過時的標準完全不出聲
severity: minor
blocking: 否
引句:「for f in ("top", "left"):」
依據: repro: `python3.14 -c 'import json,copy,table,drift;A=table.build("design/v1",json.load(open("screen.json")));B=copy.deepcopy(A);N=B["frames"]["content"];N["header.back"]["icons"][0]["color"]["token"]="x";N["item3.image"]["opacity"]=0.3;N["header.title"]["align"]="CENTER";N["summary.button"]["enabled"]=False;N["item0"]["box"][2]-=20;print(drift.drift(A,B))'`
```
[]
```
file: `governance/eval/design-check-compare-2026-12/drift.py:72`

- **漏掉的項目**:圖示顏色、透明度、對齊、停用狀態、有子層容器的寬度,這五樣同時改,輸出是空清單。
- **原因**:`FIELDS` 沒有前四樣。`anchors()` 算了 `right`,但後面從沒比過它。
- **為什麼算問題**:`table_check` 對這些都有驗,所以改版後標準確實過時了。
- **影響範圍**:封存的 8 處改版不在這幾類,「全列到」的分數沒錯。這個結果只代表那 8 處,不能讀成改版清單是完整的。程式標明只供重算,所以列 minor。

### F4 封存的 Android 標準圖指紋是舊清單的 48 張,跟最後計分用的那批對不上
severity: minor
blocking: 否
引句:「標準圖指紋在 `seals/3-base.json`」
依據: file: `governance/eval/design-check-compare-2026-12/seals/3-base.json:2`
file: `governance/eval/design-check-compare-2026-12/CHANGES.md:8`

- **指紋內容**:`android_golden` 只有 48 筆,沒有 `item0.check`、`item0.price`、`item2`、`item3`、`summary.button`。
- **實際使用**:計劃筆記寫 Android 存了 69 張標準圖。
- **缺的說明**:CHANGES 第 10 點有說標準圖重存,但沒說指紋沒有跟著更新。最後那批標準圖沒有事先封存的指紋可核對。
- **建議**:在第 10 點補一句。不要回頭改封存檔。

### F5 版本沒畫出 `screen` 節點時,`evaluate.py` 整批崩潰
severity: minor
blocking: 否
引句:「A, B = (cut(x, x["nodes"]["screen"]["frame"]) for x in (base, e))」
依據: repro: `python3.14 -c 'import judge;from PIL import Image;e={"nodes":{},"img":Image.new("RGB",(9,9)),"scale":1};judge.now_check(e,e,{"frames":{"c":{"screen":{"box":[0,0,9,9]}}}},{"states":{"c":["c","light"]}},"c")'`
```
KeyError: 'screen'
```
file: `governance/eval/design-check-compare-2026-12/judge.py:84`

- **現象**:`table_check` 對「找不到畫面」有回報一條發現。同一份證據接著進 `now_check`,就丟 `KeyError`,整批沒有輸出。
- **影響**:會大聲失敗,不會給錯分數。iOS 蒐集端本來就斷言 `screen` 存在,實際上主要是 Android 會遇到。

### 密鑰命中逐條
- 誤報: E8f021075630f 理由:`.lumos/lint-waivers.json` 那一帶是告警放行紀錄,`key` 是 16 位的告警識別碼,不是憑證。
- 誤報: E83c9e6102e86, E242fb9301625 理由:`seals/3-base.json` 第 54、57 行是畫面原始檔(`Tokens.kt`、`Tokens.swift`)的 SHA-256 指紋,檔名裡的 Token 指設計變數。

### 其餘證據與宣稱
- **`pitfalls` 資源類命中**(E 編號指向各支 `open()` 沒用 `with` 的那些):一次性、跑完即結束的腳本,讀寫的是小檔,我沒找到可造成錯誤結果的路徑。
- **棧別題與表態記錄**:我沒有找到能推翻的。`infra-*`、`py-*`、`swift-*` 對這批離線腳本的「不適用」說法成立。
- **固定席筆記**:`guard-kill`、`lumos-cli-lifecycle`、`lumos-cli-read` 三條合約都在 `scripts/lumos` 的行為上,這份 diff 沒改它,不影響。Android 資安靜態檢查那篇計劃跟本實驗資料夾沒有交集。
- **角色鏡頭**:這批程式沒有網路請求、端點或網頁,fe-* 與 be-* 各題沒有可走的輸入。
- **沒驗到的**:建置與模擬器沒跑。澆水畫面的 15/16、改版後重錄的 44 與 37 張,repo 裡沒有原始證據,無法重算。

臨時目錄已照指定指令刪除。最高等級:major(F1)。
