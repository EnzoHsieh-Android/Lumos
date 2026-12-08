severity: major

整合席(三個月後接手的開發者視角)第 2 輪審查。做法是自建小專案,照技能檔的指令實跑 dotnet 9.0.117、gitleaks 8.30.1 和 osv-scanner 2.5.1。CodeQL 沒有重跑,資安證據閘也沒有餵,這兩項讀實跑紀錄。另外跑了 `-k csharp_idioms`,結果是 522 passed、0 failed,跟計劃寫的一致。repo 沒有被我改動,我的臨時目錄已刪。

## 逐節結論

- 範圍 1〈套件弱點稽核〉:`NuGetAuditMode`、`-getProperty`、`WarningsNotAsErrors` 排除、設定檔往上找到第一份就停,都對得上實跑。缺口在下面 F3 與 F4。
- 範圍 2〈相依掃描〉:
  - `osv-scanner scan source --all-packages -L …` 的語法在 2.5.1 存在。
  - 鎖檔裡一個套件都沒有時,結束碼是 128 且不產報告,跟文件一致。
  - 專案的鎖檔有空的,只要還有別的鎖檔有套件,掃描照常。
  - 缺口是 F10。
- 範圍 3〈CodeQL〉:已讀,指令形狀與實跑紀錄一致,沒新增 finding。〈要人裁〉第 10 項(手冊說不要列工具進清單、技能檔卻要列)已知,不重報。
- 範圍 4〈秘密掃描〉:有兩個 major,見 F1、F2。F5 也在這一節。
- 範圍 5〈個資與外洩〉:對照表和壞例好例沒問題。審查鏡頭的缺口見 F7。
- 範圍 6〈T2〉與破壞測試證據:`lumos test-quality capture|check` 的旗標在 `--help` 都存在。已讀,沒新 finding。
- 範圍 7 與主線計劃七句:新字已落在主線。沒新增 finding。
- 範圍 8〈型錄與家節點〉:四列跟技能檔一致,但 `csharp規則包` 的 PITFALL 沿用了 F1 的錯誤修法。型錄缺 CodeQL,見 F9。
- 範圍 9〈派工範本〉:`templates.md` §7.8 那一行存在。

## Findings

### F1 秘密掃描「筆數要等於 `git rev-list --count`」對有合併提交的 repo 必然誤判

- 位置:SKILL.md〈秘密掃描〉的「跑完核對筆數」;計劃範圍 4 和 S11 把它列為條款;`csharp規則包` PITFALL 的修法行同樣寫「筆數對 git 數的提交數」。
- 問題:gitleaks 的 `commits scanned` 不算合併提交和空提交,`rev-list --count` 兩者都算。照文件「筆數對不上就是沒掃完」,幾乎每個用合併提交的專案都會誤判成「沒檢查」。久了接手的人會學會忽略這條核對,而它是用來防「掃 0 筆」的。
- 實測:臨時 repo 有 5 個提交(c1、c2、c3、一個合併提交、一個空提交)。`git rev-list --count --all` 是 5,gitleaks 報「3 commits scanned」。範圍 `HEAD~3..HEAD` 時 `rev-list --count` 是 4,gitleaks 報「2 commits scanned」。排除合併後 `rev-list --no-merges --count` 是 3,仍和 gitleaks 的 2 不同,因為空提交也沒算。
- 備註:淺層 clone 與線性歷史的實測(1 對 1)不受影響。
- 引句:「輸出的 `commits scanned` 要等於 `git rev-list --count <同一個範圍>`(不帶範圍的那一道對 `git rev-list --count --all`)。掃了 0 筆是**沒掃**,不是乾淨;筆數對不上是沒掃完。」
- file: `skills/csharp-idioms/SKILL.md:320`
severity: major
- blocking: 是。照字面做,核對步驟在常見 repo 上永遠亮紅,而且技能檔和家節點都把這條當正確修法。

### F2 建議的自訂規則會在一般 C# 程式碼上大量誤報,而技能檔說命中要當外洩處理

