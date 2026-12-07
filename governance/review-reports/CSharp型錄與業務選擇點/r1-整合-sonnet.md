severity: major

我是照三個月後的接手者來讀的。逐節讀完整份 spec,對照 `/Users/enzo/harness/lumos-csharp-l2b`(HEAD `440d73068`)的程式與圖譜。我沒有建任何暫存目錄,所以沒有東西要刪。

交叉引用都對得上:〈不做〉第二到第四條、〈舊否決比對〉第 2、3、8、9、10 列、附錄 B 第 7 條、範圍 1 到 8、S1 到 S14。草案 37 列的去向加總也對(27+2+1+4+3)。函式名都存在:`_choice_disposition`、`_choice_kill_pick`、`_choice_pick_iter`、`_choice_kill_reason`、`_choice_cs_judge`、`_CHOICE_SINCE_CSHARP`、`_choice_sample_marks`、`_choice_retired_problems`。引用的三個提交都存在。寫死 47 的測試斷言只有 `scripts/test_lumos.py` 的那兩處。

1. 重建所需的來源只存在 scratchpad,版控裡一份都沒有
severity: major
blocking: 是 — 暫存區被清掉後,範圍 1 與範圍 8 照做不出來,實作者只能憑記憶重建規則與樣本。
引句:「條款 S9、S3 的改動行輸入(會進版控,CI 讀得到):從 w40 探針原檔逐位元組複製 8 支到」
- 範圍 1 要「照 w44 差異套用」,範圍 8 要拿 `w44/out/picks-compare.txt` 逐行比對。
- `git ls-files` 查不到 w44 差異、w40 探針或 picks-compare 的任何副本,它們只在 `/private/tmp/claude-501/s/.../scratchpad/`。
- w44 差異包含 12 支規則與樣本加型錄,不含那 8 支探針原檔;探針原檔只在 `scratchpad/w40/work/<探針>/src/`。
- 計劃沒有「先把這幾樣存進版控或卷證」的步驟。範圍 5 的驗證筆記排在範圍 8 開工核對之後,而範圍 8 需要的 picks-compare 比對檔要等筆記建立才進版控。
引句:「重跑〈開工前硬門〉的挑法比對:9 個探針的」
- 另外,w44 差異的 base blob 是 `44ce73e58`,和現在的 `skills/csharp-idioms/checks-catalog.md` 相同。前半合併進主線時若又動了型錄,`git apply` 會失敗,計劃沒有備案。

2. 舊說法的同步清單漏了好幾處,計劃自己也把一處交給別的會談且沒有驗收
severity: major
blocking: 是 — 合併後圖譜與 README 同時說「型錄還沒開」「只有 47 列」,下一個 session 會照舊說法判斷。
引句:「總路線那句由對方會談合第 2 層時一起改;型錄檔頭那句在範圍 1 照這裡改寫。」
- 範圍 7 只寫「補 WHY/PITFALL/RULE/新檔的家」,沒有要求改寫已經過期的現有句子。
- `docs/lumos-toolchain-knowledge/Systems/csharp規則包.md` 的 WHY 還寫「第一批只收 47 列選擇點…後端業務寫法另開 「CSharp型錄與業務選擇點」計劃(還沒開…)」。
- 同篇〈自檢〉節寫「選擇點表 47 列」。
- 同篇〈檔案與分工〉節寫規則「依類別分檔」「分六支」樣本;新增的 `ef.yml`、`rs.yml`、`au.yml`、`mt.yml`、`tx.yml`、`cc.yml` 是依業務主題分,另有 `samples/edits/` 子目錄。
- `README.md:345` 寫「第一批 47 列…後端業務寫法…另排下一批」,計劃完全沒提。
- 總路線有兩處寫「還沒開,開了再接回連結」:`CSharp後端平移總路線_計劃.md` 第 58 與 70 行。計劃把它丟給對方會談,沒有條款、REVISIT 或 `[when-file:]` 去確認有改。
- 範圍 7 提到的 RULE 行需要 `[依據:][since:][retire:機器式]`,計劃沒給寫法。
- 範圍 5 的「一篇 Verification 筆記」沒有節點名稱,S11、S14 的 `[manual:]` 與 RETIRE-IF 範圍 5 都指向它。

