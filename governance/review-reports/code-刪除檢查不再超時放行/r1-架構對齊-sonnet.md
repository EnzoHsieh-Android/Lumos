severity: clean

**1. 分層與依賴方向:對齊**
- `_delguard_confidence` 仍在 delguard 同族,位置不變。呼叫端還是 `cmd_delguard_check`(`scripts/lumos:79492`,`conf = _delguard_confidence(tokens, root, gr_rel, timeout=rem)`)。
- 它只用 `_DELGUARD_ALL_EXCLUDE_DIRS` 和標準庫的 `subprocess`、`time`,沒有跨層直呼別層函式。
- 簽名沒變,仍是 `(tokens, repo_root, graph_root, timeout=None)`。
- 逾時照舊拋 `subprocess.TimeoutExpired`,git 失敗照舊拋 `RuntimeError`。兩者都落進 `cmd_delguard_check` 既有的 `except` 降級放行,契約跟舊版一樣。

**2. 命名與錯誤處理:對齊,有一處鄰居本身不一致(見 F1)**
- 剩餘時間的算法是 `t0 = time.monotonic()` 加 `timeout - (monotonic() - t0)`。這跟 `cmd_delguard_check` 的 `max(0.1, deadline - (time.monotonic() - t0))` 同一套相對預算寫法。
- rc>1 拋 `RuntimeError(f"git grep rc=...: {stderr[:200]}")`,措辭和原本、以及 `cmd_delguard_check` 的 `git diff rc=` 一致。
- git 參數沿用 `-c core.quotePath=off`、`--cached`、`-I -w -F` 和 `:(exclude)` pathspec,跟舊版逐字一樣。
- 這個函式沒有日誌,對照組(`_delguard_parse_diff`、`_delguard_vault_scan`)也沒有。

**3. 第二種做法:未見 major**
- 同檔 `scripts/lumos:93254` 已有同形狀的寫法:`git grep -w -F -q` 加多個 `-e`。「先整批 `-q`」沒有引入新的 grep 招式。
- 測試用 `check(名稱, 條件, 訊息)`、`_load_lumos_inproc()`(`scripts/test_lumos.py:292`,全檔 1424 處、`_load_lumos_module` 才 160 處)、`gctl-` 前綴的 `tempfile.mkdtemp` 加 `shutil.rmtree`。這些都跟 `t_delguard_logs_ok_too`、`t_delguard_excludes_prose_dirs` 相同。
- 筆記摘要的 `WHY:` 行帶 `[出處:] [因:] [不選:] [代價:] [test:]`,欄位齊全,跟同篇 `WHY:` 行一樣。
- Issue 筆記的 `REVISIT:YYYY-MM-DD ...` 獨立成行,符合專案規則。

## F1 ⚠ 剩餘時間自己算,沒用既有的 `_git_timeout`(交編排者,不硬判)
引句:「left = None if timeout is None else timeout - (time.monotonic() - t0)」

- 專案已有共用的「共用截止時間跑 git」輔助函式:`_git_timeout(deadline, cap)`(`scripts/lumos:85651`)、`_lens_git_dl`(`scripts/lumos:85659`)、`_secev_git_left`(`scripts/lumos:10895`)。
- 這份 diff 沒用它們,在內層 `_any_alive` 裡手寫了一份。
- 判不準的理由有兩個:
  - 同族鄰居 `cmd_delguard_check` 本來就手寫 `deadline - (monotonic() - t0)`,而且 delguard 傳進來的是相對秒數,不是絕對 deadline。新碼是對齊同族寫法。
  - `_lens_git_dl` 逾時回 `None`,delguard 需要的是 `TimeoutExpired` 和 `RuntimeError` 兩種例外,語意不同,不能直接套。
- 所以不是新發明的第二套,只是專案裡 delguard 族和 secev/lens 族各有一套。
- 要不要統一,由編排者裁。

不對齊共 0 條,其中 major 0 條

(⚠ 1 條不計入。)

臨時目錄我沒建,所以不需要清;你給的那行 `rm -rf` 我也沒跑。
