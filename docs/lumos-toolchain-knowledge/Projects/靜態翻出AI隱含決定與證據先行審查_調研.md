---
type: project
status: done
created: 2026-12-06
updated: 2026-12-06
tags:
  - type/project
  - status/done
  - scope/guards-gates
related:
  - "[[Projects/選擇點對應需求路線_計劃]]"
  - "[[Projects/改動選擇點都要有需求守住_計劃]]"
  - "[[Projects/條款回指範圍_計劃]]"
  - "[[Projects/外部回應碼語意要有出處_計劃]]"
  - "[[Projects/新增告警閘_計劃]]"
  - "[[Projects/派工鏡頭注入_計劃]]"
  - "[[Projects/資安護欄唯讀盤點_計劃]]"
  - "[[Systems/linter精選目錄]]"
  - "[[Systems/安全證據閘]]"
  - "[[Systems/arch-alignment-lens]]"
  - "[[Systems/room-guard]]"
  - "[[Systems/pitfalls-code-loop]]"
  - "[[Systems/規格閘]]"
---
# 靜態翻出AI隱含決定與證據先行審查_調研

## 白話

選擇點回指([[Projects/選擇點對應需求路線_計劃]])把 AI 在「運算子」這一層自己拍板的細規則翻出來交人,但要跑測試。這份調研回答兩個問題:

1. **需求端**:還有哪些「AI 自己做的決定」可以只看程式碼或改動(不跑測試)就翻出來、對回計劃條款或交人拍板?
2. **審查端**:功能正確之後,代碼審還要看架構、最佳實踐、風格一致、副作用與回歸、隱含資安。這五件現在多半靠 AI 審查席推理,哪些能換成確定性工具(同樣輸入每次同樣結果)?

使用者 2026-12-06 定的方向:**AI 只做調度,先由工具收集客觀證據,AI 最後只對證據做推理**,同時降低 AI 成本。好比看診先抽血照片子,醫生看報告判斷,不是一開始憑經驗猜。

做法:兩輪各派一個網路調研代理(查 40 多個與 50 多個一手來源)與一個沒看過結論的代理盤點本工具鏈現況(依紀律區塊第 2 條「要說沒有之前先派乾淨代理用原始問題對一次」),交叉比對。數字凡標「未逐字」的都只看到摘要或二手引用。

## 總結論

- **業界單項都有現成工具,但沒有一樣把翻出來的東西對回需求條款**;它們只做「跟上一版基準比有沒有變」或「寫法合不合規則」。「每個隱含決定都要掛一條條款,否則交人拍板」這一層沒找到人做——正是選擇點回指已在走的路,新機制都可接同一條寫回路(人裁寫回成條款),不另建一套。
- **確定性工具撐得起審查意見的四分之一到一半**;其餘由 AI 讀一份工具整理好的證據包來判。研究支持證據先行比讓 AI 從頭找問題更便宜也更準,弱點在 AI 把真問題判成誤報。

## 一、需求端:靜態翻出 AI 自己做的決定

| 機制 | 業界做法 | 本工具鏈現況(2026-12-06 盤點) | 缺口 |
|---|---|---|---|
| 對外能力差異(網路、寫檔、權限、環境變數、外部網址、新依賴) | Google Capslock 列兩版之間新增的能力;Android 權限基準檔外掛新增即失敗;Socket、LavaMoat 管套件能力 | 風險分級的內建提示只偵測網路、開檔、SQL 寫入並出固定提問,不擋、不對計劃;新依賴只查捏造或漏洞版本;Android 權限只有資安角度;環境變數與外部網址沒有檢查 | 基準檔+新增能力要指到計劃條款 |
| 寫死的數值(逾時、重試、上限、分頁) | detekt MagicNumber 只要求取名;OpenFastTrace 讓程式碼標籤對到規格條目但不找數字 | 只有外部回應碼一類([[Projects/外部回應碼語意要有出處_計劃]]):推送前表態並引出處 | 把外部回應碼那套擴到逾時、重試、上限這幾類 |
| 改到計劃範圍外的檔 | 小型拉取請求範圍閘(Agent Gate、agentdiff、Overreach、MergeWarden,皆作者自述、無實證) | 規格閘的落點外檢查只對「風險低、全靠人驗」的計劃擋 | 其他計劃先提醒並記觸發數,有數字再決定擋 |
| 列舉或封閉型別用 else 帶過 | detekt ElseCaseInsteadOfExhaustiveWhen(預設關、要型別解析);typescript-eslint switch-exhaustiveness-check | 沒有 | 開現成規則;只是寫法規則,不對需求 |
| 公開介面快照 | Kotlin 2.2 起內建 ABI 驗證;api-extractor;Metalava | 沒有 | 消費專案多是 App,價值較低;後端 API 要另查 OpenAPI 比對工具 |
| 失敗後備(吞例外回預設值) | detekt SwallowedException、Error Prone、Bandit;「catch 後回預設值」沒有現成規則 | Kotlin 已有一批規則包規則與選擇點列;getOrDefault 沒有 | 邊際效益小 |
| AI 抽隱含假設 | AssumptionMiner(預印本、單一作者,抽取 F1 0.816) | 沒有 | 機率式,只能當補網,不能擋 |

