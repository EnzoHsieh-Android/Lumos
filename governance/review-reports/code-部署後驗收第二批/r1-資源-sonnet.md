severity: major

## 發現

1. Prometheus 查詢的單次上限跟總時限取小,測試沒守住
severity: major
blocking: 是
引句:「kind, status, body = _dv_http_get(url, headers, min(_DV_HTTP_TIMEOUT, max(run.left(), 0.1)), _DV_HTTP_MAX, proxy)」
file: `scripts/lumos:48320`(行號是約略值,以引句為準)

1. 這行是計劃〈效能〉承諾的「整段秒數上限取 10 秒與總時限剩餘較小者」的唯一實作。
2. 我在副本裡把它改成只傳 `_DV_HTTP_TIMEOUT`,再跑 `python3.14 scripts/test_lumos.py -k t_deploy_observe_`,結果 `170 passed, 0 failed`。
3. 測試抓不到的原因:S9 G 用 `squeeze` 把剩餘時間壓到 1 秒,先被 `run.left() < _DV_MIN_LEFT` 擋掉,走不到這一行。沒有任何測試讓剩餘時間落在 5 到 10 秒、而且對方回應很慢。
4. 具體輸入:剩餘 5.1 秒,Prometheus 服務不回應。改壞後 `_dv_http_get` 的 total 變成 10,這一項多吃約 5 秒,整段超過 90 秒。這一項照樣報「連不上或沒讀完」,輸出看不出時限被超過。
5. 超出幅度最多約 5 秒,加上 `_dv_reap` 的 2 秒,仍低於 Bash 預設的 120 秒。
6. 最小重現:把上面引句改成傳 `_DV_HTTP_TIMEOUT`,測試全綠。這是我實際跑出的變異結果。
7. 嚴重度依派工詞「時限守衛的唯一驗證」判為 major。

2. 單次呼叫上限與總時限取小的寫法,測試也沒覆蓋
severity: minor
blocking: 否
引句:「out, err = proc.communicate(timeout=min(_DV_CALL_TIMEOUT, self.left()))」
file: `scripts/lumos:48010`(行號是約略值,以引句為準)

1. 這行只有 S6 ⑦(單次逾時改 2 秒)測過。「剩餘時間小於單次上限」這一支沒有案例。
2. 我沒有實際跑這個變異,只依測試內容判斷。
3. 把 `min(...)` 換成 `_DV_CALL_TIMEOUT` 的後果跟第 1 條同類。az 在剩餘 5 到 20 秒時最多多吃 15 秒,整段約 105 秒。
4. 這行是第一批就有的,這次只是搬位置,所以降為 minor。

## manifest 逐條判定

- 第 1 條(`open(` 檔案 handle,`scripts/lumos:48138`):誤報。diff 這一帶沒有 `open(` 檔案操作。`build_opener(...).open(req)` 在 `with` 裡,HTTPError 分支有 `e.close()`。
- 第 2 條(`threading.` 共享狀態有沒有鎖,`scripts/lumos:48156`):誤報,依派工詞併發類在本 repo 屬範圍外。我另外看過實質面:`box` 只有執行緒 append、主執行緒 join 之後才讀,沒有競爭。

## 本案特定鏡頭

1. 8 項全部卡住,整段會不會超過 90 秒:不會明顯超過。
   - `spawn` 的逾時是 `min(20, left)`。HTTP 讀取上限本意是 `min(10, left)`(見第 1 條,這個取小沒被測試守住)。`forward` 的等待是 `min(10, left)`。
   - 每個新呼叫前都先查 `left() >= 5`,所以餘額下限會讓後面的項記「時間不夠」。
   - 最差超出是 `_dv_reap` 的 `communicate(timeout=2)`,約 +2 秒,低於 120 秒。
   - 風險是正常慢速下的誤傷:每項 az 約 10 到 12 秒時,8 項加原有 kubectl 查詢會讓尾端幾項變成結束碼 2。這是計劃〈效能〉已承認的限制,不另列。
2. 放棄的執行緒會不會再印東西或卡住結束:
   - `work()` 用 `except Exception` 接住所有例外,只往 `box` 放結果,不印。
   - 它是 daemon 執行緒,不會卡住程序結束。
   - 它最多再握連線到自己的 `end` 檢查或 urllib 單次逾時為止。管理介面那條接埠轉發由 `run.close()` 殺掉,連線會被重置並被接住。
   - 沒有發現問題。
3. az 逾時收程序群組的寫法與第一批一致:
   - 都是 `spawn` 裡的 `start_new_session=True`,逾時走 `_dv_reap`,也就是 `_kill_proc_group` 再 `communicate(timeout=2)`。
   - kubectl 與 az 共用同一份。S6 ⑦ 驗了 az 加它的子程序都被收掉。沒有殭屍。
4. Ctrl-C 與 SIGTERM 打在中途:
   - az 呼叫中:`except BaseException` 會 `_dv_reap` 後再 raise。
   - HTTP 讀取中:`th.join` 會被中斷,背景執行緒被放棄。
   - port-forward:`finally` 的 `run.close()` 殺掉各個轉發群組。
   - 沒有發現漏收。測試沒覆蓋中斷場景,但程式路徑成立,我沒找到具體失敗輸入。

## 圖譜鏡頭

LUMOS-LENS 這次沒附固定席節點,也沒有「這次新增的殘留」段,所以不必逐條答。我只看了計劃檔〈效能〉與〈資源〉兩段。
- 計劃說「被放棄的執行緒最多再讀到本文上限就停」,跟程式一致:迴圈有 `end` 與 `max_bytes` 兩道檢查。
- 計劃說「一個目標 8 項約 40 秒」,是作者的實測承諾,我無法在不連 Azure 的條件下驗證。

severity: major
