severity: major

**F1**
severity: major
blocking: 是
引句:「⚠ 這段推送動到已經寫好的紀錄({len(found)} 處;只提醒,不擋):」
依據: repro: 臨時 repo 依序做 `ledger enable`、提交一個分段、`git revert HEAD`,跑 `code-loop check --diff origin/main..HEAD`,再套上推送前掛鉤放行時用的過濾式 `grep -E '提醒|受波及合約測試|表態閘|安全證據|新增告警閘'`
```
--- full check (rc=0)
⚠ 這段推送動到已經寫好的紀錄(1 處;只提醒,不擋):
  docs/.ledger/governance/20261223T000000000000Z-aaaaaaaa.jsonl:少了這個分段
  還原提交時一起帶走的,用這條拿回來再提交:
    git checkout 3683b976ce08 -- docs/.ledger/governance/20261223T000000000000Z-aaaaaaaa.jsonl
✅ code-loop check: OK——可以推 …
--- pre-push rc0 filter
⚠ 這段推送動到已經寫好的紀錄(1 處;只提醒,不擋):
  提醒:新增告警閘:…
  受波及合約測試:…
```
- **位置**:`scripts/hooks/pre-push` 第 36 行的 `_cl_ok_forward_re` 和第 754 行的轉印;輸出端是 `scripts/lumos` 的 `_ledger_tamper_report` 與 `_ledger_tamper_lines`。
- **失敗場景**:放行的推送(rc 0)上,使用者只看到「動到 1 處」的標題。哪個分段、少了還是被改、`git checkout` 那條救回指令全部被濾掉。「舊帳又長了 N 行」「舊帳少了 N 行」兩種明細同樣不含關鍵字,也會消失。
- **影響**:驗收條款 S14 要求逐條列出並附指令。手冊也寫著「照 `code-loop check` 印的 `git checkout <起點> -- <分段>` 拿回來再提交」,推送時看不到這條指令。`git revert` 帶走分段正是這個功能要抓的情況。
- **測試缺口**:`t_lsplit_tamper_visible` 只直接跑指令,沒經過掛鉤。
- 本機沒跑整支掛鉤,重現的是第 754 行的同一個過濾式套在真實輸出上。

**F2**
severity: major
blocking: 是
引句:「原始碼裡用舊帳檔名或那兩個常數的地方,只能在列名並寫了理由的函式裡」
依據: repro: 在臨時 clone 把 `governance/eval/cd_fix.py` 和 `governance/autonomous_loop/replay_weekly.py` 改回直接讀舊帳檔,再跑 `python3.14 scripts/test_lumos.py -k t_lsplit_no_direct_open` 與 `python3.14 scripts/test_autonomous_loop.py -k Replay`
```
governance/autonomous_loop/replay_weekly.py | 4 ++--
governance/eval/cd_fix.py                   | 4 ++--
5 passed, 0 failed
Ran 11 tests in 0.082s
OK
```
- **位置**:`scripts/test_lumos.py` 的 `t_lsplit_no_direct_open`。
- **問題**:這支守衛只讀 `GRAPHCTL`,也就是 `scripts/lumos`。S9 寫的是「原始碼」。`Systems/分段帳` 有一條 PITFALL 綁 `[test:t_lsplit_no_direct_open]`,觸發條件明寫「新寫讀帳的指令、統計腳本或圖譜裡的重跑指令」,這兩類測試一個都不看。
- **失敗場景**:任何人把外部腳本改回直接開舊帳,測試照綠,腳本安靜地只讀到啟用前那一半。現在就有一例漏掉:`recount.py` 的預設路徑(見 F3)。

**F3**
severity: major
blocking: 是
引句:「圖譜裡還有效的回頭條件若教人直接 grep 舊帳,改成」
依據: repro: `python3.14 governance/eval/seat-coverage/recount.py`(不帶參數),以及 `Projects/逃逸帳對得起來_計劃` 裡那條重跑指令的讀法
```
$ python3.14 governance/eval/seat-coverage/recount.py
json.decoder.JSONDecodeError: Expecting value: line 1 column 1 (char 0)
$ python3.14 -c "import json;e=[json.loads(l) for l in open('docs/.escape-log.jsonl') if l.strip()];print(len(e))"
json.decoder.JSONDecodeError: Expecting value: line 1 column 1 (char 0)
```
計劃範圍 5 承諾要改的重跑指令,有幾條沒改。啟用後舊帳第一行是說明行,照做的結果分兩種:
- **審查帳、逃逸帳會直接崩**:`代碼審跑滿上限的判斷依據_計劃` 第 12 行、`逃逸帳對得起來_計劃` 第 12 行、`引句錨定整段比對_計劃` 第 32 行的 REVISIT,以及 `recount.py` 不帶參數的預設路徑。
- **治理帳會安靜地少算**(說明行是合法 JSON):
  - `合約測試閘並行執行_計劃` 第 23 行的 REVISIT:2026-12-15,已到期,直接 `open('docs/.governance-log.jsonl')`。
  - `舊行尾追加不算新寫_計劃` 第 37 行的 REVISIT:2026-12-01。
  - `自主審查量尺_計劃` 第 12 行的 `grep -c`。

