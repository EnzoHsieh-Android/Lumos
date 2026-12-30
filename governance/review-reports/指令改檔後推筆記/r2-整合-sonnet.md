severity: blocker

我只審了指定的快照和對照程式碼;repo 沒有改動,實驗目錄已清掉。

### F1 舊版更新程序會註冊一支沒複製過去的掛鉤,之後整台機器的 Bash、Edit、Write 都被擋
severity: blocker
blocking: 是 — 合進主線後,照常跑 `lumos update` 的機器會被鎖住,AI 自己也修不了。
引句:「安裝一律先放檔再寫註冊,移除一律先刪註冊再刪檔。」
佐證:
- file: `scripts/lumos:46499-46552`:`_vendor_toolchain` 先 `git pull` 來源,之後沒有重啟自己,記憶體裡仍是舊清單(`_VENDORED_TREE_FILES`、`_GLOBAL_CLAUDE_HOOKS`)。
- file: `scripts/lumos:47699`:複製到家目錄用的就是這份舊清單。
- 合併腳本 `scripts/merge-claude-settings.py` 在舊的工具清單裡,所以新版會被複製過去並執行。
- file: `scripts/merge-claude-settings.py:455-467`:寫註冊時不檢查檔案在不在。
- 實跑:暫存家目錄,舊版 clone 對新版遠端跑 `lumos update`,新版照計劃的方式多一支掛鉤。結果:
```
update rc 0
registered: Bash|Edit|Write|MultiEdit …python3.14 "${HOME}/.claude/hooks/command-notes-hook.py"
hook exit 2 … can't open file …
installed file exists: False
```

情境:消費專案使用者跑 `lumos update`,指令回成功。之後每個專案的工具前事件都回離開碼 2,命令列和編輯工具全部被擋。要人自己開終端機再跑一次 `lumos install` 才解得開。S12 只測「缺 `_changedfiles.py`」,抓不到。

建議:二擇一,並補一條「舊版更新程序加新版合併腳本」的考題。
- 合併腳本只註冊目的資料夾裡已存在的檔,不存在就略過並印警告。
- 註冊的指令本身在檔案不存在時回 0。

### F2 「借用查詢與出聲」照字面做不到,輸出事件名會錯
severity: major
blocking: 是 — 照借會印出工具前的事件名和「動手前」,而且查詢借不到可用的入口。
引句:「真的有檔變了才載入它,借用查詢、冷卻、注入框與出聲。」
佐證:
- file: `scripts/hooks/claude/impact-hook.py:755,779,979`:`hookEventName` 三處寫死 `"PreToolUse"`。
- file: `scripts/hooks/claude/impact-hook.py:508,669,740`:組文字的函式自動在尾端接「動手前看一眼上面這些筆記…」。
- file: `scripts/hooks/claude/impact-hook.py:941`:`_query_files(payload, paths, …)` 整批共用一個 `payload`。指令改檔時每支檔的改動文字不同。
- file: `scripts/hooks/claude/impact-hook.py:1058`:`_impact_for_file` 一次查一支、各開一個程序,而且沒有「重試時略過冷卻」的參數。
- `_sibling_worktree_root` 收的是檔案路徑,只往父層找 `.git`。把候選工作區的根直接傳進去會回 None。

情境:工具後掛鉤借現成函式輸出,事件名是 `PreToolUse`。官方要求 `hookEventName` 等於目前事件,Codex 文件要求填 `PostToolUse`。筆記沒進對話,但程式已「印出去」,那幾支就從待推劃掉了。

另外,計劃一邊說現有掛鉤「只改兩處」,一邊又要改失敗字樣(第三處)。S12 要求編輯那條「輸出逐字相同」,失敗路徑上兩者對不起來。

建議:
- 列出要借的函式和各自要加的參數:事件名、尾端指示句、逐檔 payload、略過冷卻、工作區比對。
- 改掉「只改兩處」。
- 考題要斷言輸出的 `hookEventName` 等於輸入事件,而且全文沒有「動手前」。

