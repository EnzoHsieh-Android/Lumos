severity: major

架構對齊審查,被審版本 5458bd4d7a2bf7bde9602aacc46283f8978a6783。只看有沒有偏離既有做法,不找 bug。沒有建臨時目錄,也沒有跑測試。

## 三問

**1. 分層與依賴方向:大致一致,一處有出入(第 3 條)。**
- 開場鉤子匯入 `_hookshared._harden_git_env`,方向跟 `scripts/hooks/claude/check-graph-sync.py:46-47`、`scripts/hooks/claude/stop-lint-hook.py:445` 一樣。沒有鉤子反過來匯入主程式。
- `scripts/test_quality.py` 不匯入主程式,由 `main()` 把環境交進去,接到既有的 `run_capture_command(..., env=)`(`scripts/test_quality.py:68`),方向正確。
- `_lens_git`、`_testmap_git` 由包裝代辦差異用的環境,其他直接開 git 的地方傳 `env=`,沒有看到跨層直呼。

**2. 命名與錯誤處理:多數一致。**
- `_git_entry_env`、`_git_user_env`、`_git_hook_env`、`_git_diff_env` 跟 `_git_foreign_env`(`scripts/lumos:94289`)、`_choice_shard_scrub_env`(`scripts/lumos:115638`)同一路命名。
- 出入在第 2 條(鉤子失敗時的收法)與第 4 條(命名)。

**3. 第二種做法:有一處(第 1 條),另有一處既有工具沒用(第 3 條)。**

## 發現

### 1. 暫存資料夾改用 atexit 清理,專案裡原本沒有這種做法

severity: major

blocking: 是

引句:「atexit.register(lambda: os.getpid() == me and shutil.rmtree(box, ignore_errors=True))   # 分出去的子行程不清上一層的」

依據: repro: `grep -n atexit scripts/lumos; grep -rln atexit scripts --include='*.py' | grep -v lumos_tests`
```
98790:    import atexit
98808:            atexit.register(lambda: os.getpid() == me and shutil.rmtree(box, ignore_errors=True))
(第二個指令沒有任何輸出)
```

`scripts/` 底下非測試的程式,只有這次新增的地方用 atexit。鄰居清暫存有兩套做法:
- 用 `try/finally` 或情境管理器,例如 `_isolated_worktree`(`scripts/lumos:36224` 附近)、`_dotnet_child_tmp` 配 `_dotnet_child_tmp_drop`。
- 會被訊號強制結束的路徑,另外登記到 `_LINT_WT_REG`,例如 `_ss_tmp_register`(`scripts/lumos:74254`)。`scripts/lumos:36446-36447` 的說明寫了原因:`os._exit` 不跑收尾。

新的 `lumos-idx-` 資料夾兩套都沒走,是第三種收法。

⚠ 交編排者:這份複本要在整個行程裡跨多個呼叫點重用,`try/finally` 不好套,atexit 可能是刻意的選擇。若保留,宜在說明裡寫明為什麼不走既有兩套。

### 2. 開場鉤子設防護失敗時,在記事件之前就結束,跟它聲稱照抄的鄰居不同

severity: minor

blocking: 否

引句:「sys.exit(0)                                 # 防護設不上就不跑(跟收工檢查那支一樣,整支靜默結束)」

依據: file: `scripts/hooks/claude/check-graph-sync.py:1015`

鄰居兩支都在 `main()` 裡處理,外面包著 `_hookevent.guard`:
- `check-graph-sync.py` 用 `_SHARED_OK` 旗標,`main()` 回 0,並在 `main()` 裡呼叫 `_harden_git_env()`(第 1019 行)。
- `stop-lint-hook.py` 也在 `main()` 裡呼叫(第 445 行)。

所以鄰居匯入失敗時仍會留下「跑過」的事件。`memory-sweep.py:1097-1101` 把這段放在 `__main__`、排在 guard 之前,失敗時不會留事件。同一段上方的註解正是在講這支以前漏記事件。「跟收工檢查那支一樣」只對一半。

### 3. 查索引路徑直接開 subprocess,沒走既有的 `_lens_git`

severity: minor

blocking: 否

引句:「r = subprocess.run(["git", "-C", str(repo_root), "rev-parse", "--git-path", "index"], capture_output=True, env=base, timeout=20, check=False)」

依據: file: `scripts/lumos:2148`

同類的 `rev-parse --git-path`、`--git-common-dir` 查詢走 `_lens_git(..., binary=True)`(`scripts/lumos:2148`、`_isolated_worktree_common`、秘密掃描查 shallow 檔的那處)。`_lens_git` 的逾時、`OSError`、`ValueError` 收法是現成的。新碼自己寫了一套 `try/except`。`_lens_git` 只在子命令是 `diff` 時回頭叫 `_git_diff_env`,查 `rev-parse` 不會遞迴。要留意 `env=` 在 `_lens_git` 是併在 `os.environ` 上,呼叫端拿掉過的變數要改用 `unset=` 表達。

### 4. `_tq_user_env` 名字像其他 `*_env`,行為卻是改參數物件、不回傳

severity: minor

blocking: 否

引句:「def _tq_user_env(args):」

依據: file: `scripts/lumos:121615`

同一段的 `_git_user_env`、`_git_hook_env` 都回傳一份環境。`_dotnet_env_apply`(`scripts/lumos:36457`)這種就地改的,名字帶 `apply`。`_tq_user_env` 只做 `args.user_env = ...`,讀名字會以為它回傳環境。

### 5. 入口統一設定之後,舊的局部設法與「只有這一份」的說明沒跟著收

severity: minor

blocking: 否

引句:「_GIT_ENTRY_CONFIG = ("core.fsmonitor", "diff.external", "diff.autoRefreshIndex")」

依據: file: `scripts/lumos:55098`

有兩處沒收齊:
- 這份 diff 拿掉了 `_lint_new_cli_worktree` 自己設的 `GIT_OPTIONAL_LOCKS`,理由是入口統一設。`_lint_wt_git`(`scripts/lumos:55098`)仍自帶 `env={"GIT_OPTIONAL_LOCKS": "0"}`,說明也還寫著由它設。同一件事兩種寫法並存。
- `scripts/lumos:54934` 仍寫「不信任 repo 的 git 設定,主程式只有這一份」。現在主程式多了第二份清單 `_GIT_ENTRY_CONFIG`,走環境變數,項目跟 `_GIT_UNTRUSTED_FIXED` 部分重疊。那段註解沒有提到它。

## 固定席節點與 pitfalls

以下只按本席的架構角度、看 diff 本身判斷,沒有逐篇打開節點原文。
- **lumos-cli-lifecycle**:合約是 re-inject 只改 sentinel 之間的內容,diff 沒碰這條路,不影響。這份 diff 推翻了原本「子行程看不到外部比對變數」的行為,測試註解寫推翻紀錄在該節點;筆記不在本包,我沒核對。
- **lumos-cli-read**:search 的過濾邏輯沒動,不影響。
- **guard-kill**:只改測試子程序的環境,沒動回傳碼優先序與 `--json` 輸出,不影響。
- **bound-tests-gate**:跑綁定測試改用使用者原本的環境,擋下判定沒動。
- **測試假綠形態、測試執行器**:新測試分檔的檔頭、`_` 前綴輔助函式、既有載入器的用法跟鄰居分檔一致。
- **pitfalls-code-loop 與其餘只列名的節點**:沒看到分層或做法上的衝突。
- **pitfalls 風險型樣**(`scripts/lumos` 98810 附近開檔):用 `with open(..., "x")`,會關閉,跟既有寫法一致。

不對齊共 5 條,其中 major 1 條。
