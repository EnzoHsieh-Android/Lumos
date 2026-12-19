severity: major

## s1 本機主線落後又沒設上游時,分兩次推送仍能繞過;補讀範圍起點補不到第二次推送
severity: major
blocking: 是 這是作者說已修好的那個洞(本機 main 沒設上游又落後),第二次推送仍然判成 standard,該過最高級審查的付款檔被放行。這是修補造成的:只補讀範圍起點,而第二次推送的範圍起點就是分支自己上一次推的版本。
引句:「有分岔點、範圍起點是另一個提交:再讀範圍起點那一版(推送範圍的起點是照遠端追蹤分支算的,比落後的本機主線新)。」
- 攻擊步驟(臨時專案 `B2`,工具是 e529978f2 的複本):
  1. main 兩個提交,c1 沒有 `.lumos/risk-paths.json`,c2 加上 `{"paths":["src/Payments/**"]}`。
  2. `refs/remotes/origin/main` 指 c2。本機 `main` 指回 c1(落後),且沒有 `branch.main.remote` 和 `branch.main.merge`(沒設上游)。
  3. 從 c2 開 `feat`,第一步 `git rm .lumos/risk-paths.json` 後提交。
  4. 把 `refs/remotes/origin/feat` 指到這個提交,代表第一步已推送且審過。
  5. 第二步改 `src/Payments/A.cs` 後提交。
- 第一步實測:`pitfalls --diff origin/main..HEAD --json`
  - 輸出:`high | 改了敏感路徑清單;改到專案宣告的敏感路徑(src/Payments/A.cs;…另併了範圍起點那一版的清單)`
  - 判成 high 是對的,因為範圍起點是 c2,有清單。
- 第二步實測:`pitfalls --diff origin/feat..HEAD --json`
  - 輸出:`standard | 有程式檔改動、沒命中風險型樣`
  - risk_paths:`{'state': 'missing', 'why': '', 'ref': 'fa22fdb56cac…', 'hits': [], 'hits_total': 0, 'list_changed': False}`
  - 原因:主要那一版是 `merge-base(origin/feat, 落後的本機 main)`,也就是 c1,沒有清單。補讀的範圍起點是 `origin/feat` 頂端,清單已被第一步刪掉。聯集之後是空的。
- 對照組:把本機 main 指到 `origin/main`(等於設好上游)再跑第二步,輸出 `high ... 清單讀的是跟主線分岔點 49c491c77cad 那一版`。所以洞只出在主線落後、沒有上游這個狀態。
- 同源:`why == "no-mainline"`(本機沒有 main 或 master)時 `if why: return [], None`,什麼都不補讀,兩步法一樣能過。計劃把這格列為已知限制。但 `_risk_paths_mainline_tips` 已經寫好,而且在空樹起點本來就用它補讀。
- 為什麼算繞過:不用改工具、不用偽造帳,只靠本機主線落後加上先刪清單、後改檔分兩次推。第一步會被攔下審查,審查通過後第二步不再被攔。這跟計劃講的「分兩次推送」限制不同。有上游時已能擋(對照組),作者也宣稱落後的主線已補上。
- 修法建議:有分岔點時也併入 `_risk_paths_mainline_tips`(上限 8 個照舊),不要只在空樹起點用。
- 佐證:file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:81677-81694`(`_risk_paths_extra_refs`,81680 行是引句所在的說明,81692 行 `if why: return [], None`)

## s2 跟主線沒有共同祖先的分支,第二次推送(遠端已有該分支)沒有補讀主線頂端
severity: minor
blocking: 否 只有孤兒分支或淺層複製才會碰到,而且孤兒分支的內容要合進主線,最後還是要經過起點在主線上的推送,那一關會重新分級。
引句:「    if why in ("no-common-ancestor", "shallow", "git-failed"):」
- 攻擊步驟(臨時專案 `A`):main 有清單。建孤兒分支 `evil`,第一個提交只有 README,把 `refs/remotes/origin/evil` 指過去。第二個提交新增 `src/Payments/A.cs`。
- 實測 `pitfalls --diff origin/evil..HEAD --json`
  - 輸出:`standard | 有程式檔改動、沒命中風險型樣`
  - risk_paths:`{'state': 'missing', 'why': 'no-common-ancestor', 'ref': 'HEAD', 'hits': [], …}`
- 對照:同一個分支用 `4b825dc642cb6eb9a060e54bf8d69288fbee4904..HEAD`(範圍從空樹算)是 `high`,理由含「另併了主線頂端的清單」。
- 原因:`_risk_paths_mainline_tips` 只在 `why == "no-base"` 時用,「沒有共同祖先、淺層、git 失敗」走 `_risk_paths_fallback`,只看範圍終點那一版。
- 計劃 S9 第二組寫明終點沒有清單時不升。但計劃 221 行與 294 行寫「跟主線沒有共同祖先的分支拿掉清單,也照主線那版升」,只有空樹起點成立。
- 這是 r1 資安席 s2 的同一個洞,修補只補了第一次推送。
- 佐證:file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:81741-81743`、`/Users/enzo/harness/lumos-risk-paths/docs/lumos-toolchain-knowledge/Projects/人工指定高風險路徑_計劃.md:221`

