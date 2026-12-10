# 首輪前掃紀錄:CSharp資安靜態檢查_計劃(2026-12-08,計劃編寫員)

preflight-4: ran

- 被掃的檔:`/Users/enzo/harness/lumos-csharp-l4-sec/docs/lumos-toolchain-knowledge/Projects/CSharp資安靜態檢查_計劃.md`(864 行;分支 `csharp-l4-seccheck`,底座主線 3dd7780b0;未提交)
- 起點:上一位編寫員的修訂版四(暫存區,764 行)
- 四項:①未定義的詞 ②壞引用 ③範圍自相矛盾 ④機械宣稱驗語意(開檔讀碼,能跑就跑)
- 這份前掃是編寫員自己做的(不是另派的便宜代理);舊否決清單另派了一個乾淨代理整份讀。
- 機械檢查最後一次結果:`lumos lint` 0 問題;`refcheck` ok 24、missing 0、planned 1;`prose-lint` 0 處;`pitfalls --check` 有節;`fold-check` 只有「正文提到、開頭欄位摘要沒提」的單邊提醒(計劃筆記沒有摘要欄位,已合入的地基計劃同樣有 99 條),沒有鏡像段矛盾;`spec-gate` 結束碼 0、判風險高、依據來源 32 列過、範圍覆蓋 9 項過、預期值表 65 列過、條款 22 條全標(懸空 13 條都是還沒寫的新測試)、S6 與 S20 綁的既有測試跑綠;`doctor` 0 issues。輸出存在同目錄 `spec-gate-final.out`、`lint.out`、`refcheck.out`、`fold.out`、`pitfalls.out`、`prose.out`、`doctor.out`、`rejections.txt`。

## ① 未定義的詞(3 處,直接修)

| # | 改前 | 改後 |
|---|---|---|
| 1 | 全文用「上一版」「原範圍 5」「原範圍 6」,但修訂版四之後「上一版」指誰不清楚(有的指修訂版三、有的指修訂版四) | 〈實測〉用詞加一條定義修訂版三、四、五;全文「上一版」改成指名的「修訂版三」或「修訂版四」;〈範圍〉開頭寫明「原範圍 N」是修訂版三的編號 |
| 2 | 「接閘設定」「覆核設定」「停放設定」「三級設定」「已知誤報樣本」到處用,沒有一處說是哪三支檔 | 〈實測〉用詞加一條:三份 `sgconfig*.yml` 各載哪個目錄;已知誤報樣本 = `review-fp-` 開頭的好例 |
| 3 | 預期值表與範圍 9 用「改壞甲、乙、丙、丁、戊」,〈實測〉八列五種改壞時沒標代號、順序也跟輸出檔不同 | 〈實測〉八那一句照 `neg-run.txt` 的順序標上甲到戊 |

## ② 壞引用(8 組,直接修)

| # | 改前 | 改後 |
|---|---|---|
| 1 | 計劃引用暫存區 `…/scratchpad/l4sec/` 底下的輸出檔、兩份獨立計劃素材、裁定檔(會被清掉) | 複製到工作樹 `governance/review-reports/CSharp資安靜態檢查/evidence/`(共 54 支,含索引、裁定檔複本與主線重跑輸出;沒有任何 `.py`、`.cs`、`.yml`),計劃改引那裡;開頭定義「證據目錄」 |
| 2 | 引用暫存區 `…/scratchpad/peer-reports/` 的 `w27/out/…`、`w30/work/…`、`w9/work/…` | `w27/out/` 28 支、兩份報告、對照輸出、原草稿、原型規則檔複製進證據目錄;小專案本身與四份真 SARIF 沒複製,計劃寫明「現在開不到」 |
| 3 | 引用六支 `.py` 腳本(`gen_pack.py`、`patch_docs.py`、`hits.py`、`mutate.py`、`emu_tests.py`、`neg_probe.py`、`rule_effective_diff.py`) | 卷證不放腳本:改成描述它們做了什麼、引它們的輸出檔;`patch_docs.py` 的三處改動改引規則包補丁裡的差異 |
| 4 | `exp/perm.out`、`exp/out-sarif.stdout` 等、`w30/work/sarif_diff.out`、`rule_effective_diff.out` | 複製時副檔名後加 `.txt`,計劃裡的檔名跟著改(逐一用程式核過 32 個相對路徑都存在) |
| 5 | 範圍 2、附錄 A 指「複本規則包 `…/l4sec/pack/`」 | 改指 `evidence/l4sec/第一批規則包_對主線3dd7780b0.patch`(對主線的差異;驗過 `git apply -p2` 套回主線複本後逐檔相同、共用自檢結束碼 0) |
| 6 | 「見要人裁第 1、2、3、5、7、9 項」——那些項已被 12-08 的 13 項裁定決定 | 改成指〈已裁定〉第二張表或「2026-12-08 裁定」;〈要人裁〉重排成四小節(交設計審席判、交編排者、待使用者複核、列給使用者) |
| 7 | 依據來源表「其餘第一批規則的依據」那一列出處欄沒有可查的出處(`spec-gate` 擋) | 改成「實測 2026-12-07:…」開頭並附 CORS 文件網址 |
| 8 | 地基計劃只寫文字(當時還沒進主線、連結會斷) | 改成 `[[Projects/CSharp規則包地基與回合結束檢查_計劃]]` 連結,`related` 加一項(主線已有那一篇) |