- 位置:SKILL.md〈抓不到什麼〉裡的 TOML,正則是 `(?i)\b(?:password|pwd)\s*=\s*([^;"'\s]{6,})`。
- 問題:
  - 文件只預告「示意值 `changeme123` 也會中」,沒提到普通的指派式也中。
  - 實測 `.cs` 裡的 `var password = request.Password;`、`string pwd = hasher.Hash(request.Raw);`、`password = Normalize(password);` 三行都命中。
  - 結果是 `leaks found: 3`,結束碼 7。
  - 同一份技能檔緊接著寫「命中了怎麼辦:先當成已經外洩——撤銷並換掉那把鑰匙」。照做的話,每個有登入程式的專案第一次掃就要演練一次換鑰匙,或逐筆加指紋放行。
  - 作者的實測只有正樣本(漏掉的三個連線字串抓到了),沒有負樣本。
- 引句:「下面這條實測把上面漏掉的三個都抓到;`changeme123` 這種示意值也會中,用指紋放行。」
- file: `skills/csharp-idioms/SKILL.md:334`
severity: major
- blocking: 是。照字面採用的專案會被誤報淹沒或被迫換鑰匙,規則要收窄(例如只在引號字串裡比對 `Password=`)。

### F3 「先查專案有沒有開 TreatWarningsAsErrors」的自查抓不到只在 Release 開的寫法

- 位置:SKILL.md〈套件弱點稽核〉的警告當錯誤那一條;計劃 S18、PITFALL「專案開了警告當錯誤時…」。
- 問題:
  - 很多專案只在 Release 開 `<TreatWarningsAsErrors Condition="'$(Configuration)'=='Release'">true</…>`。
  - 自查指令 `dotnet msbuild -getProperty:TreatWarningsAsErrors` 預設吃 Debug,印 `false`。
  - 文件說「印 `true` 就是有」,於是讀者判定沒開,不加排除。
  - 專案照配方開全部模式後,`dotnet restore` 只是一條警告,結束碼 0,`dotnet build -c Release`(CI 常用)卻以 `error NU1903: Warning As Error` 失敗。
- 實測:專案引用 `Microsoft.EntityFrameworkCore 6.0.0`,設定檔開 `all`。自查印 `false`,`dotnet restore` 出 `warning NU1903`,`dotnet build -c Release` 出 `error NU1903`。在 `Directory.Build.props` 加四個代號排除後,Release 建置回到警告、`Build succeeded`。所以修法本身有效,漏的是偵測步驟。
- 引句:「先查專案有沒有開:`dotnet msbuild -getProperty:TreatWarningsAsErrors` 印 `true` 就是有。」
- file: `skills/csharp-idioms/SKILL.md:213`
severity: major
- blocking: 是。r1 為這條補的偵測遺漏一種常見形狀,依賴它的專案在 CI 的 Release 建置撞牆。

### F4 〈資安分析器配方〉第 190 行的 TWAE 建議被同一份文件新增的證據推翻

- 位置:SKILL.md 第 190 行「專案有 `TreatWarningsAsErrors` 時,新開的規則先設成警告級(這一項沒實測)」,對照第 213 行的新段落。
- 問題:修補新寫的第 213 行說警告在 TWAE 下會變成錯誤,第 190 行卻仍教「設成警告級」當緩解,兩段互相矛盾。
- 實測:`TreatWarningsAsErrors=true`、`AnalysisModeSecurity=All`、`.editorconfig` 設 `dotnet_diagnostic.CA5350.severity = warning`,`dotnet build` 輸出 `error CA5350`,警告級一樣失敗。
- 引句:「專案有 `TreatWarningsAsErrors` 時,新開的規則先設成警告級(這一項沒實測)。」
- file: `skills/csharp-idioms/SKILL.md:190`;主線 `CSharp資安靜態檢查_計劃.md` 第 616 行同句。
severity: major
- blocking: 是。有 TWAE 的專案照第 190 行做,建置會紅,而計劃附錄第 5 句只做了交叉引用,沒更正這句。

### F5 〈秘密掃描〉沒警告「不要把 gitleaks 列進工具清單」,另外兩個工具都有警告

