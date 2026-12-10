# r2 收貨紀錄(CSharp型錄與業務選擇點)

## 席位收貨(六席全部交回後一次寫入)

審材:`r2-snapshot.md`(sha256 d8b17978a0e5b0ce58860842bc05abf5a227f0f90f8599539e4548a30e8e608f,703 行)加 `r2-delta.patch`(上一輪修正差異)。席位沒有讀 r1 卷證。

席位與報告(sonnet;外家未派,結論是「只有同一家模型審過」):正確性 9 條(major 1;第一次交回把等級寫在編號同一行,退回該席照原內容重交格式,內容未改)、邊界 8 條(全 minor)、整合 12 條(major 4)、資源併發 6 條(全 minor)、回滾 6 條(major 3)、架構對齊 2 條(major 1)。共 43 條,major 9。

收貨三道:六份 quote-check 全數錨定;report-normalize 邊界、資源併發兩份是等級行縮排,用 `--write` 做純格式搬移(不改值、不碰引句),正確性那份工具轉不了、退回重交;refcheck 六份 missing 0;seat-check 只觀測(`w44/out/`、`w40/out/` 是目錄、工具讀不到;架構對齊席沒點名 `r2-delta.patch`),不影響採信。

編號:C=正確性,B=邊界,I=整合,R=資源併發,RB=回滾,A=架構對齊;數字是該席報告裡的序號(架構對齊:A1 是驗證筆記命名的 minor、A2 是情境題放法的 major)。

### 編排者重現(佐證通道)

原始輸出:`r2-repro.txt`(同目錄)。

| id | 席位宣稱 | 重現命令 | 結果 |
|---|---|---|---|
| I1 | 7 個有建置的探針提交了指向暫存區的 `nuget.config` | `git -C <探針> grep -lE '/private/tmp\|/Users/' HEAD` 九個探針 | HIT:auth、biz、biz2、cf、res、res2、res3 命中 `nuget.config`,demo、edge 沒有;內容是 `…/w40/work/empty-feed` |
| I2 | 三輪探針與草稿不在範圍 0 清單 | 計劃引用的暫存路徑逐一 `test -e` | HIT,而且更糟:工作五、十四、二十一、二十四、二十九與 `w40/wt40` 已經不在暫存區(資料夾已清) |
| I3 | 16 種情境題內容只在工作五草案 | 同上;另 grep 舊稿 w42、w63 | HIT:草案已失;舊稿也只有 16 個標題 |
| C1 | `gov --stats` 只讀本 repo 帳 | 讀 `cmd_gov` | HIT:`docs = env.vault.parent`,沒有跨專案參數 |
| I4 | 同 C1(撤除條件量的是消費專案的帳) | 同上 | HIT(同一件) |
| C2 | 預設只看 90 天 | grep `gov` 參數 | HIT:`--since` 預設 90 |
| C3 | 放行檔沒有列號 | 讀 `_lint_waivers_add` 寫入欄位 | HIT:key、rule、file、reason…,沒有 row |
| B2 | 同 C3 | 同上 | HIT(同一件) |
| RB3 | 舊處置沿用、複核步驟做不出來 | 讀 `_choice_disposition`、`_choice_kill_pick` | HIT:以(檔, 行指紋)為鍵,說明寫「型錄改了、挑到的壞法換了,行指紋沒變就照算」;殺掉、放行就算給 `--only` 也不重跑;放行沒有撤銷指令 |
| R3 | `--only` 超過 `--max-mutants` 會截 | 讀 `_choice_kill_trunc_warn` | HIT |
| R1 | demo 沒有可跑的測試 | 讀 demo 探針 `.lumos/config.json` | HIT:`run_cmd` 是 `true {method}` |
| C4 | 同 R1 | 同上 | HIT(同一件) |
| B1 | 同 R1 | 同上 | HIT(同一件) |
| I5 | 同步清單節名、括號對不上 | grep 規則包節點 `##`、README | HIT:沒有〈第一批不收〉節,是〈怎麼改〉;README 是全形括號 |
| I6 | 同步清單漏兩處 | grep `還沒開,開了再接回連結` | HIT:`CSharp選擇點回指_計劃` 三處 |
| I7 | 鏡頭原句要求引用 R 條號 | grep `finding 必須引用條號` | HIT |
| RB6 | 註解帶 CS-71 會卡住 when-gone | grep w44 差異 | HIT:規則檔註解「CS-69 到 CS-71」;`IsRowVersion` 只出現在 CS-71 規則的訊息與樣式 |
| A2 | 情境題放法跟 Kotlin 不同 | 讀 `dt_table`、`_DT_HEADER`、情境題閘讀哪份型錄 | HIT:Kotlin 八欄 D- 表在型錄、讀表只有 `dt_table` 一套;閘只讀 Kotlin 型錄 |
| B7 | CS-53 接收者是呼叫時刪掉整個請求 | 用 w44 的 CS-53 規則對自造樣本跑 ast-grep 0.51.2 | HIT:原規則 5 種形狀全中;加接收者限制後只中 `r.`、`x.Resp.` 兩種 |
| C6 | S6 預期「報 2 個」語意不清 | 讀計劃〈開工前硬門〉與〈預期值表〉 | HIT:表只寫「報 2 個」,沒說是兩條規則同時拿掉;席位逐道實測各 1 個,編排者沒重跑自檢 |
| RB1 | 單獨退情境題會讓 S12、S13 轉紅 | 讀計劃〈回退〉與條款 | HIT(文件內部矛盾,讀文即可確認) |
| RB2 | 只退收窄沒處理 S6、S2 | 同上 | HIT(同上) |

