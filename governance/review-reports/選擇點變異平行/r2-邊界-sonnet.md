severity: minor

我查了快照與 `scripts/lumos`,實跑了 `os.sysconf`、`os.process_cpu_count`、`_choice_loc_parse`。沒有建臨時目錄,所以也沒跑刪除指令。第一輪邊界席那 5 條(強殺孤兒、份數用截斷前還是截斷後、容器讀宿主值、結果檔讀得懂、暫存資料夾)這版都已折對,不重報。壞法數 0、1、少於份數也走得通:至少 1、`--max-mutants` 逐份帶得出去,`hk.between()` 讓截止時間已過的子程序在開工作樹之前就停(`file: scripts/lumos:29138`)。下面 5 條是這版新帶出或還沒補到的邊角。

## B1 現場清單的解讀規則只定了「半行」,順序、型別、解碼、數字範圍都沒定
severity: minor
blocking: 否

主程序會用清單裡的數字呼叫 killpg,也會用清單裡的路徑刪資料夾,但規則只寫了「結束的不收」和「最後一行寫到一半略過」。照字面實作有四個洞。

- **群組編號重用沒有測試案例。** pg 100 開始、`pg_end` 100、另一支測試又拿到 pg 100 沒結束。用「全部開始減全部結束」的集合差實作,這一項會被減掉,測試程序留下來。必須依檔內順序逐行處理。macOS 的 pid 上限約 10 萬,76 分鐘的 Gradle 批次要繞一圈並不離譜。S23 只用 100 與 200 兩個不同的編號,測不到。
- **數字沒有範圍檢查。** `file: scripts/lumos:28880` 的 `_kill_proc_group(proc)` 只收 Popen 物件,計劃卻要拿清單裡的整數去叫它。實作者得另寫一支吃整數的 killpg,而原函式 docstring 靠「leader 沒被 wait 前 pid 不會重用」的保護就沒了。POSIX 對 killpg 的 pgrp ≤ 1 是「未定義」;在 glibc 上 `killpg(0)` 等於 `kill(0)`(殺主程序自己那一組),`killpg(1)` 等於 `kill(-1)`(對使用者所有行程廣播)。
- **解碼可能整檔失敗。** 若用整檔 `read_text(encoding="utf-8")`,半行剛好切在多位元組字元中間(清單裡的 `repo` 欄是專案路徑,可能含中文)會丟 UnicodeDecodeError,整份清單一項都收不到,而這發生在收尾路徑。
- **形狀不符的合法 JSON 沒規定怎麼辦。** 例如 `{"pg":"abc"}`、`{"wt":null}`。丟例外會中斷整個收尾,連其餘份的停止流程都跳過。

建議改法:在〈用詞〉現場清單補一句規則。
- 以位元組讀、依 `\n` 切行。
- 每行單獨解碼與 `json.loads`,失敗或不是 dict 就略過。
- 依檔內順序維護「目前未結束」的多重集合。
- `pg` 要 `type(v) is int` 且 > 1。
- `wt` 要是字串、絕對路徑、位在系統暫存資料夾底下、名字帶 `lumos-kill-` 前綴,才拿去 `worktree remove` 或刪上層資料夾。
- S23 加兩案:編號重用、非法值。

引句:「結束的群組編號可能已被系統重用,不能拿去 killpg」

## B2 資源讀數:CPU 限額其實看不到,cgroup 記憶體值沒跟宿主取小,巢狀 cgroup 讀錯檔
severity: minor
blocking: 否

三件事各自成立。

- **CPU 限額看不到。** 〈範圍〉1 說 `os.process_cpu_count()` 看得到「限額」。但〈依據來源〉那列引的 Python 文件只說親和性,實測它回傳的是可用 CPU 數(本機 10),不含 cgroup 的 `cpu.max` 配額。Docker 的 `--cpus=2` 不改親和性,所以 10 核宿主上算出的 CPU 上限仍是 2 份。〈實務隱患〉只對「cgroup v1 或其他限額機制」警告,沒承認 v2 的 CPU 配額也漏。
- **記憶體值沒跟宿主取小。** `memory.max` 只要是數字就採用。限額設得比宿主記憶體還大時(例如 64GB 限額跑在 32GB 機器上),會高估可用記憶體。S2 只測 8589934592 與 `max` 兩案。
- **巢狀 cgroup 讀錯檔。** 固定讀 `/sys/fs/cgroup/memory.max`,在宿主上行程住在 systemd 的 service 或 scope 裡時,這個檔在根 cgroup 不存在或不是自己的上限,會靜默改用宿主值。

建議改法:
- CPU 另讀 `cpu.max`(`quota period`,或 `max`),取 `ceil(quota/period)` 再與 `process_cpu_count` 取小。
- 記憶體取 `min(cgroup 值, 宿主值)`。
- 先從 `/proc/self/cgroup` 找自己那層,再讀對應的 `memory.max` 與 `cpu.max`。
- 或在〈實務隱患〉明寫 v2 的 CPU 配額也讀不到。
- S2 補「`memory.max` 大於宿主」一案。

引句:「CPU 上限 = `os.process_cpu_count()`(看得到行程親和性與限額)」