- 位置:SKILL.md〈秘密掃描〉;計劃〈照實講的限制〉第 4 條與〈實務隱患〉守衛面第(二)項;`csharp規則包` 那條 PITFALL 只寫了 OSV-Scanner 和 CodeQL。
- 問題:
  - README 第 246 行把「工具要用前由使用者核可」說成登記進工具清單。
  - 工具清單裡一旦有 `secret_scan` 類工具,`secrets-mgmt` 護欄的替代路徑就關掉。證據在 `_secev_min_kinds`:`have` 是清單裡的類別集合,清單沒有該類別才換成人工替代。
  - 這時最低證據變回秘密掃描,但技能檔自己寫 gitleaks 報告登記不成,簽例外也蓋不掉。這條護欄只剩把覆蓋證明偷填成別種才過。
  - 〈秘密掃描〉整節沒有這句警告,而 OSV 與 CodeQL 兩節都有。
- 引句:「所以威脅類別「秘密管理」這一格,C# 專案照舊走類別表的人工審查替代路」
- file: `scripts/lumos:10646`(`_secev_min_kinds`);`docs/lumos-toolchain-knowledge/Systems/資安威脅類別表.md:50`
severity: major
- blocking: 是。「走人工替代路」的前提是不列 gitleaks,文件沒說,AI 照 README 核可流程做就會踩到。

### F6 B 計劃的回頭條件用錯鍵,在 B 立案那一次就會觸發

- 位置:計劃的 `REVISIT:[when-file:…/秘密掃描與套件弱點接進推送前_計劃.md][by:2027-01-15]`,寫的是「B 落地那一次」。
- 問題:`when-file` 判的是「檔在不在樹上」。B 的計劃筆記一建立,第一次推送就觸發、預設擋下,此時 B 還沒實作。`commands/03-寫回圖譜.md` 第 109 行寫明,講一份計劃要用 `when-status:Projects/名稱=done`。兩篇 Issue 的 REVISIT 用 when-file 沒問題,因為事件就是「立案」。
- 引句:「REVISIT:[when-file:docs/lumos-toolchain-knowledge/Projects/秘密掃描與套件弱點接進推送前_計劃.md][by:2027-01-15] B 落地那一次」
- file: `skills/lumos-project-notes/commands/03-寫回圖譜.md:109`
severity: minor
- blocking: 否。不改的話,B 立案時會在實作前被逼著改技能檔,可以事後修。

### F7 審查鏡頭的兩問沒有涵蓋「請求多收欄位」,而且資安席只在 tier=high 才派

- 位置:SKILL.md〈審查鏡頭〉;計劃〈個資外洩怎麼對應〉第 2 列;`templates.md` §7.8。
- 問題:
  - 對照表說「請求多收了欄位」靠人審,經資安席派工範本那一行送到審查席。
  - 〈審查鏡頭〉的兩問卻只問回應欄位和記錄呼叫,觸發語也只寫「碰到回應欄位或記錄呼叫時」。請求端(直接綁實體)的審查問法不存在。
  - 資安席只在 tier=high 才派(SKILL 第 51 行)。`_pitfall_tier` 對沒命中風險型樣、沒新告警的 C# 改動回 standard。
  - 新增回應 DTO、記錄呼叫這類個資改動,通常不會到 high。
  - REVISIT 2027-03-08 用「資安席報告有沒有引用」當指標,零引用不能區分是條款沒用還是根本沒派。
- 引句:「碰到回應欄位或記錄呼叫時多問兩句(〈個資與外洩〉):」
- file: `skills/csharp-idioms/SKILL.md:842`;`scripts/lumos:70886`(`_pitfall_tier`)
severity: minor
- blocking: 否。範圍 9 的目標是送到席,送不到只是覆蓋面限制,計劃已承認「送不送得到仍靠編排者」。

### F8 文件同步清單漏了 README 兩處與技能檔的描述欄

- 位置:計劃〈REVISIT〉的同步待辦只列 `Systems/linter精選目錄`。
- 問題:
  - `README.md` 第 243 行和 `README.en.md` 第 243 行把 gitleaks 列為可登記的 SARIF 證據例子,技能檔現在明寫「登記不成」。
  - `csharp-idioms` 的 frontmatter `description` 沒提資安掃描、個資。技能靠這行描述被挑選,新加的五節在描述裡不存在,做「套件稽核」或「個資」任務的人不會因描述而載入。
