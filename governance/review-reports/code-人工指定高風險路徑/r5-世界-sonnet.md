severity: major

## w1 遠端分支頂端的「不同清單版本」超過 8 份時整類被丟掉,而且往放行那一邊倒
severity: major
blocking: 是 主線不叫 main 或 master、遠端沒設 HEAD 時,清單只剩這一類讀得到。類別失敗後的退路只看被審分支自己那一版,分支比清單更早開出去時判成 standard,該過最高級審查的改動被放行。
引句:「return ([], "too-many-mainlines") if len(out) > _RISK_PATHS_MAINLINE_MAX else (out, None)」
- 輸入:臨時 git 專案,主線叫 `dev`,沒有 `main`、`master`,也沒有 `origin/HEAD`。
  - 分支 `f` 從舊提交 OLD 開出,改了 `src/Payments/x.cs`。
  - OLD 之後 `refs/remotes/origin/dev` 才加了 `{"paths":["src/Payments/**"]}`。
  - 另有 N 條遠端分支各帶一份內容不同的清單,例如 `docs/area$i/**`。
- 指令:`python3.14 scripts/lumos pitfalls --diff OLD..f --json --no-lint`
- N=3(遠端共 4 條):`high`,hits 為 `['src/Payments/x.cs']`,讀的是 origin/dev 那一版。這條路是通的。
- N=9(遠端共 10 條):`standard`,`{'state': 'missing', 'why': 'no-mainline', 'ref': 'f', 'hits': [], 'hits_total': 0}`。
  - 遠端分支頂端那一類因為不同的清單超過 8 份而整類失敗。
  - `_risk_paths_partial` 沒讀到任何版本可比,走 `_risk_paths_fallback`。退路讀被審分支自己那一版,而它沒有清單,所以不升。
  - 主線 origin/dev 明明有清單,涵蓋這支檔,卻被放行。
- 這是修補造成的:新類別沿用「超過上限就整類丟掉」的規則,「各類各自失敗、各自略過」讓整個流程繼續往下走,最後落到「退路判不升」。
- 攻擊面:任何人推 8 條以上帶不同清單的分支,就能讓這個專案此情境下的保護失效。
- 修法方向:超過上限時改成讀「宣告檔物件編號最多人用的前幾份」,或「有任何一個遠端頂端帶清單就升」,不要降到只看被審分支自己的版本。
- 佐證:file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:81746`(上限檢查),`/Users/enzo/harness/lumos-risk-paths/scripts/lumos:81844`(類別失敗後 `_risk_paths_partial` 與退路)
- 來源:https://git-scm.com/docs/git-for-each-ref 與 https://owasp.org/www-community/Fail_securely(判定不出時該往較嚴的一邊倒)

## w2 結尾帶斜線的樣式(`src/Payments/`)比不到「同名但不是資料夾」的路徑,子模組指標更新與符號連結替換會漏
severity: major
blocking: 是 設計說「只會多比到」,但結尾斜線這一種不再比 `src/Payments` 本身。受保護資料夾若是子模組,更新指標等於整份程式換掉,卻判成 standard。
引句:「return p + "**" if p.endswith("/") else p」
- 輸入:臨時專案以 `git update-index --add --cacheinfo 160000,<sha>,src/Payments` 建一個子模組路徑。分支把它換成另一個提交,`git diff --name-only` 只列出 `src/Payments`。
- 樣式 `["src/Payments/"]`:`standard`,hits 為空。
- 樣式 `["src/Payments"]`:`high`,hits 為 `['src/Payments']`。
- 樣式 `["src/Payments/**"]`:`standard`,hits 為空。這一條照 gitignore 語意算合理,但同一個清單用不同寫法漏或不漏,使用者看不出來。
- 根因:`_risk_path_expand` 對結尾是 `/**` 的樣式只回 `[p]`,`_risk_path_norm` 把結尾斜線改成 `**`。兩者都沒補上資料夾本身那一條。
- 修法方向:對 `X/`、`X/**` 都多比一條 `X`,只會多升。
- 佐證:file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:81517`、`/Users/enzo/harness/lumos-risk-paths/scripts/lumos:81523`
- 來源:https://git-scm.com/docs/gitignore(結尾斜線只比目錄)、https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners

## w3 單段結尾斜線樣式(`Payments/`、`secrets/`)被默默收下並錨在專案根,和 gitignore、CODEOWNERS 的「任意層級」相反
severity: major
blocking: 是 沒斜線的 `Payments` 會被「太寬」擋下,加了結尾斜線卻默默通過、只保護根目錄那一層。照常用法寫 `secrets/` 的人以為整個 repo 的 secrets 資料夾都受保護,實際判成 standard。
引句:「return [p] if p.endswith("/**") else [p, p + "/**"]」
- 輸入:專案已建好有 `src/Payments/x.cs` 的歷史,清單 `{"paths":["Payments/"]}`,分支改 `src/Payments/x.cs`。
- 輸出:`standard`,hits 為空,沒有任何「讀不懂」警告。`["secrets/"]` 同樣不中。
- 對照:同一個清單加 `src/Pay?ents`、`**/app/Secrets` 都中、`high`。
- 規則依據:gitignore 規定「斜線只在結尾」的樣式可以比任一層級;CODEOWNERS 的 `docs/` 也比任一層級的 docs 資料夾。這裡 `Payments` 與 `Payments/` 的處理自相矛盾。
- 計劃 S28 寫「結尾帶斜線的資料夾寫法,應照任意深度、整個資料夾命中」,字面容易被解讀成任意層級,但驗收只測 `src/Payments/`(兩段),單段沒有測。
- 修法方向:把「只有一段寫死、結尾斜線」的樣式當成「太寬」同類,不收;或自動多比一條 `**/Payments/**`。
- 佐證:file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:81523`、`/Users/enzo/harness/lumos-risk-paths/scripts/lumos:79830`
- 來源:https://git-scm.com/docs/gitignore

## 已查過、無發現
- 實跑確認 `src/Pay?ents` 與 `**/app/Secrets` 現在都命中,這輪樣式一律多比一條 `/**` 的改動成立。
  - `_cochange_excluded` 用 fnmatch,`*` 與 `?` 會跨斜線,只會多比不會少比。
  - 開頭 `**/` 有去掉再試一次,根層也比得到。
- 補讀只有兩三類失敗時(N=3),有升就停的邏輯成立,且讀的是 origin/dev 那一版。
- 遠端分支頂端只讀 `refs/remotes/`、照宣告檔物件編號去重,git 失敗時回 `decl-git-failed` 而不是放行。這一段沒再找到別的洞。
- 「遠端任何一條分支把清單寫寬或寫壞,大家都多升」是計劃已寫的代價,不重報。
- CODEOWNERS 讀目標分支最新版、這裡讀分岔點加主線頂端聯集再取聯集。方向是只會多升,對照成立。
- CI 的 `git branch --track main origin/main || true` 只補檔案,失敗不會中斷。其他主線名稱靠遠端頂端那一類補,所以 w1 的上限問題在 CI 也一樣成立。
- 圖譜固定席節點:這次沒附。
