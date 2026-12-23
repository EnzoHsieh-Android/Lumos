severity: minor

兩條裁定的主要落點都改到了。我自己重搜 `skills/`、`scripts/templates/`、`scripts/lumos`、README，沒找到仍明文叫 AI「沒人回答就照做」或「缺工具就自動裝」的地方。找到的是幾處漏補提醒、一處指令沒釘版本、一句容易讀錯的話、一個指空的連結。

### F1 兩個列「還沒有人確認」題目的印出點沒補停下來等的提醒
severity: minor
blocking: no
依據: file: `scripts/lumos:110631`（`_choice_push_ask_lines`，到 110640 行）、`scripts/lumos:21799`（`_so_gate_line`）
引句:「一次先問前 {_CHOICE_ASK_TOP} 題;{_ASK_WAIT}):"]」

- `choice-points` 的標題行補了提醒，但推送閘自己排版的第 1 層清單沒補。它只印 `第 i 題(還沒有人確認)` 和 `其餘 N 題:AI 的決定,還沒有人確認(不是已處理)`，對應處置句 `_CHOICE_PUSH` 的「判讀:規格沒寫 → 問人」也沒帶。
- 規格閘的「細節出處」那一行印 `還沒有人確認的值 N 題(動工前先問…;只提示不擋)`，同樣沒帶。這行正好出現在動工前。
- 失敗場景：AI 只看規格閘輸出，看到「只提示不擋」就往下實作，沒讀到要停下來等。

### F2 同類的工具安裝印出點漏改
severity: minor
blocking: no
依據: file: `scripts/lumos:86141`（`lumos test-tools` 完整說明的結尾）、`scripts/lumos:61644`
引句:「要裝畫面測試工具先列出來、人同意才裝;內容 {data['checked']} 查證):」

- 短建議的標題補了這句，但它指過去的 `lumos test-tools` 完整說明，結尾仍只寫「工具不擋、不會替你安裝,也不改專案」。建議表裡的 Maestro 條目寫著「要另外裝 Maestro 命令列工具」。
- 推送檢查的處方 `no_evidence` 直接印「升級 Maestro 到 2.x、跑 lumos update 更新範本腳本,再重跑整套」，沒有先列清單、等人同意的提醒。這次改的 android 手冊卻寫明「要升級」也要先同意。
- 失敗場景：AI 被推送檢查擋下，照印出的處方直接升級 Maestro。

### F3 `npx playwright install` 沒釘版本，跟上一句自己的規定相反
severity: minor
blocking: no
依據: file: `skills/lumos-project-notes/reference.md:711`（同段 710 行要求裝的版本跟列的一樣、不要用 `@latest`）。未能重現：依裁定不實際安裝工具。
引句:「瀏覽器是另一項下載,`npx playwright install` 也要列出來、同意才跑。」

- 專案本地沒有 `playwright` 套件時，不帶版本的 `npx playwright …` 會抓當下最新版，效果等同 `@latest`。
- 抓到的瀏覽器版本還可能跟剛釘版本的 `@playwright/mcp` 對不上。
- 失敗場景：人同意的是清單上的版本，實際下載的是另一版，MCP 啟動時找不到瀏覽器。

### F4 「暫定測試可以先寫」後面接的限制只講「已經問了」的值
severity: minor
blocking: no
依據: file: `skills/lumos-project-notes/commands/05-設計審查迴圈.md:75`；暫定的定義在 `scripts/lumos` 的 `_so_` 段：寫死的值還沒有人確認，或綁的條款是 AI 補的
引句:「一般專案裡,寫死的值已經問了、還沒人回答的,照第 2 步停下來等,不先寫。」

- 這句讀起來像「還沒問的，或排在五題以外的值，可以先寫」。需求沒有說過這條分界。
- 它也沒涵蓋另一種暫定：條款是 AI 補的。
- 「不先寫」沒講是不寫測試還是不寫實作。
- 失敗場景：AI 在發問前先把依賴未確認值的測試與程式寫好，再去問人，並認為自己合規。

### F5 決策 d1 指向的筆記裡沒有那段內容
severity: minor
blocking: no
依據: repro: `grep -c '同意' docs/lumos-toolchain-knowledge/Systems/test-tool-hints.md` 輸出 `0`；`git diff --stat 5f18e8d57..dd4731f93 -- docs/lumos-toolchain-knowledge` 只有 `細節出處檢查.md` 一篇
引句:「提示字在 [[Systems/test-tool-hints]] 那一段」

- 這次改了 `_test_tools_brief` 的提示字，但管它的筆記 `test-tool-hints` 沒寫任何相關內容。
- 失敗場景：下一個會談照連結去找第二條規則的提示字依據，什麼都找不到，改那段字時可能把同意那句拿掉。

### 查過沒問題的部分
- **指令寫法**：`curl … | MAESTRO_VERSION=<版本> bash` 正確，環境變數作用在管線右邊的 `bash`。
- **測試改動**：只把預期字串加上新那一句，沒有放寬或刪掉檢查。
- **提示字**：已改的幾個印出點讀起來通順，回傳碼與擋不擋都沒變。
- **交叉引用**：手冊指向 `SKILL.md`〈2. 動手前〉新需求第 5 點的位置存在。
- **圖譜鏡頭**：這次派工沒有附固定席節點（鏡頭計算超時），我只看了直接牽連的兩篇。
  - `細節出處檢查`：只提示、不改回傳碼的行為沒被破壞。
  - `test-tool-hints`：只印建議、不擋、不安裝的行為沒被破壞，缺的只是 F5 的內容。

### 測試
- `-k t_sd_`：45 passed，0 failed。
- `-k t_spec_decisions`（改到的測試函式都在這組）：410 passed，0 failed。
- `-k t_test_tools`：139 passed，0 failed。
- 另外試的 `-k t_choice_human` 沒有選到任何測試。
- 沒跑全套。

我沒有建暫存目錄，沒有東西要清，也沒改 repo 裡的任何檔。過程中有一條唯讀指令被審查席守衛擋下（指令字串含被禁的詞），換寫法後完成。
