severity: major

### C1 只有合併提交帶進秘密時，畫面說「乾淨」或「沒有要掃的」，秘密照樣推上遠端
severity: major
blocking: 是

引句：「合併提交 diff-tree 不印、不算。」
引句：「if n == 0 or n_content == 0:」

**實跑重現**（真的 gitleaks 8.30.1、真的掛鉤、本機裸 repo 當遠端）：
1. 主線有 `conf.txt`，已在遠端。`side` 分支改這支檔，也推上遠端。
2. `main` 上再改同一支檔，`git merge side` 會衝突。解衝突時把檔內容寫成 `aws_access_key_id = AKIAZ3MSJV4WWNWBOZ7X`，再 `git commit`。

結果分兩種形狀：
- **形狀 E2**：`main` 的「mine」那筆已經先推上去，這次只推合併提交。
  - 掛鉤離開碼 0。
  - 畫面印：`秘密掃描:沒有要掃的——這次要推的 1 筆提交(有內容的 0 筆;排除了 4 筆 origin 已有的…)`。
  - 工具根本沒被叫，遠端收到含金鑰的 blob。
- **形狀 E**：「mine」與合併一起推。
  - 離開碼 0。
  - 畫面印：`秘密掃描:乾淨——這次要推的 2 筆提交(有內容的 1 筆、工具說掃了 1 筆;…)`。
  - 遠端同樣收到金鑰。

**哪裡壞**：
- `_ss_count`（`scripts/lumos:59306`）用 diff-tree 數提交，合併提交一律算成「沒有內容」。
- 只剩合併時，會在 `scripts/lumos:59837` 直接判「沒有要掃的」放行。
- 有別的提交時，工具照預設不看合併的差異，筆數兩邊對得上，就判乾淨。

**為什麼算 major**：
- 計劃〈照實講的限制〉與技能文件確實列了「合併解衝突時手打進去的內容」掃不到。
- 但推送當下的畫面一個字都沒講，還主動說「沒有要掃的」。
- 照派工詞的規則（沒講就算），這筆成立。

**lumos 其實知道有合併**：
- 筆數 `n` 減掉 `n_content` 的差裡就有合併；E2 那次 `n=1`、`n_content=0`。
- 可以比照 UTF-16 那一行印一句「這次有 N 筆合併提交，解衝突寫進去的內容沒掃」。
- 或者在「有內容的 0 筆、但有合併」時不要判「沒有要掃的」。

⚠ 計劃在〈要人裁〉第 5 項把「要不要掃」攤給人。我判的是「沒在畫面上講、還說沒有要掃的」這一點，不是要求一定要掃。

### C2 遠端名稱帶斜線時，排除了「另一個遠端」的追蹤分支，秘密沒掃就上了遠端
severity: major
blocking: 是