其餘條目(C5、C7、C8、C9、B3、B4、B5、B6、B8、I8–I12、R2、R4–R6、RB4、RB5、A1)都是讀計劃本文、或讀席位附的 file:line 就能確認的文件問題,編排者逐條讀過,全部成立,不另列命令。

### 判讀

- 觀察與判準分開:RB3 的觀察(舊殺掉被沿用)成立,但「殺掉沿用是漏洞」這個判準不成立——以(檔, 行指紋)沿用是前一份計劃定好的行為(它的 S24),殺掉表示那一行有測試守過。折法是寫明殺掉照沿用、只複核放行。
- I2、I3 在收貨時發現比席位說的更糟:材料不是「範圍 0 會漏存」,是已經不在了。編排者當場把還在的材料先存進卷證(範圍 0 提前做,見處置),已失的照實寫進計劃。
- A2 席位自標 ⚠:判定成立,處置是換方向(見先查世界)。
- 重複報的同一件:C1=I4(B4 也是同根);C3=B2;R1=C4=B1;C8=I11 一半。照各席各記一條,折法相同。

### 先查世界

收貨分組時,有四組在上一輪也出現過、而且這一輪那組有 major:情境題放法(上輪組三、四)、統計口徑(上輪組六)、回退(上輪組八)、重建來源(上輪組一、二)。這四組都要寫方向行。

- 組一(撤除與回頭條件的資料來源;C1、C2、C3、C9、B2–B5、R4–R6、I4):PRIOR-ART: Google 的 Tricorder 把各分析器的「沒用」回饋集中收回平台,維持在 10% 以下,超過就改或關;我們沒有集中收集,工具鏈 repo 的 `gov --stats` 只讀自己的帳 → 不採集中收集(要新建跨專案彙總,超出這份範圍),改成人到各消費專案用 `--since` 跑、人工加總寫進驗證筆記,沒資料就順延。來源 https://www.cs.umd.edu/class/spring2019/cmsc414/papers/tricorder-building-a-program-analysis-ecosystem.pdf 、https://cacm.acm.org/magazines/2018/4/226371-lessons-from-building-static-analysis-tools-at-google/pdf
  方向:要換 — 撤除門檻原本寫成「在這裡跑一個指令就有數」,但數據在各消費專案;改成明寫去哪讀、怎麼加總、沒資料怎麼辦(上面兩個來源都是集中收回饋的做法,我們沒有那層)。
- 組二(情境題放法;A2、I3、I7、I9):PRIOR-ART: SonarQube 把要人審的「安全熱點」跟一般規則放在同一份規則庫、用類型區分(而且正把熱點改歸成一般問題類型),不另開一套放法;本 repo Kotlin 也是型錄裡一張八欄〈情境決策表〉、讀表只有一套 → 採用:C# 型錄也建同表頭的〈情境決策表〉、列號 `D-`,觸發字寫「(無)」不出情境段、不接閘。來源 https://docs.sonarsource.com/sonarqube-server/user-guide/security-hotspots.md 、https://docs.sonarsource.com/sonarqube-server/quality-standards-administration/managing-rules/security-related-rules
  方向:要換 — 上輪為了「不像有接閘」改寫成 SKILL.md 條列,結果成了第二種放法;改成跟 Kotlin 同形、用檔頭與說明段寫明不接閘。