## s3 新讀範圍起點那一版時,宣告檔路徑如果是塞滿檔案的資料夾,會把整棵子樹列進記憶體
severity: minor
blocking: 否 要先有一次審查過的推送把巨大資料夾放進遠端分支,而且量測只看到記憶體偏高,沒有實際撐爆或讓判定失效。
引句:「    items = _ls_tree_items(root, ref, [rel], timeout=20)」
- 這是修補造成的:補讀範圍起點之前,只有主線版(攻擊者改不到)會被預檢。補讀之後,分支自己上次推送的版本也會走 `_git_path_precheck`。
- `_ls_tree_items` 用 `ls-tree -r` 遞迴列出,路徑是資料夾時整棵底下的檔都會列出來,收進一個 dict。
- 實測(臨時專案 `R`):`.lumos/risk-paths.json/` 底下 30 萬個檔。直接呼叫 `_risk_paths_at(".", "origin/feat")` 回 `unreadable`,用時 0.3 秒,最大常駐記憶體約 620 MB。
- 外推到數百萬檔會到數 GB。被作業系統強殺的行程會讓 `_risk_paths_safe` 的寬接失效,掛鉤因 `|| true` 當成非 high 放行。這一步我沒有實際打到。
- 修法:預檢不要遞迴(不帶 `-r`),或先用 `cat-file -t <ref>:<路徑>` 判種類。
- 佐證:file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:81491-81509`

## 已查過、無發現
- 本機主線落後、沒上游、**第一次**推分支:範圍 `origin/main..HEAD`、三點 `origin/main...HEAD`、空樹起點都升 high。補讀範圍起點有效,命中 `src/Payments/A.cs`,理由含「另併了範圍起點那一版的清單」。
- 本機有上游的兩步法:對照組升 high,讀的是有清單的分岔點。
- 空樹起點加上孤兒分支:實測 high,理由含「另併了主線頂端的清單」。
- 掛鉤收進殼層變數的 JSON:`hits` 與 `ref` 經 `_risk_paths_show`(`_kill_esc`)跳脫。檔名裡的引號在 JSON 裡是 `\"`,`grep '"tier": *"high"'`、`"suite": *"docs"`、`"light_ok": *true` 都偽造不出來。理由句裡的外來文字都走 `_risk_paths_show`。
- 資源:fnmatch 在 Python 3.14 沒有指數回溯。`names × paths` 超過 200 萬就不逐支比,升 high。主線頂端補讀上限 8 個,每次 git 呼叫都有逾時。
- CI 補本機 main 的那行(`git show-ref … || git branch --track main origin/main || true`):檢出有 `fetch-depth: 0`,不會擋流程,也不會因為失敗中止。
- 沒有逐項實跑、只讀碼判斷:符號連結的 `.lumos`、改名、子模組、`.gitattributes` 與 git 設定影響列檔名(`--no-renames`、`--ignore-submodules=none`、`core.quotePath=false`、`-z`),以及大小寫(計劃已接受)。
- 沒有圖譜固定席節點可回答(這次沒附)。
- 臨時目錄:守衛只允許寫 `/tmp/lumos-seat-work/code-人工指定高風險路徑/資安-sonnet`,所以實驗放在那裡;派工詞裡的 `r2-資安` 沒建過。我已用字面路徑 `rm -rf /tmp/lumos-seat-work/code-人工指定高風險路徑/資安-sonnet` 刪掉它。
