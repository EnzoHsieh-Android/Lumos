severity: major

## w1 有萬用字元、結尾沒有斜線的樣式,比不到同名資料夾底下的檔
severity: major
blocking: 是 判錯方向是往低:宣告了的敏感資料夾被改,卻判成 standard,該過 high 審查的改動被放行。
引句:「沒有萬用字元(星號、問號)時照 git 的路徑樣式規則(gitignore:」
- 這一輪只替沒有萬用字元的樣式補了「底下的每支檔」(`_risk_path_expand`),有星號或問號的樣式仍然照原樣只比一條。`_glob_first_match` 走 fnmatch,要整串吻合。所以 `src/*/Payments`、`src/*Pay`、`src/Pay?ents` 這幾種樣式,在 git 路徑樣式裡會連資料夾底下的檔一起命中,在這裡卻比不到 `src/Acme/Payments/p.cs` 這種更深一層的檔。
- 實跑:臨時專案的主線叫 trunk,宣告檔是 `{"paths": ["src/*/Payments", "src/Pay?ents", "src/*Pay"]}`。分支改 `src/Acme/Payments/p.cs`,另新增 `src/Payments/q.cs`。執行 `python3.14 scripts/lumos pitfalls --diff trunk..feat --json`,結果是 `"tier": "standard"`、`"tier_reason": "有程式檔改動、沒命中風險型樣"`、`risk_paths: {"state":"ok","hits":[],"hits_total":0}`。宣告檔讀成功(state 是 ok),只是兩支檔都沒命中。
- 對照 git 本身:同一個專案放 `.gitignore`,寫 `src/*/Payments` 與 `src/*Pay`,再跑 `git check-ignore --no-index -v`,`src/Acme/Payments/p.cs` 與 `src/FooPay/z.cs` 都被命中。
- 這是修補後的缺口:計劃寫了「沒有萬用字元的樣式照 git 規則多比一條底下」,這一輪只補了那一半。「有萬用字元就照原樣」這個前提是錯的。gitignore 與 CODEOWNERS 的規則是:樣式沒有結尾斜線時,同時比對檔與資料夾,命中資料夾就連底下的檔一起算。計劃〈做法〉也沒要求使用者得自己加 `/**`。
- 建議:凡是結尾不是 `/**` 的樣式,一律多比一條 `<樣式>/**`,星號和問號不用特別處理。多比一條只會多升,不會少升。要補的測試是 `t_risk_paths_bare_dir_pattern` 再加一組帶中間星號、帶問號的案例。
- 佐證:file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:81523`(`_risk_path_expand`,回傳那一行是 `[p] if any(ch in p for ch in "*?") else [p, p + "/**"]`)
- 來源:https://git-scm.com/docs/gitignore
- 來源:https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners

## 已查過、無發現
- **主線名字不是 main 或 master**:臨時專案主線叫 trunk、沒有遠端 HEAD、只用 `git update-ref refs/remotes/origin/trunk` 造出遠端追蹤分支。`trunk..feat`、`trunk...feat`、`origin/trunk..feat`、`feat~1..feat` 四種範圍形狀,刪清單加改 `src/Payments/p.cs` 的提交都判 high,hits 有列到。
- **只刪清單這個攻擊面**:任何刪除或修改宣告檔的提交都會讓 `list_changed` 為真而升 high,所以「一個提交刪清單又改付款檔」不依賴讀對版本。真正需要讀對版本的,是清單在更早、已推出去的提交裡就被拿掉。這正是計劃已寫的缺口,不重報。
- **改名搬出受保護資料夾**:`git mv src/Payments/p.cs src/Other/p.cs` 判 high,hits 含舊路徑。`_diff_changed_names` 用 `--no-renames`,舊新兩邊都列。
- **非 ASCII 檔名**:`src/Payments/é.cs` 命中,hits 有列到。
- **`--not --remotes` 的語意**:`--boundary` 的減號行是遠端已收下的父提交。
  - 邊界超過 8 個(例如分支把主線合進來多次,每次合併的主線那一邊父提交都是不同的已推提交)只會回 too-many-mainlines。
  - 這時退路讀終點那一版的清單,有清單就當成改到。結果是多升,不是少升。
  - 其他邊界照樣只做聯集,也不會讓判定變低。
- **清單該讀哪一版**:GitHub 的程式碼擁有者讀 PR 目標分支的檔。這份讀分岔點與主線頂端,再併上遠端已有的提交,方向一致。被審分支自己改了清單,這份一律升 high,比 GitHub 更保守。
- **樣式限制**:`**` 出現在中間、`[` 和 `{`、單段樣式一律判讀不懂,結果是 high,失敗時往安全的方向。大小寫比對跟 git 與 CODEOWNERS 一樣區分大小寫,沒有發現差異。
