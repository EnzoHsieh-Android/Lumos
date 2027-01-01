# lumos-project-notes · reference（權威展開版）

> 這是 SKILL.md（頭版）的**完整細節版**。頭版給「做什麼 + 紀律」並用觸發表指你來讀對應段;此處放深規/模板/完整規格/邊角。**金科玉律 / vault 偵測 / 進場三步 / frontmatter 鐵則 / 合約標記快規等基礎已在頭版,不重複。**

## 目錄

1. 跨專案核心圖譜接點(core-knowledge)
2. 操作方式(含 實戰範例、常見工作流)
3. 資料夾與位置
4. 開頭欄位與標籤
5. 摘要區塊
6. 合約性標記與合約鏈
7. 決策與驗證
8. 自足性審計
9. 節點還原（brownfield 冷啟動）
10. 同步規則（何時更新知識圖譜）
11. 跨 session 傳訊與 CI
12. 產 maestro UI flow 的派工要求（Android UI 驗收）
13. 其他注意事項
13. 歷史與停用(只供回放舊帳判讀,不是現行規則)

---

## 跨專案核心圖譜接點(core-knowledge)

部分業務規則已**升格**到跨專案核心圖譜(`$CORE_KNOWLEDGE_ROOT` = `$CORE_KNOWLEDGE_ROOT`,詳 `lumos-core-knowledge` skill)。專案層的最小閱讀規則:

1. **看到筆記 frontmatter `core_refs:` 或 summary `CORE:` 行** → 該主題權威在核心圖譜,專案筆記殘留描述**不可當權威**(紀律上不留快照,看到疑似快照 = drift 該清)
2. **語意/規則異動** → 改核心節點(不在專案筆記改),走 `lumos-core-knowledge` skill
3. **自足性審計**的 agent 可讀範圍要涵蓋已掛載的核心 repo,否則升格後的規則會被誤判為圖譜缺漏
4. **雙向核對**:專案筆記 `core_refs` ↔ 核心 facet(`projects/{專案}.md`)的 `implements` 要對得上,巡檢時檢查


> （兩版並存，後者為 2026-08-22 搬入版）

### 核心圖譜接點(core-knowledge)

看到 frontmatter `core_refs:` 或 summary `CORE:` 行 → **該主題權威在核心圖譜,專案筆記殘留描述不可當權威**(疑似快照 = drift 該清);語意異動改核心節點(走 `lumos-core-knowledge` skill),不在專案筆記改。


---

## 操作方式

### 主要工具：lumos（讀 / 寫 / 巡檢 / 歸檔一律優先）

repo 內的 `scripts/lumos`（python3 標準庫，零 Obsidian 依賴）是**日常操作圖譜的主要工具**。讀取、寫入、巡檢、歸檔一律先用 lumos；Obsidian CLI 只保留給 lumos 沒有的少數場景（見下節）。

