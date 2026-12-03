severity: major

## A1 治理帳「寫端單一路徑」只改 `_gate_event`,版控帳另外四個寫入器仍是文字模式追加
severity: major
blocking: 是

照字面實作之後,版控帳(`docs/.governance-log.jsonl`)會有兩種追加做法並存。其中一種是 `_gate_event` 的位元組模式:整行編碼後一次 `os.write`,核對長度。另一種是其餘四個寫入器的文字模式 `open(path,"a")` 再 `write`。〈範圍〉9 說抽出的共用函式是「寫端的單一路徑」,這句話對版控帳不成立。

既有做法在哪:
- file: `scripts/lumos:1698` 的 `_local_ledger_append` 是位元組模式,docstring 寫「三支寫入器共用」。本機帳的寫入器已經收斂在這一支。
- file: `scripts/lumos:1988` 的 `_append_governance_log`:同一個函式裡本機帳走 `_local_ledger_append`,版控帳走文字模式 `open(path,"a")`。這兩條分支現在是並排的。
- 版控帳其餘文字模式寫入器:`scripts/lumos:63354`(`_drift_ledger_append`)、`scripts/lumos:75610`(`_codeloop_gov_log`)、`scripts/lumos:77344`(`_codeloop_gov_append`)。
- 設計只改 `scripts/lumos:1855` 那一支。改完後 `_gate_event` 自己寫版控帳用一套,`_append_governance_log` 同函式內的版控分支用另一套。
- 這四個也寫同一本帳。code-loop 的寫入器可能跟別的會談的 choice-kill 子程序同時追加,所以「多程序同時追加不交錯」只保到 `_gate_event` 這一條路徑。S19 若只用 `_gate_event` 驗,這個缺口會漏掉。

建議改法:二選一。
- 把抽出的共用函式也套到上述四個版控帳寫入器。開檔旗標各照現行,只統一編碼、單次寫出、核長度。
- 或在〈不做〉明寫「只收斂 `_gate_event`,其餘四個仍文字模式」並給回頭條件,同時把〈範圍〉9 的「單一路徑」改成實際範圍。

引句:「編碼加單次寫出加核長度抽成一支,版控帳與本機帳共用,是寫端的單一路徑、不另開一套」

## A2 暫存清舊另寫一份,沒直接呼叫既有的 `_isolated_worktree_sweep(repo, prefix)`
severity: major
blocking: 是

設計自己寫一段「系統暫存資料夾、同前綴、修改時間超過 `_ISOLATED_WT_STALE_SEC` 就刪」的清理。這段規則在 `_isolated_worktree_sweep` 裡已經有了,而且它本來就收前綴參數。照字面實作會多出第三份殘骸清理(另兩份是 `_isolated_worktree_sweep` 和 `_lint_new_clean_stale`),三份各自維護時限與保留標記的判斷。

既有做法在哪:
- file: `scripts/lumos:28855` 的 `_isolated_worktree_sweep(repo, prefix)` 對 `tempfile.gettempdir()` 底下的 `prefix*` 逐一判斷。資料夾要是目錄、修改時間超過 `_ISOLATED_WT_STALE_SEC`、沒有保留標記才處理。
- 它只在底下有 `wt` 時才做 `worktree remove`,最後 `shutil.rmtree`。`lumos-ckshard-*` 底下沒有 `wt`,所以那段不會跑。
- 唯一多出的動作是命中後的 `git worktree prune`,對 repo 無害。
- 直接呼叫 `_isolated_worktree_sweep(rr, "lumos-ckshard-")` 就等於設計要的行為。
- 既有呼叫端也是靠傳參數指定前綴:file: `scripts/lumos:28818`、`scripts/lumos:24369`。

建議改法:〈範圍〉3 改成「開跑時呼叫 `_isolated_worktree_sweep(<repo>, "lumos-ckshard-")`」,不另寫掃描。

