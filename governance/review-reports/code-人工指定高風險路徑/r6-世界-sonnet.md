severity: clean

我沒找到任何一條「判成比實際低」的差異。我用 `_risk_paths_result` 在臨時 git 專案裡逐項實跑過。臨時目錄是 `/tmp/lumos-seat-work/code-人工指定高風險路徑/r6-世界`,我不會再回來刪,見最後一節。

## 已查過、無發現

1. **超過處理上限時往哪邊倒**
   - 實跑:建 7、8、9 條內容不同的遠端分支頂端清單,各改一支不在清單裡的檔,結果如下:

   | 內容不同的清單份數 | `_up` | `_also` |
   |---|---|---|
   | 7 | 無 | `遠端分支頂端` |
   | 8 | 無 | `遠端分支頂端` |
   | 9 | `too-many-mainlines` | 無 |

   - 剛好 8 份仍逐條比,第 9 份起整類往嚴倒,沒有靜默丟掉。
   - 往嚴倒時,`_risk_paths_partial` 會先用其他類讀到的版本比對,有命中就停在那裡。
   - 只改簿記檔時不升級,這是計劃寫明的設計。
   - 這跟「安全地失敗、預設拒絕」的原則一致。
   - 我沒有實跑「git 逾時」這條路。它是各類自己略過、最後退到終點那一版,屬於前幾輪已處理的失敗出口。

2. **清單讀哪一版**
   - GitHub 的 PR 讀 base 分支的 CODEOWNERS。
   - 這份讀「跟主線分岔點那一版」,再取所有補讀版本的樣式聯集,比 GitHub 嚴(GitHub 是最後一條命中的勝出)。
   - 一類 `git` 失敗不會連累其他類。實測在 `refs/remotes/origin/ghost` 放一個指向不存在物件的壞 ref:
     - `rev-list --boundary … --not --remotes` 回 128 失敗。
     - `for-each-ref` 照常成功。
     - 「遠端分支頂端」那一類仍讀到清單,`hits_total=1`,判對。
   - 實跑情境「本機分支叫 `feat`、遠端 `origin/trunk` 在分岔後才加清單」(沒有本機主線):判成 `no-mainline`,靠遠端分支頂端那一類命中,沒有漏。
   - CI 用 `fetch-depth: 0`,淺層複製的情形由 `shallow` 原因碼處理。

3. **樣式怎麼比**
   - 用 `git ls-files -o -i --exclude-from` 當標準答案,對 22 個樣式、19 個路徑逐一比對,**少比到 0 筆**。多比到的都是 `fnmatch` 的 `*`、`?` 會跨斜線,只會多升級。
   - 涵蓋的寫法:結尾 `/**`、結尾 `/`、一段加結尾斜線(`Payments/`、`lib/`)、開頭 `**/`、中間 `*`、`?`,以及 `src/*`。
   - 規則頁對得上:git 官方說「結尾斜線、只有一段」的樣式比任何層級(`frotz/` 比 `a/frotz`),`doc/frotz` 這種中間有斜線的錨在根,`*` 與 `?` 不跨斜線。
   - 中間 `**`、`[]`、開頭 `/`、反斜線都被擋成「讀不懂」,而讀不懂會升級,所以安全。
   - `**/Payments`(只有一段)被判太寬、`**/Payments/**` 卻收,兩者不一致,但方向安全,不構成錯誤。
   - 大小寫比對分大小寫,GitHub 的 CODEOWNERS 也分,跟它一致。
   - 子模組與符號連結實跑:把 `src/Payments` 換成 gitlink(160000)或符號連結後,改動檔名清單是 `src/Payments` 加 `src/Payments/a.cs`,`hits_total=2`,判對。
   - `--no-renames` 讓改名的新舊兩邊都列出來。

4. **判斷哪些提交是新的**
   - `rev-list --boundary <tip> --not --remotes` 只用「-」行(遠端已收下的父提交),語意跟 git 文件一致。
   - 遠端追蹤分支沒更新時只會多讀,不會少讀。
   - 範圍起點是遠端已有的提交時,沒有新增提交,這一類為空,但主線頂端與遠端分支頂端兩類補上。
   - `cat-file --batch-check` 的 `missing` 行因為 `_LENS_SHA_RE` 兩端都有錨,不會被誤認成物件編號。

5. **本席沒有圖譜固定席節點可逐條回答**:鏡頭計算超時,沒有附節點,證據包也沒附。

**來源**
- https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners
- https://git-scm.com/docs/gitignore

**臨時目錄:** 我沒有刪除 `/tmp/lumos-seat-work/code-人工指定高風險路徑/r6-世界`。這一輪我沒有去執行那條刪除指令,請編排者收貨後用派工詞給的字面路徑刪。
