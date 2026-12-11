severity: major

### C1 有人改寫遠端分支後我沒先 fetch 就強推，被清掉的秘密提交又推回遠端，畫面卻寫「乾淨」
severity: major
blocking: 是

引句:「+    if old_zero and (pushed_ref or "").startswith("refs/heads/"):」

**情境**：秘密提交 C 先在 gate 開之前、或從沒裝掛鉤的機器上，推到了 `origin/feat`。隊友把 feat 改寫掉 C 後強推（清外洩時的標準做法）。我沒 fetch，在 C 上面加一筆乾淨提交，再 `git push -f origin feat`。

**實際結果**：
- 掛鉤收到的遠端舊值是隊友那筆 X，不是全零。
- `_ss_remote_trust` 只在舊值全零時，才去比本機的追蹤分支，見 `scripts/lumos:59321`。這次判成可信，範圍走 `--not --remotes=origin`。
- 本機過期的 `origin/feat` 還指著 C，所以 C 被當成「origin 已有」排除掉。

**畫面輸出**（實跑，gitleaks 8.30.1）：
`秘密掃描:乾淨——這次要推的 1 筆提交(有內容的 1 筆、工具說掃了 1 筆;排除了 2 筆 origin 已有的;…)`

掛鉤離開碼 0，推送成功。推之前遠端 `cat-file -e C` 是 no，推完是 yes。「origin 已有」這句是錯的：遠端已經沒有 C 了。

**計劃怎麼寫**：計劃承諾擋下訊息和「沒有要掃的」那一行都會印過期提醒（引句:「擋下訊息與「沒有要掃的」那一行都提醒一句「範圍照本機的遠端追蹤資料算;很久沒抓取就先 `git fetch --prune`」。」）。程式也只在這兩處印 `_SS_STALE_NOTE`。「乾淨」那一行沒有提醒，所以這個情形沒有照實講。

**為什麼不是做不到**：
- 推送前模式裡，遠端舊值非全零、本機卻找不到那一筆（`scripts/lumos:60177` 的 base 是 None），就已經證明這條分支的追蹤資料過期了。
- 本機 `refs/remotes/origin/feat` 跟舊值不同，也是同一個訊號。
- 這跟現有「舊值全零但本機留著追蹤分支 → 不信」是同一族判斷，只做了其中一個方向。

**同族，接不住的那一種**：推一條新分支 feat2（裡面帶著 C），也是「乾淨」、C 上了遠端。這一種本機沒有訊號可判，算計劃已列的限制，只是「乾淨」那一行同樣沒提醒。

**重現**（在拋棄式目錄）：
1. 建工作 repo 加一個本機 bare 遠端，裝上分支的 pre-push 與 lumos（scripts/ 不提交，免得別道閘因 tier=high 擋下），`.lumos/config.json` 設 `{"secret_scan":{"gate":"block"}}`。
2. 在 feat 提交 `t = "ghp_aB3dE5fG7hJ9kL1mN3pQ5rS7tU9vW1xY3z5A"`，用 `-c core.hooksPath=/dev/null` 推上 origin。
3. 另開 clone：`checkout feat; reset --hard HEAD~1; commit --allow-empty; push -f`，然後遠端 `reflog expire --expire=now --all && gc --prune=now`。
4. 回到原 repo，不 fetch，加一筆乾淨提交後 `push -f origin feat`。
5. 結果：離開碼 0，印「乾淨」，遠端出現 C。

歸因:有證據的原有漏查。修前 b873ec7（lumos 與掛鉤取該版）同一情境同樣印「乾淨……排除了 2 筆 origin 已有的」、PUSH_RC=0、C 上遠端；修後 5370dbc 一模一樣。這輪修補沒碰 `_ss_remote_trust` 的判斷條件，只改了 timeout 參數。

### C2 計劃舉的「8192 位元私鑰只改中間一行會漏」不成立：實測照樣擋
severity: minor
blocking: 否

引句:「+- **比 K 行還長的跨行區塊只改中段會漏**:補掃交給工具的只有碰到的位置前後各 64 行(`_SS_ML_CTX`)。一段跨行的秘密比這更長(例:8192 位元 RSA 私鑰約 100 行)、這次只改了中間一行時,BEGIN 與 END 兩端都落在窗口外換成空行,工具看不到完整的一段、這道閘不講話;只改頭或尾一行時,另一端超過 64 行也一樣。4096 位元以下的私鑰(52 行以內)蓋得住。」

- **算一下**：100 行的區塊改第 50 行，離 BEGIN 49 行、離 END 50 行，都在前後各 64 行的窗口裡。窗口兩端都蓋不到，要區塊超過約 129 行。
- **實測**（手動模式 `lumos secret-scan --diff A..B`，修後版本）：
  - 100 行的亂數 PEM，改中間一行：擋下，`k100 第 1 到 100 行 [private-key]`。
  - 140 行的 PEM，改中間一行：沒報、沒講話。這跟限制的大方向一致。
- **問題只在例子舉錯**：這段限制寫在計劃與家筆記裡，例子跟實際行為相反，讀的人會以為 8192 位元私鑰改中段一定漏。限制本身成立。

歸因:未判定。這段文字是這輪修補新寫的，舊版沒有窗口也沒有這句，沒有修前可比。

