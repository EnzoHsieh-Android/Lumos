---
type: project
status: doing
created: 2026-11-29
updated: 2026-11-29
tags:
  - type/project
  - status/doing
  - scope/guards-gates
lands_in:
  - Systems/guard-kill
related:
  - "[[Projects/選擇點存活回指條款_計劃]]"
  - "[[Projects/選擇點存活處置提速_計劃]]"
---
# 選擇點覆蓋快取看內容_計劃

## 白話

choice-kill 在 Android 平台開覆蓋時,開跑前要每支守的測試單獨跑一次、記下它經過哪幾行(逐測試覆蓋),之後每個壞法只跑經過那一行的條款測試。逐測試覆蓋有續跑快取:每支測試一份 `.exec`,檔名由平台、測試名、那支測試檔的物件編號算出,本來就看內容;但整份快取放在 `choice-cov/<被讀版本的提交編號>/` 底下,提交編號一變就換一個空資料夾、全部重量。

實驗專案批 4b 2026-11-29 重跑 82 個壞法花 5511 秒,其中逐測試覆蓋 `cov_secs` 2259 秒;開跑前那個提交只加了審查卷證與治理帳、一行程式都沒改,752 個快取檔(78MB)全部作廢重量。

使用者 2026-11-29 先問「怎麼沒加速的感覺」,看了量測後裁「照這個方向」:**快取資料夾改用「這次所有程式相關檔案內容」的指紋命名,不用提交編號**。只改文件、卷證、治理帳時資料夾名不變、覆蓋直接沿用;正式程式、測試或建置設定一改就照舊重量。

WHY:逐測試覆蓋的續跑快取資料夾改用程式內容指紋命名,不用被讀版本的提交編號 [出處:2026-11-29 使用者裁「照這個方向」;實測 2026-11-29 實驗專案批 4b choice-kill run 那筆 cov_secs 2259、base_secs 56] [因:覆蓋檔跟編出來的正式程式綁在一起,程式沒變覆蓋就不會變;只提交卷證或筆記就整份重量是白花 38 分鐘] [不選:改成只看測試檔內容(正式程式改了、舊覆蓋對不上);開跑前的單支基準先合併跑(量測顯示基準只 56 秒,不是瓶頸;合併跑還會讓逐測試覆蓋分不出是哪一支走過的)] [代價:指紋要列整棵樹算一次;排除清單漏掉的非程式路徑會讓快取多失效,不會用到錯的覆蓋] [test:t_choice_cov_dir_content_key]

## 實測(來源)

- 實驗專案批 4b(2026-11-29 05:51–07:23):choice-kill 82 個壞法 5511 秒;run 那筆 `cov "on"`、`cov_secs 2259`、`base_secs 56`、`cov_selected 2618`、`cov_full 30832`(有覆蓋只要跑 2618 組壞法×測試,沒有要 30832 組);開跑前提交 7ec11c6 只改 `governance/review-reports/` 與 `docs/.governance-log.jsonl`;快取資料夾 `choice-cov/7ec11c65…/` 752 個檔、78MB,上一份 `choice-cov/c7918f6f…/` 沒被沿用。

## 用詞

- **逐測試覆蓋續跑快取**:`_KillPrep` 的 `cache` 資料夾,裡面每支測試一份 `<雜湊>.exec` 與 `.base.json`(`_KillPrep._cache_path`:平台、測試名、測試檔物件編號、`_CHOICE_COV_INIT_VER`)。
- **程式內容指紋**:被讀版本那棵樹裡,扣掉排除路徑之後所有檔案的 (路徑, 物件編號) 照路徑排序串起來算的雜湊,再接上 `_CHOICE_COV_INIT_VER`。
- **排除路徑**:`_BOOKKEEPING_FILES` 列的檔、`_BOOKKEEPING_DIRS` 開頭的路徑、`docs/` 與 `governance/` 開頭的路徑、`.lumos/` 底下除了 `.lumos/config.json` 以外的檔(放行檔 `.lumos/lint-waivers.json` 每次存活處置都會改,算進去快取就永遠命中不了)。其餘(正式程式、測試、資源含 `.md`、建置檔、`.lumos/config.json`)一律算進指紋。
- **非一般檔**:樹裡模式不是一般檔的項目(符號連結、子模組);`_choice_tree_oids` 只給一般檔物件編號,這類只在路徑清單裡。

## 做法

