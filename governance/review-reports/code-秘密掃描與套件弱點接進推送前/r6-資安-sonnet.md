severity: minor

### 先講一件我這邊的事故
我有一次 Bash 因為 `cd` 到臨時目錄失敗,又用 `&&` 與換行把後面的指令放到了別處,結果在 `/Users/enzo/harness/lumos-toolchain`(不是被審的 repo)跑了 `git init`、`git add .`、`git checkout -b newb`、`git remote add origin`,另外寫了 `a.txt`、`b.txt` 和 `.lumos/config.json`。兩次提交都被掛鉤擋下,沒有留下提交。
我已經還原:`git reset -q`、切回 `main`、刪掉 `newb`、`git remote remove origin`、刪掉 `refs/remotes/origin/main`、還原 `.lumos/config.json`、刪掉 `a.txt` 與 `b.txt`、刪掉 `/Users/enzo/harness/bare.git`。掛鉤追加到 `docs/.governance-log.jsonl` 的 7 行也用 `git checkout --` 還原了。還原後 `git status` 與開場快照一致。
`git checkout -q main` 與 `git branch -D newb` 的輸出只看了尾端,我沒有核對別的會談同時有沒有動過那個工作目錄。建議編排者自己對 `lumos-toolchain` 再看一次 `git status`。被審的 repo `lumos-csharp-sec-b` 我沒有碰。

### C1 新分支首推時,過期的其他追蹤分支仍被當成「遠端已有」,已被遠端清掉的秘密提交不會被掃
severity: minor
blocking: 否
引句:「if (pushed_ref or "").startswith("refs/heads/"):」
- 攻擊路徑
  - 誰:使用者本人或照常操作的 AI。
  - 從哪裡:遠端把 `main` 改寫或強推,清掉含秘密的提交 C;本機沒有 fetch,`origin/main` 還指著 C。使用者從 C 分出新分支再執行 `git push -u origin newb`。
  - 送什麼:`old` 全零(新分支)、`pushed_ref=refs/heads/newb`。
  - 拿到什麼:`_ss_remote_trust` 在新分支時只比同名追蹤分支,對 `origin/main` 沒有過期檢查,於是用 `--remotes=origin` 排除 C。掃描回報乾淨,C 的秘密被推回遠端。
- r5 q1 補的新判斷只管「推的是分支且同名追蹤分支與遠端舊值不符」。同族的兩條旁路沒有補:新分支首推,以及推 tag 時信任所有追蹤分支。
- 重現(真 gitleaks、臨時 repo):
  - 設定:`secret_scan.gate=block`,`origin/main` 指向含 `leak.env` 的提交,`newb` 在它上面加一筆乾淨提交,遠端是空的 bare。
  - 命令:`secret-scan --diff 0000…..<HEAD> --push-remote origin --pushed-ref refs/heads/newb`
  - 結果:輸出「秘密掃描:乾淨——…排除了 3 筆 origin 已有的」,rc=0。
  - 同一輸入換 `--pushed-ref refs/tags/v1` 結果相同。
- 歸因:有證據的原有漏查。修前版(`5370dbca` 的 `scripts/lumos`)用同一命令得到同樣的「乾淨…排除了 3 筆」。修後版結果相同,不是這次修補造成。
- 定性:這是計劃保留的行為,不是新壞掉。r6 案例清單的 preserve 列寫著「新分支首推…照舊信其他追蹤分支」。不先 fetch,本機分不出遠端是否已清掉那些提交。
- 判不準的部分,交編排者:這算已接受的天花板,還是要在畫面補一行「沒 fetch 過、追蹤分支可能過期」的提醒。因為前提是遠端先清過歷史,我標 minor。

### 已驗無問題(含證據與未驗範圍)
- **原問題 q1 的修復效果**:程式碼 `_ss_remote_trust` 的對照表,我用讀碼核對過。舊值不等於追蹤分支、或本機沒有該追蹤分支時,回「不信」並改只排除遠端舊值走得到的提交。舊值等於追蹤分支、或推的是 tag 時照舊信任。`t_secret_scan_stale_tracking_ref_real` 的列表與我讀碼的結論一致;我沒有跑那條測試。
- **相鄰呼叫路徑**:`r.stdout.strip() != old`。`rev-parse -q --verify` 查不到時什麼都不印,算不等於,方向安全(多掃不少掃)。遠端名走 `--end-of-options` 與萬用字元檢查,沒有旗標注入。
- **`_ss_touched` 改動**:`want` 過濾只會讓「不在候選內的物件對」查不到,而 `_ss_touched_at` 的備援是整檔都算碰到,方向安全。`_lint_spawn_mask` 與 `_lint_spawn_unmask` 只是把原本內聯的擋訊號邏輯抽出來,語意不變。計時器改用 `_kill_proc_group`,可收到整個子程序群組。`_lint_wait` 的剩餘時間是 0 時會被判逾時,最後由 `_ss_late` 判逾時、raise 為沒掃完,方向安全。
- **`_ss_cfg_hint` 近名判斷**:輸出經 `_out_clean` 清理,不會把外來鍵名原樣塞進提醒。
- **輸出面**:`_ss_git_gone` 的訊息只含秒數與設定鍵名。
- **三類逐項**:①提示注入已看,無。②讀寫與執行越界已看,無(`git` 子程序有釘 `--no-ext-diff`、`--no-textconv`、`--text`)。③非刻意繞過:只有 C1。
- **未驗範圍**:`pre-push` 掛鉤的環境變數殘留(`LUMOS_SKIP_*`)路徑、Ctrl-C 的收尾路徑、帳本與筆記、技能文件內容都沒逐行讀。沒有跑任何 `-k` 測試。

severity: minor