## ③ 範圍自相矛盾(6 處,直接修)

| # | 改前 | 改後 |
|---|---|---|
| 1 | 開頭、範圍 2、〈實務隱患〉對地基的相依、〈已裁定〉都寫「地基還在分支上、沒合進主線」「要等地基合入主線」 | 改成現況:2026-12-08 經 PR #281 合進主線(3dd7780b0),本分支從那裡開出;相依段改寫成「主線再動時補丁可能套不上,照差異手改、重跑自檢」 |
| 2 | 範圍 7 寫「只動這一支函式(`_alert_read`)」;裁定第 8 項要一併修規則檔讀不了 | 範圍 7 加「改法二」:`_load_rule_dirs`、`alert_load_rules` 加預設關的選填參數 `errors`,`alert_pack_problems` 傳它;S19、預期值表、回退、撤除清單、〈不做〉第 9 條、守衛面②、Systems 節點的 PITFALL 都跟著改 |
| 3 | 〈不做〉第 9 條「共用自檢除了範圍 7 那一處,不加任何參數或判準」跟上一條衝突 | 改成「除了範圍 7 的兩處…不加任何命令列參數或判準」,並寫明 Kotlin 整套與 `--choice-pack` 的規則檔讀不了不處理 |
| 4 | 範圍 9、S22 釘「五句」;但範圍 2 自己往節首段補了第六句規矩(保留代號) | S22、範圍 9 改成六句(多釘「這幾個代號保留、不拿去編別的規則」);預期值表加一列(未實跑,推定);依據來源加一列 |
| 5 | 上一輪複本的型錄節首段把補的那一句貼了兩次(共用自檢與負向斷言原型都沒報) | 規則包補丁裡只留一次;計劃〈實測〉九寫明這件事與〈八〉的輸出是在重複還在的複本上跑的 |
| 6 | 範圍 2 寫 `t_csharp_rulepack_unwired_dir`、`t_csharp_rulepack_ignores_filename_only`「這次沒逐行讀,落地時跑一次看紅不紅」 | 兩支都讀了:沒有寫死條數,靠 `_CSPACK_LEVELS` 逐條跑;後一支的判斷對 11 條新規則在暫存區模擬過(都只中自己、`.g.cs` 0 命中);計劃改成「不用另改期望(讀碼加模擬;落地時實跑確認)」 |

## ④ 機械宣稱驗語意

### 有改的(4 條,改前→改後)