代理越權的研究都是執行期量的:拿掉任務裡的同意宣告,越權率從 0% 升到 17.1%(Overeager Coding Agents);刻意含糊的提示下 55.8–67.8% 的執行至少違反一條邊界(UnderSpecBench)。這說明「宣告範圍」本身有用,不直接證明靜態閘有用。

## 二、審查端:五件事的三切

研究底:審查發現約四分之三是可維護性問題、不是功能錯(Mäntylä 2009、Beller 2014 都是 75:25);現成 linter 實測約蓋 16% 審查意見、理論上限 76% 但要大量專案自訂規則(未逐字,二手引用)。

| 項目 | 工具能確定判斷 | 工具收證據、AI 判讀 | 只能 AI 從頭推理 | 本工具鏈現況 |
|---|---|---|---|---|
| 架構 | 依賴方向、分層、模組邊界、循環(Konsist、import-linter、dependency-cruiser、ArchUnit 基準線凍結) | 從歷史推導候選規則(ArchLint 準確度約 54–63%) | 規則怎麼定、該不該新開一層 | Android 有規則包與架構測試範本([[Systems/linter精選目錄]]);其他棧只在菜單;循環依賴沒有;架構對齊席每個分級都派([[Systems/arch-alignment-lens]]) |
| 最佳實踐 | 規則包能抓的部分 | 專案自訂規則 | 設計選擇、抽象層次 | 消費專案宣告了才跑、只擋新增([[Projects/新增告警閘_計劃]]);本 repo 的 ruff 宣告沒開資安族 |
| 風格一致 | 排版、命名格式、重複片段(PMD CPD) | 人寫成 Semgrep 或 detekt 規則的慣例;NATURALIZE 這類統計模型只給候選 | 同類功能兩種寫法、錯誤處理與日誌語意一致性 | 格式化與重複片段都沒接;架構對齊席不列風格偏好 |
| 副作用與回歸 | 受影響測試挑選(Ekstazi、STARTS)、遷移危險寫法(squawk、strong_migrations)、API 相容 | 呼叫圖影響範圍 | 行為語意有沒有變 | 受影響測試只提醒;Room 守衛預設擋([[Systems/room-guard]]);沒有呼叫圖;Room 以外的遷移沒有 |
| 資安 | 密鑰掃描、依賴漏洞、只看改動的規則掃描(Semgrep 基準線、CodeQL diff-informed) | 污點分析結果(真實漏洞召回 Java 12.7%、Python 單工具最多四成,誤報多) | 業務邏輯與授權漏洞 | 沒有密鑰掃描、沒有污點分析;資安證據閘只核對專案交的證據、不自己掃([[Systems/安全證據閘]]);資安席只在高風險必派 |

## 三、證據先行的代碼審

| 誰 | 做法 | 數字 |
|---|---|---|
| Google Tricorder | 分析器結果只在開發者正改那段時顯示;按「沒用」比例過 10% 就停用該分析器 | 誤報門檻 10%(CACM 2018) |
| Meta Infer | 同一分析放在審查時當留言,對照批次清單 | 修復率 70% 對 0% |
| OpenCodeReview(2026 預印本) | 規則決定審哪些檔與準則、審查只用限定工具集、最後裁決者只看 diff | token 少 5–15 倍,品質分數最高 2.17 倍 |
| 騰訊工業實證(2026 預印本) | 靜態分析警報加相關程式碼交 LLM | 消掉 94–98% 誤報,每個警報 0.0011–0.12 美元,人工每個 10–20 分鐘 |
| Semgrep Assistant(廠商自報) | LLM 過濾 SAST 誤報 | 判「真漏洞」研究員同意 96%,判「誤報」只同意 41% |