1. 新函式 `_choice_cov_key(rr, at_sha)` → (程式內容指紋 24 碼十六進位, None) 或 (None, 原因)。樹用既有 `_choice_tree_oids` 列(choice-kill 的 at_sha 一定是完整提交編號,走 `_drift_list` 的記憶;第一次列是 prune 那次,之後 `_choice_cov_dir` 命中記憶);列不出 → (None, 「列不出被讀版本的樹」);排除路徑以外有非一般檔 → (None, 「有符號連結或子模組,指紋算不出」),這次不沿用也不清快取。
2. `_choice_cov_dir(rr, at_sha)` 改成資料夾名用 `_choice_cov_key`;算不出 → 照現在印一行「⚠ 覆蓋的續跑快取資料夾拿不到(<原因>),這次不續跑」到標準錯誤、回 None。原本「at_sha 不是提交編號」那條檢查改成由 `_choice_cov_key` 的列樹失敗涵蓋(測試用 `HEAD` 這類寫法照 `_choice_tree_oids` 現有的非完整提交編號分支列樹)。
3. `_choice_cov_prune(rr, at_sha)` 改成保留「這次的程式內容指紋」那一份,再依資料夾修改時間留最新的 `_CHOICE_COV_KEEP - 1` 份,其餘清掉;舊的以提交編號命名的資料夾當一般舊資料夾清(不另寫轉換舊資料夾的程式)。指紋算不出時 prune 整個不動(不然對不上任何資料夾、會把有用的快取清到只剩一份)。
4. 快取檔本身的檔名算法(`_KillPrep._cache_path`)不改:同一個資料夾裡仍以測試檔物件編號區分。
5. 同步改過期的說明:`_choice_cov_dir`、`_choice_cov_prune`、`_CHOICE_COV_KEEP` 的註解、`_KillPrep.cached` 與 `_choice_cov_base_read` 說明裡「同一個 at_sha」改成「同一個程式內容指紋」;既有測試 `t_choice_cov_prune_keep` 與覆蓋 S6 那條檢查名稱裡的「choice-cov/<at_sha>/」跟著改。快取裡 `.base.json` 存的基準秒數(el)會跨提交沿用,逾時預算來自上一次量的那份;程式內容沒變時同一支測試的耗時同量級,接受。
6. 覆蓋指紋 `cov_sha`(`_choice_cov_sha_fn`,讀端 choice-points 與寫端 choice-kill 共用)不改:它決定帳上哪一筆判讀還有效,跟續跑快取是兩件事。

## 落點

- [[Systems/guard-kill]]:逐測試覆蓋續跑快取資料夾改用程式內容指紋。

## 不做

- 不做「只改一兩支檔時沿用其他測試的覆蓋」(依每支測試經過的檔判要不要重量):反射、依賴注入、資源與建置設定會讓沒經過的檔也改到覆蓋,判錯會用到過期覆蓋、少跑測試;先做整份沿用,量到「只改少數檔也整份重量」成為瓶頸再議。
- 不改開跑前的單支基準(實測只 56 秒)。
- 不把覆蓋快取放進版控或跨機器共用。

## 驗收條款

- [S1] 當兩個提交只差卷證資料夾底下一份 x.md、`docs/.governance-log.jsonl` 與 docs 底下一篇筆記 a.md 時,`_choice_cov_key` 應 相同、`_choice_cov_dir` 應 回同一個資料夾;只差 `app/src/main/A.kt`、`app/src/test/ATest.kt`、`app/build.gradle.kts` 或 `.lumos/config.json` 任一支時 應 不同 [test:t_choice_cov_dir_content_key]
- [S2] 當樹列不出(被讀版本不存在)時,`_choice_cov_dir` 應 回 None 並在標準錯誤印「覆蓋的續跑快取資料夾拿不到」與原因;排除路徑以外有符號連結或子模組時 應 同樣回 None 印原因;只差 `.lumos/lint-waivers.json` 時指紋 應 相同;只差 `app/src/test/resources/notes.md` 時指紋 應 不同 [test:t_choice_cov_dir_content_key]
- [S3] 當 `choice-cov/` 底下有這次指紋那一份、另外兩份較新與較舊的舊資料夾(其中一份以提交編號命名)時,`_choice_cov_prune` 應 保留這次那一份加最新的一份、清掉其餘;指紋算不出時 應 一份都不清 [test:t_choice_cov_prune_content_key]
- [S4] 當在實驗專案只提交審查卷證後重跑同一批壞法時,choice-kill 應 沿用上一次的逐測試覆蓋,run 那筆 `cov_secs` 應 比 2259 少一個數量級 [manual:實驗專案批 4b 提交卷證後重跑 choice-kill,讀 run 那筆 cov_secs 寫進驗證紀錄]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 兩提交只差卷證資料夾底下 x.md、docs/.governance-log.jsonl、docs 底下筆記 a.md;另案只差 app/src/main/A.kt;另案 app/src/test/ATest.kt;另案 app/build.gradle.kts;另案 .lumos/config.json | 第一案指紋相同、資料夾相同;其餘四案指紋不同 | 本計劃第一條 WHY;實測 2026-11-29 批 4b |
| S2 | 被讀版本不存在;另案排除路徑外有符號連結;另案只差 .lumos/lint-waivers.json;另案只差 app/src/test/resources/notes.md | 前兩案回 None、標準錯誤印原因;第三案指紋相同;第四案指紋不同 | 本計劃〈做法〉1、2;設計審前掃 |
| S3 | choice-cov/ 有這次指紋、較新一份、較舊一份(提交編號命名);另案指紋算不出 | 留這次與較新那份,清較舊那份;另案一份都不清 | 本計劃〈做法〉3;既有 _CHOICE_COV_KEEP = 2 |
| S4 | 批 4b 只提交卷證後重跑 | cov_secs 遠小於 2259 | 本計劃〈實測〉 |

