severity: minor

### A1 SIGHUP 處理另手寫一套,沒用專案已有的訊號安裝函式
severity: minor
blocking: 否
引句:「old_hup = signal.signal(signal.SIGHUP, on_term)」
file: `scripts/lumos`(`cmd_deploy_verify` 內,`r2-repair-cmd.patch` 第 361–362 行)
1. 輸入:使用者用 `nohup lumos deploy-verify finish …` 跑,進來前 SIGHUP 是「忽略」。
2. 走到:這段無條件 `signal.signal(SIGHUP, on_term)`,把原本的忽略蓋掉。
3. 不對齊:專案已有 `_situation_rule_handlers_install`(`scripts/lumos:85097`)。它同樣裝 SIGTERM、SIGHUP,離開時還原,而且進來前是 SIG_IGN 就不動(docstring 寫明「nohup 開的照留忽略」)。這份修補沿用 r1 自己手寫的 SIGTERM 安裝,只在旁邊加一行 SIGHUP,沒改用共用函式。
- ⚠ 鄰居本身也不一致:`_lint_wt_on_term`(`scripts/lumos:47172`)是另一套手寫。專案沒有單一標準,所以我只判 minor,不判 major,請編排者裁。
重現:未跑,只靠讀程式比對。
歸因:有證據的原有漏查(SIGTERM 的手寫安裝在 r1 就有,修補只是沿用並加一個訊號);修前:`signal.signal(signal.SIGTERM, on_term)` 手寫,沒有 SIGHUP;修後:加了 SIGHUP,同一套寫法。

### A2 名字驗證的正規式在鉤子與主程式各一份,沒有同步守衛
severity: minor
blocking: 否
引句:「_K8S_NAME = re.compile(r"^[a-z0-9](?:[a-z0-9.-]{0,251}[a-z0-9])?$")」
file: `scripts/hooks/claude/deploy-verify-hook.py`(`r2-repair-hook.patch` 第 63 行)對 `scripts/lumos` 的 `_DV_K8S_NAME`(`r2-repair-cmd.patch` 第 20 行)
1. 鉤子的 `_K8S_NAME`、`_CTX_NAME` 與主程式的 `_DV_K8S_NAME`、`_DV_CTX_NAME` 內容相同。
2. 主程式註解寫「鉤子那邊有同樣兩條(鉤子不能匯入主程式)」,所以兩份是刻意的。
3. 不對齊:同一檔裡其他鉤子複本有守衛。`t_deploy_hook_verbatim_copies`(`scripts/test_lumos.py:187672`)盯著逐字一致。這兩條我搜 `0,251`、`0,199` 在 `scripts/test_lumos.py` 都沒有命中,沒有對照測試。兩份漂開時,鉤子擋下訊息的照抄指令可能被主程式拒收,而且沒有任何東西會紅。
重現:未能重現,這是缺守衛,不是目前就錯。
歸因:有證據的修復造成;這兩條正規式是這次修補新增的。修前:沒有這兩條;修後:有兩份、沒有守衛。

### A3 `_kill_group` 的錯誤處理又多一種寫法
severity: minor
blocking: 否
引句:「os.killpg(proc.pid, signal.SIGKILL)」
file: `scripts/hooks/claude/deploy-verify-hook.py`(`r2-repair-hook.patch` 第 362 行,`_Recorder._kill_group`)
1. 不對齊:`stop-lint-hook.py:271` 的 `_killpg` 先判 `hasattr(os, "killpg")`。`memory-sweep.py:936` 的 `_kill_tree` 判 `os.name`。主程式 `scripts/lumos:29968` 的 `_kill_proc_group` 接 `AttributeError`。deploy-verify 這支只接 `OSError`,沒有 killpg 的平台會拋 `AttributeError`。
2. 結構對:各鉤子本來就各留一份本地實作。`stop-lint-hook.py:274` 的註解寫明「收群組是功能類,不另抽共用」,所以自己一份是專案做法,不算第二種做法。
- ⚠ 專案已經有三種寫法,這是第四種。只在 Windows 才會有差,在 macOS 上看不出。
重現:未能重現。
歸因:有證據的修復造成;這個函式是修補新增的,修前是 `subprocess.run(timeout=)`,沒有收群組。

---

### 三問

**1. 分層與依賴方向:對齊。**
- 鉤子改成 `import _hookshared` 後直接用模組。這跟 `stop-lint-hook.py:42` 的寫法一致,也比修前自己湊一個 `_Sh` 物件的做法更貼近鄰居。
- 沒有鉤子去做主程式該做的事。擋下後記帳仍然是請可信的 lumos 子程序做(`--record-stop-block`),跟修前相同。
- 主程式的新增驗證都留在 `_dv_*` 前綴內:`_dv_validate_checklist`、`cmd_deploy_verify`、`_dv_parse_workloads`。沒有繞過共用入口。
- 新的 `step_hpa` 是命令內的巢狀小函式,跟既有的 `step_rollout`、`step_scaler` 同層同型。

