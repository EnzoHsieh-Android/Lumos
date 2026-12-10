severity: major

我把整份 r2-snapshot.md 逐節讀完,並在臨時目錄套上第二輪補丁,實跑共用自檢和 ast-grep。補丁套得上,自檢印「15 條規則(接閘 1、覆核 0、停放 14)」、結束碼 0,與作者說的一致。臨時目錄已用字面路徑刪除。

**finding 清單(共 8 條):major 2 條、minor 6 條。**

### F1 〈範圍 5〉限制段與 `10-資安護欄.md` 現有的修法表直接打架
severity: major
blocking: 是。照字面實作,同一份手冊會同時叫人「不要簽」和「去簽」,人照修法表走就重開「假合格」這個洞。
引句:「不簽,閘會回 `missing:human_review_missing`、不判合格」

- 計劃只說「加一小段」,沒指定放在手冊哪裡,也沒改現有各表。
- file: `skills/lumos-project-notes/commands/10-資安護欄.md:159` 的 `missing:human_review_missing` 一列,修法寫「照〈五〉請使用者簽」。
- file: `skills/lumos-project-notes/commands/10-資安護欄.md:154` 的 `missing:no_evidence` 一列,修法寫「收那一種證據」。
- file: `skills/lumos-project-notes/commands/10-資安護欄.md:128` 的〈五〉表把 `calibration_representative` 列為「要人」。
- file: `scripts/lumos:7500` 與 `scripts/lumos:7504`:`input-injection`、`file-handling` 兩類的最低證據種類含 `static_analysis`。`authn-identity`、`authz-object` 不含(`scripts/lumos:7499`)。
- 撞牆步驟:
  1. C# 專案有 `input-injection` 護欄,照新段「先不登記」。
  2. `lumos security evidence` 回 `missing:no_evidence`。
  3. 修法表叫它去收證據。
  4. 它登記 Roslyn 報告,下一關變成 `human_review_missing`。
  5. 修法表叫使用者去簽,簽了就是情境 8 的假合格。
- 另外,「先不登記」沒講清楚是指不放證據項,還是不登記工具。威脅類別表「沒有靜態分析工具」的替代欄只在沒登記工具時生效,而且替代欄要人簽 `manual_check_scope`,新段完全沒提。
- S17 只釘新段自己的字,擋不住這個矛盾。

### F2 〈範圍 7 改法三〉宣稱補上「規則檔繞過自檢」,但 `.yaml` 副檔名這條路仍然開著,而且我實跑過了
severity: major
blocking: 是。計劃把「一條會擋人的規則可以繞過自檢全部守衛」當成加這道檢查的理由,照字面做完同一個洞還在。
引句:「補完後仍然看不到的:規則檔副檔名不是 `.yml`(例 `.yaml`)時自檢與三份設定檔載不載」

- file: `configs/ast-grep/kotlin-android/check.py:80` 規則檔用 `glob("*.yml")` 讀,`.yaml` 完全看不到。
- 作者只在附錄 E 寫「沒實跑」,我跑了:
  - 在套補丁的複本 `rules/`(接閘級)放 `cs-zz-yaml.yaml`,`severity: error`,`regex: ZZZNEVERMATCHES`,不命中任何樣本。
  - 共用自檢仍印通過、15 條規則。
  - `ast-grep scan --config sgconfig.yml` 照樣載入,對含 ZZZNEVERMATCHES 的檔印出 `error[cs-zz-yaml]`。
- 所以 ast-grep 0.51.2 會載 `.yaml`。改法三的原型也是 `glob("*.yml")`,同樣看不到。
- 解法很小:讓自檢多列「目錄裡有非 `.yml` 的 yaml 檔」一筆問題,或把 glob 放寬。
- 附錄 E 該改寫成已實跑的結論,S23 補一種情況。

### F3 〈不做〉1、2 的兩份獨立計劃沒有著落
severity: minor
blocking: 否。回頭條件有日期,但沒有東西保證計劃會被開出來。
引句:「查兩份獨立計劃(新增告警閘比規則生效集、資安證據閘核對規則生效)開了沒、做到哪」

