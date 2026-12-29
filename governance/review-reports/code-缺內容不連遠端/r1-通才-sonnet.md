severity: major

### 1. 環境裡有 `GIT_NO_LAZY_FETCH=1` 時偵測整個失效,缺物件照樣回成功,推送判定放行

severity: major

blocking: 是

引句:「"GIT_ALLOW_PROTOCOL": ""}   # 空的=哪種遠端都不准連」

依據: repro: 部分複製的最小專案,分支上改一支 `.py`,刪掉上一版那份內容,promisor 遠端指到不存在的路徑,再跑 `lumos code-loop check --diff main..HEAD --at-sha HEAD --branch feat --repo .`
```
GIT_NO_LAZY_FETCH=unset rc=1
✅ code-loop check: OK——可以推(分支 feat,版本 e8ade1ff,tier=unknown):pitfalls 失敗(fail-open): …
GIT_NO_LAZY_FETCH=1 rc=0
✅ code-loop check: OK——可以推(分支 feat,版本 e8ade1ff,tier=unknown):pitfalls 失敗(fail-open): …
```

同一個場景、設了 `GIT_NO_LAZY_FETCH=1` 時,其他指令(git 2.54 實測)都沒有「缺物件」那段:
- `impact --diff`:rc 0,回「無節點引用這些檔」。
- `test-guard --diff`:rc 0,回「作弊候選 0 條」。
- `choice-points --diff`:rc 0,回「改到的行 0」。

原因:git 有這個變數時根本不嘗試補抓,所以不會開 `git fetch`,也沒有「transport not allowed」事件,`_git_missing_seen()` 永遠是空的。`_git_entry_env` 和 `_harden_git_env` 都沒有處理這個變數。結果違反必守條件①(不准默默當成沒問題)和②的閘要擋(本機推送判定放行,高風險改動的分級也算不出來)。

這個變數是 git 公開的開關,重視安全的人或沙箱環境會設它。測試 `t_git_missing_other_files_network` 自己就用到它。

建議:在 `_GIT_ENTRY_ENV` 和鉤子共用防護把它拿掉(值設 `None`,使用者指令照舊還原)。擋連線仍由 `GIT_ALLOW_PROTOCOL=""` 負責。補一支「使用者已設這個變數」的測試。

### 2. 說明裡印的遠端網址,可能不是 git 實際會連的那一個

severity: major

blocking: 是

引句:「url = _out_clean(re.sub(r"[?#].*", "", re.sub(r"^((?:[^:/]+:+)*//)?.*@", r"\1", r.stdout.strip(), flags=re.S)), 200)」

依據: file: `scripts/lumos:122724`

遮帳密的正規式裡 `.*@` 是貪婪比對,範圍沒有限制在主機前的帳密段。網址或本機路徑的「路徑部分」只要含 `@`,`@` 以前的內容(包括真正的主機)會整段被刪掉,印出來的主機或路徑是另一個。我用無害的佔位網址跑過這條正規式,確認屬實。

必守條件②靠使用者核對這行網址,決定要不要執行會連遠端的補齊指令,所以印錯等於讓核對失效。

建議:只在 authority 段(`//` 之後、第一個 `/` 之前)去掉帳密;scp 寫法只看第一個 `/` 之前。`t_git_missing_report_safe_to_print` 現有案例的 `@` 全在帳密段,要補一題 `@` 出現在路徑裡的,並斷言主機不變。

### 3. 推送判定印「✅ OK——可以推」,離開碼卻是擋下

severity: minor

blocking: 否

引句:「return rc if _EVIDENCE_CMD in EVIDENCE_NEVER_BLOCK else _EVIDENCE_RC」

依據: repro: 同第 1 條的場景,不設 `GIT_NO_LAZY_FETCH`
```
rc=1
✅ code-loop check: OK——可以推(分支 feat,版本 e8ade1ff,tier=unknown):pitfalls 失敗(fail-open): …
```

出口只改離開碼,指令本身已經把「可以推」印出去了。掛鉤在 rc=1 時會把整段連同「逃生路:缺表態、缺審查留痕、測試紅……」印給人看,裡面沒有一條是缺物件的解法;缺物件的說明夾在中間。使用者看到「可以推」卻被擋,容易改走 `--no-verify`。

建議:`code-loop check` 印 OK 之前先問 `_git_missing_seen()`,有缺就不印 OK,改印「沒查成」。

### 固定席與 pitfalls 逐條判定

- **lumos-cli-lifecycle(★INVARIANT★ re-inject 保留 sentinel 外內容)**:不影響,這份 diff 沒碰注入邏輯。`update`、`bootstrap` 的拉取與複製仍走 `_git_hook_env()`,照使用者環境。
- **guard-kill(兩條 ★INVARIANT★)**:
  - 離開碼優先序:缺物件時出口會把 survived 的 1 改成 2,仍不放行,我判為本次設計的預期覆蓋。
  - `--json` 的 stdout 純度:缺物件說明走 stderr,不影響。
- **lumos-cli-read(search 預設排除 superseded)**:不影響,搜尋濾網沒改。
- **審查證據補取**:複本那一步改了環境,派工掛鉤的擋下判斷多認一種開頭,原本的證據擋下路徑照舊。
- **graph-sync-coverage、回合結束寫法檢查**:只多了提醒分支,不擋收工。收工寫法檢查把加固過的環境傳給 `lint-new`,工作樹模式只自動跑 ast-grep,我沒看到實害。
- **pitfalls-code-loop、bound-tests-gate**:受第 1、3 條影響(推送判定可放行,或輸出自相矛盾)。
- **測試執行器**:`_LUMOS_ENTRY_ENV` 已加兩個新變數,不影響。
- **只列名的其餘節點**:沒有逐篇讀,不下判定。
- **pitfalls「併發」(`scripts/lumos:122450`)、「資源」(`scripts/lumos:122691`)**:新增的全域狀態只在單一行程內使用;開檔有 `with`。兩條都不成立。
- **殘留問答**:這份 diff 沒改 `governance/residual-index.json` 和 `docs/.governance-log.jsonl`(看 `diff --stat` 確認),沒有新增殘留可答。

### 實驗紀錄

實驗全在我自己的臨時目錄做,遠端只指到不存在的本機路徑。做完已刪掉 `/tmp/lumos-seat-work/code-缺內容不連遠端/通才-sonnet/r`。我沒有跑測試檔裡的測試,也沒有改被審的 repo。
