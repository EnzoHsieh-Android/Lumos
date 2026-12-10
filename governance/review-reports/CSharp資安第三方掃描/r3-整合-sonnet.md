severity: major

我以三個月後接手的消費專案開發者立場,照技能檔實跑。osv-scanner 2.5.1、gitleaks 8.30.1、dotnet 9 都在本機。`-k csharp_idioms` 662 道全綠。下面每一條都是我實跑重現的撞牆步驟。圖譜鏡頭(計劃連結的七個節點)見最後。

## F1 gitleaks 正向對照:前一步失敗時,後面幾行會在使用者真的 repo 裡執行

- 位置:技能檔〈秘密掃描〉正向對照的圍欄,範圍 4 與 S11。
- 問題:圍欄第一行是 `git clone -q . ../leak-control && cd ../leak-control`,後面 `printf … > leak-control-sample.txt`、`git add … && git commit -qm control` 各自獨立成行,不受前面的 `&&` 保護。clone 失敗時,這幾行都在使用者原本的工作目錄執行。
- 重現一:上次對照被打斷,留下非空的 `../leak-control`。clone 回「destination path already exists and is not an empty directory」,假權杖檔被提交進真 repo。`gitleaks` 掃到真 repo,印 `leaks found: 1`,看起來像「對照中了、設定有效」。
- 重現二:不在 repo 根下指令。我從 `src/Api` 執行,clone 回「fatal: repository '.' does not exist」。`cd` 失敗,`src/Api/leak-control-sample.txt` 含 `ghp_…` 被提交成 `control`,`leaks found: 1`。
- 後果:真分支多一筆含假權杖的提交,可能被推上去,而對照反而「過關」,使用者沒有警訊。技能檔沒有寫「在 repo 根跑」,也沒有叫人看 clone 有沒有成功。
- 補充:新 clone 不帶本機 repo 設定。專案只在本機設 `user.name` 時,複本裡的 `git commit` 失敗,gitleaks 掃到的是原本的歷史,回 0。文件的讀法是「設定抓不到、算沒檢查」,方向偏安全,但原因會被誤判。
- file: `skills/csharp-idioms/SKILL.md:386-395`
severity: major
- blocking: 是。照字面做會在真 repo 提交假秘密,還會得到錯的「有效」結論。

## F2 套件稽核正向對照:臨時副本只含 HEAD,剛設好、還沒提交的設定不在裡面

- 位置:技能檔〈套件弱點稽核〉「設完用正向對照確認」第 1 步,範圍 1 與 S1。
- 問題:`git worktree add --detach ../audit-control` 只取出已提交的 HEAD,而這一步的情境是「設完」。我在 repo 加了未提交的 `Directory.Build.props`(`NuGetAuditMode=all`),副本裡沒有那支檔,只有 `.gitignore` 與 `App`。副本裡只加 Azure.Identity 1.10.4 還原,只印兩條 NU1902(點名 Azure.Identity),沒有 NU1901。補上設定檔 `--force` 還原才出現 `NU1901 … Microsoft.Identity.Client 4.56.0`。
- 後果:技能檔說「沒有這一行就是沒在作用,算沒看」,照排查清單去查。真實工作目錄跑 `-getProperty:NuGetAuditMode` 印 `all`,與「沒在作用」互相矛盾,使用者會被帶去錯的方向。
- 同類缺口:`.gitignore` 掉的 `nuget.config`(含私有來源憑證)也不會進副本,私有來源專案會在還原時直接 401。
- 同一步的另一缺口:第 3 步寫「只把 `--locked-mode` 拿掉」,只處理命令列旗標。專案用屬性 `<RestoreLockedMode>true</RestoreLockedMode>` 時,我實跑還原直接 `error NU1004`,不出任何 NU190x,排查清單也沒有列這一項。
- 必須的改法:第 1 步補「先提交,或把未提交的設定複製進副本」;第 3 步補屬性形式要加 `-p:RestoreLockedMode=false`。
- file: `skills/csharp-idioms/SKILL.md:207-213`
severity: major
- blocking: 是。對照是這一輪的核心機制,它的第一步在「剛設好」這個主要情境下就給出錯誤判讀。

## F3 T2 範本「每種資源各貼一份」會直接編譯失敗

