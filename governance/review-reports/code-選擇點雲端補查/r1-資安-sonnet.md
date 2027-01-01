severity: minor

### F1 流程檔只要有那串字就算「雲端接上了」,不看什麼事件會觸發
severity: minor
blocking: 否
file: `scripts/lumos:118986`
引句:「return bool(ymls), any("lumos choice-ci" in ln for _p, ls in _ci_workflow_texts(ymls) for ln in ls)」
依據: `repro: python3.14 把 scripts/lumos 載成模組,對一個流程檔只有 on: pull_request(再換成 workflow_dispatch)的臨時 repo 呼叫 _choice_ci_wired 與 _choice_cloud_says(p, at, ('origin','refs/heads/main'))`
```
pull_request (True, True) 雲端這一次會紅,但下一次推送就不會再看這幾行,現在就補
workflow_dispatch (True, True) 雲端這一次會紅,但下一次推送就不會再看這幾行,現在就補
```
- **誰**:照常操作的使用者或 AI。
- **從哪**:既有消費專案把健檢印的那一步貼進只在合併請求(或只手動)觸發的流程,之後帶 `LUMOS_SKIP_CHOICE=1` 直接推主線。
- **送什麼**:沒處置的選擇點行。
- **拿到什麼**:那幾行進主線,雲端一次都沒跑;本機訊息卻說「這一次會紅」,健檢也因為判定成已接而不再提醒。`workflow_dispatch` 的情況,那一步的 `if` 還會讓它永遠不跑。
- 計劃只寫了「不連網查有沒有真的在跑」,沒有寫到「觸發事件對不上時,略過訊息會講錯」。新專案範本是 `on: push`,不受影響。

### 資安逐類(工具鏈三類)
1. **提示注入**:已看,無新洞。
   - 雲端輸出裡的檔名、遠端名沿用推送前那一道的 `_kill_esc`。
   - `choice-ci` 印的本機指令,在流程裡帶的是提交編號。
   - 健檢印的步驟是固定字串,`source` 的值不會印出來。
2. **讀寫與執行越界**:已看,沒有可利用的洞。
   - **shell 插值**:分支名、`before`、`sha`、預設分支都經環境變數傳入,而且有雙引號。`source` 只出現在 `"$at"` 裡。
   - **規則檔來源**:網址寫死,`$at` 要是公開主線的祖先才取出,讀表程式與 `VERSION` 都來自那一版。測試 `t_choice_ci_step_runs` 有蓋「只在別的分支」的情況。
   - **`source` 能不能換**:合併請求作者可以改成較舊的公開提交,讀碼看 `HEAD` 這類名字也沒有被格式檢查擋掉。兩者都會出現在差異裡,屬刻意改動,範圍外。
   - **權杖與不該執行的東西**:`python -c`、`python -m pip` 在取出的目錄裡跑,但同一步本來就執行取出版本的 `scripts/lumos`,沒有多給權限。步驟的 `if` 不含 `pull_request_target`,範本權限是 `contents: read`。
   - **`test-tools/action.yml`**:`VERSION` 的內容放在引號裡傳給 pip,不會被當成 shell 指令。
3. **非刻意、一步繞過**:除 F1 外沒找到。以下是讀碼結果:
   - **標籤推送**:用 `--not --remotes=origin` 判斷遠端有沒有,剛推上去的標籤不會把自己排除掉。
   - **合併請求**:`refs/pull/N/merge` 看整條分支。本 repo 的 `ci.yml` 傳主線名,起點是合併提交的第一個母,範圍仍涵蓋整個合併請求。
   - **新分支首推、認不出主線、淺複製**:分別是從分岔點算、擋、擋。
   - **殘留的 `LUMOS_SKIP_CHOICE`**:直接擋。
   - **流程檔改名**:用 `*.yml`、`*.yaml` 掃,改名不影響。

我沒有自己實跑流程那段 bash,也沒有跑測試;除 F1 的重現外都是讀碼判斷。我自己的臨時目錄已刪。

### 固定席節點
- **lumos-cli-lifecycle**(re-inject 合約):diff 只在寫安裝紀錄時多記 `source`,沒動紀律區塊的注入,不影響。
- **bound-tests-gate**:`ci.yml` 只新增一步,代碼審那步與合約測試邏輯沒動,不影響。
- **guard-kill**(rc 優先序、`--json` 純度):diff 沒改 `guard kill` 路徑,不影響。
- **lumos-cli-read**(search 預設排除 superseded):沒碰搜尋,不影響。
- **pitfalls-code-loop**(★RISK★):分級與留痕判定沒改,不影響。
- **專案檢查總表**:多一項「選擇點補查」,只在宣告了平台時要求;它同樣只看字面,跟 F1 同一個限制。
- **code-loop 守衛 main-direct 盲區(事故)**:`new_project.py` 只加檢查項,沒改主線直推的判定。新的補查在主線直推時看舊值之後的行,沒有重開那個盲區。
- **測試執行器**:只動測試檔與它的登記表,沒有資安面。
- **只列名的其他節點**:我沒有逐篇打開;以 diff 碰到的路徑看,沒有發現資安面的影響。
- **新增殘留**:沒有新增。diff 沒有加殘留索引或問答列。

最高等級:minor