引句:「照 `_isolated_worktree_sweep` 的規則(系統暫存資料夾、同前綴、修改時間超過 `_ISOLATED_WT_STALE_SEC`),資料夾裡沒有工作樹,直接刪」

## A3 現場清單的寫入點放在通用層的 `_kill_run` 與 `_isolated_worktree`,沒說怎麼知道自己在平行模式
severity: major
blocking: 是

〈範圍〉3 ⑤要求在 `_kill_run` 與 `_isolated_worktree` 登記 `_KILL_RUN_LIVE`、`_KILL_WT_LIVE` 的同一處追加 `.live` 檔。這兩支是通用層,不屬於 choice-kill:
- `_isolated_worktree` 還被修正關卡呼叫(file: `scripts/lumos:24369`)。
- `_kill_run` 也被合約測試閘等其他呼叫端使用。

設計沒寫這兩支怎麼知道現在是平行模式、`.live` 在哪。可行的字面做法有兩種:
- 在通用層直接讀 `LUMOS_CHOICE_SHARD` / `LUMOS_CHOICE_SHARD_OUT`。這是通用層直呼 choice-kill 專屬的環境約定。
- 在 `cmd_guard_kill`(file: `scripts/lumos:29172` 那條呼叫)到這兩支之間多穿一層參數。

兩種都背離既有做法。

既有做法在哪:
- file: `scripts/lumos:83215`:`LUMOS_SKIP_CHOICE_MERGE` 在命令層(`cmd_choice_kill`)讀一次,轉成 `merge` 參數往下傳。
- file: `scripts/lumos:28903`:`_kill_run` 用 `started`(`_BtProcs`)、`merge`(物件)這類呼叫端注入的參數,不讓下層讀環境。
- file: `scripts/lumos:28801`:`_isolated_worktree` 用 `on_keep`、`sweep_repo` 參數由呼叫端注入。
- 同一個子程序行為(不印統計、不印存活清單)也會在 `_choice_kill_report` 這類共用函式裡判環境,同一個問題。

建議改法:在 `cmd_choice_kill` 讀環境一次,建一個「現場記錄器」物件。通用層只認這個物件,用模組層級的選用 hook,跟 `_KILL_RUN_LIVE` 一樣,未設時完全無作用;或照 `started` 的方式注入。〈範圍〉3 ⑤寫明注入點與預設 None 時行為不變。

引句:「⑤每開一支測試程序群組(`_kill_run` 登記 `_KILL_RUN_LIVE` 的同一處)、每建一棵樹(`_isolated_worktree` 登記 `_KILL_WT_LIVE` 的同一處)與它們結束時,追加現場清單」

## 對照紀錄(不是發現)
以下項目沿用既有模組邊界與做法,未發現第二種做法或跨層直呼:
- `_BtProcs`:停止中旗標與 `send` 是在既有類別上擴充,而且 `_kill_run(started=...)` 已有跨層使用 `_BtProcs` 的先例(file: `scripts/lumos:28903`)。〈範圍〉4 明寫停止中旗標與 reap 的收尾中旗標分開,不碰 file: `scripts/lumos:76497` 那條 SIGKILL 分支。
- 共用等待函式:從 `_run_bound_tests` 抽出,合約測試閘傳原本的 `_settle_and_reap`(file: `scripts/lumos:76416`)。
- `on_force`:加在 `_situation_rule_signals` 的 `st` 上,跟 `st.on_first`、`st.lock` 同一種做法(file: `scripts/lumos:79050`)。
- `_choice_kill_scan` 的 `quiet`:選加參數,不另開入口。
- 同批 run 合成:放在 `gov --stats` 交給 `_gov_choice_count_run` 之前(file: `scripts/lumos:18525`),不改計數函式本身。
- 截止時間環境變數:`LUMOS_` 前綴,有 `--max-seconds` 備援。不列 finding,理由是它要的是絕對時刻,跟 `--max-seconds` 的相對秒數語意不同。

最嚴重 severity:major;blocking 共 3 條