| # | 計劃原句 | 讀到或跑到的 | 改後 |
|---|---|---|---|
| 1 | 〈實測〉六:「`_secev_cov_sarif`…要求至少一筆 `invocations`、每筆 `executionSuccessful is True`、沒有 error 級通知」 | 主線 `scripts/lumos` 的 `_secev_cov_sarif` 只看 `toolExecutionNotifications`;`toolConfigurationNotifications` 是 `_secev_sarif_run` 另外擋 | 改成「每筆的 `toolExecutionNotifications` 裡沒有 error 級(它不看 `toolConfigurationNotifications`;那一種由 `_secev_sarif_run` 另外擋)」 |
| 2 | 〈實務隱患〉外部呼叫:「離線還原失敗…只有現在那版失敗 → 當新增的建置錯誤擋下;兩版都失敗、錯誤相同 → 互相抵掉、改到的檔列成沒檢查到;讀碼,沒實跑」 | 主線技能文件〈檢查閘接法〉寫的是「還原套件失敗只發生在其中一次建置時也會被擋…重跑即可」;「兩版都失敗互相抵掉」我在程式裡沒讀到能確認的段落 | 改成引技能文件那一句,並寫「兩次建置都還原失敗時會怎樣,這份沒讀到能下結論、也沒實跑」 |
| 3 | 範圍 9:「原型的改壞甲、丙、戊三種…地基測試都照綠」(寫成事實) | 讀 `t_csharp_idioms_stop_recipe_allowed`:只取小節第一個 json 圍欄、其餘比 15 句片語各一次,所以推得出照綠;但沒有人真的把主線文件改壞去跑那支測試 | 句尾加「(讀主線測試原文推定…沒有真的把主線文件改壞去跑)」 |
| 4 | 範圍 7:「`--alert-pack` 以外的路徑(Kotlin 整套、`--choice-pack`)不經過它,輸出不變」(只講 `_alert_read`) | `_alert_read` 確實只被 `alert_pack_problems` 呼叫兩處;但裁定第 8 項要修的 `_load_rule_dirs` 是 Kotlin 整套的 `load_rules` 也在用的;`--choice-pack` 讀規則檔走 `choice_rule_ids`。實跑:規則檔權限 000 與補非 UTF-8 位元組各一次,都是 traceback、結束碼 1,後者最後一行沒有檔名 | 範圍 7 改寫(見 ③-2),明寫 Kotlin 整套不傳 `errors`、行為不變;把「不是 UTF-8 的例外不帶檔名」當成要在逐檔處接的理由 |

### 核過、不用改的(讀主線 3dd7780b0)

- 規則層 `ignores` 八項:共用自檢 `ALERT_REQUIRED_IGNORES` 與測試 `_CSPACK_IGNORES` 一致。
- 各級收的嚴重度:`_DIR_SEVERITY`(接閘 error、warning;覆核 info;停放四級)。跟「清單型 info 放停放級」「M4 報 rules/ 只收 error/warning」一致。
- `_alert_read`:先 `is_file()`、再接 `UnicodeDecodeError`,`OSError` 沒人接;實跑型錄檔、技能文件權限 000 各一次,traceback、結束碼 1。
- `alert_pack_problems` 的 `compared` 兩格:讀檔出錯時維持 false。
- 地基測試寫死的六處(`_CSPACK_LEVELS`、「4 條規則」「停放 3」、已知誤報樣本清單與 `{"cs-task-result"}`、代號清單 SGC-1、2、3、5、兩處前置斷言的 4)都在計劃列的那幾支測試裡。
- `t_csharp_idioms_stop_recipe_allowed` 沒有任何一條比 `--format`。
- `_lint_wt_allow`:`--format` 的值只擋特殊字元與被禁參數;`--config` 只要求落在 `<工具鏈根>/configs/ast-grep/` 底下、不分級。
- 技能文件標題結構(`### 回合結束檢查` 在 `## 機檢接線` 底下;`## 檢查閘接法` 後面緊接 `## 選擇點`);型錄節首段五句各一次;技能文件現文兩個設定檔名各一次、`**/obj/**` `**/bin/**` 零次。
- 〈六〉〈七〉表的 23 個函式與常數名各一個定義;`ruleConfigurationOverrides` 零筆;兩句早退理由、「設定檔一律取現在版」、`~msg~` 字樣都在。
- `_secev_sarif_run` 版本取 `version` 再退 `semanticVersion`;`_secev_sarif_calibration` 只比 `drivers` 與每條宣告規則有命中;`_secev_norm_uri` 只做三件事;`_lint_new_project_targets` 只照宣告的副檔名認;`_DEP_MANIFEST_SUFFIXES` 含 `.csproj`。
- `_DOTNET_SARIF_TARGETS` 設 `ErrorLog` 並寫 `.covered`;技能文件的整專案宣告範本用 `{LUMOS} dotnet-sarif … --out-dir {LINT_SARIF_DIR}`;`lint-check --smoke` 存在。
- Roslyn 報告的工具名 `Microsoft (R) Visual C# Compiler`:在 `evidence/w27/out/b13-secev-scenarios.txt` 看得到。
- 圖譜:`lands_in` 四篇、`related` 八篇、`Systems/資安威脅類別表`、`Systems/pitfalls-code-loop` 都在主線;`Systems/csharp規則包` 的 RULE 是 10 處、一成。

