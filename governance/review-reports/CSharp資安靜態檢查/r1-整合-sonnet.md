severity: major

我把規則包補丁套到主線 3dd7780b0 的臨時複本上實跑過。共用自檢結果是 rc 0、「15 條規則(接閘 1、覆核 0、停放 14)」。三級設定掃樣本,接閘 3 處、覆核 0 處、停放 44 處,跟計劃一致。`-k t_csharp` 的測試紅了 5 支(7 條斷言),正好是範圍 2 列的那 5 支,沒有多也沒有少。複本與我自己留下的暫存都已刪除。

## Findings

### F1 範圍 5 叫人寫進『證據的 limitations』,但證據項沒有這個欄位
severity: major
blocking: 是。照字面寫進文件,會讓讀的人造出整塊讀不了的證據圍欄。
引句:「真的要登記,在該項證據的 limitations 寫明」
- 計劃出處:範圍 5 與 S17。
- file: `scripts/lumos:9062` 的 `_SECEV_ITEM_KEYS` 列了證據項允許的全部鍵,裡面沒有 `limitations`。
- file: `scripts/lumos:9197` 規定證據項有未列出的鍵就回『有未列出的鍵』,整塊圍欄判讀不出來。
- file: `scripts/lumos:10819` 的 `_secev_item_limits` 只負責輸出端產生限制文字,不是登記端的輸入。
- 撞牆步驟:接手的人照新增的 C# 段落,在 `lumos-evidence-v1` 圍欄的證據項加 `limitations`,圍欄整塊失效,卻以為是閘壞了。
- 現有的人審判斷 `calibration_representative`(校準樣本有代表性)已經是『要人』。新段落要寫的是『這類報告不要簽 `calibration_representative`』,而不是一個不存在的欄位。
- 另有一個範圍問題:計劃自己說這個洞不限 C#。證據 `l4sec/假合格影響面_獨立計劃素材.md` 的 G1 用別的工具名重現了同樣的假合格,判定函式沒有任何依技術棧分支的程式。
- 但 `10-資安護欄.md` 是跨語言文件,新增的段落只寫『C# 的 Roslyn 報告』。登記 semgrep 或 trivy 報告的人,看不到任何警告。

### F2 2026-12-08 裁定第 1 項(採乙)的升級條件沒落在任何會被重讀的地方
severity: major
blocking: 是。三個月後照 REVISIT 去升級的人,會漏掉一條已裁定的條件。
引句:「第 1 項採乙:停放級這一版不附逐項拿掉規則條件的改壞證據」
- 裁定寫在〈要人裁〉:任何一條要離開停放級之前,先補齊『逐項拿掉規則條件的改壞證據』,跟『10 處、一成』並列。
- 範圍 6 只寫 WHY(11 條全停放)與 SGC-13 的 PITFALL。
- 範圍 6 明說『升降級的 RULE 是地基寫的,本計劃不另寫第二條』。
- REVISIT 2027-03-05 只寫『判到 10 處以上、誤報一成以下的才升』。
- 計劃做完後〈要人裁〉不會被人重讀。依 REVISIT 去升級的人,會在沒有改壞證據的情況下升級,違反 Kotlin 包 WHY『自寫規則的逐例測試要附改壞列舉證據』。
- 同一處還缺升級的機械步驟。S1(`t_csharp_rulepack_security_not_wired`)與 S5(`t_csharp_rulepack_security_levels`)硬釘『接閘設定掃 0 命中』『`rules/` 沒有任何 `cs-auth-`』。
- REVISIT 2027-03-05 的目標就是升級,所以第一條升級必然讓 S1、S5 轉紅。計劃只寫了撤除步驟,沒有寫升級要改哪些地方。
- 建議:把改壞證據條件併進 REVISIT 2027-03-05 那行文字,並在範圍 6 補一行升級要同步改的清單(`_CSPACK_LEVELS`、S1、S5、型錄級別欄)。

