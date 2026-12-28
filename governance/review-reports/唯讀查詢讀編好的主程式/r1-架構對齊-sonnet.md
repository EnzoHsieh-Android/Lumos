severity: minor

**F1 落點漏了 `shared_build.py` 的家**
severity: minor
blocking: 否
引句:「編譯結果怎麼驗、怎麼擺好執行環境,直接用 [[Systems/測試共用主程式]] 已有的函式。」
- 情境:做完後,`shared_build.py` 的 `_pick`、`_key`、`_digest`、`_Runpy` 多了一個正式環境的使用者,就是每次查詢的啟動檔。
- 壞在哪:`lands_in` 沒列「測試共用主程式」。那篇的負責範圍仍寫只管測試執行,還明寫不加速直接跑的主程式。之後有人為了測試改 `_Runpy` 或資料夾命名,不會知道查詢路徑依賴它。
- 修法:把它加進 `lands_in`,改負責範圍與 `shared_build.py` 開頭說明。
- file: `docs/lumos-toolchain-knowledge/Systems/測試共用主程式.md:6`、`scripts/shared_build.py:6`

**F2 只重用讀的那一半,寫的那一半另寫一份**
severity: minor
blocking: 否
引句:「就用第 2 步讀到的內容當場編,拿編好的跑這一次,並存起來」
- 情境:啟動檔要自己重做編譯、警告就放棄、`marshal`、組資料夾名 `shared-大小-鍵-指紋`。這些 `_build` 已經有。
- 壞在哪:命名格式的寫方會有兩處,讀方 `_pick` 只有一處。日後改格式只改了 `shared_build.py`,啟動檔就每次都找不到、每次重編,而輸出不會提示。
- `_build` 本身不能直接叫:它要求使用者啟動檔可用,還會複製 `usercustomize`。
- 修法:在 `shared_build.py` 抽一支「編好並寫進指定資料夾」,兩邊共用。
- file: `scripts/shared_build.py:134`、`scripts/shared_build.py:150`

**F3 可信檢查是第三份,理由只講了一半**
severity: minor
blocking: 否
引句:「但在主程式載入之前叫不到它,所以啟動檔自己寫一份短的,判準相同」
- 理由對 `scripts/lumos` 成立:要叫它就得先編譯主程式。
- 漏掉的是:`_hookshared.py` 的 `_mkdir_under_home` 已是只用標準庫、沒有模組層讀寫的獨立複本,啟動檔可以像載入 `shared_build.py` 那樣載入它。
- 後果:判準變成三份,而 S17 只拿啟動檔跟主程式比。
- 修法:計劃寫明為什麼不載入 `_hookshared.py`(例如不想依賴掛鉤資料夾);若照樣複製,註解列出另外兩份。
- file: `scripts/hooks/claude/_hookshared.py:63`、`scripts/lumos:99547`

**F4 ⚠ 啟動檔沒進簽章清單**
severity: minor
blocking: 否
引句:「這份計劃不動那兩張清單,不會撞同一行。」
- 鄰居做法:會自動跑的程式都列進 `ANCHOR_FILES`,`push_queue.py` 與 `shared_build.py` 都在。
- 壞在哪:`query_launch.py` 在每次查詢都會跑、決定要執行哪份程式,卻不在清單,改它不需要核可。引句給的理由只是避免撞行。
- ⚠ 查詢結果不拿來放行,這條慣例是否涵蓋它我判不準。計劃應明寫列或不列的理由。
- file: `scripts/lumos:48683`、`scripts/lumos:48720`

**F5 「認自己裝的檔」的標記沒指定沿用既有寫法**
severity: minor
blocking: 否
引句:「第二行是固定的標記,接著一行」
- 專案既有慣例是 `lumos-managed`:目錄用 `.lumos-managed` 檔,只能用行註解的檔用 `# lumos-managed: …`,原始碼註解明寫這不是另立做法。
- 壞在哪:沒指定的話,實作者可能另發明一個字串,而安裝、解除安裝與六支掛鉤都要認它。
- 修法:寫明用 `# lumos-managed:` 開頭。
- file: `scripts/lumos:47562`、`scripts/lumos:47684`

**F6 改了既有安裝決策與守衛,計劃沒點名**
severity: minor
blocking: 否
引句:「在 macOS 與 Linux 上把入口寫成一個小檔(現在是捷徑)」
- 既有筆記寫著三件事:決策 d2「用捷徑指向來源、非複製」、「Unix=symlink」、安全守衛「解除安裝只移捷徑、不刪同名一般檔」。
- 壞在哪:新入口是一般檔,解除安裝要刪它。落點雖列了這篇,但沒寫要修訂這三處,寫回時只加新行就會新舊打架。
- 修法:計劃列出要改哪一筆決策與哪兩行。`MAIN` 仍指向來源,d2「更新免重裝」的目的沒有被破壞。
- file: `docs/lumos-toolchain-knowledge/Systems/lumos-cli-lifecycle.md:26`、`:30`、`:79`

**四問短答**

1. **分層與依賴方向:大致一致。**
   - 啟動檔放 `scripts/`,旁邊的模組按路徑載入,跟 `_load_hook_file`(`scripts/lumos:52456`)、`push_queue` 的做法同型。
   - 跨檔叫底線開頭的函式有先例:`push_queue.py:92`、`merge_pr.py:650` 叫 `lumos._mkdir_trusted_under_home`。
   - 掛鉤略過入口、直接叫原檔,沿用逐字複本的做法。
   - 唯一新的方向是正式路徑依賴測試用模組(F1)。
   - 入口放在 repo 外,理由是主目錄切到舊版本時仍能用,理由成立。

2. **命名與錯誤處理:一致。**
   - `~/.cache/lumos/build/` 合乎 `~/.cache/lumos/<子目錄>` 慣例。
   - 快取失敗就安靜照常跑,跟 `_home_cache_write`(`scripts/lumos:98615`)相同。
   - 只有安裝標記未指定(F5)。

3. **第二種做法:沒有到 major。**
   - 清舊另寫有理由:`_home_cache_evict`(`scripts/lumos:98660`)只清一般檔、清不了資料夾,而且啟動檔叫不到它。
   - 暫存資料夾寫完改名,跟 `_home_cache_write` 的寫暫存再換上是同一路數。
   - 可信檢查與編譯寫入有部分重複(F2、F3),各有結構上的原因。
   - 精簡版用 manifest 指紋認檔(`slim/uninstall.py`),它是獨立交付包,不構成這裡該沿用的對象。

4. **落點:三篇都合理。**
   - 「查詢啟動檔」另開合理,`query_launch.py` 需要自己的家。
   - 安裝與解除安裝寫進 `lumos-cli-lifecycle`,掛鉤改動寫進「hook信任邊界」。
   - 缺「測試共用主程式」(F1)。

最嚴重是 minor,共 6 條,blocking 0 條。我沒有建任何臨時檔,所以沒有東西要刪。
