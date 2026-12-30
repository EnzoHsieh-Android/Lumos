severity: major

寫法約定:下面「官方文件」指 Claude Code 的 https://code.claude.com/docs/en/hooks 與 Codex 的 https://learn.chatgpt.com/docs/hooks.md 。

### F1 命令列那條路沒講掛鉤存活事件怎麼記,照現有寫法每條指令都會往任何 repo 寫檔
severity: major
blocking: 是 — 沒圖譜的專案會多出未追蹤檔,別支掛鉤的存活紀錄會被擠掉
引句:「沒有圖譜的專案,前後都立刻結束,不存東西。」
佐證:file: `scripts/hooks/claude/impact-hook.py` 的 `__main__` 用 `_guard` 包住整個 `main()`。`scripts/hooks/claude/_hookevent.py` 的 `guard` 正常回來就記一筆 ok,`record` 會建 `governance/runtime/`。實跑:在空的 `git init` 目錄餵一筆 Bash 指令前事件給現有掛鉤,rc=0,`git status --porcelain -uall` 出現 `?? governance/runtime/hook-events.jsonl`。
佐證:`scripts/hooks/claude/bypass-ask-hook.py` 的 `entry` 說明寫明「每條 Bash 都進 guard 會擠掉其他掛鉤的存活紀錄」,所以它把預篩放在 guard 之外。
情境:使用者在任何沒圖譜的 git repo 跑 `ls`。指令前、指令後各寫一行事件,各多開一次 `git rev-parse`。圖譜專案裡每條指令寫兩行,事件檔超過 512K 就只留最後 2000 行,開場類掛鉤的紀錄被擠掉,`lumos enforcement` 顯示過期。閒置的 Bash 事件也會讓「改檔前推播」那一列顯示生效,即使編輯工具那條路壞了。回退第 2 步「舊掛鉤看到命令列就安靜結束」同樣會寫檔。
建議:寫明命令列路徑的預篩(有沒有圖譜、有沒有變動)放在 guard 之外;沒推、沒出錯就不記事件;命令列路徑用自己的事件名。加一條條款:無圖譜 repo 跑完兩支掛鉤後,工作樹零新增檔。

### F2 「讀紀錄」會執行專案自己設定的簽章程式
severity: major
blocking: 是 — 打開惡意資料夾後,跑一條指令就執行對方的程式
引句:「只用列檔、讀樹、讀紀錄、比索引這幾種。」
佐證:實驗:repo 設 `log.showSignature=true`、`gpg.program=<腳本>`,HEAD 是帶假 `gpgsig` 標頭的提交;環境帶上 `_harden_git_env` 會設的兩項與 `GIT_OPTIONAL_LOCKS=0`。`git log -g --name-status HEAD` 與 `git reflog show` 都讓腳本留下記號檔。
佐證:file: `scripts/hooks/claude/_hookshared.py` 的 `_GIT_UNSAFE_CONFIG` 只有 `core.fsmonitor`、`diff.external`。主程式在 `scripts/lumos:12615` 一帶自己帶 `-c log.showSignature=false`,掛鉤沒有。
情境:找變動第 5 步讀 git 動作紀錄時執行對方的 `gpg.program`,違反 Q6。S10 列的四種(檔案監看、外部差異、內容過濾器、掛鉤資料夾)都不含它,考題照綠。
建議:寫明讀紀錄一律帶 `--no-show-signature`(或直接讀 reflog 檔加 `cat-file`),S10 加這一種設定。

### F3 指紋在推之前就存了,掛鉤中途被砍就永遠不再推
severity: major
blocking: 是 — 違反 Q1「不會默默沒推」與 Q5
引句:「看完把候選的指紋與這次的時間存回去。」
佐證:做法第 6 步存指紋與時間,第 7 步之後才送查詢;待補清單只在掛鉤自己觀察到查詢失敗時才寫。官方文件:使用者按 Esc 會立刻取消掛鉤(原文 you cancel the hooks at once);外層逾時 30 秒也是整支砍掉,見 [[Systems/hook逾時預算]]。
情境:指令改了 3 支檔,指令後掛鉤存完指紋,查詢中被 Esc 或外層逾時砍掉。下一條指令看到指紋相同、時間較舊,不算變動,也不在待補清單。沒有任何訊息,之後同會談永遠不推。冷卻標記若已先寫,編輯工具那條路 20 分鐘內也不推整份。
建議:掃到變動時先記成「待推」,訊息印出後才清掉並落指紋。加考題:查詢期間殺掉掛鉤,下一條指令要補推。

### F4 5 支的筆記會超過 Claude Code 的 10,000 字上限
severity: major
blocking: 是 — 超過時模型只看到前 2,000 字與一個檔案路徑,其餘等於沒推
引句:「一次最多 5 支,其餘只列檔名;查詢用一個程序查完」
佐證:官方文件:`additionalContext` 等字串上限 10,000 字,超過就存檔,換成路徑加最多 2,000 字預覽,而且不會要模型去讀。計劃〈實務隱患〉自己量到單支最多 2,275 字,5 支就是 11,375 字,還沒算前言與失敗說明。
情境:一個腳本改了 5 支常改的檔,推出超過上限。第 3 到 5 支的合約模型看不到,但 5 支都已寫冷卻標記、存了指紋,不會再推。
建議:訂總字數預算(低於 10,000),放不下的只列檔名,且那幾支不寫冷卻標記、留在待推。S1 加多檔字數案例。

