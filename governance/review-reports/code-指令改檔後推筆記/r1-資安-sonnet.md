severity: minor

### F1 有一條資安發現,細節在保密段

severity: minor
blocking: 否
依據: file: `scripts/hooks/claude/_hookevent.py:80`
引句:「_hookevent.record(root, EVENT_NAME, kind, note, __file__)」

有一條資安發現在 `command-notes-hook.py` 的 `_record`,細節在保密段。

### 固定席筆記逐條判

| 節點 | 會不會被破壞 |
|---|---|
| `lumos-cli-lifecycle`(re-inject 保留 sentinel 外內容) | 不影響。這次只動安裝清單和合併器輸出,沒碰 CLAUDE.md 重新注入那段。 |
| `測試假綠形態`(還原翻紅釘要配前置斷言) | 不影響。這是考題寫法的合約;我沒逐支驗新考題,只看了 git 允許清單那支,它有前置斷言,也有「塞壞寫法要紅」的對照。 |
| `bound-tests-gate`(合約綁的測試真跑) | 不影響。diff 沒碰 `code-loop check`。 |
| `lumos-cli-read`(search 預設排除 superseded) | 不影響。沒碰 search。 |
| `guard-kill`(rc 優先序、JSON 純淨) | 不影響。沒碰 guard kill。 |
| `改檔前推播` | `impact-hook.py` 改成先設防護再做任何事,共用檔載不進來就講明沒推成、直接返回,沒看到放寬。 |
| `測試執行器`、`pitfalls-code-loop` 與其餘只列名的節點 | 從資安面看不受影響。`scripts/lumos` 這次只有安裝清單、簽章清單、防護狀態列和派審鏡頭的錯誤回報。 |

### 看過、判為沒問題

- **git 兩層防護**:我造了一個惡意小 repo,設了 `core.fsmonitor`、filter(clean、smudge、process)、textconv、`diff.command`、`core.hooksPath`、`core.pager`、`core.sshCommand`。新掛鉤跑完「指令前、改檔、指令後」整輪並推出筆記,一支惡意程式都沒被執行。對照組是同一 repo 直接跑 `git status`,fsmonitor 與 process filter 有被執行。
  - `GIT_TRACE2` 紀錄裡,掛鉤和它叫起的 `lumos impact` 只開了 `ls-files`、`ls-tree`、`rev-parse`、`cat-file --batch`。
  - 部分複製、子模組沒有實跑,只讀碼。
- **開 git 的順序**:`_harden_git_env()` 在匯入 `_changedfiles`、開任何 git 之前。`_sibling_worktree_root` 不經允許清單直接開 git,但只跑 `rev-parse`,考題的准許表也有登記。
- **別的專案**:指令文字提到的路徑,只在 git 資料夾登記過的工作區裡找,還要是同一個 repo 才看。
- **存檔與鎖**:放在家目錄下的 0700 目錄,用之前先驗擁有者、權限和捷徑。鎖檔、暫存檔、時段檔都帶 `O_NOFOLLOW`,權限 0600。
- **推進對話的內容**:檔名經 `_plain_label` 消掉換行與框線字元,檔名清單和筆記都在框內。框外的句子是工具寫死的字、數字,或 `FindFail` 的固定訊息。
- **讀檔跟捷徑**:待推的檔之後被換成指向 repo 外的捷徑時,`added_text` 會跟過去讀。內容只送進本機的 `lumos impact`,我沒找到回顯到對話的路,不列發現。
- **安裝與 Codex 註冊**:只註冊家目錄裡已存在的掛鉤檔。繞閘問人改成依檔名跳過,沒有多轉出別的條目。沒看到新的下載來源或密鑰。
- **併發類檢核題**:照派工詞屬範圍外,標誤報。表態記錄裡沒有資安相關的宣稱需要反駁。
- **暫存**:我自己那層實驗目錄已刪,沒有留下背景程序。

總結:沒找到可直接利用的洞,只有一條縱深防禦類的小問題,不擋。