## B3 主程序原樣交 `--only=<檔>:<行>`,子程序卻會改寫那個鍵,對不上時整份異常結束
severity: minor
blocking: 否

`file: scripts/lumos:80701` 的 `_choice_loc_parse` 會對檔名 `strip()` 並轉 NFC。但 `_choice_kill_pick` 與 `_choice_only_problems` 拿 `res["lines"]` 裡原樣的 `x["file"]` 去比(`file: scripts/lumos:79782`,路徑來自 git diff 的 `f["b"]`,沒轉 NFC)。我實測了兩個案例。

- NFD 檔名(含 CJK 相容字、帶重音符號的舊檔)經 `_choice_loc_parse` 後與原字串不等,與 NFC 版相等。
- 前導空白的檔名 `" a.kt:3"` 會被解成 `("a.kt", 3)`。

單份路徑下是使用者自己打 `--only`,對不上只是他的問題。平行路徑是主程序自己從 `todo` 產生 `--only=`,對不上時子程序會報「--only 有 1 行跑不了」、rc 2、沒有結果檔。主程序把它當「第 k 份異常結束」,連帶停掉其餘各份。壞的是這份分到的整疊壞法。

建議改法:分疊後,主程序對每一行先驗 `_choice_loc_parse(f"{file}:{line}") == (file, line)`。有任何一行不等,就退回單份路徑並印一行原因,不要開出會必然失敗的份。S3 補一案。

引句:「每一行恰好在一份裡」

## B4 子程序模式只認 `LUMOS_CHOICE_SHARD` 一個鍵,另外三個環境變數缺或非法時沒定義
severity: minor
blocking: 否

〈範圍〉1 說環境一帶 `LUMOS_CHOICE_SHARD` 就是子程序。〈範圍〉3 的 ①到⑥全以它為判定:提早裝訊號、印就緒標記、不印統計、寫 `.live`、寫結果檔。

但結果檔路徑在 `LUMOS_CHOICE_SHARD_OUT`、截止時間在 `LUMOS_CHOICE_SHARD_DEADLINE`,兩者缺席或讀不懂時的行為沒寫。S5 自己的輸入就是只帶 `LUMOS_CHOICE_SHARD=1/2:abc`。照字面,這個程序在子程序模式下跑完整批壞法、記完帳,最後一步才因為 OUT 缺席丟 KeyError 或 TypeError。Python 未處理例外的 rc 1 與「有存活」的 rc 1 分不開,而〈用詞〉自己指出過這個混淆。

`LUMOS_CHOICE_SHARD` 的格式 `<k>/<N>:<批次編號>` 讀不懂時,`shard` 與 `batch` 兩欄要寫什麼也沒寫。`batch` 若寫成空字串,`gov --stats` 會把所有這種 run 併成同一批。使用者的 shell 殘留這個變數(S5 的情境),或測試程序繼承到整組變數,都可能碰到。

建議改法:子程序模式的判定改成三個變數(`LUMOS_CHOICE_SHARD`、`..._OUT`、`..._DEADLINE`)都在且都讀得懂。
- 只缺或壞其中一部分時:印一行原因,走單份路徑,且不套①到⑥。
- 防遞迴只看 `LUMOS_CHOICE_SHARD` 存不存在。
- `batch` 不合 12 碼十六進位就不寫該欄,`gov --stats` 的合成鍵略過空值。
- S5 補一案:只帶第一個變數。

引句:「環境已帶 `LUMOS_CHOICE_SHARD`(自己就是子程序)時份數一律 1,不再往下開(防遞迴)」

## B5 暫存資料夾的清舊看目錄 mtime,時限極遠的批次可能被別次呼叫清掉
severity: minor
blocking: 否

`file: scripts/lumos:28855` 附近的 `_isolated_worktree_sweep` 用目錄本身的 `st_mtime` 判舊,`_LINT_NEW_STALE_SEC` 是 86400。`lumos-ckshard-*` 裡的 `.live` 是檔案內容追加,不會更新目錄的 mtime,結果檔也只在最後才寫。所以一個 `--max-seconds` 超過一天的批次(截止時間極遠,使用者自己設的),在跑滿 24 小時後,任何一次新的平行呼叫(不分 repo,清舊只認系統暫存資料夾與前綴)都會把它的 `.live` 和結果檔整個刪掉。這個批次最後會被判「所有份都異常結束」,而且活著的測試程序與工作樹就沒有清單可收。

照〈範圍〉3 的字面,清舊只按時間、不看有沒有人在用。〈併發〉那節只排除「同一 repo 兩個主程序」,沒涵蓋不同 repo。

建議改法:二選一。
- 主程序在目錄裡放一個每分鐘 `os.utime` 的心跳檔,或每次追加 `.live` 後順手 `os.utime` 目錄,清舊改看最新 mtime。
- 在目錄裡寫主程序的 pid,清舊時 `kill(pid, 0)` 存活就不動。
- 或明寫 `--max-seconds` 超過 `_ISOLATED_WT_STALE_SEC` 時不開平行。

引句:「修改時間超過 `_ISOLATED_WT_STALE_SEC`),資料夾裡沒有工作樹,直接刪」

最嚴重 severity:minor;blocking 共 0 條
