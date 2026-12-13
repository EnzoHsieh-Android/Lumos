severity: major

## 發現

1. 上界與長度界線的測試全沒釘住,四處上界都能被改寬而測試全綠
severity: major
blocking: 是
引句:「if "min_requests" in o and not _dv_is_int(o["min_requests"], 1, 1000000):」
file: `scripts/lumos:47869`(`_dv_validate_observe` 內;行號以 repo 現檔為準,在 `_dv_validate_checklist` 後面約 90 行)
1. 輸入:`min_requests` 設 1000001、`app` 設 261 字、`role` 設 201 字、`min_value` 設 10**15+1。計劃 S1 與〈清單格式〉欄位表都寫明這些要擋(1 到 1000000、1 到 260 字、1 到 200 字、絕對值不超過 10 的 15 次方)。
2. 測試案例只打了下界與遠超界:`min_requests` 只測 0 與 true,`min_value` 只測 10**400,`app`、`role`、`subscription`、`exclude_paths` 單項長度沒有任何一筆超長案例。
3. 在副本裡同時做四個改壞,再跑 `python3.14 scripts/test_lumos.py -k deploy_observe_checklist`,結果 `69 passed, 0 failed`:
   - `1000000` 改成 `10**12`
   - `{0,259}` 改成 `{0,2590}`
   - `abs(v) <= 10 ** 15` 改成 `10 ** 300`
   - `{1,200}` 改成 `{1,2000}`
4. 對照組:`while size <= max_bytes` 改成 `<`,`t_deploy_observe_http_total_deadline` 的「本文剛好等於上限」案例會紅。可見作者知道怎麼釘界線,只是欄位表這幾列漏了。
5. 預期值表的 ㊵(query 剛好 2000 字)和 ㊶(剛好 8 項)有對照組,其餘上界沒有。

2. 「還要等 N 秒」的取整在小數部分不到 0.001 時少算 1,最壞印出「還要等 0 秒」
severity: minor
blocking: 否
引句:「return int(limit - elapsed + 0.999)」
file: `scripts/lumos:47964`(`_dv_wait_left`)
1. 輸入:`limit=240`、`elapsed=239.9996`。`now` 是 `time.time()` 的小數,這個值合法。
2. `int(0.0004 + 0.999)` 得 0。`_dv_observe_ai` 在 `elapsed < limit` 的分支印「還要等 0 秒再跑 finish」,代理照做會立刻重跑、又得 3。
3. 重現:`_dv_wait_left(240, 239.9996)` 回 0,而 `_dv_wait_left(240, 65)` 回 175。計劃寫的是「無條件進位」,`math.ceil` 才對。
4. 測試只用整數秒(S5 的 F 案例),抓不到。

3. 剩餘時間在 port-forward 中途用完時,錯誤訊息不是計劃規定的「時間不夠」
severity: minor
blocking: 否
引句:「return 2, f"驗不了:{name} port-forward 到 service/{o['service']} 起不來"」
file: `scripts/lumos:48057`(`_dv_observe_prom`)
1. 輸入:同一目標有兩個以上叢集內的 Prometheus 項,第一項的 `run.forward` 花掉了時間,總時限剩不到 5 秒。
2. `run.forward` 在 `left() < _DV_MIN_LEFT` 時丟 `_DvAbort("kubectl port-forward:超過總時限,沒跑")`。`step_observe` 的 `except _DvAbort` 把它轉成「驗不了:kubectl port-forward:超過總時限,沒跑」。
3. 計劃〈共同規則〉要求每次開外部呼叫前先看剩餘時間,不夠就記「驗不了:時間不夠,這一項沒做」。這一項因此印的文字不同,後面的項才走 `_DV_NO_TIME`。結束碼都是 2。
4. 測試的 G 案例只測「做第一項之前就不夠」,沒測這條路徑。

## 其他輸入的核對(沒找到問題)
- 清單檢查:我對 `_dv_validate_checklist` 試了怪型別、超大整數、NaN、不成對代理字元、結尾換行、全形數字、巢狀 observe,沒有丟例外,收與不收都符合欄位表。
- `_dv_http_get`:本文剛好等於上限(0、999、1000 位元組)回成功,1001 回「過大」。標頭含換行、非 latin-1 字元、網址含空白,都回「失敗加例外類別名」,不丟例外。
- `_dv_prom_value`:`NaN`、空 vector、「NaN 加另一筆」、空 body、深層巢狀、`1e400`、`+5`、`.5` 的判法都符合計劃。
- `_dv_ai_rows`:浮點數、null、布林、字串數字、多列、頂層是陣列,判法都符合計劃。
- 另外一條不計入 finding:`base["ts"]` 若為 `NaN`,`age < observe` 與 `age > TTL` 都是 False,會往下走。這是第一批就有的行為,而且觀測項這邊的 `math.floor(nan)` 會被接成「內部錯誤」。

## pitfalls manifest 逐條判定
- 第 1 條(`open(` 的檔案 handle):誤報。命中的是 `opener.open(req, ...) as resp`,在 `with` 內,離開就關。HTTPError 路徑有 `e.close()`。
- 第 2 條(`threading.` 的共享狀態有沒有鎖):誤報。這是併發類,依派工詞在本 repo 範圍外。附帶一提:`box` 只有工作執行緒 append 一次,主執行緒 join 之後才讀。

## 圖譜鏡頭
派工詞說這次沒附固定席節點,所以不逐條作答,只檢查 diff 內改到的圖譜文字。
- `Systems/部署後驗收` 新增的六條 WHY 都帶 `[test:]`,名稱對得上實際測試函式。
- 沒有「這次新增的殘留」段,不適用。
- 第一批計劃只改了兩處說明(回頭條件、已知限制)與開頭一行,沒有改到合約或行為。

severity: major
(最高等級為 major,來自發現 1)
