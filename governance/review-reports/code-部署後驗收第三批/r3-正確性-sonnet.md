severity: clean

審查範圍:修補差異 `D/r3-repair-code.patch` 的 hook 部分(`scripts/hooks/claude/deploy-verify-hook.py` 的 7 個函式與 `_STATE`)和兩份筆記。我沒找到成立的 finding。

## 逐函式走查

- **`_spawn_kubectl`**
  - 補收搬進 `finally`,訊號在開程序期間記下後不會被例外吞掉。
  - 訊號落在 `spawning=False` 之後、`pending` 檢查之前也安全:`into.append` 已經做完,呼叫端會收。
  - `pending` 不會重置,但補收後立刻 `SystemExit`,不構成問題。
- **`_exit_on_signals`**:`_bye` 只是改鍵名,行為沒變。`_SPAWNING` 已無殘留,`_STATE` 在該檔沒有名字碰撞。
- **`_cluster_fallback`**
  - 讀不到的目標改走 `_fb_carry`,不再在迴圈裡保留。
  - 迴圈裡 `err` 只在 `prev` 有效時才會非空,所以 `slot[key]=prev` 不會寫入 `None`。
  - 補記沒寫成的目標在 `fresh` 內,不會被丟。
- **`_fb_carry`**
  - 只搬 `ts<=start` 且未滿 7 天、而且不在 `have` 內的目標。
  - 讀不到的目標若基準時刻在未來,或已超過 7 天,現在會被丟掉。這兩種本來就是只寫不比,對補記沒有影響。
- **`_fb_fit` / `_fb_dump`**
  - 估算長度等於實際移除長度(鍵值加分隔符),估到夠了會重新整份序列化確認。
  - 回圈不會多丟。
  - `del repos[repo]` 之後不會再 `pop` 同一個 repo,不會 `KeyError`。
  - 回 `None` 時 `repos` 已被改過,但 `_fb_save` 不寫檔,沒有影響。
  - 排序鍵 `(ts, repo, k)` 在 `ts` 為 nan 或 inf 時不會崩;這類目標在 `_fb_carry` 就被濾掉了。
  - 我造 24 個舊目標,約 3.0 MB,2 個標為 fresh。結果丟成 16 個、2.04 MB,fresh 兩個都在。
- **`_fb_save`**:暫存檔清理(`finally` 內 `unlink`)沒變。

## 保留的缺口(不升格為 finding)

多個 repo 列同一組目標,而且名字極長時,「只算這次讀到的」就超過 2 MB,會整份不寫。此時基準卡住,同樣的變化每次收工重複補記。要讓這件事發生,需要 3 個 repo 都列同樣 6 個目標、各 500 個約 250 字元的名字。程式與筆記都明寫了這個取捨,測試也鎖了它。真實的 DNS 名字沒有這麼長,所以不標。

## 三問

**1. 原問題的修復效果有何行為證據?**
- 訊號補收放進 `finally`:
  - claim:開程序期間記下 SIGTERM、`Popen` 又丟 `ValueError` 時,補收仍然執行。
  - input:包裝的 `Popen` 先 `os.kill(SIGTERM)`、再 raise `ValueError`,然後呼叫 `_spawn_kubectl`。
  - expected:rc 0、無 traceback。
  - case_source:`t_deploy_spawn_signal_window` 的第二段。我另外獨立重跑。
  - before(5eed1329):`ValueError: boom` traceback,rc=1。
  - after(b5415eed):rc=0。
  - attribution:有證據的修復效果。
- 超過上限先丟最舊的舊目標:
  - claim:超過 2 MB 時丟最舊的舊目標,fresh 不丟,基準照常往前。
  - input:我自造 24 個目標共 3.06 MB、fresh 2 個。
  - expected:總量不超過 2 MB,fresh 留著。
  - case_source:我自造的案例,加上 `t_deploy_cluster_base_size_trim`。
  - before:舊版 `_fb_save` 整份不寫。這是從差異讀出來的,我沒有重跑修前版。
  - after:2,039,085 位元組,16 個目標,fresh 兩個都在。
  - attribution:有證據的修復效果(修前部分為讀碼,修後為實跑)。

**2. 修補處的正常、錯誤與相鄰呼叫路徑是否仍成立?**
- 成立。
  - 讀指令路徑 `_spawn` 與收工路徑 `_fb_read` 都經 `into` 登記。
  - SystemExit 會被各自的 `except BaseException` 接住並收群組。
  - 這個項目是我讀碼與看測試的結論,沒有對讀指令路徑單獨實跑,所以只能說測試沒紅。
- 我跑了 `-k t_deploy_cluster`(106 個)與 `-k t_deploy_spawn`(2 個),全部通過。
  - case_source:專案既有測試。
  - before:我沒對修前版跑這 106 個,所以前後比較未判定。
  - after:通過。

**3. 新發現的同一案例修前、修後各是什麼結果?**
- 無新發現,沒有需要前後對照的 finding。

## 未驗範圍

- 真實 kubectl 與叢集:我沒有連真實叢集,只用假 kubectl 的測試。
- 多會談併發寫同一個基準檔:不在本次鏡頭內,沒驗。
- 時鐘倒退與超過 7 天的案例:只靠既有測試(`t_deploy_cluster_future_baseline`),我沒另造。
- 圖譜鏡頭:派工詞說這次沒附固定席節點(鏡頭計算超時),所以沒有逐條節點可判。
  - 我讀了兩份筆記的改動。計劃與 `Systems/部署後驗收` 都改成「讀到才整份取代、沒讀到保留、超過上限先丟最舊」,與程式一致。
  - 筆記的 `[test:]` 綁定在 `t_deploy_*` 全都存在。
- 角色卡:
  - be-api-compat:沒有對外 API。叢集基準檔是會談內部檔,格式沒變,新舊互讀成立。
  - be-authz:沒有新增端點。這是本機收工鉤子。
  - 兩題都不適用。

總結:最高等級 clean,會擋下的 0 條

臨時目錄 `/tmp/lumos-seat-work/code-部署後驗收第三批/正確性-sonnet` 還在,需要編排者執行 `rm -rf /tmp/lumos-seat-work/code-部署後驗收第三批/正確性-sonnet`。