- `docs/lumos-toolchain-knowledge/Projects/` 下沒有這兩份的節點(只有本計劃)。`related:` 也沒列。
- 素材只放在 `governance/review-reports/.../evidence/l4sec/`(卷證區,不是圖譜)。計劃自己稱「同一批改動關規則就不擋」是「機制 1 的最大缺口」。
- 只靠 2027-01-15 一條純日期的 REVISIT,到時沒人開就只是順延。
- 補法:先開兩個 `status: todo` 的 `Projects/*_計劃` 節點,把素材路徑寫進去,REVISIT 改指節點。

### F4 附錄 G「升級要同步改哪些地方」漏了一句現成的技能文件字
severity: minor
blocking: 否。升級時技能文件會寫出「接閘級只有一條」的過期說法,沒有測試會紅。
引句:「〈回合結束檢查〉講停放級條數的那一句」

- 清單列了「全部停放」字樣和停放條數那一句。
- file: `skills/csharp-idioms/SKILL.md:134` 還有一句「接閘級目前只有 `cs-empty-catch`(型錄代號 SGC-1)」。
- 照清單把 SGC-7 升到接閘級後,這句沒人提醒要改,也沒測試釘。
- 同一份清單也沒提 `Projects/CSharp後端平移總路線_計劃` 第 4 層那一列(file: `docs/lumos-toolchain-knowledge/Projects/CSharp後端平移總路線_計劃.md:60`)的進度。

### F5 〈範圍 6〉圖譜寫回漏了範圍 8、9
severity: minor
blocking: 否。專案規則要求「改了會影響行為或驗證的 code 當次寫回圖譜」。
引句:「兩行 PITFALL——`--alert-pack` 下 `--catalog`」

- 範圍 6 只替範圍 7 寫了 `Systems/kotlin規則包` 的 PITFALL。
- 範圍 8 的「範本 `--format` 改成 json 整回合靜默變成沒檢查到」有實跑證據,是最典型的 PITFALL,卻沒有任何節點接。
- `Systems/回合結束寫法檢查` 已存在,只是計劃沒列它。
- 範圍 9 的「負向斷言是黑名單」也沒有 WHY。
- 落地時 pre-commit 會要求補,計劃應先寫明落點。

### F6 〈資安涵蓋〉總表沒有撤除條件,RETIRE-IF 的機制編號和摘要錯位
severity: minor
blocking: 否。專案規則是每個機制都要寫「看到什麼就撤」。
引句:「RETIRE-IF:(機制 4,資安證據閘的限制段)獨立計劃讓閘自己核對規則有沒有生效」

- 摘要的機制 4 是「資安涵蓋總表」,並說「資安證據閘只寫限制」;〈撤除清單〉的機制 4 也含總表。
- RETIRE-IF 的機制 4 只剩證據閘限制段。
- 第二輪把總表從獨立檔併進型錄時,沒給這個新增的最大一塊文件補撤除條件。

### F7 S16 要釘的片語與附錄 C 初稿字面不同
severity: minor
blocking: 否。實作者會在測試紅時才發現,但兩邊要擇一統一。
引句:「資安證據閘分不出規則有沒有載入」

- S16 釘「資安證據閘分不出規則有沒有載入」。
- 附錄 C 初稿(明說落地時直接寫進型錄)寫「資安證據閘看不到規則有沒有載入、分析器套件版本」。
- 照附錄 C 抄,S16 會紅。

### F8 落地步驟漏兩件事:`anchor approve`、上線前查消費專案
severity: minor
blocking: 否。兩件都只出現在回退或事後的 REVISIT,不在實作步驟。

- `anchor approve`:
  引句:「改到 `scripts/test_lumos.py`,撤除也要 `anchor approve`」
  - file: `governance/anchor-baseline.json` 有 `test_lumos.py` 的錨。
  - 範圍 2、7、8、9 都要改這支檔,但只有〈撤除〉提到要簽,實作步驟沒寫。
  - 簽章要使用者在對話裡回「簽」,應預先列成交棒事項。