> **全域安裝**：`python3 scripts/lumos install` 後 `lumos` 上 `~/.local/bin`，任何專案子目錄直接打 `lumos <cmd>`（find_vault 從 cwd 往上找 docs/*-knowledge，或 standalone vault root 如核心 repo）。下表指令前綴 `python3 scripts/lumos` 與全域 `lumos` 等價。

**開頭欄位(frontmatter)用 lumos 指令改(`set`/`append`/`decision-add`);節點的建立/改名/刪除/歸檔也一律走 lumos——這些不要用 Edit/Write 直接動。正文段落可以用 Edit(改完 `lumos lint <節點>`)。查圖譜先 `lumos search`/`context`,別拿 Grep/Glob 當替代。**
lumos 提供圖譜感知能力（backlinks、links、orphans、contracts、合約測試綁定），是單純讀寫檔案做不到的;手改開頭欄位或結構會繞過寫後自驗與鐵則防護(所以走指令),正文散文不受此限。

**讀取 / 巡檢**：

| 用途 | lumos 指令 |
|---|---|
| **單檔快檢（寫完一個節點立刻自驗標籤/格式，比 doctor 快）** | `python3 scripts/lumos lint <筆記名>` — type/summary/★ 格式/裸合約/未審/ghost trap;node-local 不掃 repo |
| **測試層軟提醒（diff 命中宣告棧→提醒該跑的測試層）** | `python3 scripts/lumos test-layers --diff <range> [--json]` — 恆 rc0 advisory;讀 .lumos/test-layers.json,無宣告靜默 |
| **lint 宣告健康檢查（宣告了跑不動的 linter 抓出來）** | `python3 scripts/lumos lint-check [--repo R] [--smoke]` — 靜態格式校驗+--smoke 真跑冒煙;rc 0健康/1有問題/2非JSON |
| 治理事件帳（某節點歷來被哪幾道閘攔過） | `python3 scripts/lumos gov [<筆記名>] [--since N]` — 唯讀彙整 bypass/governance-log/governance-local(例行觀察,不進版控)/canary/kill/signoff/ci;本機可見性 |
| **設計 spec 進實作前打磨**（對抗審計 loop 到收斂;canary 協議 2026-08-14 已停用） | 調用 **`lumos-design-loop`** skill;收斂閘=`lumos loop status <編號> --disposal --spec <計劃> --repo <根>`,旗標與其他原語見 `commands/05-設計審查迴圈.md` |
| 健康巡檢（orphans / unresolved / verified_by 同步(驗收紀錄寫了 system_refs 就只看它) / plan_refs 意圖鏈 / 同名守衛 / 鐵則 lint / ★INVARIANT★→測試綁定 + 獨立合法性審計；Check P 失效檔案認領(節點正文 inline-code 路徑指向已不存在的 repo 檔 → 軟提醒「圖譜指向死碼」)；P2 殺傷力配方的原文還對不對得上程式、配方驗的測試在不在合約的測試清單上(軟提醒,附修法)） | `python3 scripts/lumos doctor [--ci]` |
| 讀單篇 decisions | `python3 scripts/lumos decisions <筆記名>` |
| 全 vault 掃被推翻決策 | `python3 scripts/lumos decisions --superseded` |
| 環境變更掃 valid_under / revalidate_when 命中 | `python3 scripts/lumos stale --match "<條件字串>"` |
| **改某流程前查「該重驗哪幾篇」** | `python3 scripts/lumos stale --candidate --match "<關鍵字>"` — 聚焦活躍 Verification 的 `revalidate_when`(未來重驗條件、排 Archive);比純 `--match` 窄(後者含 valid_under 快照 + Archive) |
| status=stale 清單 | `python3 scripts/lumos stale` |
| 最近 N 天修改 | `python3 scripts/lumos recent --days 7` |
| **條款級追溯（計劃 [SN] 條款誰認領了）** | `python3 scripts/lumos spec-trace <計劃節點> [--json]` — 計劃 body 標 `[S1]`/`[S2]`…,★2026-09-08 起裁決=條款那一行綁的 `[test:測試名]`/`[manual:怎麼驗]`(七態:綁了/靠人/未標/懸空×3/壞名),有未標 rc1★;舊制「回指(plan_refs)的 Verification 提及」欄照印只當對照。opt-in,無標記=不追溯 |
| **預期值表簽核（風險高計劃）** | `lumos signoff <計劃> --expected --note "確認了什麼"` — 簽「## 預期值表」整張表的指紋,寫治理帳 signoff 閘 expected-signed(帶 origin=human/ai);不寫 signed_off 與 .signoff-log.jsonl;推送前規格閘查表與簽;不需要必簽的計劃(風險低等)有新行為條款與合格的表也收自願簽,事件帶 voluntary: true、推送閘不要求,門判風險低的計劃規格閘印一行指紋對不對得上 |
| **業務簽核留痕（validation 那半:人點頭）** | `python3 scripts/lumos signoff <節點> --note "確認了什麼" [--by 人]` — append docs/.signoff-log.jsonl + frontmatter `signed_off`;gov 撈得到。工具只記留痕不證明確認真的發生 |
| 資料夾統計 | `python3 scripts/lumos stats` |
| 反查連入/連出 | `python3 scripts/lumos backlinks <筆記名>`／`links` |
| 進場掃脈絡（節點 + 鄰居 closet 索引；頭部突顯 ⚠ 合約） | `python3 scripts/lumos context <筆記名> [--brief]` |
| **合約登記簿（動模組前查硬合約）** | `python3 scripts/lumos contracts [筆記名]` — 列 ★INVARIANT★(改=breaking)/★DEBT★(可改);只認 KEY 行前綴標準格式 |
| **條件篩選(標籤欄位 WHERE)** | `python3 scripts/lumos query --tag 家族/值 [--tag …=AND] [--no-tag …] [--active] [--contract] [--linked <節點>] [--json]` — 「金流且未收案」「連到 X 且 open」一發拿清單;--active=排收案態、--contract=帶硬合約、--linked=1-hop 鄰域;bare 無條件 rc2。找「講到詞」用 search,篩「欄位條件」用 query |
| **全文搜尋** | `python3 scripts/lumos search <詞> [--path Systems] [--regex] [--files-only] [--top N] [--json]` — frontmatter+body,大小寫不敏感 substring;**預設 BM25F 相關性排序**(2026-07-11 轉正,goldset 評測修正尺 nDCG@5 +58.1%;只重排既有候選不擴召回,預設全量+逐檔命中明細,--top N 才截);`--legacy` 走舊字母序全量,`--regex` 自動走舊路;**A1 型別先驗:MOC 索引頁 ×0.4 降權**(仍在結果內只是後移;要找索引頁用 `--path MOC` 直達) |
| **spec 指涉宣稱機械核對(vault-free)** | `lumos refcheck <md檔> [--repo <root>] [--json]` — 抽 inline-code 檔路徑/行號、核對存在性/行號範圍、輸出證據 manifest(含行內容摘錄);design-loop 審計前先跑,存在性查證不靠 LLM。rc:全 ok=0/有 missing 或超界=1/參數錯=2 |
| **實務隱患掃描(vault-free，三模式)** | `lumos pitfalls <md>` — 輸出提問清單(spec 潛在隱患);`lumos pitfalls <md> --check` — 缺「## 實務隱患」節 rc 1(逼補節);`lumos pitfalls --diff <merge-base>..HEAD` — 代碼變更風險 manifest + 尾行 `tier: high\|standard`(`tier: high` → 調用 `lumos-code-loop` 做對抗代碼審)。**專案配 `.lumos/lint.json`(一棧一組指令、各輸出 SARIF)則 `--diff` 自動吃社群 linter**:偵測 diff 涉及棧→跑 lint→解析合併 SARIF→過濾到 diff 觸及行→併進 manifest(claim 帶 `source:"lint:<driver>"`);無宣告則 regex-only 分毫不變。lumos 只解 SARIF、不內建棧規則。`--no-lint`:`--diff` 只跑快的 regex 層(不跑專案 lint 指令)。**pre-push hook 單點把關(blocking)**(2026-07-06 ADR:撤除每回合 Stop nag——太擾民,push 才是把關時點):push 前跑 `--diff --no-lint`,tier=high 且無有效 pass/skip 留痕 → rc1 **硬擋 push**;提示三路(跑 lumos-code-loop / `lumos code-loop skip --note` / `git push --no-verify`);tier≠high 不誤傷 |
| **code-loop 收斂留痕(vault-free;留痕=逐筆 append 的持久紀錄檔,pre-push 讀它判放行)** | `lumos code-loop pass --loop <編號> --note "<收斂理由>"`(有審查帳就必帶編號,先凍結判定;改動判 high 時迴圈定錨要是 high)/ `lumos code-loop skip --note "<理由>"`(留痕綁當下版本,寫 `governance/code-loop/<branch>.json`)/ `lumos code-loop check`——check 的判定項目與順序見 `commands/06-代碼審與推送.md`。**tier=high 分支收斂後必須 `lumos code-loop pass --loop <編號>` 再 push,否則 pre-push 硬擋** |
| **受波及合約測試(vault-free;2026-09-07 從 code-loop check 裡拆出來)** | `lumos bound-tests --diff <範圍> [--advisory] [--from-json <已算好的波及結果>] [--json]` — 跑「這次改動碰到的硬合約」綁的那些測試,回 green / red / 沒東西可跑。**紅了是要修測試,不是補審查留痕**——這是拆出來的整個理由:以前紅了會讓 `code-loop check` 回 rc1,而 pre-push 把所有 rc1 一律解讀成「還沒審查」,叫人去跑 `code-loop pass`,而補留痕修不好一支紅掉的測試。★人裁 2026-09-07★:低風險推送也跑,紅了印出來、記帳,但 `--advisory` 不擋;高風險照舊擋。`--from-json` 吃 pre-push 算好的那份波及結果(一次推送只算一次)。帳的類別:green / red-advisory / red-blocked / skipped-flag / skipped-env / no-config / no-vault / no-pins / no-contract / no-bound / range-unavailable / whole-suite-deferred |
| **錨點完整性(vault-free)** | `lumos anchor verify [--repo] [--json]`/`lumos anchor approve --note "<理由>"` — 測試 runner+把關 hooks 的 sha256 baseline(`governance/anchor-baseline.json`;lumos 自己的 repo 是一支檔一份,在 `governance/anchors/`);verify 不符 rc=1(pre-push/自主 loop 入口擋)、approve=改錨點合法路徑(治理帳留痕)。改測試 runner/hooks 後記得 approve |
| **派工鏡頭(vault-free)** | `lumos dispatch-lens <base>..<head> [--json] [--role-cards]` — 代碼審派工詞的固定席(Claude 側 hook 看 `LUMOS-IMPACT:` 自動叫;派工詞另有 `LUMOS-ROLE-CARDS: on` 時多附前端/後端角色鏡頭卡,圖譜段失敗也照附;派工前先手敲一次暖 20 分快取,大範圍 45 秒會超時、超時會附一行說明);`lumos dispatch-lens --spec <計劃.md>` — 設計審用,從計劃提到的程式檔與直接連結節點算(hook 看 `LUMOS-SPEC:`;2026-09-05);`--spec` 也收 `<完整提交編號>:<計劃路徑>`(在會談 repo 從物件庫讀那個提交裡的計劃,計劃只在別的工作樹也讀得到;只對 Claude 編排有效),這一行由 `lumos spec-freeze` 產生(設計審派工前先 spec-freeze;席位材料、rN-snapshot、--reviewed 都用它產生的那份;派工單記 spec_commit。計劃在會談目錄時 `lumos spec-freeze <計劃> --out governance/review-reports/<編號>/rN-snapshot.md`;計劃在別的工作樹時先在那裡跑 `lumos spec-freeze <計劃>`(不帶 `--out`:只建不掛分支的提交、印那一行,不在那裡留檔),再回會談目錄跑 `lumos spec-freeze <完整提交編號>:<路徑> --out governance/review-reports/<編號>/rN-snapshot.md` 寫快照;不動分支與 index;`--out` 只收執行所在 repo 的 `governance/review-reports/` 底下、已存在而且內容不同就拒絕,`--json` 失敗印 `freeze_fail`);`--arm/--claim/--disarm/--status` Codex 編排用 |
| **linter→SARIF 橋接(vault-free)** | `lumos sqlfluff-sarif`(T-SQL,吃 `sqlfluff … --format json`)/ `lumos stylelint-sarif`(CSS/SCSS/.vue,吃 `stylelint … --formatter json`)/ `lumos dart-sarif`(Dart/Flutter,吃 `dart analyze --format=json`;★讀不懂就 rc2 不寫檔★,dart 沒裝時閘判「跑不動」而不是乾淨)—— 這三款無原生 SARIF,轉 SARIF v2.1 進 lint-adapter(專案 `.lumos/lint.json` 對應棧 pipe;`... \| python3 scripts/lumos <bridge> --out {LINT_SARIF_OUT}`)。**原生吐 SARIF 的不用橋接**:detekt/**ESLint(`@microsoft/eslint-formatter-sarif`)** 直接接。**C#(Roslyn)要整個專案一起編,不寫在 `.lumos/lint.json`**:改寫進 `.lumos/lint-project.json`,命令用第四支轉接指令 `lumos dotnet-sarif --project <方案檔> --out-dir {LINT_SARIF_DIR}`(每個專案各交一份報告與涵蓋清單;接法見 csharp-idioms〈檢查閘接法〉)。**Swift 編譯器的告警**同理寫進 `.lumos/lint-project.json`,用第五支轉接指令 `lumos xcodebuild-sarif --scheme <方案> --out-dir {LINT_SARIF_DIR}`(接法見 swift-idioms 的 gates.md〈檢查閘接法〉)。`lumos xcodebuild-test` 不吐 SARIF:它是測試指令用的轉接,見下面〈多模組專案依模組選測試指令〉的 iOS 那段。Landmark 真機:sqlfluff 65 .sql、ESLint 148 .vue 都驗過。盲區:Dapper 寫在 C# 字串的 SQL 非 .sql 檔 |
| **linter 版本偵測(vault-free)** | `lumos lint-watch [--repo <root>] [--json]` — 讀專案 `.lumos/lint-watch.json`(`[{name,registry,current}]`,registry=`pypi:`/`npm:`/`maven:g:a`/`google-maven:g:a`(Android/AGP/AndroidX,dl.google.com)/`nuget:PackageId`(C#/.NET)/`github:o/r`),機械查各 registry 最新**穩定**版 vs 鎖定版 → 落後產候選 manifest(`{candidates,checked,failed}`)。純數字 tuple 比較 + 等段數守衛、prerelease 一律排除、fail-open(網路失敗不升 rc)。rc:成功=0(含缺/空清單)/清單格式壞=2。治理排程 `governance/lint-watch-check.sh`(掛 daily wrapper 第3步)吃它 → seen-ledger 去重 → 新候選暫存 `governance/lint-upgrades/` + LINE 通知 → 人放行(bump `current`) |
| **Compose 重組效能(vault-free)** | `lumos compose-metrics [--repo <root>] [--json] [--update-baseline] [--audit]` — 讀專案 `.lumos/compose-metrics.json`(宣告 metrics/reports 目錄:`{"modules": [{"name", "metrics_dir", "reports_dir"}…]}`,路徑從 git 根寫起;多模組專案每個用 Compose 的模組各寫一筆,沒列到的模組不會被看)+ `.lumos/compose-baseline.json`,比對 Compose Compiler Metrics(專案 build 產出)現況 vs baseline → 退步 manifest(新增 non-skippable composable + skippable 比率退步/unstable 上升)。`--update-baseline`=放行(只寫成功解析模組)。**`--audit`=盤點模式:無視 baseline、列出當下全部 non-skippable composable(+unstable 原因)——初次採用/看既有問題點全景(補 delta-only 看不到既有債的洞)**。baseline+delta(metrics 整模組快照無 file:line)。rc:成功=0/宣告壞=2。**⚠ metrics 要用完整 build(非 incremental——incremental 只出部分檔)**;需專案 build 時給 Compose 編譯器 `metricsDestination`/`reportsDestination` 旗標(lumos 只讀不 build) |
| **Android 啟動與滑動效能(vault-free)** | `lumos macrobench [--repo <root>] [--json] [--update-baseline] [--stability <stability.json>] [--check-config]` — 讀專案 `.lumos/macrobench.json`(`results_dirs`:結果目錄清單,有 `stability` 段時可以不填;`--stability` 對收集腳本寫的結果檔判門檻檔裡寫了 `check` 的記憶體與穩定性條目,寫法見 lumos-android-evidence 的 reference.md;選填 `tolerance_pct` 預設 10、`abs_tolerance` 容差下限預設 1(容差取基準絕對值×百分比與下限兩者較大的,接近 0 的指標才不會被正常抖動誤報)、`higher_is_better`、`ignore_metrics`)指到的目錄底下所有 `*-benchmarkData.json`(Macrobenchmark 結果檔,檔名裡套件名的點會變底線,所以用掃的),跟 `.lumos/macrobench-baseline.json` 比,只報變慢:啟動類要中位數慢超過容差而且超出基準最大值;滑動類 P50/P90 過容差算退步、P99 只列出;每幀超時從準時變成掉幀不看差幅;換了裝置整項不比。`--update-baseline`=放行(讀不了的檔跳過,舊項目保留;基準檔讀不了時不覆寫)。另有 `.lumos/macrobench-thresholds.json` 時判人裁的驗收門檻(每條 `scenario`/`metric`/`stat`/`max` 或 `min`/選填 `device_model`/`contract` 指回功能節點的合約行/`decided_by`/`decided_at`),跟基準無關、沒基準也照判,輸出 `threshold_failures`/`threshold_passed`/`threshold_skipped`。rc:有沒有退步或沒達門檻都 0、設定或門檻檔壞=2。lumos 只讀結果檔,不跑 Gradle、不接裝置 |
| **效能假設檔與查詢次數預算(vault-free)** | `lumos perf-assume <check/profile/budget> [--repo <root>] [--json] [--source assumptions] [--window-seconds <秒>] [--results <結果檔>]` — 旗標各有歸屬(`--json` 只給 check 與 budget;profile 必給 `--source`、可給 `--window-seconds`;budget 必給 `--results`),給了用不到的回 2。讀專案 `.lumos/perf-assumptions.json`(表量級、端點流量、每請求查詢次數上限,每筆帶來源與確認日期)。`check` 驗假設檔(格式錯逐筆列、回 2;`engine` 寫別家資料庫時三支都回 3=沒檢查到,這一版只支援 PostgreSQL、要寫成全小寫 `postgresql`;過期 90 天等只提醒);`profile --source assumptions` 把端點流量整理成輪廓 JSON(給不出的填空值、列在缺口);`budget --results` 拿專案測試寫的結果檔對上限(超過、或次數隨資料量增加各提醒一則,這兩種提醒以「依假設成立」開頭)。全部不擋推送、不能當條款背書;沒有假設檔安靜回 0。寫法見 csharp-idioms〈照假設檔寫查詢預算〉 |
| **影響幅度偵測(關聯節點自動修復地基,vault-free)** | `lumos impact --file <檔> [--repo <root>] [--json] [--depth N]` — 算「改這支 code 波及哪些圖譜節點」:①直接(body inline-code 反查,不掃 core_refs)②間接(多源 BFS hop 1..depth,related/verified_by/plan_refs/body-wikilink 雙向,cycle guard)③相關事故(節點 `pitfall_when` glob/content-regex 命中被碰檔;去重:既結構又 trigger 命中只列 incidents)。標 direction/contract/combo。**已掛 PreToolUse hook(v1.1 降噪版,2026-07-11 goldset §6 全過轉正)**:Claude Edit/Write/MultiEdit code 時自動附上(改完那一次才看得到;Codex 沒驗)「必看(合約/事故固定席)+相關 top-8(帶分數,改動內容當查詢詞)」——從全量 40+ 行縮到數行;TTL 20min 冷卻窗內走 `--incidents-only` 快速路(事故安全面每次看)。據此判受影響節點需不需同步。rc:0/3(vault 缺)。**`lumos impact --diff <base>..HEAD [--json]`(2026-07-11 橋接)**:聚合整段 diff 各改動檔的 ranked impact(query=該檔 hunk)成受影響功能面 manifest(固定席全保+非固定 top-8+來源檔標注)——code-loop 派 reviewer 前跑,**固定席逐條貼進每席派工詞**(2026-08-29 起每席都附;★不是給 manifest 路徑——那條經兩輪設計審否決,見 [[Projects/impact鏡頭機械化_計劃]]★);advisory 人判;--diff 聚合版不接 hook——單檔版已轉正接 hook,見 impact 行)。**`--sync-check`(落成核對)**:同 range 的預期受影響節點 vs 實際動過節點 → 未同步清單(code-loop 收斂後、pass 留痕前跑) |
| **共改漏改守衛(知識同步散落的機械守衛,vault-free)** | `lumos cochange rules [--all] [--repo] [--json]` / `lumos cochange check [--staged\|--diff <A..B>] [--repo] [--json]` — git 歷史挖「改 A 歷史 X% 同改 B」規則(ROSE 非對稱 confidence,conf≥0.8/support≥3/排>20檔 commit/預設排除治理帳與生成檔),check 對變更集列漏改警告。**pre-commit Gate CC 已接線(advisory 恆不擋)**:改了機制文件漏掉歷史上總同改的列舉表會在 commit 時提醒。rc:正常 0(含空/zero-commit)/git 失敗 2。設計見 `Projects/cochange守衛_計劃` |
| **折入漂移守衛(design-loop 折入後查一致性)** | `lumos fold-check <spec路徑> [--json]` — 列鏡像段(summary/json fence/審計紀錄/天花板)逼逐段複查 + value-drift(全文域同識別詞不同值,如 `2..depth` vs `1..depth`)+ reverse-omission(高訊號 token `--flag`/★MARKER★/檔名 某段缺)。**design-loop skill step7 折入後強制跑**;排除審計紀錄段/placeholder/FENCE。rc:有 flag=1(訊號非 abort)/無=0 |
| 鄰域樹狀展開／畫圖 | `map <筆記名> --depth 2`／`export --folders Systems Projects` |

**寫入**：

| 操作 | 指令 | 說明 |
|---|---|---|
| 改純量 status/updated/created/type | `lumos set <note> <key> <value>` | 行級手術，構造性最小 diff（只改該行，其餘原樣）；日期 bare 不加引號 |
| list 追加 verified_by/plan_refs/system_refs/related/tags | `lumos append <note> <key> "[[x]]"` | 鐵則1 安全格式、自動 dedup |
| 依模板建檔 | `lumos new <type> <name>` | system/verification/issue/project |
| rename / 移檔（連結改寫） | `scripts/graph-rename.sh <舊> <新>` | 封印 wrapper（notesmd move），含 frontmatter 字串 |
| 滾動歸檔老 Verification | `lumos archive [--days N] [--apply]` | 單遍移檔 + path 式入連結正規化成 basename；dry-run 預設；**活守衛護欄**：仍背書存活守衛(綁定測試在 code)的 Verification 不按年齡歸檔 |
| **巢狀:翻盤決策** | `lumos decision-supersede <note> "<content子字串>" --by "..." [--ended DATE]` | decisions[] 某條 valid:false + superseded_by;surgical 不碰子清單/其他條 |
| **巢狀:新增決策** | `lumos decision-add <note> "<content>" --decided DATE [--context ..] [--why ..]` | append ADR 決策(無 decisions 則建) |

- T1 寫入一律**寫 tmp → 自驗(值正確+無新指紋) → atomic rename**，失敗原檔不動；BOM/CRLF 檔拒寫
- **decisions 翻盤/新增** → `lumos decision-supersede` / `decision-add`（surgical 巢狀;**非 ruamel**——ruamel round-trip 會 reflow、破壞最小 diff）
- **`summary` 改某行／加一行** → `lumos summary-line <節點> "<舊片段>" "<新片段>"`／`lumos summary-add <節點> "<一行>"`;拆成多行的條目(續行)指令不支援,才用 Edit 手改,注意 YAML 縮排與結尾 `---`
- **白名單外的 frontmatter 寫入**（`alternatives_considered` 子清單編輯）→ lumos 目前無對應,走下節 obsidian `processFrontMatter` eval 或手動 Edit

**安裝 / 生命週期**（操作工具鏈本身,不碰圖譜資料;唯一源 = 公開 repo `EnzoHsieh-Android/Lumos`，預設 clone 到 `~/harness/lumos-toolchain`）：

| 操作 | 指令 | 說明 |
|---|---|---|
| 全域安裝 lumos（`~/.local/bin/lumos`） | `python3 scripts/lumos install [--force]` | 裝完任何專案子目錄直接 `lumos <cmd>`,免打 `python3 scripts/lumos`;指令是捷徑,指到 `~/.local/share/lumos/entry.py`,由它決定用編好的主程式還是跑原檔(怎麼看有沒有在用:`commands/07-安裝維運.md`);`--force` 覆寫別人的捷徑或檔 |
| 移除全域 lumos | `lumos uninstall` | 移除 `~/.local/bin/lumos`、入口檔與 `~/.cache/lumos/build/`（不動 vendored copy） |
| 從唯一源更新本專案 vendored 工具組 | `lumos update [--source <path>] [--no-pull] [--dry-run]`(`--dry-run`:用目前的工具來源先印會改哪些規範檔與工具檔,不拉、不改動;照它結尾印的指令套用同一份) | `git pull` Lumos 來源 → 重新 vendor（lumos CLI / hooks / CLAUDE.md 與 AGENTS.md 的紀律區塊——Claude Code 與 Codex 兩家同刷）→ 結尾 diff 自癒;**圖譜資料 scaffold-skip 永不動**。`--source` 指定來源（預設 `$LUMOS_HOME` 或 `~/harness/lumos-toolchain`）、`--no-pull` 用現有來源不拉取。**跑完記得 `git commit` 那份 vendored copy**（CI/hook 靠專案內這份） |
| 一鍵裝好一切（新機器 / 新 clone 的專案） | `python3 scripts/lumos bootstrap [--pull] [--lumos-url <url>] [--lumos-home <path>]` | 自動：clone Lumos（若缺）→ 裝 user-scope skills（Claude `~/.claude/skills` 與 Codex `~/.agents/skills` 都接）→ 全域 lumos + 兩家 hook 註冊 → repo git hooks。Codex 的 hook 要開一次互動 codex 按 Trust all 才會跑。裝完**重啟 Claude Code session**（L1/L3 hooks 要 session start 載入）。**`--pull`：既有 Lumos clone 也 `git pull` 拉最新**（不加則沿用現有 clone、拿不到 skills 更新——「已設定過的人想拿更新」用這個或直接去 Lumos clone `git pull`）。`--lumos-url`／`--lumos-home` 預設讀 `$LUMOS_URL`／`$LUMOS_HOME` |

> **子命令全覽（124 個頂層命令；`lumos --help` 為現行權威）**：讀取/導航（`context` `show` `contracts` `search` `query` `links` `backlinks` `map` `export` `decisions` `rejections` `stale` `recent` `stats` `handoff` `events`）+ 巡檢/治理（`doctor` `lint` `lint-watch` `self-audit` `sync-verified-by` `gov` `ledger`(分段帳 enable/cat/check) `spec-trace` `spec-origin`(計劃與測試裡哪些細節是人說的、哪些是 AI 補的) `signoff` `situation-rule`(情境題人裁寫回規格) `choice-points` `choice-kill` `choice-layer`(改動選擇點列出、批次跑壞法與存活判讀) `choice-ai`(請沒參與的 AI 想換法、換上去跑測試,只提示) `rel-cascade` `test-layers` `test-tools`(寫不出會紅的測試時,依棧別與情境列可以考慮的測試工具) `test-quality` scan·capabilities·capture·check(測試品質候選掃描與收證核對)）+ 寫入（`set` `summary-add` `summary-line` `updated-sync` `append` `remove` `new` `archive` `decision-add` `decision-supersede` `decision-reindex` `decision-amend` `question-add` `question-set` `arch-template` 照開關組出各棧(Android、C#)的目標架構節點與架構測試）+ 合約守衛（`guard` list/scaffold/bind/audit/residual-ask/residual/trace/kill/kill-add/kill-rm）+ 對抗審計 loop（`pitfalls` --diff tier / `spec-freeze` 設計審派工前把計劃凍成不掛分支的提交與快照 / `evidence-pack` 代碼審派工前把新增告警閘、pitfalls、秘密掃描三個來源的結果收成證據包卷證檔、印 LUMOS-EVIDENCE: 那一行 / `code-loop` pass/skip/check 收斂留痕 / `canary` record·second / `loop` status / `fold-check` `report-normalize` 折入漂移 / `prose-lint` spec 模糊措辭 advisory / `refcheck` 指涉核對 / `seat-check` 席報告對 dispatch 有講沒做對帳 / `severity-check` 席報告嚴重度↔帳面對帳(第四道收貨) / `decision-refs` backlog·candidates·add-ai·list·prune·promote(T3 自動養成六原語) / `link-candidates` code→節點補鏈候選）+ 完整性/影響（`anchor` verify/approve / `impact` 影響幅度+事故觸發 / `cochange` rules/check 共改漏改守衛 / `delguard` code 側刪除傳播守衛(staged 被刪符號→grep vault 指名過期原句) / `home` check 每支檔有家(提交前/推送前擋新違規:檔要有家、節點只寫自己家的檔、寫回落對篇) / `note-shape` 筆記形狀擋(新寫的程式行號引用、沒寫來源的現況描述) / `note-audit` prepare·record·check·skip 筆記內容審(推送前派判定者逐行判新筆記是不是程式碼推得出來) / `drift` check·scan·fix·ack·exam 存量漂移守衛(已經寫進去的句子因為別處狀態變了而過期;fix 用工具改掉一筆並記修復帳) / `testmap` build·affected 檔↔測試依賴）+ 社群 linter 橋（`sqlfluff-sarif` `stylelint-sarif` `dart-sarif` `dotnet-sarif` `xcodebuild-sarif` `xcodebuild-test`(測試指令用:照方法名對到 Xcode 測試的完整名稱再跑) `compose-metrics` `macrobench` `perf-assume` `android-e2e` judge·select·history(Android 真機端到端驗收:判讀與查證紀錄、按功能挑要跑的、列本機檢測總表) `lint-check` `lint-new` 這次改動帶進的新告警(代碼審記通過前也跑) `lint-waive` `rule-check` `rule-gap` `finding-rules` note·pending·stats·candidates·decide·check(值得做成檢查的問題記下來、收成規則候選,三條只報不擋的 Python 規則)）+ CI 回流觀測（`ci-wait` `ci-status`）+ 推送範圍（`ci-range` 線上流程核對取出的提交、算後盾要查的範圍；`choice-ci` 線上流程再查一次改到的判斷有沒有測試守；`push-range` 推送前掛鉤在新分支首推時取跟主線的分岔點；`evidence` 審查證據佔磁碟：slim 收起來、fetch 指名取回、clone 開瘦的審查複本、check 量大小上限；`push-summary` 推送前掛鉤在全套測試之前的 16 道閘跑完後印彙總(有擋下時列全部擋下原因與其他閘的結果並記帳,沒擋下只印一行)；`hook-api` 推送前掛鉤一開始對一次掛鉤介面版本(印一行 `LUMOS-HOOK-API: <整數>`),lumos 太舊或跑不起來就整次擋下；`room-guard` 推送前掛鉤的 Room 守衛,擋資料庫升版缺升級路徑、結構檔或升級測試,以及改到的 DAO 方法沒有真 Room 測試 / `secret-scan` 推送前掃秘密,專案開了 `secret_scan.gate` 時用 gitleaks 掃這次第一次上這個遠端的提交,命中或工具在卻證明不了掃完就擋、工具沒裝只講一句 / `contract-diff` 推送前比介面契約,專案開了 `contract_diff.gate` 時用 oasdiff 比 `specs` 列的 OpenAPI 3 文件在基準那一版與被推那一版之間有沒有破壞相容的改動,有破壞或閘開著卻沒比到就擋、工具沒裝只講一句 / `ef-guard` 推送前查 EF Core 升級檔,專案開了 `ef_guard.gate` 時,忘了產升級檔、會遺失資料或改名而沒寫說明就擋,判不出也擋 / `vuln-scan` 推送前與雲端查 C# 套件的已知漏洞,專案開了 `vuln_scan.gate` 時有就擋,放行要公告編號、理由與到期日 / `dotnet-checks` 跑 C# 守門測試並放五處故意寫錯的程式確認分析器還在抓,專案開了 `dotnet_checks.gate` 時有紅就擋 / `test-guard` 測試防竄改比對,列出這次改動把測試刪掉、標成跳過、斷言改弱、預期值改掉、新測試沒斷言、截圖基準圖有變的作弊候選,推送前由新增告警閘一起判）+ 安裝/生命週期（`install` `uninstall` `update` `bootstrap` `init` `deinit` `teardown` `python-path` 掛鉤用來挑 3.14 直譯器 / `commit-checks` 提交前掛鉤把檢查併成一次啟動,手動不用叫）。
>
> ⚠ **這裡刻意不寫各分類的小計數字**——只有「總數」有機械守衛（`t_docs_enumeration_drift` 取 `--help` 的 choices 當真值），分類小計沒有，寫了就是新的漂移面。2026-07-29 實錘：舊寫法的小計「12+10+7+1+6+3+4+6=49」連同三份文件的「51」同時錯，因為當時的守衛用原始碼 regex 當尺、漏掉迴圈註冊的 `links`/`backlinks`——**尺自己在漂**。通則：不寫你沒守的數字。

### Obsidian CLI：僅限 GUI 檢視場景（指令已刪,見文末〈Obsidian〉節）

### ⛔ 禁用工具：notesmd-cli 的 `frontmatter` 指令

第三方 `notesmd-cli`（原 Yakitrak/obsidian-cli，Go 單檔）**只准用 `move`**（rename 連結改寫含 frontmatter 字串,2026-06-13 驗收通過;即上方 `graph-rename.sh` 封的那層）。**`frontmatter --edit` 嚴禁對真實 vault 使用**：實測會把整篇 frontmatter 鍵序重排成字母序、縮排 2→4、**日期加引號（property 型別 date→text 靜默損傷）**——一碰整篇 diff 不可審,且 pre-commit 污染指紋會擋。frontmatter 寫入合法路徑只有：lumos T1（純量/list/decisions）、obsidian `processFrontMatter` eval（白名單外）。驗收證據：MyApp vault 的 `2026-06-13_Yakitrak三題驗收`。


> （另有 2026-08-22 搬入版重申此鐵則，緊接於下；兩版並存）

> ⛔ **禁用 `notesmd-cli` 的 `frontmatter --edit`**(只准 `move`):實測會把整篇 frontmatter 鍵序重排字母序、縮排 2→4、**日期加引號(date→text 靜默損傷)**——一碰整篇 diff 不可審、pre-commit 擋。frontmatter 合法寫入只有 lumos T1 + obsidian `processFrontMatter`。
> body 段落/checkbox/表格 → 用 **Edit**(非 lumos T1 範圍);版本歷史 → git。
> 對抗審計 loop(`pitfalls`/`canary`/`loop`/`code-loop`/`refcheck`/`impact`/`cochange`/`fold-check` 等)→ 見 `lumos-design-loop`、`lumos-code-loop` skill。

### 降級模式（lumos 不可用時）
開頭欄位平常只准走 lumos 指令；`scripts/lumos` 不存在或報錯時才可以直接改，改完用〈Frontmatter 鐵則〉那條 `ruby -ryaml` 巡檢指令驗一次。正文段落任何時候都用 Edit。

### 實戰範例（lumos 為主；body 編輯走 Edit）

> 分工提醒:**讀取 / 巡檢 / frontmatter 寫入 → lumos**;**body 內容(進度段落、checkbox、表格)→ Edit**(lumos T1 只管 frontmatter);**版本歷史 → git**(圖譜同 repo 版控)。

### 開工前：掌握現況
```bash
# 掃進行中的工作(搜 tag);卡住的事沒有專用狀態,看未結案的 Issue
python3 scripts/lumos query --tag status/doing
python3 scripts/lumos query --tag type/issue --active

# 看最近的交接 / 異動
python3 scripts/lumos recent --days 7

# 快速了解某模組現況(節點+鄰居 closet 索引,頭部突顯 ⚠ 合約 — 比 read+outline 強)
python3 scripts/lumos context Systems/Billing
```

### 改完程式碼後：更新圖譜
```bash
# 更新 updated 日期(frontmatter 純量 → lumos)
python3 scripts/lumos set Systems/Billing updated 2026-03-27

# 追加一條 verified_by(frontmatter list → lumos,自動 dedup)
python3 scripts/lumos append Systems/Billing verified_by "[[Verification/2026-03-27_xxx]]"
```
> body 的進度段落、打勾待辦、串接狀態表格 → 用 **Edit** 精準改(這類 body 編輯不是 lumos T1 範圍;真要叫 GUI 給人看才用 obsidian)。

### 查關聯：更新一份筆記後檢查連帶影響
```bash
# 誰引用了這份(反向連結) / 這份連出去的(正向連結)
python3 scripts/lumos backlinks Issues/會員升等降級機制
python3 scripts/lumos links Issues/會員升等降級機制

# 搜相關關鍵字,確認其他筆記是否也要更新
python3 scripts/lumos search "贈獎"
```

### 追溯變更
```bash
# 圖譜同 repo 版控 → 直接用 git 看歷史 / diff
git log --oneline -- docs/myapp-knowledge/Systems/Billing.md
git diff -- docs/myapp-knowledge/Systems/Billing.md
```
> commit 前的本機版本(還沒進 git)→ obsidian File Recovery(obsidian-only,見上節)。

### 健康巡檢
```bash
# 一次到位:orphans / 破連結 / verified_by 同步 / plan_refs 意圖鏈 / 同名守衛 / 鐵則 lint / 合約測試綁定
python3 scripts/lumos doctor

# 資料夾統計 / 最近異動
python3 scripts/lumos stats
python3 scripts/lumos recent --days 7
```
> lumos doctor 涵蓋了舊 obsidian `orphans`/`unresolved` 等;deadends 等 obsidian-only 巡檢才回頭用 obsidian(見上節)。


> （以下為 2026-08-22 搬入版之精簡工作流範例；兩版並存）

### 常見工作流

```bash
# 開工:掌握現況
lumos query --tag status/doing; lumos recent --days 7; lumos context Systems/<模組>

# 改完 code:更新圖譜
lumos set Systems/<模組> updated <日期>
lumos append Systems/<模組> verified_by "[[Verification/<日期>_xxx]]"
# body 進度/表格 → Edit;寫完 → lumos lint <節點>

# 環境變動後:掃該重驗的
lumos stale --match "<變更關鍵字>"
```


---

## 資料夾與位置

### 知識庫位置

- **路徑**：`docs/{project-slug}-knowledge/`（專案 repo 內，隨 git 版控）— 新慣例
- **舊路徑**：`docs/knowledge/` — 舊專案維持相容
- **團隊共用**：clone repo 後用 Obsidian 開啟對應資料夾即為獨立 Vault

### 資料夾結構

```
docs/{project-slug}-knowledge/
├── Projects/          # 專案總覽筆記（一個專案一份）
├── Systems/           # 功能模組 / 系統元件筆記
├── Issues/            # 追蹤中的問題
├── Verification/      # 驗證紀錄（每個功能的測試結果）
└── MOC/               # Maps of Content（索引筆記）
```

### Vault 偵測 / 初始化

```bash
ls -d docs/*-knowledge/Projects/ 2>/dev/null   # 已存在? 存在即 lumos doctor 確認鎖得到
lumos init                                       # 不存在 → 建 5 資料夾 + hooks(改 code 沒更圖被擋);--name 自訂 / --no-hooks 輕量
```
vault 名 = 資料夾 basename,lumos 自動解析。**全程無需 Obsidian**(僅 obsidian-only 功能才註冊,見 `reference.md`)。
> `lumos init` = 專案層(圖譜+該 repo hooks);`lumos bootstrap` = 機器層(clone/skills/全域 lumos,一輩子一次)。


> （以下為 2026-08-22 搬入版之精簡敘述；兩版並存）

### 資料夾 / 位置

`docs/{slug}-knowledge/{Projects,Systems,Issues,Verification,MOC}`(隨 git 版控)。某主題筆記 >5 份 → 建/更新 MOC 索引。


---

## 開頭欄位與標籤

### 標籤慣例

| 類別 | 標籤 | 用途 |
|------|------|------|
| 狀態 | `status/doing` | 正在進行 |
| 狀態 | `status/todo` | 待辦 |
| 狀態 | `status/done` | 已完成 |
| 類型 | `type/project` | 專案 |
| 類型 | `type/system` | 系統元件 |
| 類型 | `type/issue` | 問題追蹤 |
| 類型 | `type/verification` | 驗證紀錄 |
| 驗證 | `status/pass` | 測試通過 |
| 驗證 | `status/pending` | 還沒驗完,或驗了有失敗項目(沒有 `fail` 這個值,失敗另開 Issue) |
| 驗證 | `status/stale` | 曾經 pass 但 `valid_under` 條件已變/`valid_until` 已過，需重跑 |
| 優先 | `priority/P0` | 緊急 |
| 優先 | `priority/P1` | 重要 |
| 優先 | `priority/P2` | 一般 |

### Properties（YAML Frontmatter）慣例

```yaml
---
status: doing
type: project
created: 2026-03-26
updated: 2026-03-26
related:
  - "[[系統A]]"
  - "[[系統B]]"
tags:
  - status/doing
  - type/project
summary: |
  WHY:選了什麼(否決過什麼) [出處:日期與場合] [因:為什麼這樣選]
  RULE:程式看不到的限制 [依據:人] [since:2026-03-26] [retire:when-gone:路徑]
  SEE:[[依賴模組A]]、[[依賴模組B]]
  TEST:通過數/總數(日期) | VERIFY:[[驗證紀錄]]
  DECISION:[日期]決策內容(valid)
verified_by:
  - "[[Verification/2026-04-07_API審計修復]]"
  - "[[Verification/2026-05-04_點數圈存顯示]]"
decisions:
  - content: "決策描述"
    context: "當時的背景／痛點／約束（為什麼非做不可）"
    alternatives_considered:
      - "選項A：說明 / 為何不選"
      - "選項B：說明 / 為何不選"
    why_chosen: "為什麼選了這個（vs alternatives）"
    trade_offs: "犧牲了什麼（成本／彈性／複雜度／學習曲線）"
    decided: 2026-03-26
    valid: true
---
```

### `pitfall_when`（事故語料 pattern-trigger 欄位，供 `lumos impact` 進場自動餵）

事故 Issue 節點（專案踩過、linter 抓不到的具體坑）可加 `pitfall_when` list，讓 `lumos impact`（及 PreToolUse hook）在**碰到符合條件的 code 檔時自動附上該事故**（用編輯工具改檔時附的，改完那一次才看得到；Claude Code 實測，Codex 沒驗）（補 impact「引用該檔的結構節點」撈不到的「跨檔按主題觸發」）：

```yaml
pitfall_when:
  - "glob:**/*Repository*.py"     # 比被碰檔『路徑』(PurePath.match/fnmatch)
  - "content:SELECT\\s.*FROM"     # grep 被碰檔『內容』(re.search;YAML 內 \s 寫兩個反斜線)