### F3 S22 的『保留代號』跟 S5 的保留集合不一致,會在第 5 層落地時誤紅
severity: minor
blocking: 否。第 5 層的人會看到紅燈並改測試,不會做出壞系統。
引句:「節首段列為保留的代號出現在表列時,測試 應 紅」
- S5 的保留集合是 SGC-9、16、19 到 25,不含 SGC-4。S22 說『節首段列為保留的代號出現在表列時紅』。
- file: `skills/csharp-idioms/checks-catalog.md:150` 的節首段同時列了『SGC-4 保留給第 5 層計劃』與補丁加的『SGC-9、SGC-16、SGC-19 到 SGC-25』。
- 按 S22 字面,第 5 層加上 SGC-4 那一列,`t_csharp_alert_catalog_intro_pinned` 就紅。S22 還釘死了『SGC-4 保留…』那一整句。
- 計劃的〈實務隱患〉說第 5 層『互不相干』,只提到分級期望要重對,沒提這支測試。
- 另外『SGC-19 到 SGC-25』是區間寫法,規格沒說測試怎麼展開成代號。

### F4 RETIRE-IF『到 2027-06-05 重量後仍沒有一條達升級線 → 其餘刪除』沒有 REVISIT 承接
severity: minor
blocking: 否。
引句:「到 2027-06-05 重量後 11 條裡仍沒有任何一條達升級線 → 只留清單型那一條,其餘刪除」
- REVISIT 2027-03-05 負責重量,REVISIT 2027-06-05 只寫『`rules/` 底下有 `cs-auth-` 就補涵蓋證明讀法』。
- 零條達標時,沒有任何一行寫『刪除』這個動作。純散文的撤除條件沒人會回頭。

### F5 〈沒檢查的〉漏了『行為測試範本沒貼進專案,或沒有人跑它』
severity: minor
blocking: 否。
引句:「每列:錯法、誰抓(分析器代號/自寫規則的代號與 id/行為測試/沒人抓)、級別、出處、實測狀態」
- 地基計劃第 195 行把『拿掉 `.RequireAuthorization()`』與 SGC-15 的天生誤報,都交給本計劃的 SEC01 擋。
- SEC01 只是貼進消費專案的文件範本。`lumos` 沒有任何東西檢查它在不在、有沒有被推送閘跑。
- 附錄 C 與 S16 沒有這一項,總表『誰抓』欄寫『行為測試』會給人『已有人在抓』的錯覺。

### F6 [manual] 驗收與 PITFALL 的 `[repro:]` 依賴沒保存的小專案
severity: minor
blocking: 否。
引句:「[manual:在暫存區照工作二十七 secrepo 重建,跑 feat-no-new、feat-new-alarm 兩條分支,結果記進 Verification 筆記]」
- S9 到 S14 要求『照 secrepo、authtpl 重建』。證據目錄只留了測試原始碼 `w27/EndpointAuthConventionTests.cs.txt` 與輸出。
- 證據目錄沒有 authtpl 各變體(V1、V2、V3、V4A、V4B、NOEP、FALLBACK、`-p:Violation`)的應用程式碼,也沒有 secrepo 的 10 條分支。
- 範圍 6 要在 `Systems/安全證據閘` 寫的 PITFALL,用 `[repro:]` 指向素材檔,而素材檔指的 `repro_semgrep_shape.py` 沒進證據目錄。
- 收工時的人得從 `W27-report.md` 一句話描述重建小專案。

## 逐項回答

**兩支檔並存還是併成一支:判並存(不併)。**
- 理由一:總表有一大半列不是規則包的東西,例如分析器、行為測試範本全文、〈沒檢查的〉。型錄檔是 `check.py` 與選擇點機制用『節』切開讀的檔,節首段還特別強調代號前綴不要混。
- 理由二:Kotlin 有先例。`skills/kotlin-idioms/test-templates.md` 就是型錄旁邊的獨立檔,放範本全文,型錄靠欄位指過去。
- 理由三:併進去省不掉 S15。總表對代號的測試不管併不併都要寫,`check.py` 只認〈告警型錄〉一節。
- 計劃的〈依據來源〉引用 `Systems/kotlin規則包` 的 WHY『不選:跟決策表合成一張』當先例,引錯了。那條講的是同檔另開一節,支持的反而是『併成第五節』。建議改引 `test-templates.md` 當並存的先例。
- 並存的條件是指路要有機械守衛。S15 只查『有一句指到』,不查另一邊的檔還在。至少讓 S15 驗證指到的檔名存在。