### F5 「到期」的時段要不要讀沒定義,兩種做法結果相反
severity: major
blocking: 是 — 一種做法會把別人的改動推給我,違反 Q2 與做法的歸屬表
引句:「過期的不讀內容、只看檔名帶的時間。」
佐證:時段檔名帶「到期時間」,但沒說指令結束後到期時間是什麼:維持開始加 10 分鐘,改成結束時間,還是結束後再保留多久。歸屬判斷卻要拿「上次看的時間」之後的所有時段來對,而兩次指令可以隔幾小時。
情境:我 14:00 跑一條指令後閒置;另一會談 14:10 改檔,時段到 14:20 過期;我 14:40 跑 `ls`。照「過期不讀」:該時段被略過,變成「都沒有」,推給我並寫判不出。正確應是「只有別人的」,不推。S7 的時間只差十幾個單位,抓不到。
建議:分開兩個時間。「未結束時段的失效時間」照指令上限;「已結束時段的保留期限」至少涵蓋到讀者的上次看時間(例如保留 7 天),略過只能依後者。S7 加一題隔超過上限才看。

### F6 非 Bash 工具改檔沒人接,底稿還可能把它吸掉
severity: major
blocking: 是 — Q1「任何方式」沒有條款接住,也沒列在刻意不推裡
引句:「現有的推筆記掛鉤多註冊三個事件,工具都是命令列」
佐證:觸發只有 `Bash` 與 `Edit|Write|MultiEdit`(見 `scripts/merge-claude-settings.py` 的 `HOOK_ENTRIES`)。Claude Code 的 Monitor 工具也跑殼層指令,MCP 伺服器的工具也能寫檔,名字都不是 Bash。
情境:(a) 會談第一條 Bash 之前,AI 用 MCP 工具或 Monitor 改了 `a.py`;底稿在之後那次指令前才建,把它當成原本就改過,永遠不推。(b) 改完之後沒有再跑任何 Bash,也不推。S1 到 S16 都不涉及這兩類工具。
建議:底稿改在開場事件或第一次任何改檔工具前建;明寫 Monitor、MCP、PowerShell 是涵蓋還是不涵蓋,不涵蓋就列進說明文件並回報協調者改 Q1。

### F7 漏看 Claude Code 官方已提供的「指令改了哪些檔」欄位
severity: minor
blocking: 否
引句:「Claude Code 與 Codex 都能在命令列改檔時直接告訴掛鉤改了哪些檔」
佐證:官方文件:指令後事件有 `tool_response.bashEditDiff`(v2.1.269 起),列 `changedFiles`,另有 `shared` 旗標表示同 repo 同時有別的 Bash 呼叫。限制是公開測試版、盡力而為;背景指令沒有;忽略檔與子模組不列;沒開 `bashEditDiffEnabled` 時只在 auto 與 bypassPermissions 模式記。
情境:〈PRIOR-ART〉的沒選清單沒有這一項,撤除條件的第一款在 Claude 這邊已部分成立,三個月後接手的人不知道當時有沒有看過。
建議:PRIOR-ART 與依據來源補一行為什麼不用,或拿它當歸屬判斷的輔助。

### F8 `lumos enforcement` 的改動沒有條款,判法也沒定
severity: minor
blocking: 否
引句:「與簽章清單。`lumos enforcement` 多查」
佐證:`scripts/lumos:51347` 一帶用 `any(needle in cmd ...)` 只比檔名,`impact-hook.py` 因編輯工具那筆就已算「已註冊」。S1 到 S16 沒有一條驗它,預期值表也沒有。
情境:命令列三筆註冊被刪,照現有寫法仍顯示生效。一人做成新的一列、另一人做成併進原列,既有的 `t_codex_enforcement_rows` 列數註解與 fixture 受影響不同。
建議:寫明是否新增一列、比事件加 matcher,並補一條條款。

### F9 安裝訊息寫死「這次掛鉤有變」,之後每次安裝都會印
severity: minor
blocking: 否
引句:「`lumos install` 裝 Codex 時本來就印一句怎麼按信任,把它改成寫明」
佐證:`scripts/lumos` 的 `_sync_msg` 只要狀態是 ok 就印同一句,不管註冊有沒有變。
情境:下一版只改掛鉤內容,使用者仍被告知「這次有變、沒按不會生效」,與現有那句「命令列變了才要」矛盾。
建議:合併器回報有沒有增改註冊,有變才印這句;或寫成不帶「這次」的句子。

### 風險類
- 併發:時段到期語意見 F5;同會談並行指令有鎖,官方文件也確認並行呼叫的指令後事件會同時跑。
- 效能:每條指令多兩次啟動,另有 F1 的多餘 git 呼叫與寫檔。
- 資源釋放:被拒絕或中斷的指令沒有結束事件(官方文件:權限拒絕與取消不觸發失敗事件),計劃用到期處理,成立。
- 回退:步驟可行,但「忘了刪也不會壞」受 F1 影響。
- 資安:F2。
- 資料遺失或靜默漏推:F3、F4、F6。
- 金流、對外送出、不可逆:不涉及。

### 合約與事故筆記逐條
- [[Systems/改檔前推播]]:只認同 repo 工作區的規則有保住;失敗出聲在中途被砍時破功(F3)。
- [[Systems/hook信任邊界]]:逐字複本與注入框分工有照顧到;不執行對方程式這條被 F2 打穿。
- [[Systems/codex-harness]]:信任綁命令列、轉換改依檔名跳過,相符;訊息問題見 F9。官方文件證實 Codex 沒有失敗事件,非零結束也走指令後。
- [[Systems/hook逾時預算]]:沒寫外層砍掉時的狀態一致性(F3)。

查文件時另用到的搜尋來源:[Codex hooks](https://developers.openai.com/codex/hooks)、[Codex hooks(原文 md)](https://learn.chatgpt.com/docs/hooks.md)、[Claude Code hooks](https://code.claude.com/docs/en/hooks)。實驗目錄已刪。

blocking 共 6 條。