**2. 命名與錯誤處理:大致對齊。**
- 逾時預算:`_record_block` 改成 `_inner_budget(default=_DEFAULT_BUDGET)`,跟 `ci-status-hook.py:31`、`lumos-entry-hook.py:23` 同一個用法,把修前自己算預算的那段拿掉了。
- 說明登記:`HELP_WHEN["deploy-verify"]` 加進說明表,parser 用 `"什麼時候用:" + HELP_WHEN[...]`,跟 `lint-new`、`dotnet-sarif` 一樣(`scripts/lumos:95750`、`95797`)。
- 檔頭:新增的 SPDX 兩行跟其他所有鉤子一致(我逐檔查過,全部有)。
- 輸出消毒:用既有的 `_kill_esc(..., hidden=True, wide=True)`。`scripts/lumos:16103` 的註解明說這是鄰居慣例。
- HTTP 讀取上限:`resp.read(_DV_HTTP_MAX + 1)` 再比長度,跟 `scripts/lumos:49251` 的 `_LINT_SARIF_MAX_BYTES + 1`、`80912` 的 `_LENS_SPEC_MAX_BYTES + 1` 是同一個寫法。
- JSON 讀取:`RecursionError` 跟專案其他處一起接(例 `scripts/lumos:1376`)。
- 不對齊的只有 A1(訊號安裝)與 A3(killpg 的例外種類)。

**3. 第二種做法:查過,沒有引入嚴格意義的第二種做法。** 我搜了這些詞,逐一對照:
- `killpg`、`start_new_session`:鉤子各有本地版(`stop-lint-hook.py`、`memory-sweep.py`),主程式有 `_kill_proc_group`。鉤子不能匯入主程式,`_hookshared.py` 也沒有這類函式,所以本地複本是專案做法,只留下 A3 的寫法差異。
- 讀檔尾:主程式有 `_gov_tail_bytes`(`scripts/lumos:4891`),鉤子與 `_hookshared` 都沒有同類函式。鉤子新寫 `_read_text(tail=True)`,屬跨層無法共用,不判不一致。小差異:它的 `split(b"\n", 1)[-1]` 在檔尾整段沒有換行時會留下半行,`_gov_tail_bytes` 會回空。半行 `json.loads` 會失敗被跳過,沒有行為影響。
- 字元消毒:已重用 `_kill_esc`。我搜 `_safe_`、`_sanitize`、`_strip_ctrl`、`_printable` 沒有其他同類,沒有自創。
- 名字驗證正規式:主程式沒有 K8s 名字的既有 regex(`scripts/lumos:20379` 的是別的用途),新增的 `_DV_K8S_NAME` 是新的、不重複。鉤子與主程式雙份的問題見 A2。
- 逾時預算:鉤子 `_record_block` 改回共用 `_inner_budget`。`_Recorder._left()` 保留自己的算式(下限不夾 1 秒,docstring 已說明理由),這是 r1 就有的,這次沒新增。
- HTTP 讀取上限、JSON 讀寫:見第 2 問,都沿用既有寫法。

**修補鏡頭(就本席範圍):**
- 上一輪的不一致改回既有做法:`_shared`、`_record_block` 預算、`HELP_WHEN`、SPDX。我開檔核對過,對照 G8 的修補範圍(`HELP_WHEN`、`_shared`、`_record_block`),三處都已回到鄰居寫法。案例證據:
  - claim:三處已對齊。
  - input:`r2-repair-hook.patch` 與 `r2-repair-cmd.patch` 對應 hunk,加上鄰居 `stop-lint-hook.py:42`、`ci-status-hook.py:31`、`scripts/lumos:95750`。
  - expected:與鄰居寫法一致。
  - case_source:`186c89ca` 工作樹。
  - before:修前 `_shared` 自組 `_Sh`、`_record_block` 自算預算、parser 內嵌說明字串。
  - after:三處都改回共用寫法。
  - comparison:同一函式修前修後可比。
  - attribution:修補造成,是改善。
  - 未驗:我只做靜態比對,沒有跑 `t_deploy_stop_*` 與 `t_every_subcommand_has_when`。
- 新帶進的不一致:A1、A2、A3,全部 minor,都不是結構問題,也沒有跨層直呼。

不對齊共 3 條,其中 major 0 條。

最高等級是 minor:修補把上一輪的分歧改回專案既有做法,只剩訊號安裝、兩份正規式缺同步守衛、killpg 例外種類三處小不一致。