3. 計劃自己留了一個「交設計審」的未決項,範圍 1 做不完
severity: major
blocking: 是 — 型錄〈不收〉那句的理由是實作時要寫進型錄的文字,卻沒有決定,實作者得自己裁。
引句:「仍成立的說法寫不出來,這四項要改成什麼理由或改收,交設計審。」
- 受影響的是 `Distinct`/`Trim` 整個呼叫拿掉與 `WhenAll`↔`WhenAny`、`Add`↔`TryAdd`。
- 同一段已承認「整個呼叫」錨點現在存在、換了的推定當陳述用編得過,原理由兩半都站不住。
- S1 的驗收沒有檢查這句,所以做錯也不會紅。

4. 撤除條件的「不適用/等價」比例,被計劃自己指定的放行寫法灌大
severity: minor
blocking: 否 — 現在不影響實作,日後照條件撤列會撤錯。
引句:「這四列的編不過先走〈不做〉第二條的回頭條件」
- 範圍 1 的撤除條件有兩條:編不過超過三成、放行標「不適用」或「等價」超過一半。
- 計劃只把前一條對 `CS-50`、`CS-51`、`CS-67`、`CS-68` 除外。
- 但同一計劃規定這四列的編不過要用 `不適用:…` 放行,`CS-62` 最外層、`CS-67`、`CS-50` 主鍵查詢也預期放行寫 `等價`。
- 放行標籤是結構化的(`file: scripts/lumos:88756` 的 `_choice_waive_target`,標籤取自 `等價|不是需求|不適用`)。所以這幾列的「不適用/等價」比例會被設計本身灌大,第二條就會誤觸發。
- 前半計劃第 49 行也有一條全語言的「超過一半是跑不出結果或不適用就拿掉 C# 那一列」。這份新增的 27 列會推高那個分子,兩邊門檻沒有對照。

5. 「整批降成只留情境題清單」的條件沒有排除「沒人用」
severity: minor
blocking: 否 — 條件現在不影響實作,日後可能誤撤。
引句:「整批(`CS-48` 起)上線滿八週時去重後少於 5 行 → 整批降成只留情境題清單」
- 治理帳只會有已在 `.lumos/config.json` 宣告 C# 平台的專案的事件。
- 如果八週內沒有 C# 專案接入,帳上是 0 行,這條就把整批當成沒價值撤掉。
- 條件沒有區分「沒有使用者」與「很少被挑到」。
- 同族的問題:RETIRE-IF 與 REVISIT 沒指到 `lumos gov --stats` 的「依列號」統計,接手者要手算去重後行數與最新一筆。
- `REVISIT:2027-01-31 第 4 層靜態規則包開工時…` 用日期綁事件,應改寫成 `[when-file:…][by:…]`。

6. 引擎版本有三個身分,都不等於現在的程式,範圍 8 也沒重驗殺掉那一半
severity: minor
blocking: 否 — 範圍 8 的比對會抓到挑法差異,但套用、建置、殺掉的結論沒有在最終引擎上重驗。
引句:「`scripts/lumos` 的 sha1 是 `73a776a28e4fe4a3694f7743696db640802aa7f7`」
- 〈審計修正紀錄〉另用「m7 引擎 `scripts/lumos`,sha1 `f494779b6a9fc4a8c017353b6b9a29c305ed32ce`」。
- 現在 HEAD 的 `scripts/lumos` sha1 是 `daf1c6b88f2a6e6f38185fe8da319cfdda871a7f`,三個互不相同。
- 範圍 8 只重跑挑法比對、自檢和四組子集,沒重跑 choice-kill。
- 前半在 `_choice_cs_judge` 與 `_choice_kill_reason` 動過編不過的判法(`file: scripts/lumos:84230` 的錯誤行樣式,CA/IDE 分析器錯誤也算編不過)。「每個候選至少被殺一次、一般寫法 0 個編不過」的結論是用舊引擎得出的。