- 位置:`test-templates.md` T2 使用前提第 4 條,S12。
- 問題:範本一個檔案同時定義 `ResourceOwnershipTests` 與 `TestAuthHandler`,放在同一個命名空間 `Api.Tests`。我把 T2 的程式區塊存成兩個檔放進同一個測試專案,建置得到 CS0101:「The namespace 'Api.Tests' already contains a definition for 'ResourceOwnershipTests'」,`TestAuthHandler` 同樣。
- 影響:說明沒有要求改類別名,也沒有叫人把假驗證處理器拆出去。證據裡的測試名(`Api.Tests.ResourceOwnershipTests::OWN01_…`)與破壞測試的 `--filter "FullyQualifiedName~ResourceOwnershipTests"` 都寫死這個類別名。第二種資源必須改名,三處要一起改,文件沒提。
- file: `skills/csharp-idioms/test-templates.md:179`(使用前提第 4 條)、`:205-212`、`:320`
severity: minor
- blocking: 否。編譯錯誤很明顯、改法直觀,但會讓第二種資源的登記名稱各處不一致。

## F4 B 計劃的回頭條件指向不存在的節點,`lumos drift scan` 已經在報問題

- 位置:計劃〈不做〉底下的 `REVISIT:[when-status:Projects/秘密掃描與套件弱點接進推送前_計劃=done][by:2027-01-15]`。
- 問題:B 還是「待開」,節點不存在。我跑 `python3.14 scripts/lumos drift scan`,「回頭條件、撤除條件與數量標記的問題」多了 `Projects/CSharp資安第三方掃描_計劃.md:147 … when-status 指的筆記 … 找不到(改名或刪了?)`。
- 影響:這是本次改動新增的一條固定噪音,B 開起來之前不會消失。原本改用 `when-status` 是為了避開 `when-file` 立刻成立,但換成另一種會被健檢點名的寫法。
- 其他三條 `when-file` 指向的 Issue 檔都沒被報,只有這條。
- file: `scripts/lumos:65158`(判定函式)
severity: minor
- blocking: 否。

## F5 CodeQL 一段缺〈實測過的專案形狀〉,與計劃自己宣稱的「每段」不符

- 位置:計劃〈不做〉第 6 條「技能檔每段掃描教學只列實測過的形狀」,與範圍收斂那段「每段掃描教學加〈實測過的專案形狀〉」。
- 問題:技能檔 `**實測過的專案形狀**` 只出現在三處(套件稽核、OSV-Scanner、gitleaks)。〈污點分析(CodeQL)〉整節(約 420–486 行)沒有。反而有「最小專案上兩種模式結果相同,真實專案上沒比過」這類未界定範圍的句子,也沒有「對照中了才算數」的說法。
- 影響:CodeQL 是三個掃描段裡唯一沒被收斂範圍的,後續專案(多目標框架、不可建置的專案)沒有指引。測試沒釘這一項。
- file: `skills/csharp-idioms/SKILL.md:265,352,418`
severity: minor
- blocking: 否。

## F6 登記工具清單:技能檔與手冊的欄位說法,與程式實際要的鍵不一致

- 位置:技能檔〈相依套件弱點掃描〉「工具清單怎麼填」、〈污點分析〉「登記怎麼填」,與 `10-資安護欄.md`〈四〉。
- 問題:程式要求每個工具必填 `name`、`category`、`version`、`install_source`、`verify`、`decision_ref`、`budget`、`allowed_targets`,選填 `coverage_proof`(`scripts/lumos:9245-9247`)。`category` 的值是內部 id:相依掃描 `dependency_scan`、靜態分析 `static_analysis`。
- 技能檔寫的是「類別填相依掃描」「靜態分析類」「覆蓋證明類型 `osv_packages`」,沒有鍵名,也沒有 `category` 的 id。手冊寫「名稱、類別、釘死的版本、安裝來源、預算、准打目標」,漏掉必填的 `verify` 與 `decision_ref`。
- 完整格式只在工具鏈自己的 `Projects/安全主張驗收閘_計劃.md`,不會隨技能檔安裝到消費專案。
- 影響:漏填的必填鍵,錯誤訊息會列出來。但 `coverage_proof` 是選填,漏掉不報格式錯,只在證據那層判 `coverage_unproven`,接手的人要自己猜是哪個鍵。
- file: `scripts/lumos:9245-9247,9270-9280`、`skills/lumos-project-notes/commands/10-資安護欄.md`〈四〉
severity: minor
- blocking: 否。

## F7 審查鏡頭新加三問的「不准標」與句首規定互相衝突

- 位置:技能檔〈審查鏡頭〉,範圍 5。
- 問題:同一節句首寫「finding 必須引用條號(如『違反 R1…』)…引用不出條號的風格意見不要標」,後面的個資三問沒有任何 R 編號。〈個資與外洩〉各小節沒有 R 編號,計劃自己在 r2 的架構席已承認「寫不出條號」。
- 影響:審查席照句首規則,對這三問找出的發現沒有條號可引,會被歸成「不要標」。
- 還有一層:資安席派工範本要求每條發現附「誰、從哪、送什麼、拿到什麼」四件,缺任一標「推論」且最多 minor、blocking 否。記錄檔印個資那一問(第三問)本質上沒有攻擊者入口,幾乎一定被降成 minor。計劃對照表把這條路標成「人審」,實際上它產出的發現不會擋推送。
- file: `skills/csharp-idioms/SKILL.md:911-919`、`skills/lumos-design-loop/templates.md:452-470`
severity: minor
- blocking: 否。