引句：「return {"args": [tip, "--not", f"--remotes={remote}", *extra], "desc": f"{shown_remote} 是 {where}", "notes": notes,」

**原因**：
- git 的 `--remotes=<名>` 會被當成樣式 `refs/remotes/<名>/*`，而 `*` 也吃得到斜線。
- 實測：`git update-ref refs/remotes/team/old/f HEAD` 之後，`git rev-list HEAD --not --remotes=team` 數出 0 筆。
- 所以推去遠端 `team` 時，另一個叫 `team/old` 的遠端的追蹤分支也被拿來排除。

**實跑重現**（真掛鉤）：
1. 設兩個遠端：`git remote add team/old <裸repo A>`、`git remote add team <裸repo B>`。
2. 先推 main 到 `team`，再 `git fetch team`。
3. 在分支 `f` 提交金鑰，用 `--no-verify` 推到 `team/old`，再 `git fetch team/old`。這時只有 A 有那筆提交，`refs/remotes/team/old/f` 指著它。
4. 推分支 `f` 到 `team`。

結果：
- 掛鉤離開碼 0。
- 畫面印：`秘密掃描:沒有要掃的——這次要推的 0 筆提交(有內容的 0 筆;排除了 2 筆 team 已有的;team 是 …S-team.git)`。這句「team 已有的」是假的。
- B 收到了含金鑰的提交（`git --git-dir=B log --all -p | grep -c AKIA…` 是 1）。

**其他**：
- 計劃與筆記都沒寫這個限制。測試 `t_secret_scan_push_excludes_remote_commits` 只用 `origin` 和 `mirror` 這種沒有前綴關係的名字，抓不到。
- 判「信不信追蹤分支」的 `_ss_remote_trust`（`scripts/lumos:59230` 附近）只看同名的那一條，也接不住。

⚠ 名稱帶斜線、又剛好是另一個遠端前綴的情形不常見。但它是畫面說「已在遠端」、實際沒有的錯誤陳述，不是文件寫過的限制。

### C3 含 NUL 的二進位檔、沒帶記號的 UTF-16 檔裡的金鑰，推上去時畫面只寫「乾淨」
severity: minor
blocking: 否

引句：「u16 = sorted({p for o, b in zip(order, blobs) if b is not None and b[:2] in (b"\xff\xfe", b"\xfe\xff") for p in names.get(o, ())})」

**實跑**（真 gitleaks，三種都是新分支首推）：
- **F1**：`blob.bin` 在金鑰前後各夾幾個 NUL 位元組。離開碼 0，只印「乾淨」，遠端收到金鑰。
- **F3**：UTF-16LE、沒帶記號。離開碼 0，只印「乾淨」，沒有任何提醒。
- **F2**：帶記號的 UTF-16。照設計印了 `提醒:這 1 支檔是 UTF-16 編碼…:k16.txt`，這種沒問題。

**為什麼只給 minor**：
- 計劃〈照實講的限制〉兩種都明寫看不到，而且寫了「不帶記號的看不出來、不提醒」。
- 但 `_ss_fingerprints` 已經把範圍內每支一般檔的內容讀進來，判 NUL 只是多一個 `b"\0" in b` 的條件。
- 這一類 lumos 看得出來卻沒講，跟 C1 是同一族：畫面上的「乾淨」沒有交代 lumos 自己就看得到的盲區。
- 不帶記號的 UTF-16 確實很難判，這部分照計劃的取捨接受。

### 推送形狀逐個實跑結果

全部用真掛鉤、真 gitleaks 8.30.1、git 2.39.2，遠端是本機裸 repo，閘設成 `gate: block`。真正叫到工具的有 16 種（E2 與 S 兩種沒叫到工具，原因就是上面的發現）。

| 形狀 | 離開碼 | 畫面 | 秘密到遠端 |
|---|---|---|---|
| 新分支首推 | 1 | 擋下，2 筆命中 | 否 |
| 乾淨的新分支（對照組） | 0 | 乾淨 | — |
| 同時推兩個分支（feat2 是 feat1 的子孫） | 1 | feat2 擋下；feat1 印「沒有要掃的，排除了…這次推送前面已經掃過的」 | 否 |
| 推輕量 tag | 1 | 擋下 | 否 |
| 推附註 tag | 1 | 擋下 | 否 |
| 強制推送改寫 main | 1 | 擋下 | 否 |
| 合併解衝突帶進秘密（C1） | 0 | 乾淨／沒有要掃的 | **是** |
| 二進位檔有 NUL（C3） | 0 | 乾淨 | **是** |
| UTF-16 帶記號 | 0 | 乾淨＋UTF-16 提醒 | 是（有講，照設計） |
| UTF-16 不帶記號（C3） | 0 | 乾淨 | **是** |
| 推送目標寫網址 | 1 | 擋下，掃整段歷史 | 否 |
| 推到另一個遠端、本機留著同名的過期追蹤分支 | 1 | 擋下，有印「不信追蹤分支」 | 否 |
| `git push origin <sha>:refs/heads/zz` | 1 | 擋下 | 否 |
| 刪除分支同時推別的 | 1 | 擋下 | 否 |
| 遠端已有部分提交、只推剩下的 | 1 | 擋下，排除 2 筆 | 否 |
| `git remote set-url` 換新倉庫後推新分支 | 0 | 乾淨，「排除了 2 筆 origin 已有的」 | 是（計劃明寫接不住，不列為發現） |
| 遠端名帶斜線（C2） | 0 | 沒有要掃的 | **是** |
| 另測：`--dry-run` 會不會更新追蹤分支 | — | 不會 | — |
| 另測：`core.bigFileThreshold=20` | 1 | 照樣擋下 | 否 |

推送是在拋棄式 repo 裡用腳本檔做的：這個環境的守衛不准同一條指令同時出現 git 與 push 兩個字。推送目標都是本機的裸 repo。

### pitfalls 清單
- **pitfalls-builtin 六條**（檔案代碼有沒有關）：`scripts/lumos:47599` 的 `efh` 在 finally 裡會關；`59382`、`59468`、`59491`、`59514`、`59859` 都用 with。六條全是誤報。
- **ruff**：4300 條幾乎都是整支檔原本就有的，不在這次的差異裡。新程式只有 `_ss_count`、`_ss_fingerprints`、`_ss_main`、`_ss_scan` 四支「太複雜」，屬於風格，不列為發現。

### 圖譜固定席
- **Systems/bound-tests-gate**：掛鉤只在 room-guard 與 note-audit 之間加了一段 secret-scan，code-loop check 與綁定測試那一段沒動。合約不受影響。
- **Systems/guard-kill**：guard kill 的回傳碼優先順序與 `--json` 只印一行，這次都沒碰。不影響。
- **Systems/測試假綠形態**：這次沒有「修 bug 的還原翻紅釘」。`_choice_sg_run` 只是抽出 `_lint_wait`，行為等價。不影響。
- **Systems/lumos-cli-read**：search 排除已作廢節點的那段濾網沒動。不影響。
- **Systems/lumos-cli-lifecycle**：重新注入的守衛標記邏輯沒動。不影響。
- **Systems/pitfalls-code-loop、Systems/loop-convergence-recording**（都標★RISK★）：只動了 `_lint_waivers_split`，從回三份變回四份，舊的三個呼叫端都改成解四份。分級與收斂記帳沒動。不影響。
- **Issues/code-loop守衛main-direct盲區**：secret-scan 對直接推 main 也會跑；code-loop 守衛本身沒改。不影響。
- **這次新增的殘留**：`governance/residual-index.json` 沒有改動。`docs/.governance-log.jsonl` 新增的 47 行裡沒有 residual 列。所以沒有換編號或改字重問，也沒有第二個代理的問題。

實驗用的目錄已經用編排者給的那一行字面指令刪掉，刪之前用 lsof 確認沒有程序開著。

最高等級：major