照做的人會拿啟用前的半本帳去判撤除條件。

**F4**
severity: minor
blocking: 否
引句:「lines += ["  接下來:把這幾個檔提交", "    git add " + " ".join(done)]」
依據: repro: 讓 `_ledger_prepend_mark` 寫 kill 帳時丟 `OSError`,修好後重跑 `ledger enable`
```
(1, ['沒做完:寫不進去(disk full);修好再跑一次(已做的不用重來)'])
--- rerun
    git add docs/.kill-log.jsonl docs/.escape-log.jsonl docs/.ledger/FORMAT
```
第一次已經寫好的 `.gitattributes`、治理舊帳和審查舊帳不在重跑印的清單裡,失敗那次也沒印。照抄提交會漏掉說明行和換行設定,其他簽出上的舊版工具就擋不到。啟用後還沒提交就再跑一次,只印「沒有東西要補」,也不給 `git add`。

**F5**
severity: minor
blocking: 否
引句:「帳壞在哪:上面那句;對照 git 上一版找出壞列(git diff HEAD -- 」
依據: repro: 在還沒追蹤的審查分段寫一行壞資料,跑訊息教的 `git diff HEAD -- docs/.canary-log.jsonl docs/.ledger/canary | wc -l`
```
0
```
壞列最常出現在剛寫、還沒追蹤的分段,`git diff HEAD` 看不到未追蹤檔,照做什麼都找不到。另外幾處用 `git_paths()` 組的 `git diff` 提示同樣如此。

**F6**
severity: minor
blocking: 否
引句:「print(f"這個專案沒有這本帳({name})", file=sys.stderr)」
依據: repro: `mono/sub/docs/.canary-log.jsonl` 有一筆,在 `mono/sub` 裡跑 `lumos ledger cat canary`
```
這個專案沒有這本帳(canary)
rc=0
```
紀錄檔放在子資料夾 `docs/` 的專案不支援啟用,舊帳是完整的。`ledger cat` 卻固定找 git 根的 `docs/`,回空內容和 rc 0。手冊教人用它「看合起來的內容、搜紀錄」,接 grep 會得到「沒有紀錄」。

**證據包逐筆**
- 誤報: E0512dcdfffa6 理由:`os.open` 之後同一行就 `os.close`。
- 誤報: Eb879d621c299 理由:指到的是 docstring。
- 誤報: E31547009a962, E33e6a9e98722 理由:`open` 回傳的把手交給 `_LedgerChain`,它有 `close` 和 `with`;只有接著讀分段丟例外時 `fh` 要等回收,離開碼與資料不受影響。
- 誤報: E60fd1d1222b4, Efeac98c6dede, E1a43da7547e8, Ef1e18ed50222 理由:都在 `with` 區塊內關閉。
- 誤報: Efd5da2dd1c6e 理由:這次改動沒有事件迴圈程式。
- E876b46d7022a:新增的子程序呼叫是 `run_ledger.merged`,有 `timeout=120`;逾時例外沒接,但呼叫端的 shell 都有 `|| true` 或 `|| echo ''`,不另列發現。

**圖譜鏡頭**
派工尾端只有「鏡頭計算超時」,沒有固定席節點,也沒有殘留段,所以沒有逐條可答;我沒有自行補算。我自己看到的圖譜問題是 F2(`Systems/分段帳` 的測試綁定守不到它宣稱的範圍)和 F3。

**閱讀範圍**
- **細讀**:`scripts/lumos` 的帳本區、啟用與竄改比對、相關呼叫端;外部腳本的差異;手冊差異;計劃的範圍、條款、天花板;推送前掛鉤的代碼審段。
- **只掃過**:`scripts/lumos` 其餘 hunk、`scripts/test_lumos.py`(只細看幾支 `t_lsplit_*`)、各篇圖譜筆記的差異、四本舊帳的資料 diff。
- **沒看**:`governance/replay` 的 `verdict.json`。
- **沒跑**:全套測試。臨時目錄已刪。

舊版與新版工具混用的行為,計劃〈天花板〉已承認,不重報。

總結:max severity 是 major(F1、F2、F3)。

模型 ID:claude-sonnet-5-6