## F8 提交夾帶一條計劃沒提的總路線決策

- 位置:計劃〈回退〉、S8 清單。
- 問題:`git diff 1de82654f HEAD -- Projects/CSharp後端平移總路線_計劃.md` 有 7 行新增,是 frontmatter 的決策 `d1`(後端允許安全的第三方工具),不是計劃八篇 lint 清單的成員,〈回退〉也沒提。
- 影響:〈回退〉寫「等於反轉這個功能提交」,反轉會把那條決策一併拿掉。那條決策的範圍(整個後端,不只 C# 資安)與這份計劃不同。
- 說明:這是範圍外的夾帶,不是撞牆。
- file: `docs/lumos-toolchain-knowledge/Projects/CSharp後端平移總路線_計劃.md`(frontmatter `decisions`)
severity: minor
- blocking: 否。

## 已讀、無 finding 的部分

- OSV-Scanner 兩道指令:旗標存在。2 個專案、1 支空鎖檔時兩道都回 1,SARIF 規則是 `CVE-2024-21907`,JSON 帶 `--all-packages`。連不上漏洞庫時回 127、報告寫出且 0 筆結果,與技能檔一致。
- `dotnet new gitignore` 沒有忽略 `packages.lock.json`。
- 閘的代碼名稱:`vulndb_stale`、`human_review_missing`、`calibration_rule_missing`、`tool_version_mismatch`、`evidence_ref_removed`、`control_removed_unapproved`、`insufficient_required_evidence`、`fault_unrelated`、`receipt_source_changed`、`receipt_source_unmapped`、`coverage_unproven` 等,在 `scripts/lumos` 與 `scripts/test_quality.py` 都找得到。`_SECEV_VULNDB_DAYS = 14` 也對。
- `lumos test-quality capture/check` 的旗標(`--out`、`--source`、`--test-source`、`--context`、`--report`、`--target`、`--timeout`、`--language`、`--framework`)與 `--source`、`--target` 可重複,與技能檔寫法吻合。
- 型錄〈資安涵蓋〉:相依套件、秘密、資源層級授權、記錄檔個資四列,加 SQL 注入、路徑、轉址,與技能檔對得上。
- 主線 `CSharp資安靜態檢查_計劃` 的七句:新字都在檔裡,第 13、14 條、SecurityCodeScan 回頭條件的結案標記、附錄 E 都對。
- README.md 與 README.en.md 的 C# 例句已更新。CHANGELOG、ARCHITECTURE、AGENTS 沒有 C# 資安相關敘述,不用同步。
- 家節點 `Systems/csharp規則包`:`about_code` 含 `test-templates.md`,責任句列了所有新節與 T2。
- `-m` 對合併提交與淺層 clone 的說明沒有與其他段落矛盾。

## 風險類逐類回答

- 併發:無,單人依序操作;唯一新增的共享狀態是 F1 的 `../leak-control` 固定路徑,已列。
- 效能:`-m` 的成本已寫;沒有新的壞效能路徑。
- 資源釋放:F1 與 F2 是臨時副本沒清乾淨的路徑。F1 在失敗路徑不會還原;F2 的 `git worktree remove --force` 沒問題。
- 回滾:F8。
- 對外送出:套件稽核與 OSV 只送套件名與版本,與計劃一致。
- 守衛面:
  - 沒登記資安護欄的專案,這些段落只是事實佐證,閘不判,沒有誤導。
  - 登記了但沒核可工具的專案:CodeQL 一段明寫「清單裡沒有就不跑」,正確。
  - 新舊版工具混用:`osv_packages`、`sarif_invocation` 在主線閘早已存在,只有「工具比技能檔舊時先更新」那句提醒,沒有新的混用風險。

## 圖譜鏡頭(計劃連結的節點)

- `Systems/安全證據閘`、`Systems/資安威脅類別表`:不影響。計劃只改文件、不改閘的判定與威脅類別表,類別表「物件授權」的最低證據(行為、破壞、審查,無替代)已逐字核過。
- `Systems/csharp規則包`:不影響,說明與實際吻合(見上)。
- `Systems/每輪修補差異派工`:不影響行為。責任句寫的是「修補差異材料」,新加的資安席 C# 條款不在這個範圍,計劃已用 r2 整合 F11 附理由維持現狀。
- `Systems/linter精選目錄`:不影響。
- `Systems/pitfalls-code-loop`:不影響。資安席只在 high 分級派,計劃已照實寫。

最嚴重 severity:major,blocking 共 2 條(F1、F2)。