- 組三(證據與可重現;I1、I2、I10、I12、B6、A1):PRIOR-ART: 微軟 NuGet 文件建議 `nuget.config` 用 `<clear />` 擋掉機器或使用者特定的來源,本機來源路徑不存在時報 NU1301;git bundle 把整份歷史打成一個檔、可直接 clone → 採用:探針用 bundle 存(已做),還原時換 `nuget.config`,套件版本由 csproj 寫死。來源 https://learn.microsoft.com/nuget/reference/nuget-config-file 、https://learn.microsoft.com/en-us/nuget/reference/errors-and-warnings/nu1301 、https://git-scm.com/docs/git-bundle
  方向:對 — 把重建材料存進卷證是對的(上面兩個 NuGet 來源只是補還原那一步),問題是做太晚;已改成當場先存。
- 組四(回退;RB1–RB6、B8):PRIOR-ART: 本 repo 前一份計劃的 S24(處置以(檔, 行指紋)沿用、不看壞法)與 Kotlin「已撤列號、不重用」;改測試檔要簽章是本 repo 規矩 → 採用,回退每條寫明同一個提交要改的條款、測試、簽章與放行複核。外部做法:Martin Fowler 談功能開關的退場——拿掉開關要連設定與用到它的程式一起刪(https://martinfowler.com/bliki/FeatureFlag.html),Thoughtworks 補充拿掉時連帶清掉只為舊行為寫的測試(https://www.thoughtworks.com/insights/blog/managing-feature-toggles-teams);Google SRE 的 on-call 章說回退有必要但不一定夠,資料已經被影響時要另外處理(https://sre.google/workbook/on-call/)——對應這裡「撤列後舊放行要複核」。
  方向:對 — 逐條列回退步驟的形狀沒錯,缺的是每條連帶要改的條款與測試;補齊即可。
- 組五(成本量測;R1、R2、R3、C4、B1):上輪組七查過 Stryker.NET 的做法;這組本輪全 minor,不寫方向行。拆固定成本與每個壞法成本,用 w44 現成數字當先驗。
- 組六(規則與測試細節;B7、C5、C6、C7、C8、I8、I11):PRIOR-ART: ast-grep 的 `constraints` 可以限制後設變數的節點種類(官方設定參考 https://ast-grep.github.io/reference/yaml 的 constraints:規則先比對、再用 constraints 過濾後設變數,可用 kind 限節點種類),用來收窄 CS-53 的接收者;編排者實測過。其餘是文件自身的精確度問題,沒有外部做法可比。
- 組七(同步清單;I5、I6):純文件對位,沒有外部做法可比。

### 處置

- 範圍 0 提前做(工具內部取捨,編排者代決):收貨時發現材料正在流失,當場把還在的存進 `evidence/`(探針 bundle 9 個、`probes/INDEX.tsv`、w40/w44/w60 輸出、三份差異、w40 報告,共約 2.8MB),試還原兩包成功。
- 折入(43 條):C1–C9、B1–B8、I1–I12、R1–R6、RB1–RB6、A1–A2。折入規格:`r2-fold-spec.md`(同目錄)(七組)。
- 放行:無。
- 重現不到而沒折沒放行:無(refuted-set none)。
- finding-kind:全部 spec(被審文件缺陷)。

### 列給對方會談(不代裁的業務層與代決的工具內部取捨)

1. 情境題改放法(代決,方向換了):從 SKILL.md 條列改成 C# 型錄裡跟 Kotlin 同表頭的〈情境決策表〉`D-1` 到 `D-16`,不接閘;SKILL.md 鏡頭原句改成也接受引用 `D-` 列號。
2. 工作五草案已失(事實):16 種情境題目前只剩標題,內容在實作時照官方文件重寫、每列附網址;工作十四、二十一、二十四、二十九的原始輸出也已失,計劃裡那些數字降成「摘要」,承重結論改靠 w44 重跑。
3. 範圍 0 提前做(代決):證據已存進卷證,隨這輪的提交進本機分支。
4. 撤除條件改成人到各消費專案讀帳加總(代決):工具鏈這邊沒有跨專案彙總,要不要另案做一個,列給你裁。
5. `CS-53` 加接收者收窄(代決):接收者是呼叫或 `await` 的不收,避免刪整句連請求一起刪。
