severity: major

### F1 預設分支不是 main 的專案,雲端讀不到主線上的排除資料夾,本機放行、雲端紅
severity: major
blocking: 是
file: `scripts/lumos:90588`
引句:「git show-ref -q --verify "refs/heads/$DEFAULT_BRANCH" || git branch --track "$DEFAULT_BRANCH" "origin/$DEFAULT_BRANCH" || true」
依據: repro: 臨時 bare 庫有 `main` 與 `develop`,預設分支 `develop`,`.lumos/config.json` 設 `choice.skip_dirs`(`app/src/debug`)。兩份複本都簽出功能分支。`local_dev` 本機有 `main` 與 `develop`;`ci` 只照這一步建 `$DEFAULT_BRANCH`。兩邊各叫 `_mainline_ref` 與 `_choice_skip_dirs_at(c, "origin/develop..HEAD")`。
```
local_dev default= refs/remotes/origin/develop mainline= main@{upstream} skip_dirs= ([('app', 'src', 'debug')], [])
ci default= refs/remotes/origin/develop mainline= 無 skip_dirs= ([], ['找不到主線(只認 main、master 與它們的 upstream),這次不讀 choice.skip_dirs、全挑'])
```
輸入是 git-flow 式專案:預設分支 `develop`,另有 `main`,開發者本機兩條都有。
- `_mainline_ref` 只認 `main`、`master` 與它們的 upstream,流程那一步卻只建預設分支,所以雲端找不到主線。
- `choice.skip_dirs` 整個失效。改到排除資料夾裡的判斷,推送前放行,補查擋下。
- 使用者照雲端印的指令在本機跑 `choice-points`,看不到那幾行。提示的「更新工具庫、合主線」兩招也修不好。
- 這違反計劃〈看哪一段〉的「本機的主線分支也由那一步補」與 S1 的「主線設定排除的資料夾應兩邊都不查」。S1 的測試只用預設分支 `main`。
- `configs/new-project/ci/tail.yml:29` 是同一行。本 repo 自己的後盾工作另外明寫 `git branch --track main origin/main`。

### F2 雲端的無規格擋下訊息沒有逐行放行這條出路
severity: minor
blocking: 否
file: `scripts/lumos:119047`
引句:「if site == "ci" or not any(not _CHOICE_LANGS[_choice_lang_of(x["file"])]["legacy"] for x in xs):」
依據: rule:Projects/選擇點雲端補查_計劃#S13
計劃〈下一步的說法〉表的「沒有規格」那列寫:補 `lands_in` 或連結讓改動碰到計劃,或逐行放行。
- 推送前唯一提到逐行放行的是這段出口句,`site == "ci"` 時整段回空字串。
- 雲端的訊息因此只剩「若計劃存在但沒連到被改檔的家,補 lands_in 或連結」。
- `cmd_choice_ci` 尾端附的是 `choice-kill`,它處理不了無規格。
- 碰到的改動本來就沒有對應計劃(例如熱修)的人,在雲端看不到可走的第二條路。
- S13 的測試只查禁用字樣,不查該給的出路有沒有給。

### F3 沒宣告任何一種平台的專案,流程那一步仍要求工具庫版本,缺了就紅
severity: minor
blocking: 否
file: `scripts/lumos:90592`
引句:「at=$(python -c 'import json; print(json.load(open(".lumos/vendored.json", encoding="utf-8")).get("source", "none") or "empty")' | tr -d '\r') || at=none」
依據: repro: 只宣告 `test_profile: python` 的臨時專案,`vendored.json` 的 `source` 為空字串,把 `_CHOICE_CI_STEP` 的 bash 抽出來跑(`python` 用小殼指到 3.14)。
```
::error::安裝時的工具庫不是乾淨的 git 複本:用 git clone 裝工具庫(或把它的規則檔改動推上去、還原),再 lumos update、提交。看狀態:git -C <工具庫> status -sb
rc=1
declared_here set() doctor []
```
這一步先檢查 `source`、下載工具庫、裝 ast-grep,之後才叫 `choice-ci` 判斷專案有沒有宣告平台。
- 安裝時的警告與 `lumos doctor` 對沒宣告的專案都不出聲,這種專案只會在雲端看到紅燈。
- 走得到的情形:步驟已經在流程檔裡,而專案設定沒有這三種平台。例如 `lumos init --stack csharp` 遇到既有的 python 設定,保留原設定但仍寫出含這一步的流程檔(這條路徑是讀程式判斷,未實跑)。
- 這跟 S5「沒宣告就不用工具放行」的用意不一致。`choice-ci` 本身符合 S5,紅的是外面那一步。

### 固定席逐條答
- **Systems/lumos-cli-lifecycle(合約:re-inject 只改 sentinel 之間)**:不破壞。`_vendor_toolchain` 只改了 `_vendored_manifest_write` 的呼叫,`_reinject_all` 沒動。`vendored.json` 多一格 `source`,既有讀者只讀 `files`。
- **Systems/bound-tests-gate(合約)**:不破壞。`code-loop check` 的判定沒動。`ci.yml` 只在它後面加一步。
- **Systems/guard-kill(兩條合約:rc 優先序、JSON 純淨)**:不破壞。`guard kill` 沒改。`_ChoiceCiOut` 只在 `choice-ci` 內重導輸出。
- **Systems/lumos-cli-read(合約:search 排除 superseded)**:不影響,search 沒改。
- **Systems/pitfalls-code-loop(風險)**:分級與留痕判定沒動。本 repo 的新步驟失敗時,後面的秘密掃描不會跑,但整個工作已經紅,不會放行。
- **Systems/專案檢查總表**:只在宣告了平台時多要求一步,沒宣告的不受影響。
- **Systems/測試執行器**:只新增測試檔,執行器沒改。
- **Issues/code-loop守衛main-direct盲區**:`new_project.py` 只多一列檢查,跟該盲區無關。
- **只列名的其餘節點**(測試假綠形態、審查帳、治理帳、design-loop、授權、slim 系列與各計劃等):改動沒碰它們描述的指令。唯一相鄰的是「看哪一段」另走 `_choice_ci_push_range`,推送前那條路徑的行為沒變。
- **新增殘留**:沒有新增。diff 裡沒有新的殘留索引或問答列。

其他查過而沒列的:`_choice_compute`、`_choice_scan`、`_choice_sample_check`、`_choice_push_range`、`_choice_requirement_langs`、`_vendored_manifest_write` 的呼叫者,非雲端路徑的預設值都維持原行為。沒跑任何測試;臨時目錄已刪。

最高等級:major
