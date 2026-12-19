severity: major

## s1 主線不叫 main/master 的專案,新分支首推用一個提交就能拿掉清單並改付款檔,判成 standard
severity: major
blocking: 是 一個提交就繞過;計劃用來頂住「主線改名」缺口的補償(「拿掉清單的那次推送本身是 high」)在首推這條路上不成立。
引句:「起點是空樹時不算(那時每支檔都是新增,算了首推永遠是 high、空清單也升)。」
- 前提:主線叫 `trunk`(或 develop),本機沒有 main/master,也沒有 `refs/remotes/*/HEAD`、`*/main`、`*/master`。例如 `git init` 後 `remote add`,或 CI 淺層取出。這是計劃已接受的缺口(計劃第 246 行)。
- 攻擊步驟(臨時 git 專案):
  1. `trunk` 上有 `.lumos/risk-paths.json` = `{"paths":["src/Payments/**"]}`,另有 `src/Payments/Pay.cs`。
  2. `git checkout -b feat`,同一個提交裡 `git rm .lumos/risk-paths.json` 並修改 `src/Payments/Pay.cs`。
  3. 範圍用空樹(新分支首推的算法):`lumos pitfalls --diff 4b825dc642cb6eb9a060e54bf8d69288fbee4904..HEAD --no-lint --json`
- 實際輸出:`tier= standard rp= {"state": "missing", "why": "no-base", "ref": "HEAD", "hits": [], "hits_total": 0, "list_changed": false}`
- 對照:同一個提交用 `trunk..HEAD` 算是 `tier= high`,`list_changed: true`,`hits` 命中 Pay.cs。
- 為什麼算繞過:
  - 空樹範圍時 `list_changed` 刻意不設。
  - 「一律併主線頂端」在這種專案找不到任何頂端可併,只剩被審分支自己的終點版。那一版的清單已被它自己刪掉。
  - 計劃第 246 行說這類專案「拿掉清單的那次推送本身是 high」,用來補償找不到主線頂端的缺口。首推從空樹算時這個補償不存在,所以比計劃寫的更嚴重:兩次推送其實用一次就夠。
  - 兩步版(先刪清單、再改付款檔,用 `HEAD~1..HEAD`)也實測是 standard。這條已在計劃接受範圍內,不另報。
  - 我沒有實際跑推送前掛鉤,只用 `pitfalls --diff` 驗證;「新分支首推範圍從空樹算」是依計劃第 247 行與 S63 的說法。
  - 建議:空樹範圍時,若終點那一版沒有清單、而本機找不到任何主線頂端,就不要當成「沒宣告」。或在空樹範圍時,只要終點版的檔案裡有東西命中「起點已不存在的清單」就升。S63 目前沒有涵蓋「空樹範圍 + trunk 專案」這一格。
- 佐證:file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:81763`(`why != "no-base"` 才設 `list_changed`);file: `/Users/enzo/harness/lumos-risk-paths/docs/lumos-toolchain-knowledge/Projects/人工指定高風險路徑_計劃.md:246-247`

## 已查過、無發現
以下都實際造臨時 git 專案,用 `pitfalls --diff … --json` 跑過,結果都是 high 或與預期一致。
- **先刪清單的新分支(有 origin/main)**:clone 出的專案,新分支在同一提交刪清單並改付款檔。
  - 範圍用空樹時:tier=high,`why=no-base`,hits 命中。
  - 範圍用 `origin/main..HEAD` 時:tier=high。
  - 刪掉本機 main 後:tier=high,`why=no-mainline`,`ref=origin/main`。
  - 修補的核心(併遠端追蹤主線頂端)成立。
- **清單形狀怪異**:主線清單含非字串項(整數、null、陣列、孤立代理字元)時,分支刪清單並改付款檔都是 high。`list_changed` 為 true,`state=unreadable`,沒有走到「例外且工作目錄沒清單就當沒宣告」的退路。重複鍵 `paths` 取最後一個(空清單),只在清單本身被改時升,符合預期。
- **檔名**:位元組不合法檔名、含換行、含 ESC 控制碼、改名(搬出清單範圍)、新增指到付款資料夾的符號連結。付款檔仍被命中。`hits` 裡控制碼已跳脫成 `\u001b`、`\u000a`,沒有未跳脫的控制碼帶進輸出。
- **Unicode**:NFD 檔名(`e` 加組合重音)對 NFC 樣式,命中。
- **範圍寫法**:`main...feat`、標籤起點 `t1..feat`、單一版本 `main` 都是 high。起點等於終點(`feat..feat`、`HEAD..HEAD`)是 light,合理,因為沒有改動。
- **推送前掛鉤判 high 的寫法**:`grep -q '"tier": *"high"'` 對整份 JSON 找字。`hits` 裡的檔名經 JSON 跳脫,引號變成 `\"`,偽造不出 `"tier": "high"` 這一行;就算偽造得出來也只會多升,不會少升。
- **合併邏輯**:補讀版本是聯集、只會多升。主要版本讀不懂時,讀不懂的補讀版本照升。`touches_other` 的簿記豁免只影響讀不懂與太多檔兩種原因,不影響命中。
- **樣式比對**:`_glob_first_match` 走 `fnmatch`,樣式規則已排除方括號、大括號與中間的 `**`,我沒找到會爆算的樣式。
- **計劃已接受、不再報**:本機主線與遠端追蹤分支全都落後;主線頂端超過 8 個,或補讀時 git 讀不出;兩步版的 trunk 專案;大小寫跟著作業系統;子模組只比得到路徑本身。
- **沒有對讀清單、合併、退路、比對幾支函式再做改壞測試**:作者宣稱的 115 處我沒有重驗。

這次沒附固定席節點,也沒有證據包,所以沒有逐條回答的部分。派工詞要我檢查的鎖檔 `…/8def685d…json.warming` 不存在,我沒有刪任何鎖。臨時目錄 `/tmp/lumos-seat-work/code-人工指定高風險路徑/r3-資安` 已用字面路徑刪除。
