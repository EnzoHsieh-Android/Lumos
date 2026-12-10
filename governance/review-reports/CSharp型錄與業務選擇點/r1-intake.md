preflight-4: ran

# r1 收貨紀錄(CSharp型錄與業務選擇點)

## 前掃與排乾(首輪)

前掃四項(未定義的詞、壞引用、範圍自相矛盾、機械宣稱驗語意)在開迴圈之前已經跑過三次,這一輪沿用,不重跑:

- 工作五十九 預讀(前掃):`/private/tmp/claude-501/s/775841488459/scratchpad/peer-reports/w59/W59-preread.md`(原放 w59/,已由對方會談另存到這個位置)
- 工作六十 折入與排乾:`/private/tmp/claude-501/s/634972713162/scratchpad/w60/W60-REPORT.md`
- 工作六十三 機械排乾:`/private/tmp/claude-501/s/634972713162/scratchpad/w63/W63-REPORT.md`

前掃語意類的修改(含修改前→後對照)寫在上面三份報告裡;席位可以覆核推翻。

本輪開迴圈前再跑一次機械排乾(在工作樹 `/Users/enzo/harness/lumos-csharp-l2b`,基底 `cdd0f361d`,計劃提交 `440d73068`):

- `lumos refcheck <計劃> --repo . --json`:宣稱 20 條,存在 10、計劃新增 10、不存在 0、行號超出 0。
- `lumos prose-lint <計劃>`:沒掃到模糊措辭。
- `lumos pitfalls <計劃> --check`:有實務隱患節,命中類 payment、external-send、prod-irreversible、self-governance。
- `lumos rejections`:721 行;編排者只用關鍵字(CSharp、C#、型錄、選擇點、規則包、choice、變異、kill)篩過,沒有逐條按概念讀完。計劃自己有〈舊否決比對〉一節(10 列,對 539 條跑過),這一輪靠席位覆核那一節。

凍結:`r1-snapshot.md` sha256 `9d13878733a87a591eec375a380d2b01e0709ea2338f9d4e1996b60d96c8ec28`(616 行,跟送審稿逐位元組相同);`LUMOS-SPEC: 01436842dd76343b10457da65ef5567822512408:docs/lumos-toolchain-knowledge/Projects/CSharp型錄與業務選擇點_計劃.md`。

## 編排者升級的正式發現(前掃不得自行改的核心裁定)

前掃(工作五十九預讀 1-2、3-1)點到兩處核心裁定,排乾工具都沒點到。照派工要求,在 r1 升成正式發現,跟席位的發現一起處置。

### O1 〈不做〉明文偏離總路線的理由

severity: major
blocking: 是(這條理由決定冪等、補償、訊息重送、快取一致四類在第 2 層有沒有人守;理由不成立,實作者會照一份縮了範圍的型錄做完、總路線卻以為這四類已經收了)

引句:「其餘幾類是業務規則或設定,不是單行寫法互換挑得出的選擇點,這一批不收」

問題:總路線第 2 層把型錄寫成含冪等、補償、對帳捨入、訊息重送、快取一致、JWT 驗證;這份只收對帳捨入一類,其餘以「不是單行寫法互換挑得出的選擇點」為理由不收。這個理由沒有附實測或逐類例子(例如冪等 key 的寫法有沒有可換的兄弟寫法);總路線那句由對方會談「合第 2 層時一起改」,在這份計劃與總路線之間留下一段兩邊說法不一致的時間。要判的是:理由對每一類都成立嗎?偏離要不要寫成開頭欄位決策(現在只在〈不做〉散文裡)?

### O2 範圍 1〈不收〉四項的理由交設計審

severity: major
blocking: 是(計劃把一個未決的取捨留給審查,照字面實作的人不知道型錄〈不收〉那句要寫成什麼,等同 NEEDS CLARIFICATION)

引句:「仍成立的說法寫不出來,這四項要改成什麼理由或改收,交設計審。」

問題:`Distinct`、`Trim` 整個呼叫拿掉與 `WhenAll`↔`WhenAny`、`Add`↔`TryAdd` 四項,原理由「型別敏感或需要新的錨點種類」只剩一半(錨點那半已不成立、型別敏感那半沒實測)。計劃沒有給結論,要在設計審裡定:改寫成仍成立的理由(例如「沒實測、這一版不收」並附回頭條件),或改收(要補規則、樣本、探針,等於擴大開工前硬門)。

## 席位收貨(六席全部交回後一次寫入)

席位與報告(sonnet;外家未派,結論是「只有同一家模型審過」):正確性 7 條(major 2)、邊界 6 條(major 1)、整合 10 條(major 3)、資源併發 5 條(major 2;第一次交回引句標籤寫成「引用:」、等級行縮排,退回該席照原內容重交格式,內容未改)、回滾 7 條(major 3)、架構對齊 5 條(major 3)。加編排者 O1、O2,共 42 條,major 16(整合席第 3 條 I3 與 O2 同一件)。

收貨三道:六份 quote-check 全數錨定;report-normalize 六份都已是正規化格式;refcheck 正確性 missing 2、架構對齊 missing 2,都是計劃要新增或樣板路徑(`samples/edits/`、`D-N.kt.txt`),不算壞引用;seat-check 只觀測,`w44/out/`、`w40/out/` 兩個目錄型材料工具讀不到(目錄不是檔),幾席沒點名 w42 差異,不影響採信。repo 狀態:審查期間 `git status` 只多出本卷證目錄,沒有被席位改動。席位臨時目錄只剩空的 `/tmp/lumos-seat-work/CSharp型錄與業務選擇點`,lsof 無程序後已用 rmdir 刪。

編號:O=編排者,C=正確性,B=邊界,I=整合,R=資源併發,RB=回滾,A=架構對齊;數字是該席報告裡的序號。

### 編排者重現(佐證通道)

原始輸出:`r1-repro.txt`(同目錄)(在工作樹 `cdd0f361d`+計劃提交上跑 grep/sed)。

| id | 席位宣稱 | 重現命令 | 結果 |
|---|---|---|---|
| C1 | `samples/` 底下含子目錄的 `.cs` 被引擎當教材樣本排掉 | `grep -n "^_RULEPACK_SAMPLE_RE" scripts/lumos`;讀第二份定義 | HIT:兩份定義,後一份由語言表衍生副檔名、`samples/.*` 跨子目錄;`_choice_changed` 等五處用它排除 |
| C2 | 行指紋含檔案相對路徑 | 讀 `scripts/lumos` 的 `_choice_fp` | HIT:`sha256(rel + "\0" + 前後各 2 行)` |
| R1 | 跑不出結果一律重跑 | 讀 `_choice_kill_pick` docstring | HIT:「no_result 一律重跑」 |
| R2 | 依列號統計是「曾經」終態、不是最新一筆 | 讀 `_gov_choice_by_row` | HIT:「終態不靠時間先後…曾被殺掉算殺掉」 |
| RB2 | 型錄撤號行現況是(無) | `grep -n 已撤列號 skills/csharp-idioms/checks-catalog.md` | HIT:第 25 行 `已撤列號:(無)` |
| A1 | 既有規則依類別分檔;Kotlin 業務列全進 api.yml | grep 規則包節點「依類別分檔」;`grep -o "id: C-[0-9]*" configs/ast-grep/kotlin-choice/rules-choice/api.yml` | HIT:節點寫明依類別分檔;Kotlin api.yml 由 C-19 到 C-71 |
| A3 | 第一批改動行測試用內嵌字串 | 讀 `t_cs_choice_edits` | HIT:`_cs_wrap("…")` 內嵌 |
| I2 | 圖譜、README、總路線有過期句 | `grep -n "47 列\|還沒開"` 三支檔 | HIT:規則包節點三處、總路線兩處、README 一處 |
| B1 | CS1717 是警告,警告當錯誤時編不過 | 查微軟官方文件(見先查世界) | HIT(官方文件:層級 3 警告「Assignment made to same variable」);編不過那一步沒跑 dotnet,照官方定義與席位掃描結果採信 |
| R4 | 長鏈掃描輸出二次方成長 | 沒重跑(席位在自己的臨時目錄實測,數字附在報告) | 未重現;只折成已知限制、不改規則,不靠它做決定 |

其餘條目是計劃文字本身的內部不一致或遺漏,引句已錨定到凍結快照,讀快照即可核對,不另跑命令。

### 判讀

- 觀察與判準分開:R1 觀察(必敗的行每趟重跑)成立;判準「成本無上限」不成立——每趟受 30 個、1800 秒上限約束,新行排在重跑舊行前面,推送閘在處置前一直擋,處置後不再重跑。折法是把界線寫清、加回頭條件,不改引擎。
- I10(`samples/edits/` 被遞迴掃描的運算元檢查沒預驗):邊界席已實跑過(複製 8 支進去自檢 0 問題);組一折法拿掉 `samples/edits/`,這條隨之消失。
- A2 席位自標 ⚠:判定成立——Kotlin 已有「機器認不出、交審查」的現成表格形狀,另立四欄表是第二種做法;折法選不立表、改寫成既有審查鏡頭的條列。
- O1 屬範圍取捨:冪等、補償、訊息重送、快取一致四類不收成選擇點列,這份以「不是單行換一個字」為理由由編排方代決;折入補每類例子並把總路線同步納入這份範圍,**偏離本身列給對方會談確認**。

### 先查世界

- 組五(編不過範圍,B1 等):PRIOR-ART: 微軟官方 CS1717 是層級 3 警告(自我指派),開 TreatWarningsAsErrors 就成錯誤 → 採用,把已知限制從「可空警告」擴成「警告或分析器升錯」。來源 https://learn.microsoft.com/en-us/dotnet/csharp/misc/cs1717
- 組七(重跑成本,R1):PRIOR-ART: Stryker.NET 用 mutant schemata,編不過的壞法回滾並記成 CompileError/BuildError 終態,不在後續重跑;它的增量模式靠基準報告沿用舊結果 → 不採(改引擎屬前半的裁定「跑不出結果一律重跑」),只加回頭條件評估「編譯錯誤記成終態」。來源 https://stryker-mutator.io/docs/stryker-net/technical-reference/mutant-schemata/ 、https://github.com/stryker-mutator/stryker-net/discussions/2860
- 組一、組二(測試輸入與重建來源,C1、C2、A3、I1):PRIOR-ART: Go 慣例把測試輸入與黃金檔放在 `testdata/`,工具鏈刻意忽略那個目錄,輸入跟產品碼分開 → 部分採用:輸入不放進引擎會當教材排除的 `samples/`,照本 repo 既有做法內嵌在測試總檔(第一批 `t_cs_choice_edits`);重建來源存進卷證目錄。來源 https://eli.thegreenplace.net/2022/file-driven-testing-in-go/ 、https://go.dev/src/go/doc/testdata/
- 組三、組四(分檔、情境題格式,A1–A5):PRIOR-ART: 只查了本 repo 的既有做法(Kotlin 規則依類別分檔、業務列進 api.yml、每批一支樣本、情境決策表八欄)——這幾條判的是「跟專案既有是否一致」,外部做法不是判準;沒有另外上網查。
- 組六(統計口徑,R2 等):PRIOR-ART: 本 repo `gov --stats` 依列號段的註解寫明照 PIT、Stryker「每個壞法一個終態再依種類彙總」→ 採用既有統計,不新增。
- 組八(回退,RB):查了本 repo Kotlin 第二批的「已撤列號、不重用」機制與其理由(帳上舊事件帶列號) → 採用,整批退回也寫進撤號行。沒有另外上網查。
- 組九(O1、O2):範圍取捨,沒有外部做法可比;O2 採本 repo 既有原則「沒經開工前硬門的不收」。

這輪沒有「同一根因連兩輪」的組(首輪),不寫方向行。

### 處置

- 折入(41 條):O1、O2、C1–C7、B1–B6、I1–I10(I3 併 O2)、R1–R4、RB1–RB7、A1–A5。折入規格:`r1-fold-spec.md`(同目錄)(十一組)。
- 放行(1 條):R5(放行檔隨處置行數變大、沒有清除、多分支衝突)——理由:那是既有放行檔機制的行為,這份計劃不新增也不改那個機制,只是寫入量變多;要處理屬放行檔本身另案。minor。
- 重現不到而沒折沒放行:無(refuted-set none)。
- finding-kind:全部 spec(被審文件缺陷)。

### 列給對方會談(不代裁的業務層)

1. O1:冪等、補償、訊息重送、快取一致四類不收成選擇點列、明文偏離總路線——這份由編排方代決,請確認。
2. 代決的工具內部取捨(已寫進折入):測試輸入改內嵌字串並沿用探針原路徑;規則改依類別併進 `api.yml`/`sbr.yml`;情境題改寫成 SKILL.md 審查鏡頭條列、不立表;〈不收〉四項這一版不收;撤除條件改用 `gov --stats` 依列號;整批退回也寫撤號行。
