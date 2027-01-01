severity: major

### F1 遠端換過預設分支後,本機讀到舊分支的設定,拿掉平台宣告不再被擋
severity: major
blocking: 是
file: `scripts/lumos:100164`
引句:「r = _lens_git_dl(repo_root, "symbolic-ref", "-q", head + "HEAD", deadline=deadline) if remote else None」
依據: repro: `python3.14 probe.py <work> <修前 lumos> <修後 lumos>`,情境與輸出如下
```
情境:遠端預設分支是 develop 時 clone;之後在 main 加上 C# 平台宣告,遠端預設改成 main,develop 保留(沒有宣告)。
      work 做過 git fetch,切到 main 再開 feat,feat 上拿掉宣告並改一支 .cs。base = main。
probe:base → _choice_trusted_ref → _choice_declared_at(可信版本)

origin/HEAD=refs/remotes/origin/develop        (fetch 之後仍是舊值,git 2.54.0)
修前 主線= main@{upstream} 可信版本宣告= ['csharp'] 本分支宣告= []
修後 主線= develop@{upstream} 可信版本宣告= [] 本分支宣告= []
```
- **歸因**:這次修補造成。
- **攻擊路徑**:
  - 誰:照常操作的使用者或 AI。
  - 從哪:遠端在網站上切換預設分支、舊分支保留之後,本機照常 fetch、開分支、推送。
  - 送什麼:一個拿掉 `.lumos/config.json` 平台宣告、同時改判斷式的提交。
  - 拿到什麼:`declared()` 裡 `gone` 是空的,走「不用查」,「宣告被拿掉」那道守衛沒有觸發。
- **為什麼會讀錯**:`refs/remotes/origin/HEAD` 是 clone 當時記下的值,`git fetch` 只在它不存在時補上,不會更新。修後它排在 `main@{upstream}` 前面,舊分支就成了「可信版本」。跑 `git remote set-head origin --auto` 之後才會改指 main(同一個臨時專案實跑過)。
- **波及**:同一支 `_lens_trusted_ref` 也供 `choice.skip_dirs`、證據包開關、審查角色、目標架構、`source_sets` 讀設定。舊分支上較寬鬆的值會生效(這幾項是讀碼推得,沒逐一實跑)。敏感路徑另外聯集各主線頂端,不會因此放鬆。
- **雲端擋不擋得住**:新取出的 runner 會照 GitHub 給的預設分支補 `origin/HEAD`,所以接了補查那一步的專案雲端仍會擋。沒接的既有專案沒有第二道。
- **測試與計劃**:`t_choice_ci_default_branch` 每次都重新 clone,考不到過期的 `origin/HEAD`。計劃〈代碼審第二輪〉只提到「本機沒記預設分支」,沒提「記的是舊的」。
- **沒跑到的**:整道推送檢查沒有端到端跑。本席護欄擋下含 git 與推送字樣的指令,我改成直接呼叫判定函式。「走不用查」是照 `declared()` 的程式碼讀出來的。

### F2 本機預設分支的上游被設成功能分支時,讀到功能分支自己的設定
severity: minor
blocking: 否
file: `scripts/lumos:100166`
引句:「for cand in (full[len(head):] + "@{upstream}", full) if full.startswith(head) else ():」
依據: repro: `git branch --set-upstream-to=origin/feat main` 後跑 `python3.14 probe2.py <work> <修前> <修後>`(base = feat)
```
修前 主線= main@{upstream} 可信版本宣告= [] 本分支宣告= []
修後 主線= main@{upstream} 可信版本宣告= [] 本分支宣告= []
```
- **歸因**:原有漏查,與這次修補無關,修前修後行為相同。
- **輸入與結果**:`origin/main` 有 C# 宣告,但可信版本讀到的是空的,因為拿來當主線的是 `origin/feat`。
- **攻擊路徑**:
  - 誰:照常操作的 AI。
  - 從哪:在本機 main 上提交後,用 `-u` 推到另一個分支名,main 的上游就被改掉。
  - 送什麼:先單獨推一個只改設定的提交,再推改程式的提交。
  - 拿到什麼:第二次的可信版本是功能分支自己的。
- **為什麼只標 minor**:兩次推送的完整流程是讀碼推得(推論),整道未能重現,所以降一級。雲端取出的版本庫沒有這個上游設定,不受影響。

### 上一輪重大問題(甲組:主線讀到落後的那一條)
原本那個情境**已修好**。臨時專案是遠端預設 `master`、有宣告,另有落後的 `main`、沒宣告,本機有追蹤 `origin/main` 的 `main`,跑同一支 probe(base = master):
```
修前 可信版本宣告= []          修後 可信版本宣告= ['csharp']
修前 跨行觸發清單= set()       修後 跨行觸發清單= {'pull_request'}
```
第二行是上一輪的小問題「中括號跨行讀不到」,也修好了。

修補有沒有弄壞別的:有,見 F1。「預設分支是 main 的專案讀到的版本不變」沒有做修前修後對照,判未定。乙組(兩個語言的時限)不是資安面,沒實跑。

### 資安三類
- **① 提示注入**:已看,無。新增輸出裡的事件名只收 `[a-z_]`,檔名與遠端名有跳脫,原因句是固定字串。
- **② 讀寫與執行越界**:已看,無新的可利用點。
  - 遠端名與分支名只以參數陣列傳給 git,前面帶 `refs/remotes/` 或走 `--end-of-options`,不進 shell。
  - 流程檔的事件值走 `env` 而且有加引號。
  - 規則檔只從寫死的公開網址取,網址不能用環境變數蓋掉。
  - `vendored.json` 的 `source` 由分支控制,要利用得刻意偽造,屬範圍外。
  - 沒看到新的密鑰或信箱。
- **③ 非刻意繞過**:F1、F2。補查遇到 `LUMOS_SKIP_CHOICE` 任何非空值都擋,已看無洞。
- **技術棧條款**:R15、R16、R18 已看,除上述外無。併發類檢核題判範圍外(誤報)。

### 固定席與證據包
- **`pitfalls-code-loop`(★RISK★)**:新增的 WHY 說本機與雲端同一支判定「哪一版可信」。F1 是它沒涵蓋的情況,兩邊在 `origin/HEAD` 過期時會讀到不同版本。
- **`lumos-cli-lifecycle`(★INVARIANT★ re-inject)**:不影響,`_vendor_toolchain` 只多傳一個參數給寫指紋清單那支,沒碰重注入。
- **`bound-tests-gate`(★INVARIANT★)**:不影響,`ci.yml` 只是另加一步,`code-loop check` 跑綁定測試的路徑沒改。
- **`guard-kill`、`lumos-cli-read`(★INVARIANT★)**:不影響,diff 沒碰 kill 的離開碼、JSON 輸出與 search 濾網。
- **`專案檢查總表`、`測試執行器`**:前者只多一列條件式的要求,後者只有測試分檔與對應表的改動。兩篇宣稱的行為不受影響。
- **Issue「code-loop 守衛 main-direct 盲區」**:不影響,`new_project.py` 的改動只在雲端步驟清單。
- **其餘只列名的節點**:沒逐篇讀。diff 裡沒看到碰它們主題的行為改動。
- **新增殘留**:沒有新增。diff 對系統筆記只加 WHY、PITFALL 與日期、措辭,沒有殘留索引或問答列。
- **證據包**:0 筆。秘密掃描是部分完成,有 1 支檔太大或讀不到,那支我不能當成掃過。

臨時目錄已用指定的那一行刪掉,repo 沒有改動。

最高等級:major