證據包的共同形狀:每筆發現帶規則編號、位置、資料流軌跡;只裁出跟警告相關的程式切片;審哪些檔、套哪些準則由規則決定,不讓 AI 自由探索。

## 優先序建議

需求端(把 AI 自己做的決定翻出來對回條款):

1. 對外能力基準檔,新增能力要指到條款——最直接對上「背離系統邊界」。
2. 寫死數值擴大外部回應碼那套——現成路徑,成本低。
3. 範圍外改檔檢查擴大到所有計劃(先提醒)。
4. 開 else 窮舉規則。

審查端(工具收證據、AI 只判證據):

1. **證據包加 AI 只判證據的派工流程**——骨幹,其餘各項都餵進來;每條結論要回指某筆證據,指不出降成建議;AI 判「誤報」的要抽查或留人裁。
2. 密鑰掃描(gitleaks 召回 88% 最高,誤報交 AI 判)。
3. 只看改動的資安掃描,補中低風險改動沒有資安席的空檔。
4. 架構規則延伸到 Python(import-linter)與 TS(dependency-cruiser),加循環依賴。
5. 檢查工具一律開基準線,ruff 補開錯誤處理、日誌、資安族。

WHY:審查端改成工具先收證據、AI 最後只判證據,不讓 AI 從整份改動從頭找問題 [出處:使用者 2026-12-06 原話「讓他負責做調度,依照工具收集,或是客觀證據收集後,再去做最完備的推理」與本調研第三節] [因:AI 推理不可重現、成本隨改動大小走;研究顯示限定證據與工具集後 token 少 5–15 倍且誤報大降] [不選:維持固定席位編制、證據只當附件] [代價:AI 判誤報那一側弱(同意率 41%),要留抽查或人裁]

REVISIT:2027-01-31 從「證據包加 AI 只判證據」開計劃並過規格閘;到期還沒開就回來判這份優先序要不要重排

## 可信度與沒查到的

- 2026 年論文幾乎都是預印本;AssumptionMiner 單一作者;16% 與 4.5% 覆蓋率、Ekstazi 倍數、ZeroFalse 的 F1 都是二手或未逐字。
- 沒找到:把「AI 每條結論必須回指證據編號」做成閘並量過效果的研究;有對照組量「靜態分析先過濾」對每次審查 token 成本影響的研究;寫死逾時值在 LLM 程式碼裡的盛行率研究;靜態的代理越權偵測研究;能上線的「從 repo 學專案慣例」確定性工具。
- Spec Kit、Kiro、OpenSpec 的範圍強制機制只查了少數幾輪,沒找到。
- 本工具鏈現況是讀程式與規則檔得出,沒有實跑各閘驗證會擋。

## 來源

需求端:Capslock https://github.com/google/capslock 、https://pkg.go.dev/github.com/google/capslock/cmd/capslock-git-diff ;Android 權限基準檔 https://github.com/Telefonica/android-permissioncheck ;Socket https://docs.socket.dev/docs/socket-for-github ;LavaMoat https://github.com/LavaMoat/LavaMoat/blob/main/docs/policy.md ;Deno 權限 https://docs.deno.com/runtime/fundamentals/security/ ;dependency-review-action https://github.com/actions/dependency-review-action ;Kotlin ABI 驗證 https://kotlinlang.org/docs/gradle-binary-compatibility-validation.html ;api-extractor https://api-extractor.com/pages/overview/demo_api_report/ ;Metalava https://android.googlesource.com/platform/tools/metalava/+/HEAD/README.md ;detekt 規則 https://detekt.dev/docs/rules/style/ 、https://detekt.dev/docs/rules/exceptions/ 、https://detekt.dev/docs/rules/potential-bugs/ ;typescript-eslint https://typescript-eslint.io/rules/switch-exhaustiveness-check/ ;OpenFastTrace https://github.com/itsallcode/openfasttrace ;Overeager Coding Agents https://arxiv.org/abs/2605.18583 ;UnderSpecBench https://arxiv.org/abs/2607.02294 ;SWE-MISBEHAVIOR https://arxiv.org/abs/2610.18206 ;ETH SRI https://eth-sri.github.io/blog/fixedcode ;AssumptionMiner https://arxiv.org/abs/2607.22898 ;Ambig-SWE https://arxiv.org/abs/2502.13069v3 ;EvilGenie https://arxiv.org/abs/2511.21654 ;MergeWarden(廠商自述)https://www.producthunt.com/p/mergewarden/we-scanned-2-204-merged-ai-agent-prs-zero-declared-what-they-intended-to-change 。