**分析器配方與第 1 層檢查閘接法會不會被混用:**
- 配方寫在 `lint-project.json`(整專案建置),回合結束寫在 `lint.json`(ast-grep)。
- 我把配方的 `{LUMOS} dotnet-sarif … {LINT_SARIF_DIR}` 放進 `lint.json` 試跑 `lumos lint-check`。它報『缺 `{LINT_SARIF_OUT}` 佔位符』與『含 `{LINT_SARIF_DIR}`:要整個專案一起編的命令寫進 `lint-project.json`』兩個問題。
- 混用有機械擋,這一題無 finding。

**`10-資安護欄.md` 的限制跟現有說明有沒有打架:**
- 現有檔沒有任何 C# 或 ast-grep 的字,只有『各種掃描 | `sarif` | 另附覆蓋證明』一列。
- 『ast-grep 報告不能當證據』符合程式:`_SECEV_COVERAGE_READERS` 沒有 ast-grep 的讀法。
- 打架的只有 F1 的 `limitations` 欄位,以及 C# 專屬的範圍。

**已接地基四條規則的專案,這批規則進來那一刻看到什麼:**
- 什麼都不會變。消費專案的 `lint.json` 宣告 `sgconfig.yml`,只載 `rules/`;11 條全在 `rules-unwired/`。
- 三級設定的掃描結果已實測。只改 `SKILL.md` 的一句通用說明,不影響行為。
- 把停放級誤接上閘的風險,地基計劃已有 REVISIT 2027-03-05 負責(『查已接上的消費專案 lint.json 有沒有人宣告』),不重複列。

**新舊版工具混用:**
- 舊版 `lumos` 讀不到新規則,但規則包在工具鏈的 `configs/` 裡,跟著 `git pull` 走。
- 專案內附舊版 `scripts/lumos` 時,N3 提醒本來就有,無新增問題。

**風險類逐類:**
- 併發:無。不引入新的寫入點,計劃已排除。
- 效能:共用自檢 15 條規則實測 0.35 秒(`time` 實測),已有 REVISIT 2027-06-07 管破百條時的成長。11 條規則停放,不進回合結束的路徑。
- 資源釋放:無。純文字與規則檔,沒有常駐程序或檔案開啟。
- 回滾:〈回退〉寫了撤除順序。缺的是升級步驟(見 F2),以及改到 `scripts/test_lumos.py` 時前進路徑要 `anchor approve`。地基計劃也只在撤除段寫這件事,不另列。

**預期值表來源、文件同步清單、〈不做〉的獨立計劃:**
- 預期值表:S1、S2、S3、S4 第一列、S5 的命中與自檢結果,我都實跑對上了。『未實跑,推定』的列都有照實標。已讀,除 F2、F3 外無 finding。
- 文件同步清單:`Systems/回合結束寫法檢查`、`Systems/pitfalls-lint-adapter` 沒有被這次改動打到。已讀,無 finding。〈範圍 6〉的 `linter精選目錄` 說『C# 段加資安分析器列』,但該檔有兩個 C# 位置:表格與接法段,沒指明加哪一處,屬文字精度。
- 拆出去的兩份獨立計劃:`docs/` 下只有本計劃提到它們,沒有任何 Project 或 Issue 節點。著落只靠 REVISIT 2027-01-15 與 `governance/review-reports/.../evidence/` 裡的素材檔,算『有回頭條件、沒有計劃殼』。我不另列 finding,因為計劃已照實寫。

## 節點判定
- `Systems/design-loop`、`bound-tests-gate`、`slim-install-安裝器`、`slim-uninstall-一行卸載`、`lumos-cli-lifecycle`:全部不影響。它們的合約牽連檔是 `governance/anchor-baseline.json`,本計劃只會多一次 `anchor approve`,不動這些合約的行為。
- `Systems/csharp規則包`、`kotlin規則包`:計劃會改它們,但改法是新增行與 `about_code`。我實跑確認地基既有的 PITFALL 與 RULE(八項 `ignores`、`[SGC-n]`、120 字、升級線)都被 11 條新規則照辦。

最嚴重的是 major,blocking 共 2 條(F1、F2)。
