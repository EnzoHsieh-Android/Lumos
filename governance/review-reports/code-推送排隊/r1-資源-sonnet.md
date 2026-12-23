severity: minor
模型:Claude Sonnet 5.6(claude-sonnet-5-6)

資源鏡頭沒有找到 major 或 blocker,只有兩條 minor。

### F1 開跑提示的「不要少於 45 分鐘」比排隊上限 50 分鐘還短
severity: minor
blocking: 否
引句:「時限給 120 分鐘(7200000 毫秒),不要少於 45 分鐘;機器上有別的推送或整套測試在跑時會先排隊。」
file: `scripts/hooks/pre-push:421`
依據: file: `scripts/push_queue.py:24`
敘述:
1. `WAIT_DEFAULT = 3000`,也就是最多排 50 分鐘,之後還要加上整套檢查的時間。
2. 會談照提示的下限給 45 分鐘(2700000 毫秒),而前面的推送佔鎖超過 45 分鐘時,背景工具會在還在排隊時砍掉推送,整次重來。
3. 同樣的下限也寫在 `skills/lumos-code-loop/finish.md:25` 與 `commands/06-代碼審與推送.md:90`。
4. 提示的主要建議仍是 120 分鐘,所以我判 minor。建議拿掉 45 分鐘這個下限。

### F2 範圍退回空樹時,關鍵字從原本的 0 個暴增到一萬四千個
severity: minor
blocking: 否
引句:「return dict(full, key_files=non_docs, reason=」
file: `scripts/lumos:88060`
依據: repro: `python3.14 <短腳本>` 對 `<空樹>..59e8442ed` 呼叫 `_test_suite_for_range` 與 `_affected_test_keys(dirs=True)`,再跑 `python3.14 scripts/test_lumos.py --suite keys --keys "<上述字串>" --list`
```
4b825dc642cb key_files 1389 argv bytes 115106 code 0
 keys 14208 2.318596839904785 maxrss MB 375.980032
keys string bytes 321884
( ... --suite keys)  109.21s user 1.04s system 86% cpu 2:07.80 total
(對照:5 個關鍵字的同一指令 11.721 total;量測時一分鐘負載約 34–76、10 核心)
```
敘述:
1. 遠端舊值在本機找不到時(例如 force push 前沒 fetch),`pp_block_range_for` 保留「空樹..頂端」這個範圍。
2. 這種範圍一定含守衛檔。`code` 是空的,但 `key_files` 有 1389 支,抽出 14208 個關鍵字,字串 321884 位元組。
3. 功能分支降成 light 時,4 片各自挑一次。單片光挑選就要約 128 秒,比 5 個關鍵字時多約 2 分鐘,而且 4 片同時吃 CPU。
4. 推測:Linux 單一參數上限是 131072 位元組,`--keys` 會直接 `Argument list too long`,keys 那組判紅、推送被擋。**這點未能重現**(本機是 macOS),所以不升級。
5. 我沒有實跑掛鉤走完這條路,只量了抽關鍵字與挑選兩段。
6. 建議對關鍵字個數或總長設上限,超過就當成抽不出來並印明。

### 查過、沒有列為發現的
- **握鎖小程序的回收**:正常結束、被擋、INT/TERM/HUP、掛鉤被強制結束這幾條路都有收掉或自行結束。掛鉤裡沒有不帶參數的 `wait`,所以不會卡在等小程序。
- **鎖被子程序繼承**:掛鉤那邊由獨立小程序握鎖。執行器自己握的 fd 有 `O_CLOEXEC`,只有 `fork` 而不 `exec` 的子程序會繼承;我看到的 `fork` 用法只有幾支測試裡的 `multiprocessing`,沒有逐支確認都有收掉。
- **時間預算**:掛鉤硬上限 3700 秒大於小程序最長的 3600 秒。本次範圍載入 lumos 約 0.27 秒、抽關鍵字約 0.19 秒,啟動多花的時間可忽略。
- **SSH 閒置斷線**:這個 repo 的遠端是 HTTPS,排隊很久不會因此斷線。

### 證據包
誤報: Eaa6c5744c5ec, E1cb66acddfb8, Ec0b18374f82c, Ecec7d97034a1 理由:第 80 行的 fd 拿不到鎖時有關閉、拿到時刻意留著;第 186 行在 `with` 區塊裡;第 191 行的 devnull 隨小程序結束釋放;第 195 行是同步程式裡每 0.5 秒睡一次。
誤報: Efd5da2dd1c6e 理由:沒有 asyncio 事件迴圈。

### 圖譜鏡頭(前 8 篇)
| 筆記 | 判定 |
|---|---|
| code-loop守衛main-direct盲區 | 不影響。code-loop check 的範圍與順序沒動,排隊只加在它前面。 |
| bound-tests-gate ★INVARIANT★ | 不破壞。綁定測試照跑;多出來的 `LUMOS_PUSH_QUEUE_HELD` 只影響排不排隊。 |
| pitfalls-code-loop | 分級沒動,改的是 `affected_keys` 的來源(影響見 F2)。 |
| lumos-cli-read ★INVARIANT★ | search 沒被改到。 |
| guard-kill ★INVARIANT★ | 回傳碼順序與 `--json` 輸出沒被改到。 |
| 測試執行器 | 新增排隊與挑選排序;帶 `-k`、`--shard`、`--suite`、`--list` 照舊不排。 |
| loop-convergence-recording | diff 沒碰收斂記帳。 |
| lumos-cli-lifecycle ★INVARIANT★ | re-inject 沒被改到。 |

依你的指示沒有跑任何測試,只用 `--list` 和短腳本量測。自己那層暫存 `/tmp/lumos-seat-work/code-推送排隊/資源-sonnet` 已刪掉,repo 檔案沒有改。