審查端:ArchUnit https://www.archunit.org/userguide/html/000_Index.html ;Konsist https://docs.konsist.lemonappdev.com/ ;modules-graph-assert https://github.com/jraska/modules-graph-assert ;import-linter https://import-linter.readthedocs.io/en/stable/ ;Tach https://docs.gauge.sh/getting-started/introduction ;dependency-cruiser https://github.com/sverweij/dependency-cruiser/blob/main/doc/cli.md ;ArchLint https://www.llp.dcc.ufmg.br/Publications/Journal2016/2015_emse.pdf ;Mäntylä 2009 https://mmantyla.github.io/wiki/What+Types+of+Defects+Are+Really+Discovered+in+Code+Reviews%253F.html ;Beller 2014 https://repository.tudelft.nl/record/uuid:8747d363-137b-4a9a-a02a-f8aebd26c674 ;Mehrpour 與 LaToza(未逐字)https://saharmehrpour.github.io/files/CanStaticAnalysisDetectMoreDefects_EMSE_2023.pdf ;Google CACM 2018 https://cacm.acm.org/magazines/2018/4/226371-lessons-from-building-static-analysis-tools-at-google/pdf ;ruff https://docs.astral.sh/ruff/rules/ ;detekt 基準線 https://detekt.dev/docs/introduction/baseline ;Android Lint https://developer.android.com/studio/write/lint ;PMD CPD https://pmd.github.io/pmd/pmd_userdocs_cpd.html ;NATURALIZE https://arxiv.org/abs/1402.4182 ;Getafix(未逐字)https://arxiv.org/abs/1902.06111 ;靜態 RTS https://mir.cs.illinois.edu/~marinov/publications/LegunsenETAL16StaticRTS.pdf ;Meta 預測選測 https://arxiv.org/abs/1810.05286 ;binary-compatibility-validator https://github.com/Kotlin/binary-compatibility-validator ;griffe https://mkdocstrings.github.io/griffe/checking/ ;squawk https://squawkhq.com/ ;strong_migrations https://github.com/ankane/strong_migrations ;Java SAST https://ink.library.smu.edu.sg/sis_research/8976 ;Python SAST ICSE 2026 https://conf.researchr.org/details/icse-2026/icse-2026-research-track/30/An-Empirical-Study-on-Static-Application-Security-Testing-SAST-Tools-for-Python ;改動層級 SAST https://arxiv.org/abs/2407.12241 ;OWASP Benchmark https://owasp.org/www-project-benchmark/ ;ReproDroid https://arxiv.org/abs/1804.02903 ;密鑰掃描比較 https://arxiv.org/abs/2307.00714 ;Semgrep 基準線 https://docs.semgrep.dev/kb/semgrep-ci/trigger-diff-scans-env-var ;CodeQL 增量 https://docs.github.com/en/code-security/how-tos/find-and-fix-code-vulnerabilities/scan-from-the-command-line/incremental-analysis 。

證據先行:Meta Infer https://discovery.ucl.ac.uk/10084236/1/O%27Hearn%20AAM%20scaling-static-analysis-at-facebook.pdf ;Meta RADAR(作者自報)https://arxiv.org/abs/2605.30208 ;Copilot code review https://docs.github.com/en/copilot/concepts/agents/code-review ;CodeRabbit https://docs.coderabbit.ai/tools/list ;Semgrep Assistant https://semgrep.dev/blog/2025/building-an-appsec-ai-that-security-researchers-agree-with-96-of-the-time/ ;Qodo 工業研究(未逐字)https://arxiv.org/abs/2412.18531 ;騰訊實證 https://arxiv.org/abs/2601.18844 ;LLM4FPM https://arxiv.org/abs/2411.03079 ;ZeroFalse(未逐字)https://arxiv.org/abs/2510.02534 ;IRIS https://arxiv.org/abs/2405.17238 ;CORE https://arxiv.org/abs/2309.12938 ;OpenCodeReview https://arxiv.org/abs/2608.09290 ;Grounded AI for Code Review https://arxiv.org/abs/2510.10290 。
