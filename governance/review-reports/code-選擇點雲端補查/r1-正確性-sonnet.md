severity: major

### F1 預設分支不是 main 或 master 時,雲端讀不到主線的排除資料夾,本機放行、雲端變紅
severity: major
blocking: 是
file: `configs/new-project/ci/tail.yml:29`
引句:「git show-ref -q --verify "refs/heads/$DEFAULT_BRANCH" || git branch --track "$DEFAULT_BRANCH" "origin/$DEFAULT_BRANCH" || true」
依據: repro: `PYTHONDONTWRITEBYTECODE=1 python3.14 e.py`
```
local  : mainline= ('main@{upstream}', '5f1a3b1e…') skip_dirs= ([('app', 'src', 'debug')], [])
cloud  : mainline= None skip_dirs= ([], ['找不到主線(只認 main、master 與它們的 upstream),這次不讀 choice.skip_dirs、全挑'])
```
重現用的 `e.py` 做了這些事(跑完已刪):
- 臨時遠端:`main` 的 `.lumos/config.json` 設 `choice.skip_dirs` 為 `app/src/debug`,另開 `develop` 與 `feature`。
- 本機複本:有追蹤遠端的 `main`。
- 雲端複本:只有推的分支,再照步驟執行 `git branch --track develop origin/develop`。
- 兩邊各叫一次 `_choice_skip_dirs_at`。

輸入是預設分支叫 `develop`、`main` 仍存在的專案(git-flow),改到排除資料夾裡一行判斷。
- **壞在哪:** 步驟只補本機的 `$DEFAULT_BRANCH`,而讀專案設定的 `_mainline_ref` 只認 `main`、`master` 與它們的 upstream。雲端因此找不到主線,排除資料夾失效,那一行要求處置。`scripts/lumos:90588` 貼給既有專案的那一份相同。
- **後果:** 本機放行、雲端紅,違反 S1「主線設定排除的資料夾應兩邊都不查」。擋下訊息附的「先 `lumos update`」「先把主線合進分支」都解不了。
- **缺的部分:** 遠端有 `origin/main` 或 `origin/master` 時,也要補成本機分支。`t_choice_ci_same_verdict` 對應的預期值列只寫了「主線設定排除」的情況,沒有預設分支另有名字的輸入。

### F2 逐檔判要不要求時,副檔名或檔名不合慣例的檔不看計劃有沒有涵蓋,一律算沒涵蓋
severity: minor
blocking: 否
file: `scripts/lumos:118092`
引句:「if list(extra).count(lang) or any(bare(rel) for rel in mine):」
依據: rule:Projects/選擇點雲端補查_計劃#S14

- **輸入:** `Foo.CS`(或檔名含引號的 `.cs`)的家連著一份生效日前的進行中計劃,這次沒有其他沒涵蓋的檔。
- **走到哪:** `required()` 把它放進 `extra`,`list(extra).count(lang)` 大於 0,直接改看今天,於是要求處置。接著這支檔以「查不了」擋下,要改名或逐檔放行。
- **壞在哪:** S14 寫「兩支都由舊計劃涵蓋應照舊不要求」,改動前這個輸入也不要求。
- **註解不符:** 上一行註解說「檔名對不回來的 extra 沒有路徑可查」,實際上 `required()` 是從 `self.entries` 的鍵(就是路徑)挑出 `extra`,路徑拿得到。

### 固定席逐條
- **`lumos-cli-lifecycle`(re-inject 合約):** 不影響。這次只讓 `_vendored_manifest_write` 多寫 `source`,`_reinject_all` 沒改。舊版讀 `vendored.json` 只取 `files`。
- **`bound-tests-gate`:** 不影響。`code-loop check` 與合約測試的判定沒有改動,`ci.yml` 只是在它後面多一步。
- **`guard-kill`(rc 優先序、`--json` 純淨)、`lumos-cli-read`(search 預設排除):** 不影響。差異沒有碰這些函式。
- **事故 `code-loop守衛main-direct盲區`、`pitfalls-code-loop`:** 不影響。分級與代碼審判定沒改,`new_project.py` 只在總表多一個有條件的必要步驟。
- **`專案檢查總表`:** 行為與 S10 一致,只有宣告了三種平台之一才要求「選擇點補查」。
- **`測試執行器`:** 這一包是程式差異,沒有改到執行器。
- **只列名的其他節點:** 名稱所指的機制在這包差異裡沒有對應改動,沒有逐篇打開。
- **新增殘留:** 沒有新增。差異裡沒有新的索引或問答列。

### 角色鏡頭
- **be-api-compat:** `vendored.json` 只加鍵,`choice-ci` 是新指令,沒有改掉舊呼叫端用的欄位或預設值。
- **be-authz:** 沒有新增或改動端點。

### 查過、沒發現問題的部分
以下是讀程式推演的結果,沒有逐一實跑:
- 主線從舊值起算,其他分支與 `refs/pull/` 從分岔點起算。
- 已合進主線後又推判為不適用。
- 非主線分支刪掉重建時不看舊值。
- 主線舊值不在、淺複製會擋。
- 整次總時限傳到逐檔掃描、挑壞法與重驗;單檔時限在雲端放大,重驗維持原值。
- 推送前路徑的時限數值沒被改到。
- `init --stack` 先寫設定再寫 `vendored.json`,所以記不下版本的警告印得出來。

整套測試與 `-k` 測試照規則沒有跑,流程那一步也沒有整段實跑。

最高等級:major