## 回退

- 還原功能提交:資料夾名回到提交編號,舊的指紋資料夾被當一般舊資料夾清掉,不影響帳。
- 先關不還原:`choice-kill --no-cov` 關掉覆蓋(整個不用快取)。

## 實務隱患

- 排除清單漏列非程式路徑:只會讓快取多失效、多重量一次,不會用到錯的覆蓋。
- 排除清單多列了會影響覆蓋的路徑(例:放在 `docs/` 底下被建置讀的資源):會用到過期覆蓋。排除只收 `docs/`、`governance/` 前綴、簿記檔與 `.lumos/` 非設定檔,資源裡的 `.md` 照算;覆蓋只在設定 `coverage: true` 的平台開。
- 快取的覆蓋跟這次編出來的類別對不上時分析不會報錯:JaCoCo 對不上的類別整支記成沒經過,那幾行會判「沒有條款經過→存活」,是多判存活的方向(不會漏殺,但會多一批假存活)。指紋涵蓋樹裡所有程式內容,樹內的改動不會發生;樹外的 JDK、Gradle、AGP 升級不在指紋裡,靠既有覆蓋抽查(`--cov-audit`,每次抽幾行照跑全部守的測試)與 RETIRE-IF 第二條發現。
- 覆蓋還依賴本機工具鏈(JDK、Gradle 快取):這些不在樹裡,換機器或升級 JDK 時快取不會失效;`_CHOICE_COV_INIT_VER` 照舊在改初始化腳本時遞增,工具鏈大改時手動刪 `choice-cov/`。
- 已排除:金流:只改本機快取資料夾命名,不碰付款
- 已排除:對外送出:不連網、不寄送
- 已排除:不可逆:快取可刪、回退後重量一次,治理帳不改
- 已排除:守衛面:快取命中只省重量時間;判讀用的 cov_sha 不改,推送前那道照舊判

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 快取鍵看輸入內容不看提交 | Gradle build cache 用任務輸入的內容指紋當鍵,輸入沒變就沿用輸出 | https://docs.gradle.org/current/userguide/build_cache.html |
| 變異測試沿用前次結果 | Stryker 的 incremental 模式依檔案內容差異沿用上一次的結果 | https://stryker-mutator.io/docs/stryker-js/incremental/ |
| 覆蓋快取是瓶頸 | 批 4b 重跑 cov_secs 2259、base_secs 56 | 實測 2026-11-29:實驗專案批 4b choice-kill run 那筆 |
| 排除路徑沿用簿記清單 | 簿記檔與卷證資料夾本來就判成「紀錄不是碼」 | `scripts/lumos`(`_BOOKKEEPING_FILES`、`_BOOKKEEPING_DIRS`) |

PRIOR-ART:Gradle build cache 與 Stryker incremental 都以輸入內容當快取鍵;這份沿用既有 `_choice_tree_oids` 列樹、`_BOOKKEEPING_FILES`/`_BOOKKEEPING_DIRS` 當排除清單,不新增設定鍵。
RETIRE-IF:連續一個月治理帳 choice-kill run 那筆,開覆蓋的每一次 `cov_secs` 都沒有比同批壞法第一次跑時少一半以上(快取從沒命中);或查到一次快取命中卻用到過期覆蓋、讓該跑的測試沒跑(覆蓋抽查判不一致就算一次)。

## 審計修正紀錄