```

- 前綴 `glob:`=比路徑、`content:`=比內容;任一命中該事故即相關;新建檔(無內容)只 glob 生效。
- **caveat**:`content:` 避嵌套量詞(`(a+)+$` 對大檔 catastrophic backtracking、python re 無 timeout);`glob:**/x` **不** match 根層檔(要蓋根層用 `glob:*x*` 或兩條)。
- 天花板:trigger 人寫(GIGO)、regex 假陽假陰、命中=「可能相關」非定論(Claude 自己判;改檔時附的要改完那一次才看得到,想在改之前判就先跑 `lumos impact`)。詳見 `Projects/pitfalls事故觸發_計劃`。

### Frontmatter 鐵則（違反 = 圖譜長 ghost 節點或整篇 frontmatter 報廢）

2026-06-10 MyApp 圖譜健檢實際踩雷總結，四條鐵則：

1. **多個 wikilink 必須是 YAML list，一項一連結**。❌ `verified_by: "[[A]], [[B]]"`（單一字串）→ Obsidian 把整串從第一個 `[[` 貪婪吃到最後一個 `]]` 當成**一個**超長連結 → 圖譜長出亂碼灰色 ghost 節點；在 Obsidian 點到該節點還會**自動建立含 `]], [[` 的垃圾檔案**（檔名中的 `/` 切成巢狀資料夾）。✅ 寫法見上方 `related` / `verified_by` 範例。
2. **block scalar（`summary: |` 等）內的 wikilink 不會被索引**。寫在 summary 裡的 `[[X]]` 只是文字，不產生圖譜連結、不算 backlink——要建立關聯必須同時在內文（如「## 相關模組」）或 list 型 property 放一份，否則目標筆記可能變孤兒。
3. **含 `: `（冒號+空格）的長文必須用 block scalar 或引號**。❌ `- content: 處置 SQL: UPDATE ...`（未引號）→ YAML `mapping values are not allowed` → **整篇 frontmatter 解析失敗**，所有 property 查詢對此筆記隱性失效。✅ `- content: |-` 換行縮排放長文。
4. **同一層級禁止重複鍵**。`decided:` / `valid:` 在同一個 decision item 出現兩次 → Obsidian 的 js-yaml 直接整篇 fail（CLI 的 ruby/libyaml 寬鬆放行，**用 CLI 驗過不代表 Obsidian 讀得到**）。

**巡檢偵測指令**（健康巡檢時跑）：

```bash
# 偵測 frontmatter YAML 解析失敗（鐵則 3；macOS 內建 ruby，注意 libyaml 比 js-yaml 寬鬆，過了不代表 Obsidian 過）
ruby -ryaml -rdate -e 'Dir.glob("docs/{vault-name}/**/*.md").each { |p| t = File.read(p); next unless t.start_with?("---"); parts = t.split(/^---\s*$/, 3); next if parts.length < 3; begin; YAML.safe_load(parts[1], permitted_classes: [Date], aliases: true); rescue => e; puts "#{p} -> #{e.message[0,120]}"; end }; puts "scan done"'

# 偵測 Obsidian 端解析失敗（鐵則 3+4 都抓得到；對「有 frontmatter 卻讀不到」的筆記交叉確認）
obsidian vault="{vault}" eval code="app.vault.getMarkdownFiles().filter(f => { const c = app.metadataCache.getFileCache(f); return c?.sections?.[0]?.type === 'yaml' && !c.frontmatter; }).map(f => f.path).join('\n') || '全部可解析'"

# 偵測字串型多 wikilink（鐵則 1）與 ghost 垃圾檔案
grep -rln ']], \[\[' docs/{vault-name}/ --include='*.md' | head
find docs/{vault-name} -name '*\]\]*'
```


> （以下為 2026-08-22 搬入版之精簡四鐵則；兩版並存）

### Frontmatter 鐵則(違反 = 長 ghost 節點或整篇 frontmatter 報廢)

血換來的四條,**不可犯**:

1. **多 wikilink 必須是 YAML list,一項一行**。❌ `verified_by: "[[A]], [[B]]"`(單字串)→ 貪婪吃成一個超長連結 → ghost 節點 + 垃圾檔。✅ list 一項一連結。
2. **block scalar(`summary: |`)內的 wikilink 不被索引**。summary 裡的 `[[X]]` 只是文字;要建關聯必須同時在內文或 list 型 property 放一份。
3. **含 `: `(冒號+空格)的長文必須 block scalar 或引號**。❌ `- content: 處置 SQL: UPDATE`(未引號)→ 整篇 frontmatter 解析失敗、所有 property 隱性失效。✅ `- content: |-` 換行縮排。
4. **同層禁重複鍵**。`decided:`/`valid:` 出現兩次 → Obsidian js-yaml 整篇 fail(CLI ruby 寬鬆放行,**CLI 過不代表 Obsidian 讀得到**)。

> 純量/list/decisions 走 lumos T1 天生避開這些雷;手改 frontmatter 才要盯。巡檢偵測指令見 `reference.md`。

---


以下為 2026-08-05 定版的標籤家族分類（新增 scope/risk/flag 等家族，非重複前述表格，是後續擴充）：

### 標籤家族(2026-08-05 收編定版;值域 lint 自 2026-08-06 硬擋新節點,舊帳不回溯)

| 家族 | 值域 | 語意/消費者 |
|---|---|---|
| `type/` `status/` | enum(status 依 type:system=doing/done/planned/deferred/rejected/superseded/stale;project=todo/doing/done/superseded;issue=open/doing/resolved/done/wontfix;verification=pass/stale/superseded/pending/abandoned;moc=doing/done) | 生命週期;lint 硬擋野值 |
| `priority/` | **P0-P3** | 處理優先級(P0 最急),主用 Issues |
| `scope/` | kebab 值;**值域由專案自己宣告**在 `.lumos/config.json` 的 `scope` 區塊(`{"values":[…],"required":true}`)——宣告了 lint 才唸(沒掛/掛超過兩個/值不在表內都只 warning 不擋),沒宣告=自由值零噪音 | 消費專案=業務域切片(pointsmall/concurrency…);lumos 工具鏈自己=九個研究方向(node-content/retrieval/loop-engineering/agent-dag/evals/guards-gates/stack-knowledge/platform/ux-docs-hygiene,定義與邊界見該圖譜 `Projects/工具分類_計劃`)。★一篇一個主類,真橫跨才第二個★;★feature/ 與 area/ 已凍結,新寫入一律 scope/(讀側仍認舊帳)★ |
| `risk/` | **金流/對外送出/不可逆/守衛面** | Systems 專用;消費者=impact(★2026-08-24 起 RISK·值不再保送必看——降入「守衛面參考」lane 小節;固定席只認 INVARIANT/IRREVERSIBLE+事故★)+design-loop light 硬否決 |
| `flag/` | 小寫語意標;已知有效:do-not-modify/security-relevant/depends-on-claude-code-internals/depends-on-obsidian-internals | 節點級警示,AI 讀 |

- **這些是寫給 AI 看的**(2026-08-05 Enzo 定調):context 頭部自動攤出 type/status 以外全部家族——寫了就會被進場讀到,不用重複進 summary。
- summary 的 `FLAG:` 行=語意類別,只收 TECHNICAL/DECISION/ORIGIN 三值(敘述內容照紀律範本的前綴分類寫);與 `flag/` tag 家族是兩回事。


加 tag 用指令(一次一個):

```bash
lumos append <節點> tags <值>
```


---

## 摘要區塊

### 先分「程式碼推不推得出來」（2026-09-21 起；2026-10-01 起改成格子寫法）

**分類規則的唯一來源是紀律範本** `scripts/templates/graph-discipline.md` 的〈寫筆記時〉一節（前綴、核心一句、必有鍵那張表），它會被注入每個專案的 CLAUDE.md，所以動筆時本來就在眼前；skill 裡不放複本（`t_note_convention_single_source` 擋第二份定義）。**這一節不重寫那張表**，只補範本放不下的細節：鍵的意思、值怎麼寫、撤除條件與作廢。要改規則本身，改範本，不要改這裡。設計與理由：[[Projects/筆記格子寫法與過期檢查_計劃]]。

判準一句話：**程式碼推不推得出來，不是重不重要**。程式碼查得到的現況描述別抄，抄了就會過期。

### 格子的細節（範本表格的補充）

- **欄位**：只有白名單裡的鍵才算欄位；其他方括號（`a[0:3]`、`[RFC:9110]`）是正文。冒號收半形與全形，冒號後的空白不算進值；英文鍵名不分大小寫。行內程式碼（成對反引號）裡的方括號不算欄位。
- **核心一句**：整行去掉前綴與所有欄位之後剩下的文字；冒號後有東西卻沒有核心一句算缺。冒號後什麼都沒寫的骨架行（任何前綴）不算違規，lint 也不唸。
- **值**：可以含成對的方括號（`[[連結]]`、`[0-9]`、`app/[id]/page.tsx`）；指令裡有單獨的方括號，就把整個值用反引號包起來。`[test:]` `[test-gone:]` `[applies:]` `[不適用:]` `[不選:]` `[同族:]` 可以寫多次，其他鍵寫兩次算寫錯。
- **日期**一律 `YYYY-MM-DD`。
- **鍵的意思**：`[出處:]`=這句話從哪來（日期加對話、審查、事故）；`[因:]`=為什麼；`[依據:]`=誰或什麼規定了這條限制；`[來源:]`=這個現況值從哪裡觀測；`[confirmed:]`=最後一次確認還成立的日期（RULE 與 FACT 共用）；`[recheck:N天|N週|N月]`=FACT 多久要重新確認（沒寫照來源預設：生產 30 天、資料庫／外部／部署 90 天、人工 180 天）；`[防回歸:無 <理由>]`=PITFALL 真的沒有測試也沒有重現指令時，老實寫出來；`[test-gone:名稱@提交]`=綁的測試已經刪了（提交編號選填、只當線索，有寫就至少 7 碼十六進位），不算防回歸，名稱還指得到真測試時推送會擋；`[觸發:]`／`[applies:]`=這條教訓在什麼情況適用；`[不適用:]`=什麼情況不適用（可重複）。PITFALL 兩邊都沒寫、或教的是改測試／改預期值／略過而 `[不適用:]` 沒點名「測試抓到真 bug」，提交時提醒不擋（開關 `note_shape.lesson_hints`：warn／off）。
- **撤除條件 `[retire:]`**（RULE 必有，一行一個）：
  - 事件：`when-file:路徑`、`when-symbol:路徑::名稱`、`when-test:路徑::名稱`、`when-status:節點=值`、`when-gone:路徑[::字串]`——跟回頭條件同一套條件語法；符號與測試必帶路徑。條件因為某次推送成立，那次推送會被點名。回頭條件另有的 `when-changed`（綁程式本體指紋）不收進撤除條件：程式改了不等於限制消失。
  - 度量：`度量 <閘>.<種類> <比較> <整數> 近<N>週`，閘取已知閘清單、種類只收 blocked／warned／skipped-env／hinted／acked，比較收 `<` `<=` `>` `>=` `==`，N 是 1 到 8。
  - 人裁：`人裁`，另必寫 `[until:日期]`，到期提醒。
- **作廢**：加 `[status:superseded]` 就必寫 `[被取代:…]`，值是 `[[節點]]`、全域決策編號 `節點路徑#dN`（`decision-add` 會印），或 `無 <理由>`（限制自然消失、沒有接手的）。節點開頭 `decisions:` 裡的決策翻案照舊用 `lumos decision-supersede`。
- **SEE**：只放連結的 DEP/FLOW 改寫成 `SEE:[[A]]、[[B]]`；連結之間可以用 見、→、、、逗號、分號、與、和、及、｜ 分隔。別名 `[[X|…]]` 與段落 `[[X#…]]` 不收（別名裡能夾帶現況句，同 FLOW/DEP 只放連結的判法）；SEE 夾了句子提交時會被擋。

### summary 欄位（中文結構化摘要）

**所有 Systems 和 Issues 筆記必須有 `summary` 欄位。** 讓 Claude Code 掃一眼 frontmatter 就掌握模組全貌，不需要讀完整篇筆記。

分類用的前綴（WHY、RULE、PITFALL、FACT/FLOW/DEP、SEE）看範本那張表；其他符號：

| 符號 | 用途 | 範例 |
|------|------|------|
| `AUTH:` | 認證方式 | `HMAC-SHA256`, `JWT` |
| `KEY:` | 新寫只用於合約行；舊筆記的 KEY 不用追改 | `KEY:★INVARIANT★ 自動型只派V` |
| `TEST:` | 測試狀態 | `12/12通過(2026-04-07)` |
| `VERIFY:` | 驗證紀錄連結 | `[[2026-04-07_API審計修復]]` |
| `DECISION:` | 重大決策（簡版） | `[日期]內容(valid/superseded)` |
| `FLAG:` | 語意標記 | `TECHNICAL`, `DECISION`, `ORIGIN` |
| `→` | 流程方向 | `A→B→C` |
| `｜` | 分隔同類項目 | `A｜B｜C` |
| `,` | 分隔同欄細項 | `a,b,c` |
| `(valid)` | 現行有效 | |
| `(superseded)` | 已被取代 | |
| `★INVARIANT★` | KEY 行前綴：業務合約，改動 = breaking | `KEY:★INVARIANT★ 自動型只派V` |
| `★DEBT★` | KEY 行前綴：已知偶然行為，可改不算 breaking | `KEY:★DEBT★ RetentionDays=7寫死非設定` |

不同筆記類型的重點：
- **Systems**: WHY + RULE + PITFALL 為主；只放連結的寫 SEE；程式碼查得到的現況一律不寫，程式碼答不了的照範本帶 `[來源:…]` `[confirmed:]`
- **Issues**: FLAG + PITFALL + DECISION（標記、踩過的坑、決策）
- **Verification**: TEST + VERIFY（測試結果、驗證紀錄）

### ★已結案的 Issue:body 開頭必須有結案橫幅★(2026-08-13 立,血換的)

`status: done/resolved` 的 Issue 節點,**body 第一段就要寫「已結案 + 一句修法 + 一句實證」**,
並標明「以下症狀/根因是當時的排查紀錄,不是現況」。

**為什麼不能只靠 frontmatter**:`status` 與 summary 的 `FLAG:✅已結案` 只在
`search`/`context` 看得到;**`lumos show --body-only` 刻意剝掉 frontmatter 與 summary**,
從 body 讀的人完全看不到結案訊息——長節點尤其危險(排查紀錄動輒上百行,
修法與驗證埋在後半)。

★實際事故(2026-08-13)★:`Issues/註冊來源空白_storeCode模組層凍結`(body 220 行)
兩層結案標記都在(`status: done` + `FLAG:✅已結案`),但讀者跑
`show --body-only | head -45` 只看到「症狀:34.7% 註冊來源為 NULL、7/16 起每天發生」,
**把兩週前就修好並驗證過的問題當成正在發生**,並據此對使用者做出錯誤的資料判讀。
修法(A/B 對照實證)與結案結論全在第 130 行之後。

橫幅最小內容:

```markdown
# <標題>

> ## ✅ 已結案（<日期>）— <修法一句話>
>
> <修法做了什麼>。**<實證形式>**：<關鍵對照數據>。
> 詳見下方〈X〉〈Y〉節。
>
> ⚠ <殘留限制/仍需知道的事,若有>
>
> ★以下「症狀 / 根因」是**當時的排查紀錄**,不是現況。★
```

⚠ **這是第二道保險,不是主要解法**。主要解法是**進場走 `search → context`**,
別拿 `show --body-only` 當「快速看一下」——那個旗標的用途是讀全文,且**不要截斷**。

---


---

## 合約性標記與合約鏈

### ★INVARIANT★ / ★DEBT★ 合約性標記（合約 vs 偶然）

Systems 節點記錄的是「做完的功能描述」（現在是什麼），天生分不出哪些行為是**合約**（改了 = breaking）、哪些是**偶然**（實作副產物，可隨意改）——未來修改者只能猜。解法是 KEY 行的合約性前綴（2026-06-12 Sonnet 對抗審計選定：**不開「需求與邊界」H2 段**——那會是繼 KEY 行 / decisions[] / DECISION: 行之後第四個放不變量的位置，多軌必漂移；收進既有 KEY 行單一位置）：

- `KEY:★INVARIANT★ ...` — 業務合約。改動此行為 = breaking change，動之前必須先翻 decisions[] 確認意圖
- `KEY:★DEBT★ ...` — 已知偶然行為（實作副產物 / 暫定值 / 寫死常數）。可重構，不算 breaking
- **未標 = 未聲明**（合約性未知，動之前自行判斷）。不回溯大掃除；動到節點時若當下脈絡足以判定，順手補標
- **不確定就不標**（寧漏勿錯，同 L3 confidence 0.7 哲學）。**嚴禁從現況 code 反推「應該是合約吧」**——把偶然行為合約化會鎖死重構，比沒標更毒。只有對話中業務語意明確、或 decisions[] 已載明意圖的行為，才配 ★INVARIANT★（例：decisions 標「暫定，待業務確認」的行為 = ★DEBT★，不是 ★INVARIANT★）
- **跨專案級不變量不在這裡標**：屬核心業務規則（引用密度 ≥2 專案）→ 走 lumos-core-knowledge 升格紀律，專案 KEY 行留 `CORE:` 指針，不留快照
- 慣例起源範例：某筆記的 `KEY:★INVARIANT★ 自動型流程只允許 X、不得走 Y`（合約性標記常自發長出，本規範把它 codify 成統一格式）

### ★INVARIANT★ → `[test:]` 綁定（合約即測試，2026-06-14 機制；doctor Check T 強制）

★INVARIANT★ 只是「宣稱」，沒有可執行證據就還停在「形式為真」（讀 code 看得出）而非「驗到真」（真跑會綠）。**每條 ★INVARIANT★ 在行尾加 `[test:方法名]`**，認領一個真實存在的測試方法：

```
KEY:★INVARIANT★ 點數不足 → INSUFFICIENT_POINTS,在扣點/寫 Registration 之前擋下 ... [test:ActivitySignupInsufficientPointsRejected]
```

- **doctor Check T 強制**：`lumos doctor` 把每條 ★INVARIANT★ 對到一個真實的測試方法(C# 認 xunit `[Fact]/[Theory]/[SkippableFact]`、NUnit `[Test]/[TestCase]/[TestCaseSource]`、MSTest `[TestMethod]/[DataTestMethod]` 與名字以 Fact、Theory 結尾的屬性;自訂屬性要專案自設 `test.method_regex`)（`discover_test_methods` 認真方法，**非子字串比對**——綁到散文/工具方法/拼錯 = 偽證據,擋）。裸合約（沒綁）也擋。
- **① 先判平台（綁 [test:] 的第 0 步;單技術棧專案可略過）**：問「這條合約由**哪個平台/repo 的測試**驗?」——
  | 情境 | 綁法 |
  |------|------|
  | 同 repo 單技術棧(多數專案) | 裸 `[test:名]`(現況) |
  | **單一圖譜記錄的系統橫跨多技術棧 / 多 repo**(前端 App 一個 repo、後端 API 另一個 repo,共用同一圖譜) | `.lumos/config.json` 用 `platforms` map(各平台指 profile + root),綁 **`[test:平台:名]`**、`guard bind/scaffold --platform <平台>`。合約講**哪一端的行為就綁那一端的測試**(如後端合約 → `[test:<後端平台名>:…]`),別把它硬綁到另一端的測試(會變偽證據/套套邏輯) |
  | 合約由 **UI E2E** 驗(點擊流程/跨畫面/真機或瀏覽器,非單元) | 該平台 profile 用 **`maestro`**(mobile)/**`playwright`**(web),綁 flow `name:` / `test('id')`(見文末 test_profile 段) |
  - 判不準測試在哪個平台就**別亂綁**——先確認測試真的在哪、config 有沒有該平台(缺就先補 `platforms`)。詳見 [[Systems/test-profile-multiplatform]]。
- **② 三種 guard（在選定平台內,選最能「驗到真」的那種,別寫套套邏輯）**：
  | 類型 | 專案 | 何時用 | gate |
  |------|------|--------|------|
  | 純函式 | `MyApp.Tests` | 載重**公式**(累點/單次上限) | ubuntu 真跑,dev+prod+PR |
  | 行為整合 | `MyApp.IntegrationTests` | **拒絕路徑**零寫入(點數不足/超賣) | lab deploy 真跑(帶 DB secret) |
  | 狀態驗證 | 同上 | 真寫入 → **讀回 DB 斷言落地值**(累點真加對 AccountBalance、Complete↔Void 淨零) | 同上 |
- **誠實鐵則（B3/B4 教訓）**：守衛**不可靜默跳過**。唯一合法 skip = 本機/PR 無 `DB_CONNECTION_STRING`(整段 SkippableFact skip)。其餘「比率過期/種子取不到/schema 變更」一律 `Assert.True(...)` **大聲失敗**——否則守衛悄悄變儀式,綠燈但什麼都沒驗。純規則的套套邏輯測試(讀 code 就看得出對錯)不算數,要驗 service→repo→SQL→DB 真落地。
- **lab2 = 測試庫**：整合/狀態守衛用全新唯一測試會員,`finally` 依 CustNo 全刪,不留痕。不要把 lab2 當正式機綁手綁腳。
- **不重複**:guard 怎麼寫的細節 / lab CI 真機證據,寫進對應 `Verification/2026-06-14_lumos_*.md`,KEY 行只留 `[test:]` 指針。流程已知限制見 [[2026-06-14_lumos_guard審計_已知限制]]。

### ★INVARIANT★ → `[kill:recipes]` 殺傷力驗證（第三級，選配，2026-07-10）

`[test:]` 證保鑣存在、`[audit:]` 審保鑣合格——都沒真打一拳。高風險/金流合約建議補第三級：

```bash
lumos guard kill-add <node> "<KEY子字串>" --file F --old X --new Y --note "業務上壞了什麼" [--covers 題目id,…] [--try]   # --try 寫完當場只跑這一條
lumos guard kill <node> [--id <短身分>]   # 沙盒(worktree)真弄壞 → 綁定測試必翻紅;survived=稻草人 rc1
```
- **`--covers`(2026-10-01,[[Projects/併發與效能表態要合約背書_計劃]])**:宣告這條壞法涵蓋哪幾題要背書的棧別檢核題(`java-concurrency`、`swift-concurrency`、`sql-transaction`、`sql-nplus1`、`cs-data`、`node-data`、`java-data`)。同一條配方(同筆記、同 invariant、同 file、同 old)已存在時,`--new` 相同、`--note/--platform/--test` 沒帶或跟既有相同 → 只把 covers 換成這次的清單;其他情況照舊擋。這幾題表態 satisfied 時,寫表態那一刻工具會在本機讀 kill-log 算背書:破壞測試那次的 HEAD 要對被表態的版本有效(同一版或只差簿記檔)、涵蓋這題的配方沒有任何一次 survived、而且至少有一次非弱的 killed(整套一起跑、flaky 平台、筆記沒提交就跑都算弱)。沒有背書只在推送前提醒一行,不擋。
- **怎麼拿到背書(補救順序)**:寫次數或併發測試 → 在管那支檔的筆記寫一條 ★INVARIANT★(若還沒有)→ `lumos guard bind` 綁上測試 → `guard kill-add --covers <題目id>` → 把測試、程式、含配方的筆記一起提交(要壓提交就先壓)→ `guard kill`(環境失敗就修好環境在同一版上重跑)→ 重表態。
- **併發測試怎麼寫才咬得住**:用同步起跑(barrier)讓請求同時撞進關鍵段;斷言最終狀態(成功幾次、餘額多少),不斷言花了多久;最穩是在讀與寫之間留一個測試專用的暫停點,強制製造交錯。配方拿掉鎖、交易、唯一鍵或冪等檢查。偶發才紅的測試破壞測試抓不準,別拿來背書。**每一筆回應都要歸類**:成功、預期中的拒絕(例:庫存不足回 409),其餘(5xx、逾時、例外、錯誤碼不對)算歸不了類,斷言歸不了類 = 0 再看最終狀態——只看最終狀態,大半回 500 也照綠。C# 起跑閘用共用的 `TaskCompletionSource`(只保證放行前沒人進關鍵段、不保證到齊),不用 `Barrier`。範本:kotlin-idioms T4〈測試:並行請求每筆回應都要歸類〉、csharp-idioms T5。
- **效能怎麼寫才咬得住**:斷言次數不斷言毫秒——查詢次數、對外呼叫次數、一次載入的筆數;資料量從 10 變 100 時次數不變。配方把批次改回逐筆。絕對延遲(p95 之類)不收當背書:寫成 `RULE:` 加 `FACT:[來源:生產]`,交給固定機器的效能 CI 或監控。
- 壞法**從業務行為推導**（「驗章短路成恆真」），不從實作反轉；跑測試的指令由 `.lumos/config.json` 宣告（多平台 `platforms.<名>.run_cmd`、單平台 `test.run_cmd`，含 `{method}` 佔位）。Gradle 多模組專案、或 iOS 專案裡有好幾個 Swift 套件，每個模組的測試指令不同時，在同一層多寫一張模組指令表 `module_cmds`，`guard kill` 會照配方綁的測試所在的模組換指令——寫法與限制見下面〈多模組專案依模組選測試指令〉。
- 八態（2026-07-29 oracle 品質包升級七態；2026-11-14 改動選擇點加 `skipped`）：**`killed`＝強證據**（綁定測試名與失敗標記鄰近共現，且標記不落在名字串內）／**`killed_unattributed`＝弱證據**（紅了但歸因不到綁定測試，可能是編譯錯/環境掛，印警告建議 run_cmd 加 filter）／**`timed_out_weak`＝弱證據且不計 killed**（刻意變更：掛掉可能是環境非變異）／`survived`（稻草人）／`drifted`（配方漂移重寫）／`abort`（baseline 就紅）／`error`／`skipped`（只在呼叫端傳了 stop_group_on 時出現：同一組已有決定性結果就略過，不算進 rc）。
- rc 優先序：survived→1；drifted/abort/error→2；**全部弱證據→1**（沒有任一條被證實咬住，不得以 rc0 報成功）；有強殺且無錯→0。摘要「咬得住」只配全強殺，混弱證據改印「強殺 X / 弱 Y」。留痕進殺傷力帳(`lumos ledger cat kill`)，`lumos gov` 可查。
- 天花板：證「接得住這條壞法」不證「接得住所有壞法」；沙盒只隔離程式碼不隔離 DB——只對自我清理的測試跑。

#### 多模組專案依模組選測試指令（`module_cmds`，2026-12-15）

Android 專案拆成多個模組時，每個模組跑測試的 Gradle 任務都不一樣，平台只有一條 `run_cmd` 時別模組的測試一律「找不到」。平台設定可以多寫一張表：鍵是模組資料夾，值是那個模組的指令。筆記裡的 `[test:]` 照舊只寫測試名，工具自己從測試名找到測試檔、認出模組、換指令。主說明在 [[Systems/test-profile-multiplatform]]。

```json
{"platforms": {"android": {"profile": "kotlin-junit", "root": ".",
  "run_cmd": "./gradlew :app:testDemoDebugUnitTest --tests '*{method}'",
  "module_cmds": {
    "core/money": "./gradlew :core:money:test --tests '*{method}'",
    "payments/legacy-pay-impl": "./gradlew :legacy-pay:testDebugUnitTest --tests '*{method}'"}}}}
```

單平台寫法把它放在 `test.module_cmds`。

**iOS：一個 Swift 套件當一個模組**（2026-12-23，[[Projects/iOS多模組依模組選測試指令_計劃]]）。常見的樣子是一個 Xcode 專案加好幾個本地套件，兩邊都有測試。鍵是直接放著 `Package.swift` 的資料夾：

```json
{"platforms": {"ios": {"profile": "swift-xctest", "root": ".",
  "run_cmd": "{LUMOS} xcodebuild-test --scheme App --destination 'platform=iOS Simulator,name=iPhone 17e' --test {method}",
  "module_cmds": {
    "Packages/Pay": "swift test --package-path Packages/Pay --filter '[./]`?{method}`?(\\(|$)'",
    "Packages/Ui": "cd Packages/Ui && {LUMOS} xcodebuild-test --scheme Ui --destination 'platform=iOS Simulator,name=iPhone 17e' --test {method}"}}}}
```

- **指令在平台根執行**，所以指令裡的路徑跟鍵一樣從平台根寫起；`root` 是 `ios` 時寫 `Packages/Pay`，不寫 `ios/Packages/Pay`。
- **不用 iOS 專屬介面的套件用 `swift test`**：不開模擬器、比較快。篩選寫成上面那樣（JSON 裡反斜線要寫兩個），無參數、帶參數、反引號名稱的 Swift Testing 測試與 XCTest 方法各對到一支。名稱裡的正規式字元（`|`、`(` 這類）工具會替你跳脫。
- **只支援 iOS 的套件（用到 UIKit 這類）不能用 `swift test`**，它在 Mac 上編譯會失敗；照 `Packages/Ui` 那一列，先進套件資料夾再叫 `xcodebuild-test`。
- **叫 Xcode 跑測試用轉接指令 `xcodebuild-test`**（2026-12-24，[[Projects/iOS測試照名字自動對到完整名稱_計劃]]）。Xcode 的篩選要「測試模組/類別/方法」，合約只寫方法名；這支指令先叫 Xcode 列出測試，自己對到完整名稱，再只跑那幾支。各道檢查都讀得懂它的結果：
  - `--scheme`、`--destination`、`--test` 都必填；另可給 `--project` 或 `--workspace`，其餘的 xcodebuild 參數接在 `--` 後面。`-quiet`、`-only-testing`、`-resultBundlePath` 這類由工具自己管的不能給。
  - **同名的測試全部要通過才算綠。** 有任何一支被跳過、在測試計劃裡關掉、標成已知問題，或名字沒對到，都算「沒跑成」：合約測試閘擋下，規格閘判證不出，`guard kill` 記錯誤而不是抓到。
  - 帶參數的測試只有部分輸入被跳過時，這支指令看不出來，照樣算通過；Xcode 平行跑時合約測試閘看得到，會擋。
  - `{LUMOS}` 會換成正在跑檢查的這支 lumos，**不要包在引號裡**（健檢會點名）。
  - **不要把 `bound_tests.parallel` 調大**：同一個建置資料夾同時建置兩次，Xcode 會說資料庫被鎖而失敗。
  - 每支測試多列一次清單，小套件約 2 到 5 秒。
  - **專案有用到網路上的 Swift 套件時，第一次下載前 Xcode 可能跳出鑰匙圈授權視窗**，沒人按就一直等。套件都是公開的，可以在指令最後加 `-- -packageAuthorizationProvider netrc`，改成不讀鑰匙圈。
- **直接寫 `xcodebuild test … -only-testing:模組/類別/{method}` 照舊能用**，但一條指令只跑得到一個類別；建議換成上面那條。
- **綁到停用、跳過、取消或標成已知問題的 Swift 測試，合約測試閘會判「證不出」**（2026-12-26，[[Projects/iOS綁到停用測試要擋_計劃]]），直接寫 `swift test` 或 `xcodebuild` 也一樣。說明會附那一行輸出與修法。
  - **有三種看不到、照樣判綠**，因為輸出裡沒有線索：整套跑時，停用的是有顯示名稱的測試（`@Test("…", .disabled())`，指令加 `-v` 就看得到）；單支跑時，只連到有顯示名稱而且通過的別支；參數化測試有輸入被取消（平行跑的 Xcode 除外）。
  - 綁 XCTest 時 `swift test` 不要加 `--parallel`：它不印 XCTest 的結果，通過的也會被擋。
  - 單支跑只看到別支的結果也會擋：綁的那支多半沒編進來，或 `--filter` 連到名字相近的測試。
- **以前照 `lumos init` 的提示設過 `swift test` 的專案要自己換篩選**：結尾是 `(\\(\\)|$)` 的，帶參數的測試會跑 0 支；`{method}` 前後沒有 `` `? `` 的，反引號名稱會跑 0 支。換成上面那條。工具不替你改設定。

**新專案:`lumos init` 會先列出模組資料夾**（2026-12-19）。專案還沒有設定檔、判成 Android、而且往下找到兩個以上的模組資料夾時，設定骨架多一個鍵 `_module_cmds_骨架`：每個模組資料夾一列，指令留著 `YOUR_MODULE` 佔位。這個鍵以底線開頭、載入時不讀，**不生效**；工具只列資料夾，不替你填 Gradle 路徑與任務名（模組可以在設定檔改位置，上例的 `:legacy-pay` 就不在同名資料夾）。照骨架 `_請先確認` 的說明做：

- `run_cmd` 是**沒列進表的模組**用的指令：先把它的 `YOUR_MODULE` 換成最主要那個模組的 Gradle 路徑（通常是 app）。
- 其他有測試的模組各搬一列到 `test.module_cmds`（多平台是 `platforms.<平台>.module_cmds`），`YOUR_MODULE` 換成那個模組的 Gradle 路徑；純 Kotlin、Java 的模組任務改成 `test`。
- 搬完把 `_module_cmds_骨架` 整個刪掉。
- Gradle 專案放在子資料夾、而且往下正好只有一個時，骨架直接用多平台寫法把那個平台的 `root` 指過去；找到兩個以上不替你挑，說明欄列出候選。
- 純 JVM 的多模組專案不列骨架（頂層的 `./gradlew test --tests` 本來就會跑所有模組）；模組超過 200 個只列照名字排序的前 200 個，說明欄會講；離平台根超過六層的不列、也不講。

已經有設定檔的專案 `lumos init` 不碰。漏寫由 `lumos doctor` 的「Android 測試設定」段點名（只提醒、不擋、不算進問題數）：指令還留著 `YOUR_MODULE`、指令以 `./gradlew` 開頭而平台根底下沒有 `gradlew`、有兩個以上「有單元測試資料夾」的模組沒列進表、表有錯。專案確定只測一個模組時，最後那一行會一直在。

**誰會照表換指令**：推送前的合約測試閘、規格閘、代碼審修正關卡、`lumos guard kill`，以及選擇點（`lumos choice-kill`）與人裁（`lumos situation-rule`）。選擇點與人裁的事前檢查與實際執行看的是同一條指令：測試在表內模組就用表裡那條，其餘用平台的 `run_cmd`。

**寫表的規矩**（寫錯會在載入時被點名，標準錯誤印一行「⚠ 」開頭的警告）：

- **鍵是資料夾，不是 Gradle 模組路徑**（Swift 是套件資料夾，不是套件名或 scheme）。寫 `core/money`，不寫 `:core:money`；模組另外指定了資料夾時（上例 `:legacy-pay` 在 payments/legacy-pay-impl）寫資料夾。鍵含冒號算錯。
- **鍵從平台根寫起。** Gradle 專案放在平台根底下的子資料夾時要帶那一段，例 `android/core/money`。
- **鍵相對平台根，別的設定從 git 根寫起。** 實機驗收的 `app_dirs`、效能結果資料夾（`results_dirs`）、選擇點略過資料夾（`choice.skip_dirs`）都從 git 根寫起；平台根在子資料夾（例 `root` 是 `android`）時兩種寫法差一層——表裡寫 `core/money`，那幾個設定寫 `android/core/money`。工具不替你轉換。
- **鍵指的資料夾裡要直接放著建置檔**：Gradle 是 `build.gradle.kts` 或 `build.gradle`，Swift 是 `Package.swift`。 寫成沒有建置檔的上層資料夾（寫 `core` 而模組在 `core/money`）算錯。
- **鍵的大小寫與 Unicode 寫法要跟磁碟上的資料夾名逐字相同。** 不同會被點名，訊息給出磁碟上的寫法。只差 Unicode 組合寫法時（兩串字看起來一樣），訊息建議把資料夾改成只用英數字的名字——設定檔跨機器共用，同一個資料夾在不同機器上的寫法可能不同，照本機的寫法改不保險。「是不是只差寫法」用 Unicode 官方的不分大小寫比對來認（不是只轉小寫），少數轉小寫後會變形的字也對得起來。建置檔查不到而且資料夾進不去（這一層或上層沒有進入權限）時，訊息講「讀不到資料夾」，不講「沒有建置檔」；資料夾只是不能列、建置檔拿得到時照過。訊息裡看不見的字、像一般空白的字（不換行空白、全形空白這類）會印成 `\uXXXX`（超出基本平面的字是 8 碼的 `\UXXXXXXXX`），看到這種寫法就是鍵裡夾了那個字。
- **模組的建置檔要用預設檔名**（`build.gradle.kts` 或 `build.gradle`；Swift 是 `Package.swift`，只有 `Package@swift-6.0.swift` 這種帶版本檔名的資料夾不認）。建置檔另外取名的模組：它自己列在表裡會被點名「沒有 Gradle 建置檔」；它沒列、而它的上層資料夾在表裡時，它的測試會被當成上層模組的、用上層的指令跑：上層那條指令帶 `{method}` 時，結果是找不到測試而紅；上層那條是整套跑（不帶 `{method}`）時，結束碼 0 就判綠，那支測試其實沒被跑到——這是已知限制。出口：改回預設檔名，或不要把它的上層列進表。
- **鍵不能經過符號連結**，要寫實際的資料夾。
- **有表必有 `run_cmd`。** 表只列例外的模組；沒列到的模組與不屬於任何模組的測試用平台的 `run_cmd`。不支援只寫表。
- **能寫表的 profile 有三種**：`kotlin-junit`、`java-junit`（看 Gradle 建置檔）與 `swift-xctest`（看 `Package.swift`）。
- **多平台設定下 `test.module_cmds` 不生效**：寫了 `platforms` 之後最上層 `test` 整段都不生效，這個鍵也一樣；載入設定時會在標準錯誤提醒一次（只提醒、不擋），看到就把表搬到 `platforms.<平台>.module_cmds`。
- 值裡沒有 `{method}` 不算錯，代表那個模組整套跑。
- 工具不替你拼任務名，也不檢查鍵跟指令裡的模組路徑對不對得上；指令寫錯的結果是那條指令找不到測試，合約測試閘會判紅或證不出。

**表寫錯會怎樣**：那個平台的綁定測試全部判「證不出」（說明以「模組指令表:」開頭、點名是哪個鍵錯在哪），高風險推送擋到修好為止；`guard kill` 對那個平台的配方各記一列錯誤。這幾條路上別的平台照常。選擇點與人裁不一樣：`lumos choice-kill` 是開跑前整次擋下（這次的守衛測試所屬的平台有一個表有錯就不跑、不寫帳、結束碼 2，別的平台的行這次也不跑）；`lumos situation-rule` 是事前拒絕（殺傷力沒跑、計劃沒動）。兩者的訊息都以「模組指令表:」開頭、點名平台與那句錯誤，修好設定再跑。

**同名測試**（同一個測試名在專案裡有好幾份）：

- 全部在沒列進表的地方：只跑一次 `run_cmd`，跟沒有表時一樣。
- 全部在表內的模組：合約測試閘每個模組的指令各跑一次、有一條紅就紅；`guard kill` 不跑那條配方、記錯誤，請把其中一支改名（殺傷力驗證要一支明確的測試，工具不替你挑）。
- **一半在表內的模組、一半在沒列進表的地方：那支測試判證不出**，`guard kill` 同樣記錯誤。「沒列進表的地方」包含沒列的模組、平台根自己的測試資料夾、專案裡的整份副本（例如放在專案資料夾裡的另一棵工作樹）、`buildSrc`、用 includeBuild 收進來的建置。訊息會列出兩邊的資料夾與檔。出口三選一：
  - 把那個模組列進表（includeBuild 收進來的建置也可以列，指令寫成帶建置名的任務路徑）；
  - 把其中一支測試改名；
  - 把副本移到平台根以外。
- 選擇點與人裁遇到同名落在多個模組的測試：`lumos choice-kill` 不擋整次執行，那支測試不跑、開跑時在標準錯誤提醒一次，被它守而沒被別支測試殺掉的壞法記成「跑不出結果」（原因以「模組指令表:」開頭）；`lumos situation-rule` 事前拒絕。出口都是把其中一支改名。

**`guard kill` 的差別**：

- 原本每個平台一組，現在每個「平台加模組」一組，各量各的基準；同一個平台的各組依序共用一棵隔離工作樹、只換指令（每組各開一棵等於每組從頭建置），平台之間不共用。依序跑，組多只會跑得久。工具不設組數上限、不替你開建置快取；要快取自己把 `--build-cache` 寫進指令。
- 結果列與殺傷力帳本（`lumos ledger cat kill`）的平台欄照舊是原平台名，用了模組指令的列多一欄 `module`。配方裡自己手寫 `module` 欄不算數。沒有表的專案一欄都不多。
- 配方的平台欄與 `--platform` 只認設定裡宣告的平台名，指不到某個模組。
- **`--keep-worktree` 每個平台留一棵樹**（中途因樹不乾淨或起點提交變了而換樹時多一棵）：裡面混著這個平台各組的編譯產出，不是單一組的現場；要看單一組的現場，只跑那一組（`guard kill --id …` 或 `choice-kill --only <檔>:<行>`）。每棵是整個專案的一份加編譯產出，各在主倉庫多一筆工作樹登記。清法：`git worktree list` 找出來，`git worktree remove --force <路徑>` 逐棵清。

**選擇點（`lumos choice-kill`）的差別**：

- 有守衛測試分到模組時，開跑會印一行「依模組分組:平台 X 模組 Y N 支測試;…」，可以用它確認換指令有沒有生效。
- 一行的守衛測試分在多個組時，要每一組都跑完才有判定。被 `--max-seconds` 或中斷截斷時，這種行前面幾組的結果不留、下次整行重跑；收尾會點名這些行並印可照抄的 `lumos choice-kill --only <檔>:<行>`，一次跑一行；單獨跑仍跑不完就調大 `--max-seconds`。
- 治理帳的選擇點事件，用了模組指令的多幾個欄位（`killing_module`、`modules` 等，有才寫）。第一次寫表、把測試搬到別的模組、或改了表裡那條指令之後，受影響的行舊的「存活」紀錄不沿用、會各重跑一次。
- 已經用「每個模組設成一個平台」繞法的專案可以改成表。

**工具退版前的自查**（lumos 退回沒有這個功能的版本時，留著的 `module_cmds` 會被舊版安靜忽略）：打開自己的 `.lumos/config.json`，平台的 `run_cmd` 沒有 `{method}`、而且寫了 `module_cmds` 的專案要先處理——舊版對表內模組的測試會跑平台那一整套、結束碼 0 就判綠，那支測試其實沒被跑到，而且沒有任何提醒。出口是先把平台指令改成帶 `{method}`（模組少的專案也可以改回每個模組一個平台）。平台 `run_cmd` 帶 `{method}` 的專案退版後是表內模組的測試回到「找不到」，會紅、不會假綠。

### ★INVARIANT★ → `[audit:]` 獨立合法性審計（合約即外審，2026-06-18 機制；doctor Check T 強制）

`[test:]` 證的是「程式**有沒有照規則做**」(verification);它證不了「這條**該不該**是不可改的鐵則」「綁的測試**夠不夠格**(會不會是同源套套邏輯)」。這兩個判斷**沒有標準答案**,而 2026 maker/checker 共識(治理日報 6/17)說得很白:**讓提出者自己評必手下留情**。所以:

> **每條 ★INVARIANT★ 一旦綁了 `[test:]`(視為宣告完成),其「合法性」必須由一個*無對話脈絡的獨立 agent* 判過並通過,在行尾留 `[audit:模型/日期]`。** doctor Check T 對「綁了測試卻沒 `[audit:]`」報**未審**(`--ci`/`--strict` 下擋)。

```
KEY:★INVARIANT★ 點數不足 → INSUFFICIENT_POINTS,扣點前擋下 ... [test:InsufficientPointsRejected] [audit:sonnet/2026-06-18]
```

**「乾淨」與「範圍」兩條件(缺一不算第三方驗證)**:

1. **乾淨脈絡**:審計 agent **只拿到圖譜 + 程式**,**不餵你的結論、不餵你的理由、prompt 必須中立(用「試圖反駁」而非「請確認這條合法」**——後者是帶風向,等於自己改自己的考卷)。它若繼承了 maker 的框架,只是換個分身蓋章,不算外人。
2. **範圍=五問 rubric,逐條打勾**(2026-07-27 升級,borrow Sage arXiv 2512.16041:判官難題約 1/4 偏好前後不一、無明確準則時同模型因情境飄移——rubric 錨定把「情境偏好」變準則判斷。原兩問保留為 ②③):
   - ① **意圖證據**:decisions[]/緣起讀得到「這是刻意設計」嗎?讀不到意圖=候選不合格(可能是 code 反推)。
   - ② **合約 vs 偶然**:只讀圖譜,這是『不可改的合約』還是『現在剛好這樣實作』被誤標?
   - ③ **測試夠格**:構造一個違反這條保證、但綁的測試**仍會過**的情形——構造得出的反例照下面〈第 3 問的反例分三種去向〉處理:**這一問過 = 每個反例都殺掉(補測試到 `killed`),或經第二個獨立代理確認測不到(`residual-ask` 判 untestable)**;測不到的那幾型在蓋 `[audit:]` 之後才記成殘留(`[residual:]`,順序見下面〈記殘留〉——記殘留要先有 `[audit:]`,所以放行不能等「已記成殘留」)。**必須實際去看測試碰了什麼**,不能只讀。
   - ④ **可證偽性**:宣稱有沒有可觀測的「違反長什麼樣」?「應該要好/要穩」型散文=不合格。
   - ⑤ **爆炸半徑**:改掉它,說得出具體 breaking 什麼下游(誰依賴這個行為)?說不出=可能不是合約。
   - **判決=五項全過才 legal**;任一不過=不合格並指出項次。逐項要「過/不過+一句證據」,不收整體印象分。
   - **穩定性探針(選配,難判場觸發)**:審計員判得猶疑/勉強過 → 同材料**換問法重問一次**(「試圖反駁」→「這條若降級為 ★DEBT★,會有什麼實害?」),兩問判決不一致=**unstable,不蓋章、記 note 交人裁**。理由(Sage):可靠度別拿小量人工標註當金標準(人標本身不一致),換序自一致是更便宜誠實的代理。
   - **防應試化兩道(2026-07-28,borrow arXiv 2605.12474:評分表公開固定→被評方學會剛好滿足字面,分數漲實質沒變好;強評分者只能減輕不能根除)**:① 派工時**五問語意不變、措辭改述**(每次審計換句式,勿逐字貼本節文字——固定考卷會被背熟);② **定期無表抽考**:約每 5 次 audit 抽 1 次不帶 rubric 的開放式獨立判定,兩邊結論落差記 note——落差拉大=五問正被寫合約方「照著填」,評分表儀式化訊號,回報人裁。
   - **第 3 問的反例分三種去向**(2026-10-14,[[Projects/審查收斂規則_計劃]];起因:後端示範連三輪推翻合約,第 3 問只要肯重寫設計永遠構造得出新壞法,只能靠人喊停)。派工時照上面防應試化的規則改述措辭,語意不變:
     - **局部退化,殺得掉**(預設):保留設計點名的機制(鎖、約束、冪等鍵查詢、交易邊界……),只是用錯或漏用——漏呼叫、條件寫反、範圍或順序錯、錯誤處理吞掉、少一條約束、新增的路徑沒經過那個機制。審計員附一條 `lumos guard kill-add` 配方(先提交;`--try` 的試跑是弱證據),補測試直到 `lumos guard kill` 對它是 `killed`;`survived` 繼續補,`drifted` 先改寫配方。**分不清是哪一種的,一律先當殺得掉的局部退化。**
     - **局部退化,殺不掉**:努力補過測試,配方仍是 `survived`/`killed_unattributed`/`timed_out_weak`,原因是行為其實等價、只在特定交錯時序才出事而現有測試設施跑不穩、或要多檔多處才寫得出(一條配方只收一處替換)。記成殘留。
     - **繞過設計**:要改架構或部署形態才做得到(例:單一資料庫換成多節點並改用程式內互斥)。記成殘留。例:「庫存多時另開不加鎖的快路徑」「拿掉資料庫約束」是局部退化(併發壓測打所有下單入口、檢查資料庫結構都測得到),先補測試;「改用程式內互斥並跑多個節點」才是繞過設計。
     - **分類不由想收斂的一方決定**(maker≠checker):分類由審計員(無脈絡獨立代理)做;編排者只能把審計員判成要記殘留的改成「殺得掉」——只准往嚴改,不准反過來。要記殘留的每一條,另派**第二個獨立代理**(沒看過審計報告結論,只給那條反例、合約行與它綁的測試)問「這能不能在現有測試設施下穩定測到」,當場用 `lumos guard residual-ask <節點> "<KEY 子字串>" --case <反例編號> --checker <模型>/<日期> --verdict testable|untestable` 記下;**同一條合約同一個反例只准問一次**(第二次回 2;同一條合約 = 節點加合約宣稱的指紋,判過 `testable` 的反例也記在這把鍵上)——**這是方便,不是保證**:反例編號是編排者自己取的,換一個編號、改節點名、改合約一個字都問得到第二次,字面身分怎麼比都擋不住。**真正的把關是新增殘留的推送要過高風險代碼審**:推送範圍新增了殘留(殘留索引頂端有、起點沒有),`pitfalls` 分級升 high,派工鏡頭把那筆殘留決策與第二個代理的問答附給審查席、列一題必答——**只保證跑一輪高風險代碼審,審查席有沒有答沒有機械核對**(收貨時編排者自己看);新增判 untestable 的問答也升 high(同一筆決策追加反例不動索引的鍵);改到存著已登記殘留決策的那篇筆記也升 high(反例清單寫在決策內容裡,改哪一段都算——刻意的粗粒度);推送裡刪改治理帳的 `residual-ask` 列也會被判高風險。判 `testable` 就照它說的補測試(回到第一種)。跟穩定性探針不衝突:探針管合約合不合法,這裡管反例分類;兩邊不一致時這裡取嚴的那一邊。
     - **記殘留**(順序:① `lumos guard residual-ask` 記第二個代理的問答(判 untestable)→ ② 五問其餘也過了,`lumos guard audit` 蓋 `[audit:]` → ③ `lumos decision-add` 記殘留決策 → ④ `lumos guard residual <節點> "<KEY 子字串>" --add …`;第 ④ 步寫入當下驗:問答判 untestable、這條合約沒判過 testable、這條合約最近一次 `guard audit` 晚於那個反例最晚一筆問答(比治理帳上兩筆事件的完整時間戳記——`guard audit` 每次都記一筆 `guard-audit`;早於、或帳上找不到審計紀錄(舊審計、手寫的 `[audit:]`)就擋,照順序重審)、決策在且內容含那筆 `checker:`):`lumos decision-add` 記一筆殘留決策(四欄齊),內容逐型列殘留、每型標「殺不掉」或「繞過設計」與反例編號、寫第幾輪審計收斂,尾端寫 `checker:<第二個代理的模型>/<日期>`(決策欄位是單行文字);再 `lumos guard residual <節點> "<KEY 子字串>" --add <資料夾>/<節點>#dN --case <反例編號>…` 在合約行尾加 `[residual:…]`(寫入當下驗決策在、沒翻案、內容含那筆 `checker:`、問答判 untestable、合約行已有 `[audit:]`)。殘留在派工鏡頭顯示成「⚠帶殘留 N 筆」徽章;新增殘留的那次推送、之後改到它守的程式的推送,`pitfalls` 分級都升 high、走高風險代碼審。
     - **三輪上限**:第 3 問的補測試—重審最多跑三輪;第三輪之後還有沒歸好類的反例,不開第四輪,攤給人裁(後端示範 d12 的收法)。
     - **定期無表抽考照舊**,抽考時不帶這套分類;比較兩邊結論時把「帶殘留通過」當成「不合格」看,落差才不會被系統性拉大。
   - ⚠ 一個節點**通過第四道自足性審計(讀得懂、還原得出)** ≠ 這五問被覆核過——是不同的問題,別混為一談。

**天花板(再乾淨也跨不過)**:`[audit:]` 只買到 verification 那一半;它**證不了 validation**——「這條金流規則**現在還符不符合真實業務**」要對著業務現實的人來確認(見下節 `decisions`/最高層鐵則的『上次對業務確認』)。**別讓「乾淨 agent 過了」被誤讀成「業務上也對」**;不可逆動作與業務正確性,該擋的閘仍留給人。

**模型選擇**:預設 `sonnet`(`--model` 可改)。刻意用較弱模型是為了讓它**不腦補補洞**——圖譜真的自我解釋得通、測試真的擋得住,才過得了關;強模型太會「替你圓場」。

**留痕**:`lumos guard audit <node> "<KEY 行子字串>" [--model sonnet] [--date YYYY-MM-DD]`(寫後自驗,重審覆蓋舊日期)。**工具只記留痕,不證明審計真的乾淨**——那靠上面兩條件的誠實自律,同 §「防帶風向鐵則」。

### ★CHECKPOINT★ / ★IRREVERSIBLE★ → `[rollback:]` 可逆性綁定（2026-06-19;doctor Check R）

不可逆動作(上架、prod DB 遷移)動手前要寫好怎麼收回。KEY 行前綴,**僅限 Systems 節點**:
- `KEY:★IRREVERSIBLE★ <宣稱> [rollback:decisions]` — 收不回。**必綁**;`[rollback:decisions]` 需本節點 `decisions[]` 有非空 `rollback` 欄位(實際回退 SQL/補償步驟)。缺=doctor Check R **error**(--ci/pre-push 擋)。
- `KEY:★CHECKPOINT★ <宣稱>` — 改了難救;建議補 `[rollback:decisions]`,缺=warning 不擋。
- 未標 = 可逆(git/測試級,放手)。
- **天花板**:`[rollback:]` 證「你寫下了 undo」,**不證明它跑得動 / 與現行 schema 一致**(同 [test:]/[audit:])。別把「有寫」當「安全」。
- v1 手寫 `[rollback:decisions]`(無專用指令);`lumos lint` / `doctor` Check R 把關。
- 外部不可逆動作(信已送出、prod 遷移下游已消費)事後無逆操作 → 用 `[guard:decisions]`(decisions[] 記非空 `guard`:冪等鍵/核可閘)取代 `[rollback:]`;兩軌任一即過 Check R,`[guard:]` 僅 `★IRREVERSIBLE★` 適用。

### `lumos guard`：對談驅動的守衛 scaffold（2026-06-15)

把「★INVARIANT★ → 寫守衛 → 綁 [test:]」這條手抄苦工交給 lumos 的機械部分,**斷言本體仍由你經對談向人確認後填**。三步:

```bash
lumos guard list [--unbound]        # 列所有 ★INVARIANT★ 綁定狀態(real/dangling/fake/naked);--unbound 只列未綁
lumos guard scaffold --node <Systems/X> --invariant "<KEY行子字串>" \
    --method <測試函式名> --type pure|behavioral|state --claim "<向人確認過的可測斷言>" \
    [--out <測試專案目錄>] [--template <路徑>] [--class <類別名>]
    # 不帶 --out 時自己找測試資料夾;Kotlin/Java 多模組專案放筆記 about_code 所在模組的測試資料夾,挑不出(列管的檔切不出模組、分散在好幾個模組、那個模組沒有測試資料夾)就擋下,要給 --out
lumos guard bind <node> "<KEY行子字串>" <測試名>   # 把 [test:測試名] 綁回 KEY 行(寫後自驗)
lumos guard audit <node> "<KEY行子字串>" [--model sonnet] [--date YYYY-MM-DD]   # 合法性經無脈絡獨立 agent 審計過 → 留痕 [audit:](見上節);每次記一筆治理帳 guard-audit,記殘留時比它跟問答的先後
lumos guard residual-ask <node> "<KEY行子字串>" --case c1 --checker <模型>/<日期> --verdict testable|untestable   # 第二個獨立代理對第 3 問反例的判定(記治理帳;同一反例只准問一次是方便,把關在新增殘留的推送要過高風險代碼審)
lumos guard residual <node> "<KEY行子字串>" --add <資料夾>/<節點>#dN --case c1 [c2…] | --remove <資料夾>/<節點>#dN | --reindex   # 合約行尾加/拿掉 [residual:](寫入當下驗),重寫 governance/residual-index.json
lumos guard trace [<node>]          # 合約→守衛測試→Verification 證據鏈(reverse:改某模組會動到哪些守衛/驗證)
lumos guard kill-add <node> "<KEY子字串>" --file F --old X --new Y [--test 名] [--note "業務上壞了什麼"] [--covers 題目id,…] [--try]   # 宣告壞法配方(kill_recipes+[kill:recipes]);--try 寫完當場只跑這一條(弱證據)
lumos guard kill-rm <node> [--id <短身分>]   # 移除一條配方(原文失配時先移舊的再照印出的範本 kill-add);不帶 --id 列出這篇每條的短身分
lumos guard kill <node> ["<KEY子字串>"] [--json] [--id <短身分> …]   # 殺傷力驗證:worktree 隔離→baseline 綠→套壞法→綁定測試必須翻紅;survived=稻草人 rc1;--id 只跑那幾條
```

**改某模組前查爆炸半徑**:`lumos guard trace Systems/X` 列出該節點每條 ★INVARIANT★ → 綁的測試方法 → 哪篇 Verification 背書(grep 輸出某測試名即反查「這守衛紅了會牽動誰」)。

**補 verified_by 漏寫**(doctor Check 3 的零判斷項自動修):
```bash
lumos sync-verified-by            # dry-run:列 Verification 連到 Systems 但 verified_by 漏列的
lumos sync-verified-by --apply    # 真寫(T1 atomic append,自帶 dedup,冪等)
```
> 只補 verified_by 這一項。orphan 補掛 / plan_refs 斷鏈需**語意判斷**,doctor 只報不自動修(亂補會掛錯節點)。

- **scaffold 產的是預設紅燈 stub**:套技術棧範本(`.lumos/guard-templates/<type>.tmpl`,專案自備、lumos 語言無關不內建),填好 class/method/invariant/claim/TestIds 前綴,**斷言留 `// TODO` + `Assert.Fail(...)`**——逼你填到綠,不准假綠。
- **bind 是 KEY 行外科手術**:把 `[test:]` 寫進 summary block 的 ★INVARIANT★ 行(已綁則 merge 進同一個 `[test:A,B]`),寫 tmp→自驗該 ref 真的 parse 得到→atomic。

**⛔ 防帶風向鐵則(leading the witness)**:這套指令存在的前提是「claim 的真來自**人確認的意圖**,不是 code 反推」。Claude 用它時必須:

1. **先問「這裡什麼必須永遠為真」,再去看 code 怎麼實作**——不可先讀 code 反推出斷言、再包裝成「請確認」讓人蓋章(那是假 validation,繞回 Check T 在打的套套邏輯)。
2. **誠實標記每條斷言的來源**:是「你(人)講的意圖」還是「我從 code 猜的、請你裁示」——後者必須明講、等人確認才寫進 `--claim`。
3. **重大 invariant 的 claim 等同重大決策**:確認時順手把 `decisions[]` 的 context/why 補上(見下節),別只留一句斷言。
4. **殘餘誠實**:人可能確認一條錯的 invariant——這是 validation 的天花板,工具只保證 claim 被攤開+明確確認,不保證人一定對。別吹過頭。

> scaffold/bind 只省「打字」,不省「確認」。doctor Check T + 誠實鐵則(上節)照舊兜底:stub 不填(留 Assert.Fail)= 紅;綁了不存在的方法 = 懸空被擋。
>
> **測試棧 profile(語言可插拔,P5)**:guard/Check T 的「認哪些測試方法」由 `.lumos/config.json` 決定。內建 profile(以 `TEST_PROFILES` 為準):**`csharp-xunit`(預設)**、**`kotlin-junit`**(Android 單元)、**`maestro`**(Android/iOS E2E,綁 flow `name:` 欄位;`file_must_match=^appId:` 只認真 flow;多字 name NO MATCH)、**`playwright`**(web E2E,綁 `test('名')`/`test.describe('名')`,標題整串比對,中文與空白都可以;不收半形逗號與方括號;檔名錨 `*.spec.*`/`*.test.*`)、**`dart`**(Flutter,檔名錨 `*_test.dart`)、**`python`**(行首 `def test_*`+檔名錨)、**`swift-xctest`**(iOS:XCTest `func test*` 與 Swift Testing `@Test func` 兩代並收;頂層 `*Tests` 目錄,pure 排除 `*UITests`;沒有 import XCTest 或 Testing、相對平台根的路徑也沒有一段以 `Test`/`Tests` 結尾的檔不算測試檔,套件工具下載回來的相依套件也不算;只跑綁的那幾支用 `{LUMOS} xcodebuild-test --scheme <方案> --destination '<目的地>' --test {method}`(完整設定例見上面〈多模組專案依模組選測試指令〉),它自己把方法名對到 Xcode 要的完整名稱,純 Swift 套件用 `swift test --filter`)、**`node-jest`** / **`node-vitest`**(Node 後端,同一份設定:`test/it/describe('名')` 含 `.only/.skip`,標題整串比對(句子名可綁,2026-10-15 起,見 [[Projects/測試名收自由字串_計劃]]);檔名錨 `*.test.*`/`*.spec.*`,`__tests__/` 下無後綴的檔不在錨內;2026-09-08 補,★尚無真專案跑過★)。各 profile 定:掃哪些副檔名、方法 regex、scaffold 副檔名、測試目錄偵測。**無 config = csharp-xunit,完全向後相容**。逃生口:`config.json` 的 `test` 可欄位級覆蓋 `exts`/`scaffold_ext`/`method_regex`/`file_name_match`(測試檔名錨,Playwright 自訂 testMatch 時用);多平台時寫在那個平台的設定裡(跟 `run_cmd` 同一層)。範本仍技術棧專屬、放各專案 `.lumos/guard-templates/`。
> ```json
> // 單平台:Android 專案 .lumos/config.json
> { "test_profile": "kotlin-junit" }
> ```
> **多平台(單一圖譜跨平台綁測試,見 [[Systems/test-profile-multiplatform]])**:圖譜記錄橫跨前後端的系統時,用 `platforms` 多根多 profile map,讓 `[test:平台:方法]` 綁到不同 repo 的測試。`default_platform` 給無前綴裸 ref 的歸屬(多平台缺省即報錯)。`load_platforms`/`resolve_test_refs` 以「config 有無 `platforms` 鍵」為 legacy 信號,舊 `test_profile`/裸 ref 照舊。`guard bind/scaffold --platform` 指定平台(平台另帶,bind 寫 `[test:平台:名稱]`;bind 收句子名,名稱有冒號時必帶 `--platform`;scaffold 拿名字產程式碼,`--method` 維持識別字)。Check T/`classify_invariants`/`cmd_archive` 各 ref 對其平台的 root+profile 判定(跨 repo)。
> ```json
> // 多平台:<圖譜所在 repo>/.lumos/config.json(平台名/profile/root 依專案自訂)
> { "default_platform": "app",
>   "platforms": {
>     "app":     {"profile": "kotlin-junit", "root": "."},          // 前端 App(同 repo)
>     "e2e":     {"profile": "maestro",      "root": "."},          // 同 repo 的 E2E flow
>     "backend": {"profile": "csharp-xunit", "root": "../<後端 repo>"}  // 後端 API(另一 repo)
>   } }
> ```
> **同一個平台底下有多個 Gradle 模組或 Swift 套件**(每個模組的測試指令不同):不用把每個模組設成一個平台,在那個平台多寫一張 `module_cmds` 表(鍵是相對平台根的模組資料夾、值是那個模組的測試指令;單平台寫法放 `test.module_cmds`),`[test:]` 照舊只寫測試名。鍵要跟磁碟上的資料夾名逐字相同(大小寫、Unicode 寫法)、不能經過符號連結、不是 Gradle 模組路徑;有表必有 `run_cmd`;多平台設定下 `test.module_cmds` 不生效。完整規矩、同名測試的處理與選擇點、人裁的差別見上面〈多模組專案依模組選測試指令〉。
> 天花板:Check T 只驗測試識別子存在、不驗跑綠(CI 的事);E2E(maestro/playwright)要裝置/瀏覽器(無裝置才 skip);跨 repo 只讀不寫。**撰寫期用 Maestro MCP / Playwright MCP** 把 scaffold 的紅燈 stub 填到綠(開發工具、非合約守門)。
> - **工具缺席(先列出要裝什麼,人同意才裝;無人值守時也一樣)**:要用該 MCP 但工具清單裡沒有(deferred 也 ToolSearch 不到)→ 先 `claude mcp list` 確認真的沒有,再一項一項列給人看:**工具名稱、來源(套件名或下載網址)、版本、會改到什麼**(寫進哪個設定檔、改不改 PATH、另外下載什麼)。MCP 伺服器、命令列工具、瀏覽器下載都算;沒列到的不裝,裝的版本要跟列的一樣,不要用 `@latest`。決策見 [[Systems/細節出處檢查]] d1。
>   - Playwright(web),同意後才跑:`claude mcp add playwright npx @playwright/mcp@<列給人看的版本>`(前置 Node18+);瀏覽器是另一項下載,也要列出來、同意才跑 `npx playwright@<版本> install`(版本要跟那版 MCP 用的一樣,查法 `npm view @playwright/mcp@<版本> dependencies.playwright`)。
>   - Maestro(mobile),同意後才跑:先裝 CLI `curl -Ls "https://get.maestro.mobile.dev" | MAESTRO_VERSION=<列給人看的版本> bash`(裝進 `~/.maestro`,會在 shell 設定檔加 PATH),再 `claude mcp add maestro -- maestro mcp`。
>   - 裝完**重啟 session** 或重跑 ToolSearch 讓 MCP 工具載入,再繼續填 stub。E2E 仍需模擬器/真機(mobile)或瀏覽器(web)才跑得起來。
>   - 沒同意、或沒人回答:不裝,明記「UI 層未驗+原因」,不得靜默跳過、不得說成驗過。
> **stub 的紅燈哨兵放在 skip 之前**——未填的整合守衛在無 DB 的 PR CI 也會紅(不被 skip 掩蓋成假綠);填完斷言後刪哨兵行,skip 才恢復「無 DB 才 skip」。

### 重生守衛(Check J):from-scratch 重建節點的 provenance 分級(2026-07-16)

**問題**:重建(目擊記錄佚失/接手 legacy/整篇重寫)=從 code 快照逆向工程 why——AI 沒有目擊記憶,會編出自信但腦補的「當初為什麼」;最毒是發明假合約(把偶然寫法標成 ★INVARIANT★ 鎖死重構)。統一原則:**讓重建優雅退化成「誠實的、分級的不確定」,把缺口變可見+有型別,不編自信 prose**。設計全文與三輪對抗審:`Projects/from-scratch重生守衛_計劃`+`governance/golden/fromscratch-m1/`。

**完整工作流**:
1. 重建前:舊節點還在就 **diff 更新別整篇換**(保住殘存目擊內容);真要從零才走本流程。
2. 重建完蓋章:`lumos set <節點> regen from-scratch/<日期>`(`regen` 在 SCALAR_KEYS 白名單)。
3. summary 每條 claim 標身分(**只掃 summary 行**,body 內標記是人讀輔助、機器不執法):
   - `[src:路徑]` / `[src:路徑:行號]` — Tier A,現 code 可驗(行內 bracket 指針,同 [test:] 族)
   - `[git:sha]` — Tier B,變更事件作證(commit/revert/PR;7-40 位 hex)
   - `推測:` — Tier C 前綴,**緊接在 KEY:/DECISION: 後**(`KEY:推測: ...`);沒證據的推論顯式標
   - `佚失:` — 前綴同上;證據已不存在,老實留空不編
4. `lumos lint <節點>` 立驗;doctor 全圖同規(共用 check_regen_provenance,兩入口不漂移)。

**Check J 四檢**(只對 regen 節點):
- **J-a(擋)**:★INVARIANT★ 行無 [src:]/[git:] → 擋。[test:] 只證「行為現在成立」,不證「意圖是合約」——重建場景把偶然合約化是頭號毒;regen 節點的合約=[test:] **且** [src:]/[git:] 疊加。
- **J-b(擋)**:DECISION 行無證據指針且未標 推測:/佚失: → 擋(重建的 why 必須標來源或標推測)。
- **J-c(擋,substring gate)**:[src:] 真開檔驗存在+行號範圍;[git:] 真跑 cat-file 驗 commit;假路徑/空白/絕對路徑/`..` traversal/假 sha 全擋(防幻覺證據)。shallow clone 驗不到 git 物件→降警告不擋+顯性標示(僅 doctor --ci 落治理帳)。
- **J-d(提醒不擋)**:無標記 KEY 行計數提醒(prose 級誠實機械驗不了)。
- **不對稱接線**:`推測:`/`佚失:` 行不得承載 ★INVARIANT★/★IRREVERSIBLE★(合約不能建在推測上)→ 擋,恰一則專屬訊息。

**升級路徑**:推測→查證後補 [src:]/[git:];或業務面人工確認走 `lumos signoff`。**天花板**:J-c 只驗「指針可解析」不驗「內容真支持 claim」(語意層靠對抗審/人);佚失的 why 永久佚失,正確輸出是「佚失:」——嚴禁編一個合理的(把「不知道」渲染成「知道」正是 code 衍生 wiki 的原罪,見 `Systems/外部對照-code衍生wiki`)。


> （以下為 2026-08-22 搬入版，精簡重述以上 ★INVARIANT★/★DEBT★/[test:]/[audit:]/[kill:]/[rollback:]/重生標記各節；兩版並存）

### 合約性標記(合約 vs 偶然;最重要,動筆前掃一眼)

Systems 記的是「現在長怎樣」,分不出哪些是**合約**(改=breaking)哪些是**偶然**(可改)。用 KEY 行前綴聲明:

```
KEY:★INVARIANT★ <業務合約,改=breaking> [test:測試名] [audit:模型/日期] [kill:recipes] [residual:<資料夾>/<節點>#dN]
KEY:★DEBT★ <已知偶然行為,可改不算 breaking>
```
- **未標 = 未聲明**;**不確定就不標**(寧漏勿錯)。**嚴禁從現況 code 反推「應該是合約吧」**——把偶然合約化會鎖死重構,比沒標更毒。只有業務語意明確或 decisions[] 載明意圖才配 ★INVARIANT★。
- 跨專案級不變量不在這標 → 走 `lumos-core-knowledge` 升格,KEY 留 `CORE:` 指針。

**合約鏈(行尾指針,遞增嚴格;深度規格見 `reference.md`)**:
- `[test:方法名]` — 綁一個真實測試(doctor Check T 強制,裸合約擋)。**綁定走指令**:`lumos guard bind <node> "<KEY子字串>" <測試名>`。
- `[audit:模型/日期]` — 綁測試後,合法性須經**無脈絡獨立 agent** 審過(prompt 中立「試圖反駁」,不帶風向;**判準=五問 rubric 逐條打勾,五項全過才 legal**——意圖證據/合約vs偶然/測試夠格/可證偽/爆炸半徑,含穩定性探針與防應試化兩道,完整規格見 reference.md〈[audit:] 獨立合法性審計〉段)。`lumos guard audit <node> "<KEY子字串>"`。
- `[kill:recipes]`(選配,金流建議)— 沙盒真弄壞、綁定測試必翻紅。`lumos guard kill-add` / `kill`。
- `[residual:<資料夾>/<節點>#dN]`(審計產物,可以多個)— 第 3 問的反例經第二個獨立代理確認測不到、蓋了 `[audit:]`、記成殘留決策後才加;放在既有標記之後,只用 `lumos guard residual` 寫(寫入當下驗決策、問答與 `[audit:]`);重審 `guard audit` 只換 `[audit:]`、不碰它;doctor 驗決策還在、殘留索引跟圖譜一致。新增殘留的推送、之後改到帶殘留合約守的程式的推送,`pitfalls` 都升 high。完整規則見 reference.md〈[audit:] 獨立合法性審計〉段的第 3 問三種去向。
- **綁 `[test:]` 前對照 [[Systems/測試假綠形態]] 八型清單**——綁上去的測試若中了其中一型,合約鏈看起來完整、實際什麼都沒守住(★最隱蔽的是「現場走不到被測分支」★:把修法還原回去測試照樣全綠)。修 bug 的翻紅釘★必須配一條「現場成立」前置斷言★。
- **天花板**:[test:] 只買 verification;「這規則現在還符不符合真實業務」是 validation,要對業務現實的人確認(`lumos signoff`)。

**可逆性(危險動作動手前先寫好收回,僅 Systems)**:
```
KEY:★IRREVERSIBLE★ <收不回:上架/prod遷移> [rollback:decisions]   # 必綁,否則 doctor Check R 擋
KEY:★CHECKPOINT★   <改了難救>                                     # 建議補 [rollback:],缺=提醒不擋
```
外部不可逆(信已送/下游已消費)→ 改用 `[guard:decisions]`(事前冪等鍵/核可閘)。`[rollback:]` 證「有寫 undo」≠「驗過能跑」。

**重生標記(from-scratch 重建的節點必蓋,Check J 守衛)**:
- **何時**:目擊記錄佚失/接手無人 legacy/整篇重寫——由 AI 看 code「重建」筆記時(≠平常 incremental 更新)。重建=逆向工程,可能編出自信的假 why/假合約,故課更嚴檢查。
- **蓋章**:`lumos set <節點> regen from-scratch/<日期>`(不蓋=Check J 不看;蓋了才守)。
- **summary 每條 claim 標身分**(四選一):`[src:路徑(:行號)]` code 作證(Tier A)/`[git:sha]` 提交作證(Tier B)/`推測:` 前綴=沒證據的猜(接在 KEY:/DECISION: 後)/`佚失:` 前綴=查不到,不編。
- **Check J 擋什麼**(lint/doctor 自動):★INVARIANT★ 無 [src:]/[git:] 意圖證據→擋(拒發明合約);DECISION 裸寫→擋;證據指針假的(檔案不存在/行號越界/git 查無)→擋;`推測:` 行承載 ★合約→擋。無標記 KEY 行只提醒不擋。
- **升級**:查證後補 [src:]/[git:] 或走 `lumos signoff`;**佚失的 why 正確輸出是「佚失:」,嚴禁編一個合理的**。深規見 `reference.md`〈重生守衛〉段。

---


---


### 設計審查收斂閘(現行;從舊 canary 節抽出的兩句,因為是全檔唯一出處)

> 現行:輪記帳 `lumos canary record none ...`(純處置帳載體);「審計員有沒有讀」由 quote-check 引句錨定把關;收斂閘=design-loop 與 code-loop 皆 `loop status --disposal`(code-loop 自 2026-08-08 起;見 lumos-code-loop skill);`--gate --panel` 僅供已定錨 panel 記帳的舊迴圈帳面重放。(原句全文見〈歷史與停用〉canary 節第一段。)
> **gate 契約補注**:`--spec` 在 code-loop 情境可省略(`loop status --gate` G1 skip,無 spec 可驗引用座標屬預期);design/spec loop 仍帶 `--spec`(G1 會跑 refcheck 驗引用座標)。**design-loop 新制(2026-08-04)**:收斂閘改 `loop status --disposal --spec <計劃> --repo <root>`(處置閘各步:G3∧處置帳全清∧留痕 sha 重驗∧quote-check 引句全錨定∧條款綁定(設計審,2026-09-08)∧資安席(代碼審 high,2026-09-11));panel 閘(`--gate --panel`)僅供已定錨 panel 記帳的舊迴圈與帳面重放——code-loop 自 2026-08-08 起亦走處置閘(2026-08-25 d2 訂正,原「留給 code-loop」說法過期)。

## 決策與驗證

### decisions 欄位（ADR：決策時間有效性 + 為什麼選/為什麼不選）

**有重大架構/技術決策的筆記必須有 `decisions` 陣列。** 追蹤「為什麼當初選 A 後來改 B」，讓過期決策不污染 Claude Code 的上下文，並讓「為什麼不選 B」的學習資產保留下來。

> 設計理由：純粹只記「選了什麼、被誰取代」會掉資訊——下次有人想再考慮被推翻的方案時，看不到「當初為什麼放棄、放棄理由現在是否還成立」。`context` / `alternatives_considered` / `why_chosen` / `trade_offs` 是業界 ADR 標準四欄位，**「為什麼選 / 為什麼不選」才是真正的決策智慧，「選了什麼」只是結果。**

```yaml
decisions:
  # 重大決策範例（ADR 完整版）
  - content: "點數保留鎖採用 MSSQL 樂觀鎖（rowversion + 重試）"
    context: "POS 尖峰 300-1200 RPS，需避免重複扣點；既有架構只有 SQL Server，沒 Redis 基礎設施"
    alternatives_considered:
      - "Redis 分散式鎖：低延遲但要新增基礎設施、增加故障容錯複雜度"
      - "資料庫悲觀鎖（SELECT ... FOR UPDATE）：簡單但長交易卡連線池"
      - "MSSQL 樂觀鎖（rowversion + 退避重試）：用既有 DB，無新依賴"
    why_chosen: "POS API 共用連線池場景下，避免長交易最關鍵；樂觀鎖在 1200 RPS 實測通過，無新依賴成本"
    trade_offs: "高衝突場景重試成本高（但本系統實測衝突率 <0.1%）；錯誤處理複雜度↑（要實作退避重試）"
    decided: 2026-03-10
    valid: true

  # 被推翻的決策（保留 ADR 欄位作為學習資產）
  - content: "用 Redis 做保留鎖"
    context: "初期評估時假設需要跨服務分散式鎖；當時只看 throughput 沒看基礎設施成本"
    alternatives_considered:
      - "DB 鎖：當時誤判會卡連線池"
    why_chosen: "（當時）Redis 是業界主流選擇，throughput 數字漂亮"
    trade_offs: "新增基礎設施、運維負擔、故障容錯複雜度"
    decided: 2026-02-20
    valid: false
    superseded_by: "改用 MSSQL 樂觀鎖（見上方）"
    ended: 2026-03-10

  # 小決策範例（不需 ADR 完整版）
  - content: "採用三階段流程（reserve→complete→void）"
    decided: 2026-02-15
    valid: true
```

**規則**：

| 欄位 | 重大決策 | 小決策 |
|------|---------|--------|
| `content` | ✅ 必填 | ✅ 必填 |
| `decided` (日期) | ✅ 必填 | ✅ 必填 |
| `valid` (true/false) | ✅ 必填 | ✅ 必填 |
| `context` | ✅ **必填** | ⭕ 選填 |
| `alternatives_considered` (陣列) | ✅ **必填**（至少 2 項） | ⭕ 選填 |
| `why_chosen` | ✅ **必填** | ⭕ 選填 |
| `trade_offs` | ✅ **必填** | ⭕ 選填 |
| `superseded_by` | 推翻時必填 | 推翻時必填 |
| `ended` (日期) | 推翻時必填 | 推翻時必填 |

**「重大決策」判定**（任一即是）：
- 架構選型（DB / 快取 / 訊息佇列 / 框架）
- 技術方案（鎖機制 / 認證方式 / 序列化格式）
- 流程變更（三階段流程 / 工作流順序 / API 契約版本）
- 安全/合規方案（加密方式 / 授權策略 / 個資處理）

**Claude 的填寫義務**（在更新圖譜時主動完善這些欄位）：

1. **建立新筆記寫第一筆決策時**：判定是否「重大決策」→ 是 → **主動 ASK USER** 取得 `context` / `alternatives_considered` / `why_chosen` / `trade_offs`，**不可省略只填 content+valid**
2. **讀到舊筆記只有 content+valid 但內容是重大決策**：標記為「ADR 不完整」，**主動詢問使用者**是否補上四欄位（不可自行編造，缺資訊就問）
3. **決策被推翻時**：
   - 舊決策**保留** ADR 四欄位（不刪），加 `valid: false` + `superseded_by` + `ended`
   - 新決策**重新填寫**完整 ADR 四欄位（不是繼承舊的）
   - 新決策的 `why_chosen` 必須提到「為什麼舊方案的 trade_off 不再可接受」
4. **`alternatives_considered` 至少 2 項**（含被選中的方案在內共 3 項才合理；只有 1 個選項不算決策）
5. **不可自行編造**：context/alternatives/why_chosen/trade_offs 若無法從對話/code/commit 推得，**問使用者**，不可生成似是而非的內容污染學習資產
6. Claude Code 讀到 `valid: false` 時，理解為**歷史脈絡 + 學習資產**而非現行規格——但下次有人想用同方案時要先檢查「當時放棄的 trade_offs 現在是否還成立」

**self-check 清單**（每次新增重大決策時用）：
- [ ] context 講清楚當時的約束（不是泛泛而談「為了效能」）
- [ ] alternatives 至少 2 項，每項都有「為何不選」理由
- [ ] why_chosen 明確對比 alternatives（不是孤立陳述「因為 X 好」）
- [ ] trade_offs 寫具體犧牲（不是「沒什麼缺點」這種廢話）

### verified_by 欄位（Verification 反向索引）

**所有 Systems 筆記應有 `verified_by` 陣列**，列出**驗證過此模組的 Verification 筆記 wikilink**。改 Systems 時直接看 frontmatter 就知道哪些驗證會受影響，不用每次跑 `backlinks` 反查 + 過濾雜訊。

```yaml
verified_by:
  - "[[Verification/2026-04-07_API審計修復]]"
  - "[[Verification/2026-05-04_點數圈存顯示]]"
  - "[[Verification/2026-05-08_runbook_auto_rollback_e2e]]"
```

**設計理由**：
- Obsidian 內建 `backlinks` 已能反查引用關係，但會混入所有引用者（Issues、Sessions、Projects），需手動過濾 `Verification/` path
- `verified_by` 是**結構化、過濾後的純驗證索引**：Claude `property:read` 一次取出，不需要 eval 過濾
- 改 Systems 時可直接 iterate `verified_by`，逐一檢查並標 `stale`，比 backlinks 後處理更直接

**Claude 的同步義務**（雙向同步，缺一不可）：

1. **建立新 Verification 紀錄時** → **同時**把該 Verification 的 wikilink 加進**所有相關 Systems** 的 `verified_by`（Verification 的「## 相關模組」列了幾個 Systems，就要更新幾個）；正文另有只是指路、沒驗的功能連結時，開頭欄位寫 `system_refs` 列真的驗了的（見下方 system_refs 欄位那節）
2. **廢棄/刪除 Verification 時** → **同時**把對應 wikilink 從相關 Systems 的 `verified_by` 移除
3. **改 Systems 筆記時的優先順序**：
   - 先讀 `verified_by`（一個 property:read 命令）
   - 再對每個 wikilink 比對 `valid_under` 與當前環境
   - 不匹配的標 `status: stale`
   - **不再需要先跑 backlinks 再過濾 Verification path**（除非懷疑 `verified_by` 不同步）
4. **發現 verified_by 與 backlinks 不一致** → 跑同步檢查 eval（見下方），把缺漏補上

**設定指令**：

```bash
# 加入新的 verified_by 條目 → lumos append(鐵則1 安全 YAML list 格式、自動去重)
python3 scripts/lumos append Systems/OrderService verified_by "[[Verification/2026-05-04_點數圈存顯示]]"

# 讀取 → lumos context(節點 frontmatter 一覽)或直接看檔
python3 scripts/lumos context Systems/OrderService --brief
```

> ⚠️ **絕不要用 obsidian `property:set` 塞逗號串接的多個 wikilink**（`value="[[A]], [[B]]" type="list"`）——實測存成**單一字串**而非 YAML list，圖譜長出亂碼 ghost 節點(2026-06-10 踩雷 14 篇)。`lumos append` 天生用安全 list 格式,沒有這個雷;真要走 obsidian 則用 `processFrontMatter` 陣列操作,別用 property:set。

**自動同步檢查** → `lumos doctor`（巡檢用,Check 3「verified_by 雙向同步」直接掃出漏寫的 Systems,不必再寫 eval）：

```bash
python3 scripts/lumos doctor    # 含「所有 Verification 都已掛進對應 Systems 的 verified_by」檢查
```

> 注意：歷史筆記的 `verified_by` 可能殘留字串型值（非 list）;lumos 讀取已內建正規化,obsidian eval fallback 才需自己 `Array.isArray(raw) ? raw.map(String) : ...`。

### system_refs 欄位（Verification 驗了哪些功能，選填）

**正文的每個 `[[Systems/X]]` 都會被當成「驗過 X」**（doctor 3/4 要求 X 反向登記 `verified_by`、`sync-verified-by` 會幫它補）。正文要放只是指路、沒驗的功能連結（例如更正括號「現況見 [[Systems/X]]」）時，在開頭欄位寫 `system_refs` 列出真的驗了的功能——有寫就只看它，正文連結不算：

```yaml
system_refs:
  - "[[Systems/Billing]]"
```

- 只在作者主動寫時才生效；`lumos new verification --systems` 不會自動寫（自動寫了，事後正文補的功能就不再被檢查）。**寫了之後正文再補驗了的功能，要自己同步進 `system_refs`。**
- 每項跟 `verified_by`、`plan_refs` 的具名連結同一套判法：整項只寫一個 `[[連結]]`；寫了路徑的要跟檔案路徑完全一致（大小寫也算），沒寫路徑的用檔名找、只收唯一一篇；要落在 `Systems/`。寫壞的任何形狀（空的、多寫一句、純文字路徑、找不到、同名多篇、不是功能筆記、區塊寫法）doctor 3/4 都列出來、算 issue，不會默默當成沒驗。
- 加減用 `lumos append`／`lumos remove`；拿掉最後一項時鍵會一起消失，紀錄回到從正文推。
- 功能的 `verified_by` 掛了某份有宣告的紀錄、而那份沒列這個功能時，doctor 3/4 只提醒（不計問題數）。
- 一個功能都沒驗、正文卻有指路連結的紀錄，沒有宣告寫法——把指路連結寫成純文字。

### plan_refs 欄位（Verification → 計劃的意圖鏈）

**落地或迭代某個計劃節點的 Verification 應有 `plan_refs` 陣列（選填）**，反指它對應的計劃筆記。意圖鏈 = 計劃（動工前的共識）→ 實作 → Verification 回指；有了這條邊，「後續翻盤有沒有回頭對照計劃」就從個人習慣變成 graph-doctor Check 4 可機械檢查的事。

```yaml
plan_refs:
  - "[[服務台豁免作廢_計劃]]"
```

設計理由（2026-06-12 Sonnet 對抗審計收斂，原「plan 物種四件套」提案砍半）：
- **單向指針，不雙寫**：計劃側不設 `fulfilled_by` 鏡像欄位——那會跟 Systems 的 `verified_by` 形成雙軌雙寫，必 drift。要看某計劃落地了哪些驗證，反查 `plan_refs` 即得。
- **不建 plan 物種**：計劃沿用 `type: project` + 檔名 `_計劃` 後綴識別；`proposed/agreed/done/superseded` 四態對單人+AI 流程過重。部分翻盤（計劃 5 條決策翻 1 條）用既有 `decisions[].valid: false` 決策級粒度表達，不整篇標 superseded。
- ~~**不做模板化盤問**~~（2026-06-12 否決，**2026-10-12 已作廢**）：計劃筆記現在可以記待決問題(存開頭欄位 `pending_questions`、用 `question-add`/`question-set` 寫入,規格閘擋標阻塞且沒結的需求與架構題,見 [[Projects/待決問題改存開頭欄位_計劃]])；取代理由與撤除條件見 [[Projects/後端工程提問與證據擴充_計劃]]。enforcement 仍只管「鏈的存在與一致」，不評思考的品質。

**何時寫計劃節點**（opt-in，非義務；2026-06-12 審計收斂的客觀判準）：

1. **需求討論跨超過一個 session → 預設寫**（session 數客觀可判，「大改造」主觀不可判）
2. 動工前需要跨人 / 跨團隊共識（如服務台豁免案的後台分工）
3. 變更跨多個 Systems 節點（計劃沒有單一宿主可住）
4. **任何工具產出「設計 / spec」→ 一律寫計劃節點**（brainstorming、writing-plans、OpenSpec、其他 SDD / spec-driven 框架皆同；既然有正式設計產出，它就該住圖譜，不是散在 repo 檔）

其餘變更**不寫計劃**：節點 `decisions[]` 一條 + Verification 即可——一條 decision 就是微型計劃（superseded 條目自帶意圖凍結語意）。常態工作流維持「對話敲定 → 依當下脈絡開發 → 事後沉澱」，計劃節點是大型變更的 opt-in，不是進場義務。

> **⚠ 橋接任何 spec/SDD 工具的預設輸出路徑（必讀）**：各家工具都有自己的 spec 落點——`superpowers:brainstorming` → `docs/superpowers/specs/YYYY-MM-DD-*.md`、`writing-plans` 有自己的落點、`OpenSpec` → `openspec/`、其他 SDD / spec-driven 框架亦各有目錄——**在本紀律下一律覆寫成 lumos 計劃節點**（`Projects/<主題>_計劃.md`，`type: project`），**不另存 `docs/superpowers/specs/`、`openspec/` 或任何 repo 路徑**。理由:「圖譜即唯一真相」涵蓋計劃/設計,不只 code;spec 散在 repo 檔 = 圖譜外的第二真相源,必 drift。多數此類工具也明示「user/專案偏好可覆寫預設 spec 路徑」,本紀律即該覆寫。落地的 Verification 用 `plan_refs` 回指該計劃節點。

**條款級追溯（opt-in，2026-07-10）**：計劃的規格 bullet 可標 `[S1]`/`[S2]`…；落地的 Verification（有 plan_refs 回指）在 body 提及 `[SN]` 即認領；`lumos spec-trace <計劃節點>` 每條印綁定態；★2026-09-08 起 rc 看「有沒有未標」（條款那一行要綁 `[test:]` 或 `[manual:]`；設計審處置閘第五步會擋沒標的），舊制回指欄只當對照★。大計劃建議標，小計劃不用。一篇 Verification 盡量只回指一個計劃（條款 ID 無計劃域，多計劃回指會交叉記帳）。

**Claude 的維護義務**：

1. **寫 Verification 時，工作對應某個計劃節點** → 填 `plan_refs`。**含迭代/翻盤該計劃範圍的後續驗證，不只首輪落地**（意圖鏈斷裂的高發點正是第二輪之後）。
2. **動 Systems 筆記前** → 順手確認 Projects/ 是否有 `status: doing` 的計劃引用該 system（`grep -l "目標System" docs/{vault}/Projects/*_計劃*.md` 即可），有 → 本次 Verification 填 `plan_refs`。
3. **翻盤計劃中某條決策** → 改計劃本體（bump `updated` + 決策註記或 `decisions[].valid: false`），不是只改 Systems。graph-doctor Check 4 靠「計劃 `updated` 早於回指 Verification 的檔名日期」偵測漏做。
4. **計劃改名/歸檔** → `plan_refs` 是 frontmatter 字串，Obsidian 不會自動改寫（body wikilink 才會）→ 主動修各 Verification 的 `plan_refs`，graph-doctor Check 4 會抓斷鏈兜底。

### 讀取 decisions 的方式

decisions 是巢狀物件,**用 lumos 讀**（格式化輸出 valid/superseded,免自己寫 eval 拆 `[object Object]`）：

```bash
# 讀取單篇筆記的決策(格式化:✅/❌ + 日期 + content + superseded_by)
python3 scripts/lumos decisions Systems/OrderService

# 全 vault 掃所有被推翻的決策
python3 scripts/lumos decisions --superseded

# 看 summary / 整篇 frontmatter
python3 scripts/lumos context Systems/OrderService --brief
```

> fallback(無 lumos 的舊專案):obsidian `eval` 讀 `getFileCache(f).frontmatter.decisions` 自己 map,或 `property:read name="summary"`。

### 更新圖譜時的 summary / decisions / verification 維護規則

1. **新增功能/模組** → 建立筆記時同時寫 summary
2. **修改功能** → 更新 summary 中受影響的行（WHY/RULE/PITFALL/TEST 等;用 `summary-line`、`summary-add`）
3. **新增重大決策** → 主動填齊 ADR 四欄位（`context` / `alternatives_considered` / `why_chosen` / `trade_offs`），缺資訊就問使用者不要編造
4. **決策被推翻** → 舊決策保留 ADR 欄位（學習資產）+ 加 `valid: false` + `superseded_by` + `ended`；新決策重新填完整 ADR
5. **測試完成** → 更新 `TEST:` 和 `VERIFY:` 行，同時建立 Verification 紀錄並填 `valid_under` / `revalidate_when`
6. **新增 Verification** → **必須同步**把該 Verification 的 wikilink 加進相關 Systems 的 `verified_by`（雙向同步）
7. **環境/依賴變更** → 主動掃 Verification 看誰的 `valid_under` 命中變更條件 → 標記 `status: stale` 並提示使用者重跑
8. **Systems 筆記改規則、現況或依賴（RULE/FACT/SEE/合約行，以及舊筆記的 KEY/DEP/FLOW 行）** → 優先讀 `verified_by` 取出相關 Verification 清單 → 逐一比對 `valid_under` → 命中的標 `stale`（不再先跑 backlinks）
9. **廢棄 Verification** → 從相關 Systems 的 `verified_by` 移除對應 wikilink
10. **Verification 對應某計劃節點（含後續迭代/翻盤）** → 填 `plan_refs` 反指計劃（見 plan_refs 欄位章節）
11. **翻盤計劃決策** → 改計劃本體（bump `updated` + 決策註記），不是只改 Systems

### 測試前：查既有驗證紀錄（必做）

要測試某個功能前，**優先順序**：

1. **先讀對應 Systems 筆記的 `verified_by`**（最快）：`lumos context Systems/<相關系統> --brief`
2. **若 Systems 無 `verified_by` 或不確定完整性，再搜**：`lumos search <功能關鍵字> --path Verification`
3. **同步檢查**：`lumos doctor` 會列出 verified_by 漏掛的；補掛用 `lumos sync-verified-by --apply`

判斷準則：
- **有，`status: pass` 且 `valid_under` 條件仍成立** → 照著紀錄的測試項目跑，更新 `date` / `commit`
- **有，`status: stale` 或 `valid_under` 條件已變** → **必須重跑全部測試**，跑完後改回 `pass` + 更新 `valid_under`
- **有，`valid_until` 已過期** → 同上，必須重跑
- **沒有** → 寫新測試，跑完後建立驗證紀錄並更新對應 Systems 的 `verified_by`

**Claude 必做的有效性檢查**（讀到 Verification 時自動跑）：
1. 比對 `valid_under` 每一條跟當前環境（commit hash / DB schema 版本 / 依賴版本 / 預估 RPS）
2. 任一條不匹配 → **主動提示使用者**「此驗證的 `valid_under` 條件已變（具體哪條），建議改 status: stale 並重跑」
3. 不可以「假裝沒看到」直接拿舊驗證當保證

### 功能完成後：寫驗證紀錄（必做）

每完成一個功能並測試通過後，在 `Verification/` 建立驗證紀錄。**`valid_under` 與 `revalidate_when` 是必填欄位**（讓未來的人/AI 知道這份驗證在什麼條件下還算數）：

建檔用 `lumos new verification <日期>_<功能名稱> --plan <計劃> --systems <節點>`（自動雙向連好）；建好後用 `lumos set <節點> valid_under <值>…`、`lumos set <節點> revalidate_when <值>…` 填那兩欄，用 Edit 填正文（變更範圍、測試項目表、測試方式）。

**命名規則**：`{日期}_{功能簡稱}`，如 `2026-04-01_點數圈存顯示`

**Frontmatter 欄位**：

| 欄位 | 必填 | 說明 |
|------|------|------|
| `type` | ✅ | 固定 `verification` |
| `status` | ✅ | `pass` / `pending` / `stale` / `superseded` / `abandoned`（見下方規則） |
| `feature` | ✅ | 功能簡述 |
| `commit` | ✅ | 驗證當時的 commit hash |
| `date` | ✅ | 驗證日期 |
| `valid_under` | ✅ **必填** | 列出驗證**有效的環境條件**（list）—— 平台版本、規模、依賴版本、DB schema、外部 API 版本 |
| `revalidate_when` | ✅ **必填** | 列出**需要重驗的觸發條件**（list）—— 人類可讀，AI/人遇到該條件時應提示重跑 |
| `valid_until` | ⭕ 選填 | 只有絕對失效日才填（廠商合約到期、SDK EOL）；無就留空靠 `revalidate_when` 觸發 |

**status 規則**：
- `pass`：全部測試通過 + `valid_under` 條件仍成立
- `pending`：還沒驗完,或有失敗項目——不標 `pass`,失敗原因和後續處理開一篇 Issue 記（狀態值沒有 `fail`,寫了 lint 會擋）
- `superseded`／`abandoned`：被新的驗證取代／決定不驗了
- `stale`：曾經 pass，但 `valid_under` 條件已變或 `valid_until` 已過 → **下次有人依賴此功能前必須重跑驗證**，等同警告：「別把這份結論當現行依據」

**紀錄內容**：
- 變更範圍（改了哪些檔案/API）
- 測試項目表格（步驟 → 預期 → 實際結果）
- 測試方式（Python 腳本、curl、瀏覽器、DB 查詢等）
- 關聯模組（wikilink）

**Claude 主動填寫義務**：
- 對應計劃若有 `[SN]` 條款標記 → 本 Verification body 提及所認領的 `[SN]`（spec-trace 的舊制對照欄靠這個；★裁決欄看條款行綁的 `[test:]`/`[manual:]`，2026-09-08 起★）
- 重大業務規則（金流/對外合約）落地或翻盤後 → 提醒使用者跑 `lumos signoff <節點> --note "..."` 留 validation 簽核痕（技術驗證 ≠ 業務確認）
- 寫 `valid_under` 不可只填「現在好用」這種廢話；要具體版本/規模/schema 數字
- `revalidate_when` 從 `valid_under` 反推：每條 `valid_under` 對應一條「當條件 X 改變時」的 `revalidate_when`
- 若使用者沒提供具體環境條件（版本/RPS/schema 版本）→ **主動詢問**，不可自行假設
- **建立 Verification 後同步更新 Systems**：Verification 的「## 相關模組」列了幾個 Systems wikilink，就要更新幾個 Systems 的 `verified_by` 欄位（追加，不是覆蓋），雙向同步缺一不可；寫了 `system_refs` 的紀錄只看它列的

> 進場提示(2026-06-29 起):`lumos context` 讀節點時會在最上方自動顯示 `valid_under` 條件(>90 天未更新加紅標),並由 `lumos doctor` Check V 量全圖過期率——失效條件從「寫入時標記」變「進場主動提示」,不需 AI 自己去 `lumos stale` 查。

### Verification 健康檢查（巡檢時必做）

開工前、commit 圖譜更新前、重大環境變動後，用 lumos 掃 Verification：

```bash
# status: stale 的驗證(需重跑)
python3 scripts/lumos stale

# 環境變動後:掃 valid_under / revalidate_when 命中某條件的驗證(改了 .NET 8 → 比對哪些要重驗)
python3 scripts/lumos stale --match ".NET 8"

# Systems 改動後查 verified_by + 反向連結
python3 scripts/lumos context Systems/{剛改的系統} --brief
python3 scripts/lumos backlinks Systems/{剛改的系統}

# verified_by 雙向同步漏寫 → doctor Check 3 一次掃全 vault
python3 scripts/lumos doctor
```

> `valid_until` 過期掃描 lumos 暫無對應(valid_until 用得少;多數用 valid_under 條件式),需要時走 obsidian eval fallback。

**掃出 stale / 過期 → Claude 必做**：
1. 列給使用者看：哪些 Verification 過期 / stale
2. 詢問：「這些要現在重跑、還是先標起來之後處理？」
3. 重跑通過後：更新 `date` / `commit` / `valid_under` / status 改 `pass`
4. 暫不處理：至少確保 status 已是 `stale`，不要保留 `pass` 假象


> （以下為 2026-08-22 搬入版，精簡重述 decisions/verified_by/plan_refs 各節；兩版並存）

### 決策(ADR)· 驗證 · 雙向同步(要點;完整見 `reference.md`)

- **重大決策**(架構/技術/流程/安全選型)`decisions[]` 必填四欄:`context`/`alternatives_considered`(≥2)/`why_chosen`/`trade_offs`——**缺資訊就問人,不可編造**污染學習資產。翻盤:舊條 `valid:false`+`superseded_by`+`ended`,新條重填完整四欄。
- **Verification** 必填 `valid_under`(有效條件:版本/規模/schema)+ `revalidate_when`(重驗觸發)。建 Verification **同步**把 wikilink 加進相關 Systems 的 `verified_by`(雙向,缺一不可;漏寫 `lumos sync-verified-by --apply` 補)。
- **plan_refs**:落地某計劃的 Verification(含後續迭代)填 `plan_refs` 反指計劃節點(意圖鏈,doctor Check 4 把關)。
- **計劃/設計一律寫圖譜計劃節點**(`Projects/<主題>_計劃`,`type:project`),**不寫 `docs/superpowers/specs/`、`openspec/` 等 repo 路徑**——覆寫任何 SDD 工具的預設落點。
- **計劃節點的行為斷言必配具體例**(輸入→預期;寫不出例=該斷言本身即 blocking 級缺陷);**審計修正紀錄每輪固定兩行**:「rN(日期,席數):N 條/blocking N/一句結論」+指標到 `governance/review-reports/<迴圈編號>/` 席報告——細節住席報告,blocking 數帳上無欄、來源=席報告總結句(2026-08-25 [S4],[[Projects/設計審收斂重定義_計劃]];舊案不回溯)。

---


---

## 自足性審計

### 圖譜更新後：Sonnet agent 自足性審計（必做）

**原理**：圖譜的存在目的是讓「沒有主對話脈絡的下一個 session」能單靠圖譜還原現況。所以驗收方式就是模擬這件事——派一個**乾淨的 Sonnet agent**（沒有主對話上下文）只讀圖譜還原脈絡，主對話比對它的還原結果與自己腦中的現存脈絡：**有出入 = 圖譜當下不健全，需補足缺漏後重審**。

**時機**：每次對圖譜的**實質內容更新**完成後（新增/修改 Systems、Issues、Verification、decisions、summary）。純格式修正（typo、缺欄位補登、連結修復）可豁免，但修完建議至少跑一次健康巡檢。

**做法**：用 Agent tool 派出 subagent，`model: sonnet`(Codex 下用 spawn_agent 點名席位,模型寫在席位設定檔——散文審 `lumos_reviewer`(medium)、程式碼審 `lumos_reviewer_code`(xhigh)、高風險 `lumos_reviewer_max`(xhigh);三席模型都是 gpt-5.6-sol)，prompt 模板：

```
你是知識圖譜審計員。只允許讀 docs/{vault-name}/ 下的筆記（唯讀；用 lumos search / context / show / backlinks / decisions 查），
禁止讀程式碼、git log、其他文件——模擬「只有圖譜」的新 session。

請基於圖譜還原以下脈絡，據實回答，圖譜裡找不到的就明說「圖譜未記載」不要腦補：
1. {本次更新涉及的模組} 當初為什麼這樣做、程式碼看不出的限制與踩過的坑、現行有效的決策
2. 最近一次對 {模組} 的變更做了什麼、為什麼做、驗證狀態如何
3. 有哪些進行中(doing)的工作、未結案的 Issue 與未決問題
4. 哪些決策已被推翻、被什麼取代

輸出：條列還原結果 + 末尾列出你覺得圖譜記載模糊或互相矛盾的地方。
```

**判定與處置**（主對話執行）：

| Agent 還原結果 vs 主對話脈絡 | 判定 | 處置 |
|---|---|---|
| 一致，無模糊點 | ✅ 圖譜自足 | 記錄審計 PASS（commit message 或 Verification 註記）|
| 缺漏（主對話知道但 agent 還原不出來）| ❌ 圖譜不健全 | 把缺的脈絡補進對應筆記（summary/decisions/內文）→ **重派 agent 直到一致** |
| 誤讀（agent 還原出與現實相反的結論）| ❌ 圖譜誤導 | 通常是過時決策沒標 superseded、summary 沒更新、或 frontmatter 解析失敗讓 property 隱性消失 → 修正後重審 |
| agent 自己回報「模糊/矛盾」| ⚠️ 視同缺漏 | 逐條釐清補寫 |

**注意**：
- 審計 agent 用 lumos 查（search / context / backlinks / decisions）；lumos 不可用時才用 Read/Grep 唯讀
- 主對話**不可把自己的脈絡餵給 agent**（污染測試），prompt 只給「審哪些模組」的範圍
- 比對時注意 agent 還原不出來的東西，到底是「圖譜缺漏」還是「本來就不該進圖譜」（如一次性對話細節、程式碼查得到的現況）——後者不用補

**留痕（2026-06-23）**：審過且補到一致後，`lumos self-audit <node> [--model sonnet] [--date YYYY-MM-DD]` 蓋 `self_audit: <model>/<date>` 戳記到該節點 frontmatter（純量、走 T1 寫入）。語意：「這整篇被無脈絡乾淨 agent 還原審過」——**節點級**戳記，有別於 ★INVARIANT★ 軸的行級 `[audit:]`（驗單條合約合法性），兩軸獨立。**工具只記留痕，不證明審計真乾淨**（同 guard audit 的 maker/checker 誠實前提）。
- **doctor Check S（軟提醒、不擋）**：`type=system` 節點**無 `self_audit`** → 列「從未跑 L4」；`self_audit` 日期 **< `updated`** → 列「節點更新後未重審（過期）」。用 `warn_soft`、不計 issues、`doctor --ci` 仍 exit 0，是摩擦地板不是 gate（真實性機器驗不了）。
- `[H]` 漏標可逆性提醒（`doctor --ci` 才跑）:掃 diff 碰 prod/外部 API/寄送 → 軟提醒「是否漏標 ★IRREVERSIBLE★」。只提醒、不擋。

### 變體 B：圖譜×程式碼交叉審計（無主對話脈絡時用，以 code 為真值）

標準自足性審計需要「主對話脈絡」當比對基準。**沒有脈絡時**（定期巡檢、接手陌生專案、審很久沒動的大節點），改用程式碼當真值，兩階段、每節點各派一個乾淨 Sonnet agent：

**階段一（還原）**：agent **只讀單篇 Systems 筆記**（禁讀 code/其他筆記/git log），萃取 12~15 條「可被程式碼驗證的具體主張」：
- 挑載重最高的：流程順序、方法/類別名、欄位語意、invariant、邊界規則
- 必須可證偽（「設計良好」這種不算）；筆記有提檔案/方法名就照抄
- 只取 `valid: true`（或 partial 的「仍有效」部分）的決策，被推翻的不要
- 輸出：`C1. [主張] | 預期驗證點: [檔案/方法]`

**階段二（實證）**：另一個 agent **只讀程式碼（嚴格禁讀 docs/——那是被審計對象）**，逐條判定：
- ✅ 一致（附 file:line 證據）／❌ 不一致（說明 code 實際）／❓ 找不到（說明搜過哪裡）
- 多節點時兩階段都可並行（一節點一 agent）

**判定與處置**（主對話執行）：❌ = 圖譜腐爛 → 修筆記（過時決策標 superseded、錯誤描述更正並註明「YYYY-MM-DD 程式碼實證」）→ 建 Verification 紀錄審計結果 → 相關 Systems 的 `verified_by` 雙向同步。**修正一律以 code 為準**——除非 code 本身是 bug（那就開 Issue，不改筆記遷就）。

**實戰教訓（2026-06-10 四大節點首跑，60 主張 85% 一致）**：
1. 最高頻腐爛型態 = 「**決策在別篇筆記被推翻、本篇沒跟上**」——hooks 抓不到（改 code 時只同步了主筆記），交叉審計是目前唯一掃得出它的機制
2. **計數/清單型主張最會漂**（「共 5 處」「6 個檔案」「1 筆」）——寫筆記時這類數字要附截至日期或乾脆不寫死
3. 有筆記**引用了 codebase 不存在的方法名**（從未實證過就寫進去）——升格任何主張前先 grep 一次
4. 同篇筆記可能 KEY 行已更新、decisions 卻沒標 superseded——**自相矛盾**型,審計時兩處都要看


> 「對抗設計審計的 canary」原文（2026-06-19 制定、2026-08-14 全面停用）已搬至〈歷史與停用〉章，僅供回放舊帳判讀，此處不留副本。

> （以下為 2026-08-22 搬入版，精簡重述自足性審計流程；兩版並存）

### 自足性審計(圖譜實質更新後必做)

派**乾淨 sonnet agent 只讀圖譜**還原脈絡 → 主對話比對「還原結果 vs 腦中現存脈絡」:有出入 = 圖譜當下不健全,補缺後**重審到一致**。純格式修正可豁免。審過留痕:`lumos self-audit <node>`(doctor Check S 軟提醒未審/過期)。
> 無主對話脈絡時(定期巡檢/接手陌生專案)→ 改用「圖譜×程式碼交叉審計」(以 code 為真值),做法見 `reference.md`。
> 對抗**設計稿**審計(乾淨 agent 逐輪找洞+引句錨定收貨)→ 走 `lumos-design-loop` skill,不在此。

---


---

## 節點還原（brownfield 冷啟動）

> 白話:接手一個已經在跑、但圖譜是空的(或很稀疏)的專案——七步把功能脈絡從 code 和 git 裡還原成節點。守衛端(〈重生守衛(Check J)〉,見〈合約性標記與合約鏈〉大節)管「重建不准瞎編」;本節管產出端:建哪些、從哪開始、還原到多深。設計脈絡與六輪審計史見 [[Projects/節點還原SOP_計劃]]。

**何時用**:裝了 lumos、圖譜空或稀疏的既有專案;或目擊紀錄佚失的舊模組。最典型觸發:要在龐大既有 codebase 上**加新功能**——先把會碰到的關聯面還原成節點,新功能踩在節點上開發;還原產出直接變成新功能 spec 的護欄素材(共用面清單=不准亂動的承重牆;合約候選=「改了就壞」的**候選**紅線——候選≠已驗,升格走 guard 全鏈才算合約,下游當警示線索不當已證邊界),code-loop 的架構對齊席負責抓「跟既有寫法不一樣」,high 的資安席負責抓能被利用的洞。

**生長哲學=惰性(進場三分岔,本節為正本)**:節點不整倉攤平。進場先查——先 `lumos search <詞>`,命中再 `lumos context <節點>`(接續關係,不是二選一):**有且健全→照既有慣例用,不動它;有但殘缺/過時→照步驟 4 的前置 diff 更新;沒有→走七步產一篇**。圖譜沿著實際被動過的面慢慢長回原始樣貌,永遠不欠「全倉還原」的債(Strangler fig 漸進接管在知識層的同構)。

**七步(步驟 0–6)**:

- **0|進場與最小骨架**:圖譜空 → `lumos init` 裝殼——init **已自動建好** `MOC/index.md` 空殼,**填它、不要另建**(`lumos new` 沒有 moc 型)。正文用 Edit 填:repo 是做什麼的、幾個大件、各自入口在哪(檔案/目錄指針);只寫指針不寫敘事。**先策展再自產**:README/既有 ADR/測試名先撿,撿得到算有據、撿不到才寫推測。**整頁當假設經營**(reflexion models 式):步驟 2 追流或步驟 6 審計完成後,實際依賴與骨架頁不符就**當場 Edit 骨架頁**(對上的改標有據、猜錯的改寫或補新增、不存在的刪)——靠紀律,無機械掛鉤。**骨架停手線:一篇、指針 ≤30 行、不展開**;超大 monorepo 只列第一層大件。
- **1|錨點階梯定位**(冷啟動場景本步含 2–3 直接讀 code,不算違反「lumos 優先」——那條管圖譜有料時):①**獨特字串**(畫面文字/元素 class、CLI --help 或輸出、log 訊息/錯誤碼、字串資源檔)②抓不到(minify/生成碼)→**識別子**(函式/類名/路由/協定欄位/暫存器位址;i18n 兩跳:畫面文字→語系檔抓 key→再搜誰用 key)③都沒有→**結構文件**(建置腳本、DAG 定義、接腳表、部署設定)④一到三級全滅→**動態差分**(software reconnaissance,1995):「會踩到該功能」與「不會踩到」兩情境各跑一次,收執行軌跡或覆蓋率相減——工具用**目標專案自己棧內的**(pytest-cov/JaCoCo/Istanbul 類),與 lumos 零依賴家規無關。**錨點信度**:兩種獨立技術交叉命中才算高(綜述定性結論:混合勝單一)。**兩條紅線**:④前置=能建置、能跑、能收軌跡,不成立(vendor 壓縮碼常態)→退回③老實標推測/佚失,不硬跑;**金流/對外送出/不可逆的功能,禁止在生產環境跑「會踩到」情境**(那等於真的觸發一次)——只准在「斷真實外部端點(webhook/郵件/簡訊)、用測試憑證/假身分、資料可重置」三項齊備的隔離環境,湊不齊就不用這招。
- **2|追流+圈承重牆**:這個單元的輸入從哪來、輸出到哪去、**誰還共用它**。共用面**至少兩個來源**:①拿單元名全域搜用法 ②該棧的間接接線處(DI/IoC 設定、路由表、DAG 依賴清單、建置依賴圖、事件訂閱表);加分來源:git co-change(長期共改=行為上共用)、步驟 1 若跑了動態差分則兩情境軌跡**交集是候選線索**(不是定義——啟動器/登入/遙測雜訊會進交集,先濾掉與功能無關的共通路徑再過兩來源複核)。**要下「沒有別人共用」的否定結論、且它會決定少建節點時:照 CLAUDE.md ★第四條派乾淨 agent 拿原始問題對一次,這個場合沒有降級選項**。順手圈出專案自己的錯誤語言(包裝過的 logger、錯誤碼表——部落知識,git 考古不出來)。產出:共用清單(步驟 4 寫成 RULE);輸入輸出的流向只在追的當下用,程式碼看得出來的不寫進節點。
- **3|考古還原 why**:git 為主——`git log -S'字串'` 找這行哪次進來/離開、`-G` 吃正則、`git log -L` 追函式全史、blame 撞搬家用 `git blame <sha>^ -- 檔` 重跳;**blame 到 squash commit 別停:撈 PR 編號去讀討論串**(理由主要藏在 issue/PR,squash 只抹平 git 內的顆粒)。git 沉默→**非 git 來源**(issue tracker、wiki、部署文件、硬體資料手冊),都沒有才標佚失。標身分:有據標 `[git:sha]`/`[src:路徑:行號]`;推論標 `推測:`;查不到標 `佚失:`——**語序:標籤後可有空白,但 `推測:`/`佚失:` 必須是第一個非空白內容**(`DECISION:推測:依據…`、`DECISION: 推測:依據…` 都合法;`DECISION: 原因不明,推測:…` 夾了文字不算)。**佚失是合格產出**(squash 起家大量佚失是預期);嚴禁從「現在長怎樣」反推發明「當初為什麼」;**`推測:` 行不准引具體識別子當佐證**(編造最常長在像真的細節上)。**考古紅線**:git log/PR/issue 常夾憑證、資安細節、人事內容——**不入圖譜**,只記「涉敏感背景,細節不錄」。
- **4|落節點**:前置=進場三分岔(已存在且健全→不動;殘缺→照〈重生守衛〉第一條 diff 更新別整篇換;從零→往下)。起手 `lumos new system <模組> --code <檔> … --responsibility "<負責什麼、不負責什麼>"`(每支檔有家,2026-09-11:一個模組一篇、它管的檔寫進 about_code、別人的檔用連結;提交前擋沒家的新檔與新寫進去的別人檔名,見 [[Projects/每支檔有家_計劃]])。★`--code` 是還原節點的必要條件★:家是推筆記的入口,還原出來的節點沒說自己管哪些檔,之後每一次寫回都不知道該落哪篇——這次新蓋 regen 章又一支檔都不管的節點,提交前會被擋;真的不管檔的主題篇(整理跨模組脈絡那種),這次一起寫一句負責範圍講明它為什麼不管檔就放行(沿用舊文字不算交代)。★跟著誰住★:組裝檔(依賴注入那種接線用的)跟著它接起來的東西住——按功能拆的注入模組住那個功能的節點;只有一支大組裝檔時才另開一篇「組裝」節點,負責範圍寫「哪個介面接哪個實作、各自活多久,不管實作本身」;★不要把一支組裝檔同時掛進每個功能節點——家太多等於沒家★。版面檔、導覽圖這類非程式檔可以列進用它的那篇(推送前的波及計算與派審查員的圖譜參考會推出那篇;改檔當下那一刻還不會,那要等「指名非程式檔也必須有家」那一案)——骨架摘要預留 WHY/RULE/PITFALL/SEE 四行(用不到就刪),**DECISION 行骨架沒有,用 `summary-add` 加**;summary 用 `lumos summary-add`／`summary-line` 改;只有拆成多行的條目(續行)指令不支援,才用 Edit 手改,注意 YAML 縮排與結尾 `---`。行分工:只放連結的寫 SEE(舊骨架的 FLOW/DEP 指針行改寫成 SEE;程式碼推得出的流程描述不寫);**步驟 2 的共用清單寫成 RULE**(`RULE:這個面被 X/Y 共用,改介面要一起改 [依據:相容] [since:日期] [retire:when-gone:路徑] [src:…]`——`KEY:` 新寫只用於合約行;別塞 DEP,DEP 是「這篇依賴誰」的反方向);**考古出的 why 放 DECISION 行**(J-b 硬擋保護;放別的行只有軟提醒)。時序:**正文與身分標記全部寫完 → `lumos set <節點> regen from-scratch/<日期>` 蓋章 → `lumos lint` → 同一次 commit**;出口審計抓到要修=正常的後續 commit。多節點同批落按**依賴拓撲序**(從步驟 2 追到的流向推,先底層後上層)。**知識分工**:半衰期短、跟單檔綁死的細節就地寫 code 註解,長脈絡與跨檔 why 才進圖譜。落完 `lumos link-candidates <主要 code 檔>` 看有沒有既有節點該連。
- **5|合約候選,不升格**:「改了就壞」清單開 `## 合約候選(收斂時複核,候選≠已標)` 章節,**放這次還原批次的計劃筆記**(Projects/——既有先例全在那,零篇在 Systems);Systems 節點只在對應的那一行旁註「合約候選」。**本步到此為止**。升格是另一次任務:取得意圖證據→改標 ★INVARIANT★→`guard scaffold`(多模組專案挑不出測試資料夾時會擋下,照訊息給 `--out`)→寫測試→`guard bind`→`guard audit`(實形照本檔〈lumos guard〉段,不重抄)。專案沒測試→先補特徵化測試(Feathers:釘現況行為、不判對錯;綁不上≠降格,標「待 seam」;golden master 適合 AI 代產;綁上後 mutation 驗收——變異不翻紅的測試不算數)。
- **6|出口:交叉查核+雙軌留痕**:收工前跑一次 `lumos doctor`,這批還原動到的模組,它們的程式檔在「每支程式檔有沒有家」那段不該再被列出來;真的不該有家的(產生出來的碼、外來的檔),把樣式寫進`.lumos/config.json` 的 `node_home.ignore`——★那個設定只吃字串清單,沒有地方掛理由(硬塞非字串項會被整條略過只印警告)★,所以理由寫在那次提交訊息與這批還原的驗證紀錄裡。再來是**指針級機械核對**——蓋章時 lint 的 J-c 已驗 summary 裡的指針(注意:shallow clone 下 `[git:]` 找不到物件只警不擋,full clone 才算驗過,shallow 要在下述階段二補驗);報告級引用用 `lumos refcheck`(只認**反引號包住的** path[:行號] 且首段是現存頂層目錄;裸寫座標與裸函式/欄位名驗不了——誠實邊界;`lumos search --code` 搜的是筆記不是 codebase,別當 code 側掃描用)。再跑**變體 B 交叉審計**(機制原文見上面〈自足性審計〉變體 B 節):**逐節點**各派兩個乾淨 **Sonnet** agent——階段一只讀單篇筆記萃取 12~15 條可被程式碼驗證的具體主張(且逐條可證偽),階段二只讀 code 逐條判 ✅/❌/❓。本 SOP 的兩條延伸裁定:還原批次**必跑**;**❓ 不可原樣放行**(回頭改標推測/佚失或修掉)。處置:❌ 修筆記(**以 code 為準**;code 本身是 bug 就開 Issue 不改筆記遷就)。留痕**雙軌**:建 Verification 紀錄+`verified_by` 雙向同步,**且**逐節點蓋 `lumos self-audit <節點>`(先例:L4 清帳 30 節點雙軌全蓋)。之後要動 code,走現行紀律(`lumos impact`、design-loop、code-loop);還原節點日後被行為事實打臉→照家規立事故筆記+作廢/supersede,這就是還原內容的收回路徑。

**深度停手線**(與步驟 0 的骨架停手線是兩條規則):夠=這次任務要動的面+它的共用面有節點;不追求覆蓋率、不為還原而還原。深挖由下一個任務驅動。

**機械把關的真實範圍(誠實地圖)**:Check J 只掃 summary 行——硬擋=J-a(★INVARIANT★ 缺意圖證據)、J-b(DECISION 行缺標記)、J-c(懸空指針,**逐行跑**、FLOW/DEP 帶指針照樣驗,但只驗存在不驗「證據真的支持主張」);J-d 對沒標身分的 KEY 行只計數提醒。regen 章是宣告制,不蓋完全繞過。prose 級誠實機械驗不了——防線是步驟 6 的交叉審計。

## 同步規則（何時更新知識圖譜）

### 程式碼變更後（必做）
寫進改到那支檔的家（`lumos impact --file <檔>` 找）：這次為什麼這樣改（`WHY:`）、新出現的程式看不到的限制（`RULE:`）、踩到的坑（`PITFALL:`）；程式碼查得到的檔案、端點、表結構不要抄。計劃裡完成的項目用 Edit 打勾。

### 更新筆記後（必做）
`lumos backlinks <剛改的節點>` 看誰引用它 → `lumos search <相關關鍵字>` 逐一確認是否過時。

### 發現 Issue 時
`lumos new issue <名稱>` 建檔 → `lumos set` 填 status/type/priority → body 用 Edit 寫現象/相關系統/解法/狀態。

### 里程碑完成時
`lumos set <計劃> status done` + `lumos set <計劃> updated <日期>`;相關 Issue 一併 `lumos set ... status done`。

### 退場自問（code 有「拿掉/反轉」的改動時，收工前跑一遍）

1. 這次改動**拿掉或反轉**了什麼？（函式/呼叫點/欄位/條件/預設值——過期幾乎都來自拿掉，不是新增）
2. 把那些名字逐個丟 `lumos search <名> --code`（--code 必帶：search 預設排除 code block；另注意預設排除 superseded）。哪些節點內文在講它們？貼原句。
3. 逐句判：改動後這句還成立嗎？成立→一句話為什麼；不成立→**現在改掉或標作廢**。
4. **這次有動到使用者看得到的畫面嗎？**（Android／web UI 都算）
   有 → 除了單元測試，補一支**可重放的 UI flow 檔**（Android＝maestro `.maestro/*.yaml`），
   並用 `[test:<平台>:<flow名>]` 綁回該功能的圖譜節點;專案有 `.lumos/macrobench.json` 的 `e2e` 段時,另把 flow 登記進 `e2e.flows` 與 `e2e.features`,用 `android-e2e-run.sh --changed` 驗(iOS 專案是 `ios-e2e-run.sh --changed`;見 lumos-android-evidence〈端到端驗收〉與它的 `ios-e2e.md`)。
   ★斷言必須含「畫面上出現什麼字」★——只斷言「有沒有被擋」等於白做（實例：折扣超過 100%
   確實被擋，但畫面顯示的是登入頁的「請輸入員工編號!」，單元測試結構上測不到）。
   寫法與七個坑見 `reference.md` 的〈產 maestro UI flow 的派工要求〉。
   ★綁定前置★：`guard bind`／Check T **只認 `KEY:★INVARIANT★` 行**——該節點沒有合約行就
   **別為了綁而標**（鐵則：不確定是不是合約就不標）；先只寫 flow 檔、在節點內文記一句指向它。
   缺工具 → 先列出要裝什麼、人同意才裝（見〈`lumos guard`〉的「工具缺席」）；沒同意、沒裝置或起不了環境 → **明記「未驗＋原因」**，不得靜默跳過。
⚠ 新增一條 verified_by/related 連結**不算同步**。有裝 delguard（pre-commit Gate DG）的 repo，S1 命中時會機械吐**上面 1-3 這三問**（delguard 不管 UI，第 4 問純靠自律）；沒裝的 repo 四問全靠這段自律。


---

## 跨 session 傳訊與 CI

### CI 回流細則

- **push 後拉回 CI 結論（僅當專案 `.lumos/config.json` 宣告 `ci` 區塊時；未宣告＝此條不存在）**：`lumos ci-wait` → 綠且 `verdict=green` 才收工；**rc1（紅）＝當輪修**（讀它印的失敗步驟＋log 尾段 → 修 → 推 → 再等，上限 2 次，仍紅則寫 Issue 攤給人）；rc0 但 verdict 是 `timeout`/`no-run`/`unavailable`/`undetermined` **不算綠**（分別是：還沒跑完要手動查／此 sha 沒觸發任何 workflow／環境缺 gh／跑完了但結論既非成功也非失敗——`cancelled`·`action_required`·`stale`，要人判）。**紅燈不過夜**：修不完也要在收尾報告明講「main 上有紅燈未解」，不得靜默收工。⚠ **這是觀測不是強制**：`ci-wait` 擋不了 push、也擋不了 merge，工具缺席／config 壞損一律 fail-open rc0；要「紅燈進不了 main」得在 GitHub 設 branch protection required check（本工具不碰 GitHub 設定）。

### 跨 session 傳訊的形狀(2026-08-14 拍板)

本專案改動需要**他專案配合**時,可用 `ListAgents`/`SendMessage` 直接通知對造 session(實測互動視窗雙向可用、能喚醒閒置 peer,見 [[Verification/2026-08-14_跨session傳訊互動視窗實測]])。

> ★鐵則★ **訊息只傳「指標＋觸發」,不傳「內容本身」。**

理由:訊息內容只活在對造那個 session 的記憶裡,視窗一關即蒸發;把協同結論當訊息送過去就算數 = 在圖譜之外長出第二個沒人維護的真相源。

三步形狀:①先把改動寫進圖譜(跨專案規則走核心圖譜升格) ②訊息只說「我動了哪一條/去讀哪個節點/你那邊要跟什麼」 ③明確要求對造把跟進結果也寫回它自己的圖譜。

⛔ **禁止**:拿傳訊當「問規則的捷徑」(規則權威在圖譜,不在誰的 session 記憶)、拿 peer session 當審計獨立席次(脈絡髒於全新子代理且更貴)、以及**把本 session 被閘擋下的動作轉請 peer 執行**(權限洗白;同機確實存在跳權限確認的 session,此條純自律無機械守衛)。
> ⚠ 本節目前**沒有任何機械檢查**在守——對造沒把跟進寫回圖譜,工具不會知道。

---


---

## 產 maestro UI flow 的派工要求（Android UI 驗收）

> 設計脈絡在 **lumos-toolchain 的** `Projects/Android側UI測試綁圖譜工作流_計劃`（本節是跨專案通用摘要；消費端專案的圖譜查不到那個節點是正常的）。

派 agent 產 flow 時，prompt 必須含下列全部：

**1 · 斷言要驗「使用者看到什麼」**
```yaml
- assertVisible: "折扣超過上限。.*"
- assertNotVisible: "請輸入員工編號.*"   # 回歸釘：不可再退回誤用的字串
```
只斷言「流程有沒有被擋」等於白做——回傳值對、UI 拿它去換錯的字串，單元測試結構上測不到。

**1b · 斷言要對到驗收句**（專案 `e2e.features` 的情境寫了 `accept` 時；單源在 **lumos-toolchain 的** `Projects/UI流程驗收句與檢查對照_計劃`）：每個斷言加 `label: "驗收:<功能>.<情境>#<id>"`，一個斷言只對一句；派工詞要附那個情境的驗收句清單。新情境的每一句都要有一個真的跑過、狀態完成的斷言帶它的 label，推送前會逐句對照；`optional: true`、條件沒成立的 runFlow、AI 類檢查都不算數。

**2 · 命名與位置（錯了會「Check T 綠但 flow 壞」）**
- `name:` ＝檔名去副檔名轉底線（`smoke-05-x.yaml` → `smoke_05_x`），**識別字**、**該行無其他內容**（不得有行尾 `#` 註解）、**放在 `---` 之前的 config 區塊**。
- 要綁的 Kotlin 反引號測試名(含中文、空白)寫進 `[test:]` 時照原樣寫、反引號可留可去(整串被一對反引號包住會拆殼);不收半形逗號與方括號(2026-10-15 起,見 [[Projects/測試名收自由字串_計劃]])。`guard scaffold --method` 仍要識別字(它拿名字產程式碼)。

**3 · 七個會「沉默地做錯事」的坑（回報成功但做的是別的事，比紅燈危險）**
| 坑 | 症狀 |
|---|---|
| 同畫面兩個鍵盤共用同一組 `resource-id` | 用 `text:`／`id:` 選會打到另一個，不報錯 |
| Maestro 的 `text:` 是**全字串正則** | `tapOn: "."` 匹配任意單一字元（實測把 3.25 打成 3125） |
| 選付款方式會自動帶入金額 | 再自己輸入反而算錯 |
| SeekBar 要 `swipe` 不能 `tap` | 起點落在元件外會靜默無效 |
| `name:` 行帶行尾註解 | discover 抓不到 → Check T 判懸空（紅在 doctor，人會找錯方向） |
| 人與 agent 同時操作同一台裝置 | 每個 `tapOn` 都點到「某個東西」→ 綠燈但畫面狀態已亂 |
| `name:` 放在步驟區 | Check T 不看 `---` 分界 → 照樣判「存在」（綠），但 maestro 讀不到、flow 壞 |

**4 · 完成判準**
- 專案的 `.lumos/macrobench.json` 有 `e2e` 段時:新 flow 加進 `e2e.flows`,並在 `e2e.features.<功能>.cases.<情境>.flows` 登記(沒有那個功能就新開,`paths` 寫這個功能的程式路徑),然後用 `sh scripts/templates/android-e2e-run.sh --case <功能.情境>` 實跑(iOS 專案換成 `ios-e2e-run.sh`);沒登記進 `features` 的 flow,整套驗收照樣會跑(看的是 `e2e.flows`),但按功能跑挑不到它。細節見 lumos-android-evidence〈端到端驗收〉。
- 新流程至少要有一個斷言（推送前零檢查的新流程會被擋）；只做前置的步驟寫成子流程用 `runFlow` 引進來，不列進 `e2e.flows`。
- ★以**檔案形式**實跑通過一次★才算完成（inline 跑得通 ≠ 寫成檔案跑得通：`runFlow` 相對路徑、`optional`、共用子流程都可能出錯）。
- 跑之前先確認裝置 ready（各專案自填清單，如 `.maestro/README.md`）。
- ★金流前置★：flow 只准跑**測試門店／測試帳**；測試門店未確認前，該 flow 標「僅手動、不進回歸集」，終審不得自動 `run`。

**5 · 天花板（要講給人聽）**
版面一改就要重錄；`name:` 唯一性與 name↔檔名一致性都沒有機械守衛；`[kill:]` 第三階在 UI 層走不通（斷言被刪掉不會有任何機械檢查翻紅）。例外：新流程整支零檢查會被擋、新情境的每一句驗收句要有斷言對到（有斷言的流程刪掉一條斷言仍然不會紅，只會在推送時提醒檢查數變少）。

**6 · 有基準圖的畫面：跑腳本，不要開頁看一眼**
流程本體在 **lumos-toolchain 的** `Projects/截圖基準驗收流程_計劃`（消費端圖譜查不到是正常的）。專案的 `.maestro/` 裡若有 `visual-check.sh`，代表那個畫面已有人核可過的基準圖：
- 驗收：`.maestro/visual-check.sh <畫面> <證據目錄>`。退出 0 就是畫面沒變；退出 1 會印一行「畫面 X 相符率 Y%，門檻 99.5%，diff 在 …」並把 diff／實際／基準三張圖搬進證據目錄，照抄回報。
- ★agent 永遠不跑 `visual-record.sh`、不動 `.maestro/baseline/`★——回歸還是預期改版由人裁，改版才由人重錄並開 PR 看圖。
- 不准為了讓動態內容過關而降門檻（`THRESHOLD`）；要釘資料、釘狀態列或 `cropOn`。
- 截圖比對抓「版面位移／破圖」很準（跑版一定紅），但抓不到「小字改動」（加兩字只動 0.17% 像素會放行）——文字關鍵的斷言仍要用 `assertVisible "字串"`，兩者並用。
- 前置沒過（模擬器沒開、機型不對）腳本會退出 1 並說原因：回報「環境未就緒＋原因」，不得靜默跳過。
- 沒有基準圖的畫面照舊：開頁看一眼、截圖進證據。

---


## 其他注意事項

### Obsidian（僅 GUI 檢視;指令參考已刪）

日常讀寫巡檢**全用 lumos**(見上方速查表)。Obsidian 只當**檢視器**,且只在這幾件 lumos 做不到時用(做法查 `obsidian --help`,不列指令):
- 在 App 開圖譜關係圖 / 開筆記或搜尋視圖給人看
- **權威解析驗證**(「這篇 Obsidian 到底讀不讀得到」最終判定) · **File Recovery** 版本比較 · 白名單外 frontmatter 的 `processFrontMatter` 寫入
> vault 有 `.obsidian/` = 會被 App 開 → frontmatter 四鐵則(頭版)因此是活的。若已純 headless 不開 Obsidian,連本節都可刪。

### MOC（Maps of Content）維護

MOC 是索引筆記，彙整某個主題下的所有相關筆記。
當某個領域的筆記超過 5 份時，建立或更新 MOC。

### 注意事項

1. **Mermaid 換行**：Mermaid 區塊內換行用 `<br/>` 不是 `\n`
2. **Wikilink**：筆記間互連用 `[[筆記名]]` 或 `[[資料夾/筆記名]]`
3. **不要覆寫**：優先用 `append` / Edit，除非明確要重建
4. **更新 updated**：每次修改筆記後，更新 `updated` property
5. **中文檔名**：可直接使用
6. **隨 git 版控**：所有變更被 git 追蹤，commit 時一起提交
7. **衝突處理**：圖譜、記憶、程式碼對不上時，照 CLAUDE.md〈怎麼用〉第 3 條裁；記憶不能當依據
8. **Verification 豁免**：Verification 筆記不需要 `summary` 和 `updated` 欄位（有 `feature` + `date` 已足夠），**但 `valid_under` + `revalidate_when` 是必填**
9. **避免假 Tag**：內文中的 `#` 會被 Obsidian 解析為 tag，顏色值用 backtick 包裹（如 `` `#FFF3E0` ``），編號用 `1~3` 不要用 `#1-3`
10. **ADR 不可編造**：`decisions` 的 `context` / `alternatives_considered` / `why_chosen` / `trade_offs` 若無法從對話/code/commit 推得，**問使用者**，不可生成似是而非的內容污染學習資產
11. **Verification 巡檢時機**：開工前、commit 圖譜更新前、重大環境/依賴/schema 變更後，跑健康檢查 eval 指令掃 `status: stale` 和過期 `valid_until`
12. **verified_by 雙向同步**：新增/廢棄 Verification 時，**必須同步**更新對應 Systems 的 `verified_by`；改 Systems 時優先讀 `verified_by` 而非跑 backlinks（backlinks 含 Issues/Sessions 雜訊）

### 另開的工作區掛回來後 git 不認得

症狀：隨身碟沒掛或資料夾搬走的那段時間跑過 lumos，掛回來後 `fatal: not a git repository`。2026-12-28 以前的 lumos 收自己的暫存工作樹時，會把當下資料夾不在的工作區登記一起清掉；更新後不會再發生，已經中的照下面救。先不要跑 `git gc`。

檔案、分支、分支上的提交都還在。下面在主要的那個工作區跑：

1. 借一份新登記：`git worktree add --no-checkout <暫時路徑> <原本的分支>`；原本沒掛分支就寫 `--detach <原本停的提交>`；記不得停在哪就只寫 `--detach`，第 4 步再找。
2. 接回去：把 `<暫時路徑>/.git` 這個檔蓋到 `<原資料夾>/.git`，刪掉暫時路徑，再跑 `git worktree repair <原資料夾>`。
3. 重建索引：`git -C <原資料夾> reset`。檔案內容不動，已加入的要自己重新加入。
4. 撈沒掛分支的提交與加入過的內容：`git fsck --lost-found`。原本沒掛分支的，從列出的 dangling commit 挑出自己的，`git -C <原資料夾> reset <提交>`。列不出來，代表原本停在別的分支或標籤已有的提交、自己沒新增過：跑 `git log --oneline --all`，挑檔案差異最少的那一個（`git -C <原資料夾> diff --stat <提交>`）。

救不回的：操作紀錄、合併或變基做到一半的狀態、那個工作區自己的設定、它的子模組裡沒推送的提交。常放在隨身碟的工作區，平常就用 `git worktree lock <路徑>` 鎖住，git 自己的自動回收也不會清它。

### 指令怎麼找(別憑記憶,開索引)

**`commands/INDEX.md`**(本 skill 目錄下)是 124 個指令的總目錄:先看「grep 衝動對照表」,再按你正在做的事開十個子檔之一(進場查脈絡 / 動手前算波及 / 寫回圖譜 / 自檢與健康 / 設計審查迴圈 / 代碼審與推送 / 安裝維運 / 自動跑的 / 節點還原 / 資安護欄)。只開需要的那一個;`06-代碼審與推送.md` 很長,先拿擋下訊息的關鍵字在裡面搜。

最常用六條(其餘開索引):
| 你在想… | 敲 |
|---|---|
| 這件事為什麼這樣 / 圖譜記了嗎 | `lumos search <詞>` → `lumos context <節點>` |
| 動這段有什麼不能碰 | `lumos contracts <節點>` |
| 改這個會波及什麼 | `lumos impact --file <檔>` 或 `--diff <範圍>` |
| 改狀態 / 加驗證紀錄 / 記決策 | `lumos set` / `lumos append` / `lumos decision-add` |
| 寫完一篇 | `lumos lint <節點>` |
| 收工 | `lumos doctor` |

**被催「直接改、不用解釋」時**:不解釋可以,不查不行——改 code 前 `lumos impact --file <檔>` 一行(幾秒),沒它你改到合約都不知道。
| 計劃結案前看哪些條款沒綁測試/沒寫怎麼驗（舊制「誰認領」欄照印） | `lumos spec-trace <計劃節點>` |


---

## 歷史與停用(只供回放舊帳判讀,不是現行規則)

### 對抗設計審計的 canary（test-the-tester，2026-06-19）

> ⛔ **協議已於 2026-08-14 全面停用**(Enzo 裁,單源=Systems/canary-audit d5)——本節植入/判定/panel 變體全部**不再執行**,僅供回放歷史帳判讀。現行:輪記帳 `lumos canary record none ...`(純處置帳載體);「審計員有沒有讀」由 quote-check 引句錨定把關;收斂閘=design-loop 與 code-loop 皆 `--disposal`(code-loop 08-08 起;多席 2026-08-25 甲裁後亦然,`--gate --panel` 僅舊迴圈回放;none 制輪有效=記帳席≥2)。

派乾淨 agent 對抗審計一份 **spec/設計稿**(挑毛病、找 blocker)時,**順手驗證審計員這輪有沒有認真讀**——放水審計員回報的「沒問題」是最危險的假乾淨。做法(★停用前舊制★):

1. **植一個 canary**:在審計用的**工作副本**裡塞一個刻意、已知、**純加性**的瑕疵(只允許不牽動其他段落的型:**指向不存在章節的交叉引用**、或**約束引用未定義的詞**)。**禁用「與某段矛盾的需求」**那類非局部 canary(會污染審計員對被矛盾那段的真實意見)。給它一個唯一 token 當定位記號。**提交的文件永遠不含 canary。**
2. **正常跑審計,不告訴 agent 有 canary**(講了就作弊)。
3. **判定**:唯一算數的是 agent **清楚且正確描述了那個瑕疵**(光是 token 出現不算)。
   - **抓到** → 這輪是醒的;只信它對**同類、同段**的真實 findings(不是全面合格證)。移除 canary、依真實 findings 改。`lumos canary record caught --auditor <模型>`。
   - **沒抓到** → 放水。**這輪判決作廢**,換不同 canary 重跑。`lumos canary record missed --auditor <模型>`。連 2 次 missed 就升級模型/把文件切小(升級前 `lumos gov --since 7` 看 missed 史)。
4. **panel 變體**:一輪派 N 個審計員時,每個各給自己的 canary;漏抓自己 canary 的剔出投票。

**收斂留痕(2026-06-19;讓多輪審計能機械終止)**:把每輪記成一筆帶 loop 的 canary——`lumos canary record caught|missed --loop <設計slug> --severity clean|minor|major|blocker --findings <存活折入條數> --auditor <模型>`(`severity`=忠實轉錄審計員的最嚴重 finding;`--findings`=辯方裁決後存活折入的真 finding 條數)。收斂查詢用**證據閘**:`lumos loop status <slug> --need 2 --gate --spec <spec md> --repo <root>`——輪次紀律(連 2 輪 caught+乾淨)為必要條件,合取 G1(spec 引用座標 refcheck 全 ok)與 G2(發現枯竭:findings 單調不增、末輪 ≤1 且末步下降)→ exit 0=GATE PASS(綠燈進實作)。missed/缺 severity/blocker/major/引用壞座標/發現未枯竭都讓它不收斂(逼修了再審);不帶 `--gate` 為舊版純輪次判準(向後相容);panel/light/settle 三模式判準各異(見 design-loop skill,settle=清單全結清∧G1∧G3)。`gov` 看得到整段輪歷史。
> **gate 契約補注**:`--spec` 在 code-loop 情境可省略(`loop status --gate` G1 skip,無 spec 可驗引用座標屬預期);design/spec loop 仍帶 `--spec`(G1 會跑 refcheck 驗引用座標)。**design-loop 新制(2026-08-04)**:收斂閘改 `loop status --disposal --spec <計劃> --repo <root>`(處置閘各步:G3∧處置帳全清∧留痕 sha 重驗∧quote-check 引句全錨定∧條款綁定(設計審,2026-09-08)∧資安席(代碼審 high,2026-09-11));panel 閘(`--gate --panel`)僅供已定錨 panel 記帳的舊迴圈與帳面重放——code-loop 自 2026-08-08 起亦走處置閘(2026-08-25 d2 訂正,原「留給 code-loop」說法過期)。

**天花板**:canary 抓得到「審計員根本沒讀/只吐通用回應」,**抓不到「讀了但複雜權衡判錯」**;判定「有沒有抓到」「severity 多嚴重」都由植入者自己做、無外部檢查——canary/收斂是**降低放水機率的摩擦 + 可觀測地板**,不是閉合驗證或 oracle。設計全文見 `docs/design/2026-06-19-canary-audit.md`、`…-convergence-recording.md`。