- 上線前查消費專案:
  引句:「所以上線前與退版後各查一次」
  - 消費專案的 `lint.json` 直接指向工具鏈工作樹路徑(技能文件範本 `$HOME/harness/lumos-toolchain/...`),合進主線後立刻生效。
  - 若某專案違規宣告了 `sgconfig-unwired.yml`,規則進來那一刻就會多擋 11 條裡命中的那幾條。
  - 「上線前查」只寫在〈回退〉。驗收條款和 2027-01-31 的 REVISIT 都在合併之後。
- 附帶:範圍 6 的 RULE 只寫了 `[依據:審計]`、`[since:]`、`[retire:]`,沒寫 `[confirmed:]`。
  引句:「`[依據:審計]`、`[since:]` 寫落地日」
  - 照專案規則,沒有 `[confirmed:]` 的 RULE 只是線索、沒有挑戰程式碼的效力,與計劃把它當升級門檻的用意不符。

### 實務隱患鏡頭
- 併發:無。計劃不新增寫入點,規則和文件都是靜態檔。
- 效能:無新問題。作者量過 70002 行產生碼會被「檔太大」擋,範圍 2 補了文件。
- 資源釋放:無。
- 回滾:〈回退〉第二輪重寫後可執行,我沒找到新缺口。
- 守衛面(新舊版混用):
  - 已接地基四條的專案只宣告 `sgconfig.yml`,新規則進來後什麼都不會看到(接閘和覆核設定掃 11 條壞例好例都是 0 命中),行為不變。
  - 唯一變化的是違規宣告停放設定的專案,見 F8。
  - 範圍 7 的「讀不到 id 也算問題」會讓原本靜默通過的壞規則檔變紅,這是刻意的,但要先解決 F2 的 `.yaml` 缺口才算完整。

### 與 Kotlin 規則包不同之處
- 升級線 10 處對 20 處:已在〈舊否決比對〉交代理由並標待複核。
- 逐項改壞證據晚補:已寫成升級條件。
- 型錄的統計核對:Kotlin 有,C# 資安涵蓋沒有,只靠 S15。這點計劃沒說理由,但不算 finding。

### 已讀,無 finding 的節
- 摘要、白話、為什麼、PRIOR-ART。
- 實測一到九。
- 範圍 1、3、4、6。範圍 6 的 RULE 缺 `[confirmed:]` 已併入 F8。
- 範圍 2:11 條規則的數字(28 處、8 處、47 處、13 支與 18 支)與 `hits-r1fold.txt` 逐項相符,我也用補丁複現了結果。
- 不做 3 到 17、驗收條款 S1 到 S15、S18 到 S24。
- 預期值表。
- 回退。
- 已裁定、要人裁。
- 附錄 A、B、B2、D、F、G。附錄 G 的缺漏已列在 F4。
- 審計修正紀錄。

### 圖譜鏡頭(計劃牽連的節點)
- `Systems/bound-tests-gate`:不影響。計劃新增的 `[test:]` 綁定在實作時都會有對應測試,沒有懸空。
- `Systems/slim-install-安裝器`、`Systems/slim-uninstall-一行卸載`:不影響。計劃不碰 CLAUDE.md 注入或安裝。
- `Systems/design-loop`:不影響。S1 到 S24 每條都帶 `[test:]` 或 `[manual:]`,符合處置閘第五步。
- `Systems/lumos-cli-lifecycle`:不影響。計劃不動 re-inject。
- `Systems/kotlin規則包`、`Systems/csharp規則包`:不破壞現有合約。範圍 7 預設關,Kotlin 整套入口的輸出逐位元組相同,不過 F2、F5 要回頭補。
- `Systems/資安威脅類別表`:不影響。計劃沒補列 C#,F1 提到最低證據種類與「先不登記」的銜接。

### 總結
最嚴重 severity 是 major,共 2 條(F1、F2);blocking 共 2 條(F1、F2),其餘 6 條都是 minor、blocking 否。

引句已逐條核對,都在 `/Users/enzo/harness/lumos-csharp-l4-sec/governance/review-reports/CSharp資安靜態檢查/r2-snapshot.md` 中恰好出現一次。
