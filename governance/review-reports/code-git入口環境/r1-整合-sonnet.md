severity: minor

### 1. hook信任邊界 引錯決策編號,「跑專案程式照使用者環境」指到不相干的決策

severity: minor

blocking: 否

引句:「而且照使用者自己的環境跑([[Systems/lumos-cli-lifecycle]] d7)。」

依據: file: `docs/lumos-toolchain-knowledge/Systems/hook信任邊界.md:126`

`lumos-cli-lifecycle` 的 d7 講 skills 用捷徑指向來源 clone、全域 lumos 改成指到入口檔。本次新增的「使用者指令還原原本環境」是 d8。接手的人照 d7 去查會查到不相干的內容,改成 d8 即可。

### 2. 幾篇筆記的主句還寫「子行程都繼承」,跟同一行改過的代價格相反

severity: minor

blocking: 否

引句:「所有子行程繼承(lumos 自己產生差異的 `git diff` 都已帶 `--no-ext-diff`,`GIT_EXTERNAL_DIFF` 那行實際管的是 lumos 起的子行程)」

引句:「lumos 自己與子行程的 git 都繼承(例外寫在代價那格)」

引句:「lumos 自己與所有子行程的 git 都繼承」

依據: file: `docs/lumos-toolchain-knowledge/Projects/審查收斂規則_計劃.md:118`

這幾行只改了 `[代價:]`,主句沒改。

- **審查收斂規則_計劃:118**:括號那句現在整個反了。使用者的子行程會拿回自己的 `GIT_EXTERNAL_DIFF`,入口那行 pop 實際管的只剩 lumos 自己叫的 git。
- **lumos-cli-lifecycle:16 與 :43**:兩行仍寫「子行程都繼承(例外寫在代價那格)」。代價格原本列的 xcodebuild 例外整段拿掉了,換成「要先想它是誰的指令」。主句與代價格現在互相打架。
- **回頭重讀指紋_計劃:69**:同一個問題。
- **「掛鉤還原成他自己的環境」**:審查收斂與回頭重讀兩行的代價格漏了「掛鉤仍保留不看替身與嫁接歷史兩項」。同批改過的規格閘那行有寫。

### 3. 派工鏡頭計劃還有沒標作廢的「暫存 index」舊句

severity: minor

blocking: 否

引句:「指向暫存 index 時 `read-tree` 與 `update-index` 會跑 `post-index-change` 掛鉤(第四輪邊界席實測記號寫了三次)」

依據: file: `docs/lumos-toolchain-knowledge/Projects/派工鏡頭可指定目標repo_計劃.md:104`

本次只在上一條(建提交的步驟)加了「2026-12-28 改」的橫幅,範圍只蓋那一條。

- 緊接的 :104 仍以現在式叫人用 `_lens_git` 的 `env` 傳 `GIT_INDEX_FILE`。
- 開頭欄位 `decisions` 的 `why_chosen`(:22)仍寫「spec-freeze 用暫存 index 建不掛分支的提交」。決策欄位在本專案有挑戰程式碼的效力,這一句現在跟程式不符。

### 4. 從收工檢查鉤子叫起的 lumos,會把鉤子加的 git 設定當成使用者原本的

severity: minor

blocking: 否

引句:「使用者的測試、建置、檢查命令與專案掛鉤要還原成他自己的環境(_git_user_env、_git_hook_env,推翻紀錄見本篇 d8)」

依據: repro: 照鉤子的做法先呼叫 `_harden_git_env()`,再開子行程載入 lumos,依序呼叫 `_git_entry_env()` 與 `_lint_spawn("env | grep '^GIT_' …")`;起始環境用 `env -i`

```
(起始環境沒有任何 GIT_ 變數,使用者指令看到的:)
GIT_OPTIONAL_LOCKS=0
GIT_CONFIG_PARAMETERS='core.fsmonitor=' 'diff.external=' 'diff.autoRefreshIndex='

同一個只動過時間、內容沒變的檔,git diff --name-only:
plain:   (空)
leaked:  f
```

- **走到哪裡**:`stop-lint-hook.py` 先呼叫 `sh._harden_git_env()`,再開 `lumos lint-new --worktree`,沒有還原環境。裡層 lumos 把鉤子設的值記成「使用者原本的」,`_git_user_env` 因此不會拿掉。
- **跟程式自己的說法衝突**:`_git_entry_env` 的 docstring 寫「再叫一層 lumos 也要還原」,鉤子這一層沒照做。本次新增的 `diff.autoRefreshIndex` 也走這條路外漏。
- **為什麼只是 minor**:這條路上自動執行的命令限於 ast-grep,我沒有找到它受這幾項影響的情況。
- **建議**:在鉤子叫 lumos 時給還原過的環境,或在筆記寫明這個例外。

### 5. 體檢新增那行,不熟 git 的人看不懂要做什麼

severity: minor

blocking: 否

引句:「內容過濾器、抓取遠端。體檢輸出的結尾也寫了這一句;來路不明的資料夾先別直接在裡面跑 lumos。」

依據: file: `scripts/lumos:5713`

- 輸出寫「還沒防的兩類 git 設定」,但「抓取遠端」是一個動作,不是一種設定。沒有背景的人分不出指什麼。
- 這句在 `doctor` 跑完才印,也就是已經在那個資料夾裡跑過了。
- 使用者在自己的專案每次體檢也會看到,沒說「自己的專案不用理」。
- 建議改成一句條件式的白話,例如「如果這個資料夾是別人給你的:目前還擋不住它的 git 設定在某些情況下執行程式,先別在裡面跑 lumos」。

### 其他核對結果

- 筆記 diff 裡引到的 `t_` 測試名,在 `scripts/test_lumos.py` 與 `scripts/lumos_tests/` 各恰有一支定義。我只查存在與部分內容,沒有跑測試。
- `_nodehome_git`、`_ns_git`、`_lens_git_dl`、`_note_reread_git` 都經 `_lens_git`,會套 `_git_diff_env`。跟工作目錄比的差異,我抽查到的呼叫沒有漏掉。
- `skills/`、README 與 `docs/` 根目錄文件搜不到需要跟著改的舊說法。
- 秘密掃描計劃裡「`_lint_spawn` 開工具的環境是目前環境的複本」仍成立,因為參數清單那一支沒有改成還原環境。
- 本次新增的公開筆記文字只點出類別名稱,我沒有看到具體佈置方法。

### 固定席節點與 pitfalls 清單

- **lumos-cli-lifecycle(合約:re-inject 保留框外內容)**:不影響,這次沒動注入邏輯。筆記文字問題見第 2 條。
- **lumos-cli-read(search 排除 superseded)**:不影響,沒動搜尋。
- **guard-kill(回傳碼優先序、JSON 純度)**:只改測試指令與還原檔案時的環境,回傳碼與 stdout 路徑沒改。
- **測試假綠形態**:新測試多處有前置斷言,看起來符合。
- **bound-tests-gate**:綁定測試的執行改拿使用者環境,符合必守條件①,紅綠判定沒改。
- **pitfalls-code-loop、code-loop 守衛盲區事故**:差異呼叫改帶 `_git_diff_env`,兩版本範圍原樣不變,分級邏輯不受影響。
- **其餘只列名的節點**:依整合鏡頭沒有逐篇展開。
- **pitfalls 風險型樣(開檔有沒有關)**:`_git_diff_env` 裡建鎖檔用 `with`,有關。

實驗副本 `r` 已刪,沒有產生 `私下細節.md`。