### 跑過的(暫存區複本,輸出在 `evidence/l4sec2/主線複本重跑_2026-12-08.txt`)

- 主線複本自檢:4 條(接閘 1、覆核 0、停放 3),結束碼 0;套補丁後 15 條(接閘 1、覆核 0、停放 14),結束碼 0。
- 三級設定掃全部樣本:`cs-auth-` 壞例 25 處、五支已知誤報樣本 8 處,檔名與行號跟計劃〈實測〉八的表逐列相同。
- 規則檔讀不了、不是 UTF-8;型錄檔、技能文件讀不了:四種都是 traceback、結束碼 1。

### 沒驗到的

- 〈八〉的逐項改壞 14 種、回合結束 `--format json` 實驗、負向斷言原型:腳本是上一位的、沒進卷證,這次沒重跑,沿用輸出檔。
- 所有 dotnet 實跑(〈實測〉一到五)、CA5359 與 ASP0001 的行為:沒重跑。
- 地基測試在加了 11 條之後紅不紅:這一階段不准改規則包與測試,只有讀碼與模擬。
- 〈舊否決比對〉前半(12-06、12-07 查的那幾列):只確認節點還在,內容沒逐列重讀。
- 上網:這次沒有新開網頁(沒有新增需要外部事實的說法);計劃裡的網址沿用上一位 12-07、12-08 開過的紀錄。

## 舊否決清單(`lumos rejections`,744 筆)

- 2026-12-08 在工作樹重敲,輸出存 `rejections.txt`(750 行)。派一個沒看過計劃結論的乾淨代理整份讀完、按概念比對(它回報讀到第 750 行、四段 596+79+48+21)。
- 它點出的五條,編寫員各開原筆記核了原文,寫進計劃〈舊否決比對〉後半九列(含三條一致的)。沒有硬性牴觸;兩處要人看:升級線 10 處對 Kotlin 資安先例的 20 處、Kotlin 包要求自寫規則附「逐項拿掉規則條件」的改壞證據而這份沒有。

## 動到核心裁定或範圍、沒有自己改、交編排者的

1. **11 條規則要不要附「逐項拿掉規則條件」的改壞證據**(`Systems/kotlin規則包` 的 WHY 要求;這份只有樣本層證據)。計劃〈要人裁〉的〈交編排者〉第 1 項列了三條路,編寫員傾向「停放級先不做、寫成升級條件」。
2. **裁定第 8 項的範圍**:這份只讓 `--alert-pack` 那條路的規則檔讀不了回一行問題;Kotlin 整套自檢(`load_rules`)與 `--choice-pack`(`choice_rule_ids`)照舊 traceback。要不要一起修。
3. **升級線 10 處跟 Kotlin 資安先例 20 處不同**:照 12-07 裁定寫 10 處,在〈舊否決比對〉標明;提醒複核。
4. **編寫員自己加的三處小設計**(不是裁定原文,請過目):①S22 多釘第六句;②範圍 4 總表「誰抓」欄的寫法規矩(只核過標題的寫「可能,沒實跑」);③範圍 7 規則檔那一種用「預設關的選填參數 `errors`」這個形狀,問題的「誰」寫成「級別目錄/檔名」。
5. **交設計審席判的一項**:`security-checks.md` 與〈告警型錄〉要不要併成一支檔(裁定第 12 項)。
6. **證據的存法**:規則檔與樣本沒有以 `.yml`、`.cs` 原檔放進卷證,存成一份對主線的補丁(卷證目錄現有 2664 支 `.patch`、沒有任何 `.cs` 或 `.yml`;怕原始碼檔進卷證會撞「每支檔有家」之類的檢查,沒有驗這個顧慮是不是真的)。席位要看規則全文,讀補丁裡的新檔段落即可。