### F3 Codex 的注入上限約 2,500 token,9,000 字會被截掉中段,之後還從待推劃掉
severity: major
blocking: 是 — 在 Codex 上默默沒推,違反 Q1。
引句:「超過 10,000 字時 Claude Code 會存成檔案、只給模型看前 2,000 字。放不下的那幾支留在待推」
佐證:Codex 官方文件(https://learn.chatgpt.com/docs/hooks.md)寫每則掛鉤輸出上限約 2,500 token。超過就存檔,模型只拿到頭尾預覽;每個處理器可以用 `additionalContextLimit` 調整。
情境:Codex 一條指令改 5 支檔。按計劃自己的量測平均每支 1,355 字,合計約 6,800 中文字,明顯超過 2,500 token。中段的筆記模型看不到,掛鉤卻當成已送達。
建議:依執行環境分別訂上限,或在 Codex 註冊帶 `additionalContextLimit`;S17 加 Codex 那一邊。

### F4 Codex 的工具事件分不出子代理
severity: major
blocking: 是 — S13 和「子代理各算一個」在 Codex 上不成立。
引句:「子代理自己一份標記:它看不到主代理收過的筆記。」
佐證:同一份 Codex 文件。工具前後事件沒有 `agent_id` 或 `agent_type`,並寫明「Subagent hooks use the parent session id.」
情境:Codex 主代理收過 A 檔筆記,20 分鐘內子代理改 A。兩者會談編號相同,子代理被冷卻擋住,只比對事故。時段檔也是同一個,主代理與子代理同時改檔不會判成「判不出」。
建議:寫明這是 Codex 的限制並放進說明文件;或在 Codex 上不對「指令推筆記」套冷卻整份抑制。S13 註明只涵蓋 Claude Code。

### F5 Codex 的編輯工具是 `apply_patch`,計劃完全沒提
severity: major
blocking: 是 — 照字面讀 `file_path`,Codex 上快照與時段都不會更新。
引句:「前面記時段(只管那支檔),那個工作區還沒有快照時就先拍」
佐證:
- file: `scripts/hooks/claude/impact-hook.py:80-96`:`apply_patch` 沒有 `file_path`,要解析 patch 全文,而且一次可以多支檔。
- Codex 文件:比對條件寫 Edit 或 Write 會命中,但輸入的 `tool_name` 仍是 `apply_patch`。

情境:Codex 用 `apply_patch` 改 A,工具後掛鉤取不到路徑。下一條命令列指令把 A 當成指令改的,再推一次,歸屬寫錯。別的會談也看不到這段時段。S12 只數指令前後兩筆,S22 只考 Claude 的形狀。
建議:寫明 `apply_patch` 走多檔解析(解析放共用處,閒置時仍不載入大掛鉤);S22 加 `apply_patch` 題。

### F6 回退直接刪檔,違反 repo 既有的兩階段撤掛鉤規則
severity: major
blocking: 是 — 還帶著舊註冊的進行中會談,刪檔後每條命令列指令都會被擋。
引句:「再刪家目錄裡那支檔 → 重跑 `lumos install`。舊版安裝不會移掉新的註冊,也不會刪檔」
佐證:
- file: `scripts/lumos:47710` 起的註解:撤掛鉤分兩階段,先換成離開碼 0 的空殼(`_RETIRED_STUB_CLAUDE_HOOKS`),下一版才真刪。那是 2026-08-22 實際發生過的事。
- Claude Code 文件說設定檔的改動「通常」會被自動重讀。Codex 會不會重讀,我沒有查到。

情境:照步驟刪檔時另有會談在跑且仍持有舊註冊,工具前掛鉤回 2,指令被擋。回退步驟也沒提 `~/.codex/hooks/` 那一份和 `_changedfiles.py`。
建議:回退改成把檔案放進空殼清單,下一版再真刪;兩個家目錄、兩支檔都寫出來。

### F7 `lumos enforcement` 不會自動多一列
severity: minor
blocking: 否
引句:「`lumos enforcement` 因為是獨立檔名,自己有一列」
佐證:file: `scripts/lumos:51346-51366`(Claude)和 Codex 那份清單都是寫死列舉,註解寫明加掛鉤一定要回來加一行。現有判定 `_hook_recent_ok` 只認近期的 ok 事件,也做不到「只看註冊與最近有沒有出錯」。
情境:照字面不改清單,就沒有這一列;加了但沿用現有判定,七天沒推就顯示過期。
建議:點名兩份清單、層名與事件名,以及判定要怎麼改。

### F8 指令前後靠「第幾條」配對,沒說用什麼配
severity: minor
blocking: 否
引句:「在自己的時段檔加一行「第幾條、開始時間、宣告的時間上限、看哪些工作區」」
佐證:指令前後是兩個獨立程序;Claude Code 與 Codex 的事件都有 `tool_use_id`。
情境:同一會談並行兩條指令(S14),用序號配對會讓 A 的結束配到 B 的開始。
建議:改寫成用 `tool_use_id`。

### F9 開關只寫了 Claude 的關法
severity: minor
blocking: 否
引句:「環境變數 `LUMOS_COMMAND_NOTES=0`(寫在使用者設定檔的 `env` 段)」
佐證:Codex 的 `hooks.json` 沒有 `env` 段,合併腳本也不碰 `config.toml`。Codex 文件沒寫 `config.toml` 的環境設定會不會傳到掛鉤(⚠ 未驗)。
情境:Codex 使用者照回退第 1 步做,找不到可寫的地方。
建議:寫明 Codex 的關法(啟動前 export,或在 `/hooks` 停用),S23 一併涵蓋。

### F10 會翻紅的既有守衛沒點名
severity: minor
blocking: 否
引句:「兩支新檔加進安裝到家目錄的清單、裝到消費專案的清單(`_VENDORED_TREE_FILES`)與簽章清單。」
佐證:
- file: `scripts/lumos_tests/test_100_lwt_r3.py:1151`:每支有入口的掛鉤都要有 `_clean_path_env` 逐字複本,並在入口第一句呼叫。
- file: `scripts/lumos_tests/test_037_impact_hook.py:795`:Codex 註冊筆數寫死為八筆。
- 新掛鉤要找 lumos 時,可信來源解析與預算那兩段也有逐字複本規則。

情境:實作完才在 CI 看到紅燈。
建議:在〈程式放哪〉列出這幾項。

### 與其他掛鉤同跑、官方支援
- **支援情況**:Claude Code 的 `PostToolUseFailure` 支援 `additionalContext`,同事件的掛鉤並行、各自的附加文字都會收到。取消中的指令不觸發失敗事件。
- **同跑衝突**:部署後驗收的工具後掛鉤只記帳、不輸出;繞閘問人、收工提醒沒有共用存檔。沒看到會打架的地方。
- **分兩個合併請求**:加速那份先合的相依寫得清楚;缺口只在 F2 的逐檔 payload。

### 風險類
- **併發**:有鎖和待推清單;缺配對鍵(F8),Codex 子代理共用會談(F4)。
- **效能**:閒置成本有 S11;我沒有重跑計時。
- **資源釋放**:逾時的 git 兩支都收,寫明了。
- **回退**:見 F6。
- **安裝與相容**:見 F1。
- **安全(執行對方程式)**:允許清單加 S10,我沒有另找到漏洞,也沒有實跑驗證。
- **注入(陌生文字進對話)**:沿用注入框與同 repo 限制。
- **金流、對外送出、不可逆資料**:不涉及。

### 附帶筆記逐條
- **`lumos-cli-read` 的搜尋預設排除規則**:不碰搜尋,不破壞。
- **`lumos-cli-lifecycle` 的重新注入只改標記之間**:不改注入邏輯,不破壞。
- **`slim-install` 的注入原地取代與冪等**:不碰精簡版安裝器,不破壞。
- **`slim-uninstall` 的移除前比對與步驟互不阻擋**:不碰,不破壞。
- **改檔前推播的同 repo 限制**:沿用,但要照 F2 改呼叫方式才接得上。
- **hook 信任邊界**:計劃用允許清單加逐字複本,守衛清單要補(F10)。
- **hook 逾時預算**:30 秒外層、21 秒內層符合公式。
- **`codex-harness`**:F3、F4、F5、F9 是缺口。
- **事故「hook 卸載殘留註冊」**:F1、F6 會讓同類事故重演。
- **只列名的其餘筆記**(`design-loop`、`bound-tests-gate`、`refcheck`、`anchor-integrity`、`deinit`、`pitfalls-code-loop`、真機掛鉤被刪事故、主動影響偵測驗證紀錄):我沒有逐篇打開,不下判斷。

blocking 共 6 條。