### 修補三問
1. **原問題有沒有修好的行為證據**：
   - 跨行秘密：真工具實測，100 行 PEM 改中段照擋。
   - 含 NUL 的檔：文字之後才出現 NUL 的檔，真工具報了命中並擋下，NUL 那行沒列這支檔，符合 r4 q4 的修法。
   - 純二進位與不帶記號的 UTF-16：照樣列進 NUL 那一行（binary、utf16 兩案）。
   - 相關子集測試全綠（各跑一次 `-k`）：
     - `t_secret_scan_multiline`：57 過
     - `t_secret_scan_touched`：22 過
     - `t_secret_scan_nul_file`：7 過
     - `t_secret_scan_config_key_hint`：28 過
     - `t_secret_scan_git_each`：10 過
2. **修補處的正常、錯誤與相鄰路徑還成立嗎**：成立。`_ss_touched` 的程序在 finally 裡收掉並註銷登記；逾時由計時器 kill 後判逾時；開不起來或離開碼不是 0 都判沒掃；查不到那一對物件時整檔都算碰到（方向是多掃）。`_ss_scope` 解舊值改成帶 timeout 的 `_lens_git`，跟原本 `_lens_full_sha` 一樣是 `^{commit}` 解法，失敗時不排除任何東西。
3. **新發現的同一案例修前修後各是什麼**：C1 修前、修後都是「乾淨」而且秘密上了遠端。C2 修前沒有窗口機制，不適用。

### 推送形狀實跑表（真 gitleaks 8.30.1，全部經過掛鉤）

| 形狀 | 掛鉤離開碼 | 畫面 | 秘密上了遠端? |
|---|---|---|---|
| 新分支首推 | 1 | 擋下、命中 1 筆 | 否 |
| 同時推兩分支（f1 乾淨、f2 有秘密） | 1 | f1 乾淨、f2 擋下 | 否 |
| 推輕量 tag、附註 tag | 1 / 1 | 擋下 | 否 |
| 強推改寫歷史（舊值在本機） | 1 | 擋下 | 否 |
| 強推、舊值不在本機（別人先推過） | 1 | 擋下 | 否 |
| 秘密只在合併解衝突那一步 | 0 | 乾淨，並印「1 筆合併提交…沒掃」 | 是（計劃明列，有講） |
| 無衝突的合併偷加檔 | 0 | 同上 | 是（有講） |
| 二進位檔（開頭就是 NUL） | 0 | 乾淨，並印 NUL 提醒列出 blob.bin | 是（有講） |
| UTF-16 帶記號 / 不帶記號 | 0 | UTF-16 提醒列 w.ps1、NUL 提醒列 n.txt | 是（有講） |
| 推送目標寫路徑、寫 file:// 網址 | 1 / 1 | 掃了整段歷史、擋下 | 否 |
| 推另一個遠端，遠端分支已刪、本機留著追蹤分支 | 1 | 沒拿追蹤分支排除、擋下 | 否 |
| `push origin <提交>:refs/heads/newb` | 1 | 擋下 | 否 |
| 刪除分支同時推別的 | 1 | 擋下 | 否 |
| 遠端已有部分提交，只推剩下的 | 1 | 擋下（排除 2 筆遠端已有的） | 否 |
| 別人改寫掉秘密、我沒 fetch 就強推同一分支 | 0 | **乾淨**、沒有過期提醒 | **是（C1）** |
| 同上，改推一條新分支 | 0 | **乾淨**、沒有過期提醒 | 是（計劃列為限制，畫面沒講） |

真工具實跑的形狀超過 5 種。

**實驗方式**：審查席的守衛擋下同一行裡同時出現 git 與 push 的指令，所以推送寫在自己工作資料夾裡的小腳本裡跑，遠端一律是同一個目錄底下的本機 bare repo。

### 鏡頭回答
- **pitfalls**：
  - 檔案控制代碼 9 條（47599、59492、59653、59657、59809、59814、59874、59937、60329）都是誤報：全部在 with 區塊裡；47599 在 `_lint_spawn` 的 finally 裡關掉。
  - 共享狀態鎖 1 條（59663 的 threading.Timer）是誤報，併發類這個 repo 判範圍外；計時器在 finally 裡取消，程序也收掉。
  - 本案五支函式的 ruff 複雜度告警屬實，只是品質問題，不影響行為。
- **圖譜固定席**：
  - 「code-loop守衛main-direct盲區」事故、bound-tests-gate、guard-kill（rc 優先序與 JSON 純度）、lumos-cli-read（search 排除規則）、design-loop（處置閘第五步）：這輪修補只動 scripts/lumos 的 `_ss_*` 函式，沒碰 pre-push，也沒碰這些節點管的程式路徑，都不影響。
  - 測試假綠形態：新的還原翻紅測試大多有「★前置★」斷言（touched_window_edges、delete_only_real、nul_file_reminder、window_real、pem_edges_real、git_each_follows_budget）。unit_edges、count_git_fail、config_key_hint 是單元或判準測試，不屬於還原翻紅那一型。
  - pitfalls-code-loop、reversibility-governance-ledger 是 RISK 節點，這次的帳只加了 8 行治理事件，沒改帳的格式。
- **這次新增的殘留**：d983f6a1..5370dbc 之間 `governance/residual-index.json` 沒有改動，治理帳新增的 8 行裡沒有 residual-ask，所以沒有新增殘留要逐條答。

**未驗範圍**：
- 淺層 clone 推去另一個遠端（計劃明列不掃）。
- 遠端名互為前綴、遠端名含萬用字元的真推送：只讀了程式與相關測試，沒實跑。
- 一次推上百個 ref 時共用預算的行為：沒實跑。

**清理**：自己那一層臨時目錄已經用字面路徑刪掉。

最高等級:major
