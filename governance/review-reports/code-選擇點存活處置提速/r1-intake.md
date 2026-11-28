# code-選擇點存活處置提速 第 1 輪收貨(2026-11-28,standard,2 席)

材料:r1-snapshot.patch(702672534..d409a4e82,1718 行)。兩席全部交回後才一次存檔(從逐字稿存)。

## 機械收貨

- 2 份已正規化、引句全錨定。正確性 4 條(1 major)、架構對齊 3 條(1 major)。

## 發現與處置

| id | 席 | 一句 | 處置 |
|---|---|---|---|
| A1 | 架構對齊 | skip_dirs 比對另寫一套段前綴、形狀檢查沒重用 `_config_glob_error` | 折:改用 `_glob_first_match` 比 `<dir>/**`、形狀先過 `_config_glob_error`;計劃〈做法〉1 改字 |
| C3 | 正確性 | 形狀檢查放過 KMP 的 commonMain、androidMain | 折:source set 名以 Main 結尾也擋;S1 加案例 |
| C1 | 正確性 | --only 指到乾節點、沒有壞法、候選用完的行靜默不跑還回 rc 0 | 折:這三種狀態也列原因、rc 2、不跑 |
| C4 | 正確性 | 讀不到可信版本的提醒連沒設定的專案也印 | 折:只在工作目錄設定含 skip_dirs 時印 |
| A3 | 架構對齊 | --only 擋下訊息沒走 `_situation_rule_say` | 折:標題走它 |
| C2 | 正確性 | 略過 N 支檔算的是有增行的檔,不是真少挑選擇點的檔 | 折:字樣改成「有改動的檔」、--only 訊息改成整支不挑 |
| A2 | 架構對齊 | `_choice_skip_dirs_at` 幾乎是 `_arch_targets_at` 的複本 | 放行:席位自標 ⚠ 鄰居本身不一致(review_roles 內嵌字串、arch_targets 用常數),沒有唯一基準;抽共用要改既有兩處讀法,超出本次範圍;結構(同一組 ref 與讀法函式)已對齊 |

## 先查世界

- PRIOR-ART:設定檔宣告的路徑怎麼比對——git 的 gitignore 規格(https://git-scm.com/docs/gitignore)定義 `dir/**` 只吃 dir 底下的路徑、不吃 dir 開頭的同名兄弟;本工具 arch_targets 與 node_home.ignore 都已用 `_glob_first_match`。採用:樣式寫成 `<dir>/**` 交既有函式,不另寫段前綴。設計審 r1 時編排者以「glob 比較寬」為由不用,這次查到窄的形狀靠前面的形狀檢查就能保證,比對本身用既有的即可,原理由排除。
- PRIOR-ART:KMP 的 source set 命名——Kotlin 官方文件(https://kotlinlang.org/docs/multiplatform-discover-project.html#source-sets)以 commonMain、<平台>Main 為正式碼 source set、<x>Test 為測試;所以「以 Main 結尾」等同正式碼,擋掉。
- --only 狀態、提醒條件、訊息走共用函式是本工具內部處理,照既有函式,不另查。
