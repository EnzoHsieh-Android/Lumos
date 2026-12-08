severity: minor

整體對齊,落點與分層沒有跨層或第二種做法。有兩條格式/命名上的小不一致,都不擋。

## 1. 分層與落點:對齊

- 驗證結論放 `Verification/`、原始檔放 `governance/eval/results/<主題>-<日期>/`,跟既有做法一樣。對照:`governance/eval/results/` 現有 6 個目錄(例:android-unit-standard-drill-20261101、test-quality-native-consumers-20261008)。`Verification/2026-11-01_Android單元測試標準實機演練.md:24` 和 `Verification/2026-11-02_Android測試防竄改檢查實跑.md:18` 都是筆記指向 results 目錄。
- 目錄命名 `csharp-unwired-oos-20261208` 是「英文主題-日期」,跟 `test-quality-native-consumers-20261008` 同形。
- `plan_refs` 兩個計劃 `Projects/CSharp資安靜態檢查_計劃` 和 `Projects/CSharp規則包地基與回合結束檢查_計劃`,以及連結對象 `Systems/csharp規則包`,三個檔都存在。依筆記內容(規則包停放規則、升級線)判斷合理。
- 引用卷證目錄時用反引號寫路徑,在 `2026-12-08_CSharp停放規則樣本外量測.md` 的〈怎麼量的〉。這個目錄不是任何 Systems 節點的家檔,跟 CLAUDE.md 鐵則 5 沒有衝突。既有筆記也這樣寫(`Verification/2026-11-01_Android單元測試標準實機演練.md:24`)。

## 2. 命名與格式

**開頭欄位、摘要行、章節:對齊**
- 欄位 `type/status/date/valid_under/revalidate_when/tags/plan_refs` 跟 `Verification/2026-12-03_選擇點平行前置量測.md` 的開頭欄位齊全、順序相同。
- 另有 `summary` 欄位。358 篇驗證筆記裡 107 篇有 `summary`,所以不算第二種做法。
- FACT 行都帶 `[來源:外部] [confirmed:2026-12-08]`,符合 CLAUDE.md 前綴表。`[查:]` 屬常用選填。SEE 行只放 `[[連結]]`。
- 章節「結果」「結論」「怎麼量的」「天花板」「回頭條件」中,「結果」是驗證筆記最常見的章節名(774 次)。REVISIT 行是 `REVISIT:2027-03-08 一句要做什麼`,跟 `2026-12-05_CSharp檢查閘實機驗收.md:49` 同形,符合鐵則 4。
- 筆記的 `[查:…]` 值寫了目錄路徑,是路徑字樣不是程式行號,不違反鐵則 5。

### 卷證目錄缺說明檔與清單檔
severity: minor
blocking: no
引句:「governance/eval/results/csharp-unwired-oos-20261208/group-A.json」
既有 6 個結果目錄全都至少有 README 或 manifest。對照:android-test-guard-drill-20261102、android-unit-standard-drill-20261101、ai-test-verification-research-20261102 各有 README.md 加 manifest.json,test-quality-native-consumers-20261008 另有 consumer-README.txt。新目錄 11 個檔(3 個 group、5 個 scan、3 個 verdict)沒有 README.md,也沒有 manifest.json。既有目錄的 README 會交代「這是原始證據、絕對路徑代表原跑、不代表重新執行」(`governance/eval/results/test-quality-native-consumers-20261008/README.md` 第 3 行)。新筆記的〈怎麼量的〉雖然有一句類似的話(「檔裡的絕對路徑是量測當時的暫存區位置」),但說明放在筆記裡、不在目錄裡,目錄單獨讀不懂。manifest.json 在既有 4 個目錄裡是用來雜湊原始證據的。

### 卷證未去識別化的量測機路徑
severity: minor
blocking: no
引句:「/private/tmp/claude-501/s/634972713162/scratchpad/unwired-scan/repos/dotnet_eShop/src/Ordering.API/Apis/OrdersApi.cs」
既有公開摘要有明講去識別化(`Verification/2026-11-01_Android單元測試標準實機演練.md:24`)。新目錄直接放帶本機工作階段路徑的原始輸出,這點跟既有做法不一樣。筆記有說明這是量測當時的暫存位置,所以只算 minor。⚠ 這算不算「該去識別化」交編排者定。卷證裡的外部專案是公開開源碼,本身沒有隱私問題。

## 3. 第二種做法:沒有

沒有新的目錄層級、新的欄位或新的筆記類型,也沒有程式檔。同一篇筆記內,`summary` 用 FACT 加 `[查:]`,正文用「結果/結論」章節,而 `2026-12-07_CSharp結果檔落地前手驗.md` 用「## 摘要」章節放 FACT 行。這是既有的兩種並存寫法,不是這份新引入的。

不對齊共 2 條,其中 major 0 條