7. 兩個詞沒有定義,其中一個證據在允許範圍之外
severity: minor
blocking: 否 — 影響的是接手者查證,不影響做法。
引句:「引擎目前暫填 `2026-12-07`(m7 的 `_CHOICE_SINCE_CSHARP`)」
- `m7` 在〈用詞〉沒有定義。
引句:「`/private/tmp/claude-501/s/634972713162/scratchpad/w60/out/s2-marker-flip.txt`」
- `w60` 不在〈用詞〉與附錄 A 的材料位置,也不在審查材料的證據路徑清單,接手者無從找到這個檔。

8. CI 的 ast-grep 釘 0.51.1,計劃所有證據用 0.51.2
severity: minor
blocking: 否 — 小版本差異多半不影響,但 S2、S4、S9 的新測試在 CI 是真掃描。
引句:「環境:ast-grep 0.51.2、.NET SDK 9.0.117、net9.0、xunit 2.9.2」
- `file: .github/workflows/*.yml:193` 的註解寫「釘 0.51.1:規則包用到的語法以這版為準」。
- 計劃沒在 0.51.1 上重跑自檢與挑法比對,也沒提這個差異。

9. S3 列出九種該不中的形狀,預期值表只給了兩種的輸入
severity: minor
blocking: 否 — 輸入由實作者自己造,測試能寫,但「預期值表」的角色缺位。
引句:「當掃含 catch 裡的 `throw;`、JWT 驗證旗標設成 true、`ClockSkew` 指派、單獨的 `[Authorize]`」
- 預期值表 S3 只有 `auth-Program.cs` 第 15 行與 `if (ownerId != me) return Forbid();` 兩列。
- w44 差異的樣本與 w40 探針原始碼裡,沒有 `ValidateIssuer`、`DateTime.Now`、`Forbid`、`ClockSkew`、`UtcNow`、`throw;` 的實例,所以這些形狀的輸入沒有現成來源。
- 這些形狀沒有任何規則會中,測試只有對「日後有人加規則」才會紅。

10. `samples/edits/` 的 8 支真實程式會被規則掃描整個遞迴掃進去,計劃只驗了標記那一半
severity: minor
blocking: 否 — 自檢多半仍會過,但這個組合沒實跑過。⚠ 交編排者決定要不要在放入 8 支後先跑一次。
引句:「放子目錄不會被當成標記樣本;檔名加探針前綴,不跟六支樣本撞名」
- `check.py` 的 `_choice_sample_marks` 只讀第一層,這點計劃說對了。
- 但 `file: configs/ast-grep/kotlin-android/check.py:1734` 的 `_choice_scan_hits` 對整個 `samples/` 遞迴掃。
- `_choice_operand_problems` 對每個命中,不論有沒有標記,都要求需要運算元的列帶回 `$A`、`$B`。
- w44 的自檢是在沒有 `edits/` 的情況下跑的(0 問題)。8 支真實程式裡任一處讓規則沒帶回運算元,自檢就會紅。
- 計劃只寫「實作時加進去之後自檢仍要 0 問題」,沒有預先驗過。

圖譜鏡頭(固定席節點)
- `Systems/csharp規則包`:這份設計會讓它的 WHY、〈自檢〉節與〈檔案與分工〉節過期,見第 2 條。
- `Systems/kotlin規則包`:不影響它宣稱的行為,因為計劃明寫不動 `check.py`。唯一關聯是第 10 條的遞迴掃描走的是這支自檢程式。
- `Systems/規格閘`:不影響。計劃引用它的 REVISIT(編不過三成重評位元碼層)我已核對,語意對得上,也不動挑法。

風險類
- 金流、對外送出、不可逆:無。計劃只加型錄列、規則與樣本,不新增執行路徑;還原提交即可退。
- 自我治理:有。新列進推送前的 choice-kill 問答,過期的 RETIRE-IF(第 4、5 條)會讓日後的撤列判斷失準。
- 知識同步漂移:有,見第 1、2、3、6 條。

最嚴重 severity 是 major,blocking 共 3 條(第 1、2、3 條)。
