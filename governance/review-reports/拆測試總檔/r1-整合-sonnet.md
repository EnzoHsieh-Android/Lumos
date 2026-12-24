severity: major

### F1 兩支守衛用檔名豁免總檔,切開後必紅,「只做搬移」那個合併請求過不了
severity: major
blocking: 是

1. `t_metric_criteria_drift_guard` 遞迴掃 `scripts/` 底下全部檔案,含 `.escape-log.jsonl` 或 `★圖譜攔截★` 的檔只准是 `ALLOWED = {"scripts/lumos", "scripts/test_lumos.py"}`。
2. 測試總檔裡有 31 個函式(含輔助函式)帶這兩個字串,例如 `t_loop_escape_residual_ref`(第 5086 行起)、`t_gov_stats_review_yield`、`t_rule_gap`、`t_lsplit_write_edges`,也包括這支守衛自己。
3. 照範圍 7 切開後,這些函式落在 `scripts/lumos_tests/test_NNN_*.py`,不在清單裡,於是 `hits <= ALLOWED` 失敗。
4. `t_nogo_light_review_text_gone` 同樣的毛病:它掃 `git ls-files` 的全部檔,只用 `f == "scripts/test_lumos.py"` 排除總檔(第 92394 行)。它自己的前置樣本句(第 92386 行起,如「不做清單略過了危險詞時,…」)搬進分檔後會被 `_ng_text_hit` 抓到,跟著紅。
5. 計劃要第二個合併請求只做搬移,S19 又要求搬移前後每支結果相同。照字面做,這兩支由綠變紅,只能手改豁免清單,也就是改斷言。範圍 2、6、9 都沒列到這兩支:它們不是讀總檔原文,而是用路徑名豁免總檔。
6. 修法應放在第一個合併請求:讓兩支的豁免同時認得入口與分檔資料夾,並掃一次有沒有其他用字面路徑排除或放行總檔的地方。

引句:「第二個只跑切檔程式做搬移,合之前拿最新主線重跑一次」
file: `scripts/test_lumos.py:64987`

### F2 手冊裡掃總檔的指令,拆完後只掃到沒有測試的入口,離開碼照樣是 0
severity: minor
blocking: 否

1. `skills/lumos-project-notes/commands/03-寫回圖譜.md` 教人跑 `lumos test-quality scan scripts/test_lumos.py --check-helper check --json`。
2. 拆完後本 repo 的這支檔不含任何 `t_`(範圍 8 的硬規定)。
3. 照手冊跑,只掃到執行器,零候選;同一份手冊寫 rc 0 代表「本次選定範圍已掃完」,讀的人會以為整套測試掃過了。
4. 範圍 11 列的手冊改動只有放哪、簽章、舊分支三項,沒有這一行。應改成同時指向分檔資料夾,並註明消費專案仍是單檔。

引句:「手冊寫新測試放哪、一檔一份簽章怎麼用、舊分支怎麼接。」
file: `skills/lumos-project-notes/commands/03-寫回圖譜.md:66`

### F3 只存在於分支上的分檔,連簽章一起刪掉後驗簽會過,與 S7 的全稱說法不符
severity: minor
blocking: 否

1. 功能分支照範圍 8 開新的主題分檔 `test_foo.py`,核可並提交(提交一)。
2. 之後清理時誤把分檔與它的簽章一起 `git rm`(提交二),再做一個無關提交(提交三)。
3. 驗簽比的三個版本是頂端、第一個父提交、與遠端主線的分岔點,三者都沒有這份簽章,也沒有分檔,結果回 0。
4. 這走的是正常的合併請求流程,不屬於〈天花板〉寫的「一次推很多提交直接上主線」那個情況;〈天花板〉接著寫走合併請求時分岔點比得到,但分支上新增的檔在分岔點本來就不存在。
5. 應把這個缺口照實寫進〈天花板〉,或改成比分岔點之後的每個提交。

引句:「一次推很多提交直接上主線、又把遠端主線的本機紀錄弄舊,就可能比不到」
file: `scripts/lumos:50231`

### F4 既有的「簽章名單等於清單」測試在換簽章後沒有定義新判法
severity: minor
blocking: 否

1. `t_anchor_files_match_baseline` 讀 `governance/anchor-baseline.json` 的 `anchors` 鍵,要求等於 `ANCHOR_FILES`。
2. 第一個合併請求把它換成只登記一個不存在檔名的指路檔,這支會紅。
3. 範圍 6 列的是讀者與名單,沒講這支測試要改成比什麼。
4. 應寫明改比 `governance/anchors/` 底下的簽章集合,而且兩個方向都比:清單有的要有簽章,簽章有的要在清單或分檔資料夾裡。

引句:「既有的簽章讀者與名單跟著改:風險掃描讀簽章名單、各層防護狀態」
file: `scripts/test_lumos.py:65325`

### 其他查過的部分
- **固定席 `Systems/bound-tests-gate`(★INVARIANT★)**:判不會破壞。
  - `run_cmd` 仍走入口的 `-k`。
  - python 棧的測試索引會遍歷整個 repo 的 `test_*.py`,分檔找得到。
  - 分檔沒載到時是離開碼 2,或 `-k` 選中 0 支,兩者都會紅,不會安靜放行。
- **落點 `Systems/測試執行器`、`Systems/anchor-integrity`**:寫進既有兩篇即可,不必另開。
- **殺傷力配方**:我查到的圖譜 `kill_recipes` 欄位沒有一條指向 `test_lumos.py`,拆檔不影響。
- **消費專案**(安裝、移除、內容指紋、跳過判定):照範圍 3 的單檔包,讀程式沒找到破口。
- **推送前挑測試與耗時表**:照範圍 2 做沒看到缺口;耗時表以測試名為鍵,不受分檔影響。
- **線上檢查**:各工作都是 `fetch-depth: 0`,「比舊版」在那裡取得到父提交。
- **其他節**(白話、需求、名詞、預期值表、不做、依據來源、實務隱患、回退):已讀,除上面各條外無發現。

以上多為讀程式推得,沒有實際切檔,也沒跑任何測試。暫存目錄沒有用到,repo 裡沒改任何檔。

最高等級 major,blocking 共 1 條(F1)。