- 引句:「SARIF 掃描結果（例如 Semgrep、gitleaks、OSV-Scanner、ZAP）」
- file: `README.md:243`;`skills/csharp-idioms/SKILL.md:3`
severity: minor
- blocking: 否。文件精度,不影響閘。

### F9 型錄〈資安涵蓋〉完全沒提 CodeQL

- 位置:`checks-catalog.md` 第 194 行〈轉址〉列;型錄裡沒有 SQL 注入、路徑注入的列。
- 問題:技能檔說 CodeQL 實測抓得到 SQL 注入、路徑、轉址,型錄「誰抓」欄卻只寫自寫規則 SGC-18 和 CA3007「可能,沒實跑」。整份型錄 CodeQL 的出現次數是 0。
- 引句:「轉址的目的地不是字面字串(開放式轉址) | 自寫規則 SGC-18(`cs-auth-open-redirect-nonliteral`);分析器 CA3007:可能,沒實跑」
- file: `skills/csharp-idioms/checks-catalog.md:194`
severity: minor
- blocking: 否。計劃只承諾補四列,但型錄的用途是回答「誰抓」,這裡是缺口。

### F10 「鎖檔支數要等於有引用套件的專案數」跟實際不符

- 位置:SKILL.md〈相依掃描〉的多專案段。
- 問題:開了 `RestorePackagesWithLockFile` 後,連沒有任何套件、只有專案參考的 Domain 專案也會產生鎖檔,內容是 `"net9.0": {}`。實測 `git ls-files '*packages.lock.json'` 列出 2 支,有套件的專案只有 1 個,照字面核對會判成不符。把空鎖檔也給 `-L` 是無害的(那支報 0 個套件,其餘照掃)。應該改成「等於開了鎖檔的專案數」。
- 引句:「用 `git ls-files '*packages.lock.json'` 列舉,支數要等於有引用套件的專案數。」
- file: `skills/csharp-idioms/SKILL.md:275`
severity: minor
- blocking: 否。文件精度,讀者多半能自己判斷。

### F11 `Systems/每輪修補差異派工` 的職責文字沒涵蓋新加的資安席 WHY

- 位置:`Systems/每輪修補差異派工.md`。
- 問題:`responsibility` 寫「管理代碼審修訂輪的修補差異材料與副作用提問」,新加的 WHY 是資安席派工範本那一行,職責裡找不到。日後查「資安席派工詞歸誰管」的人搜不到這篇。`templates.md` 有四篇節點管它,另一篇 `pitfalls-code-loop` 的 KEY 才講資安席。
- 引句:「WHY:代碼審資安席派工範本(§7.8)「這個技術棧慣例 skill 裡的資安條款」那一行加 C#」
- file: `docs/lumos-toolchain-knowledge/Systems/每輪修補差異派工.md`(`responsibility` 與 `summary`)
severity: minor
- blocking: 否。

## 實務隱患(守衛面)

這份計劃命中的風險類是「外部報告被當成保證」和「文件跟實作版本不同步」。

- **沒登記資安護欄的專案**:閘整個不判(手冊明寫)。這份文件教的掃描和登記都是自願的,掃了沒人驗,所以掃描沒綁推送閘。文件已寫沒掃算沒掃。這點沒發現新問題。
- **登記了但沒核可工具的專案**:類別表走人工替代,文件講到了。F5 是 gitleaks 這一個特例沒講。
- **新舊版工具混用**:⚠ 沒驗到。技能檔沒有寫「消費專案的 vendored `scripts/lumos` 要多新」。技能檔(新)教的 `coverage_proof: osv_packages`、14 天、九個斷言,是由漂移測試守在工具鏈這一側。消費專案若留舊 lumos,技能檔和閘可能不同步,目前沒有任何提示(lint-project 那段有「先更新工具再加宣告」,資安這幾節沒有)。拿不到舊版工具重現,不列為 finding。
- **併發與資源釋放**:CodeQL 約 5 GB 記憶體、OSV 掃描連外,文件已寫;沒發現新隱患。
- **回滾**:只涉及文件、範本、測試,可整筆反轉。已讀,無 finding。

## 總結

最嚴重 severity 是 major,blocking 共 5 條(F1、F2、F3、F4、F5),minor 共 6 條(F6 到 F11)。
