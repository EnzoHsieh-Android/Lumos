severity: minor

我沒找到 blocker 或 major。我逐 hunk 走過整份 diff,也在臨時目錄用假 kubectl 實跑了鉤子:第一次收工只寫基準,版本變動後補記並擋下,同回合再收工不重複補記。計劃〈做法〉列的逐條要求,程式都有照做,沒有發現計劃與程式不一致。下面四條 minor 都是實跑或函式呼叫確認過的邊角。

## Findings

1. 長 KUBECONFIG 會讓叢集補記一直寫不出來(邊界:一行 3500 位元組)
   - 輸入:鉤子環境的 `KUBECONFIG` 約 3600 位元組(約 80 個路徑用冒號串起來),某目標有一個名字的版本變了。
   - 路徑:`_fb_lines` 每筆都帶完整的 `kubeconfig_env`,單一名字的 `rec([n])` 超過 `_LINE_MAX`,於是 `if not chunk: return None`。接著 `_fb_record` 回「一筆放不下一個名字」,基準不前進。
   - 結果:每次收工都記一筆存活事件,但永遠不會補記,叢集保底對該使用者形同失效。我實測 `_fb_lines` 在 3599 位元組的 `KUBECONFIG` 下回 None。
   - 為什麼多餘:叢集補記的 `kubeconfig_env` 在擋下訊息裡不會用到,因為 `_verify_cmds` 只取讀指令記的那幾筆。
   - 引句:「"deployments": chunk, "revisions": {n: cur[n][1] for n in chunk}, "kubeconfig_flag": None, "kubeconfig_env": env,」
   - file: `scripts/hooks/claude/deploy-verify-hook.py:_fb_lines`
severity: minor
   - blocking: 否

2. 已驗過、版本也對的名字,會被同組後來的補記連帶要求重驗(時間)
   - 輸入:`api` 在 ts=100 補記(版本 6),整區收據 start=200、版本表 `{api:"6"}`。之後 `worker` 在 ts=500 補記,另有指名收據 start=600。
   - 路徑:`since = max(r["ts"] ...)` 對整組取最晚,`api` 的收據 start=200 小於 500,在 `_pick` 的 `c["start_ts"] < since` 被跳過。
   - 結果:實跑 `_problems` 回「沒驗」,而 `api` 沒再變過。每次叢集補記都會讓之前所有已滿足的補記重新要求驗收。
   - 這是計劃寫明的行為(「一律用該組最晚 ts」),只是摩擦,不是資料錯誤。
   - 引句:「since = max(r["ts"] for r in g["recs"])」
   - file: `scripts/hooks/claude/deploy-verify-hook.py:_problems`
severity: minor
   - blocking: 否

3. 時鐘倒退時,補記的 ts 會落在未來,收據永遠對不上
   - 輸入:收工 1 在 T=1000 寫下基準,系統時鐘被校回 3600 秒前,之後有名字版本變了。
   - 路徑:`start - prev["ts"] >= _FB_STALE` 為負值,所以不當成過期。補記 `ts=prev["ts"]`(在未來),之後所有收據 start 都小於它,`_pick` 一律跳過,直到時鐘追上或用放棄指令。
   - 結果:只會多擋、不會漏擋,出口是放棄指令。
   - 引句:「if prev is None or start - prev["ts"] >= _FB_STALE:」
   - file: `scripts/hooks/claude/deploy-verify-hook.py:_fb_record`
severity: minor
   - blocking: 否

4. 刪掉重建且版本號相同時,舊收據仍算數(衍生資料)
   - 輸入:基準 `api=(uidA,"1")`。agent 在基準之後、重建之前驗過 `api`(收據版本表 `{api:"1"}`)。接著 uninstall 再 install,新實例是 `(uidB,"1")`。
   - 路徑:補記因 uid 不同而產生,要求版本 "1"。收據版本表也是 "1",`c["revisions"].get(name) != rev` 為假,舊收據 start 又晚於基準時刻,所以放行,新實例沒被驗過。
   - 原因:版本表沒有 uid。
   - 這個場景要求 agent 在重建前剛好驗過一次,條件較窄。
   - 引句:「if name is not None and rev is not None and c["revisions"] is not None and c["revisions"].get(name) != rev:」
   - file: `scripts/hooks/claude/deploy-verify-hook.py:_pick`
severity: minor
   - blocking: 否

## 逐項核對的結論

這幾項我走過路徑,沒有找到會出錯的輸入:

- **進入與資源**:進入條件、gate 為 off 不讀、會談名為空、目標排序與合計 6 個與去重、500 與 501 個 Deployment 的邊界、輸出逐行格式驗證、截止時刻 `min(5, 剩餘 − 6)` 與不到 1 秒不讀,都對。kubectl 子程序與執行緒在逾時、超量和收到訊號時都會收掉。
- **基準與補記**:7 天門檻、先寫補記再推基準、修剪、基準壞掉或型別不對時當沒有、2 MB 上限,都對。
- **收據比對**:同名取 ts 最晚一筆、被刪名字剔除、清單內外挑收據與版本篩選、開關拿掉後忽略叢集補記,都對。舊版收據(沒有 `revisions`)與沒有 `via` 的舊待驗收,新程式都讀得了。
- **記帳**:`--via-cluster` 被舊版 lumos 拒絕時,結束碼為 2,鉤子會不帶旗標重記。拒絕發生在寫事件之前,所以不會重複記帳。`--waive` 的 `via_cluster` 筆數也對。
- **寫一半**:補記寫到一半又被砍時,基準沒推進,下次會重補一份新編號的重複紀錄。這是計劃接受的先寫紀錄再推基準的取捨,而且 `_wanted` 對同名同 ts 取同一筆,所以不影響放行判定,我沒另列。

## 固定席與角色鏡頭

- **固定席**:這次沒附固定席節點(鏡頭計算超時),不適用。
- **be-api-compat**:新增欄位(`via`、`revisions`、`via_cluster`)都是可選。舊鉤子、舊 lumos 讀到新資料、新鉤子讀到舊資料時,行為都沒壞。
- **be-authz**:沒有新增端點。`--context` 和 `-n` 傳給 kubectl 的值,都先過字元規則濾過,而且目標只從清單現讀,不會從快取來。

總結:最高嚴重度 minor,blocking 0 條。
