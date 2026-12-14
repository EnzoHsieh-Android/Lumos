# code-部署後驗收第三批 r2 收貨紀錄

- 派工:7 席全新(正確性、邊界、整合、資源、通才、架構對齊、資安;全 sonnet),2026-12-13,base_commit 5eed132953236552afe48229aea7272d09075248;修補鏡頭修前 5c04c604c → 修後 5eed13295,來源 r2-repair-binding.json,配對案例 r1-behavior-cases.json。
- 收貨:七席全部交回才一次從逐字稿存進卷證;正確性、通才、資安三份經 report-normalize 純格式搬移。
- 整合席材料:派工單只列測試那包(r2-repair-tests.patch),它的四條引句有兩條引自計劃改動,對完整修補差異 r2-repair.patch(同一輪凍結、含程式測試與筆記)全數錨定;記帳時它那筆的 --snapshot 填 r2-repair.patch、--scope-lines 1023。
- 機械三道:五份引句全數錨定;兩條錨不到,編排者機械重現見下表;refcheck 全部對得上;seat-check 多席標 binding 或主審 patch「一個字都沒提到」(只觀測,引句與證據都錨在那些材料上)。
- 圖譜鏡頭:多席寫「沒附固定席筆記」,兩席提到 dispatch-lens 的 .warming 鎖檔不存在。派工前一刻有暖快取(rc0,外部碼表補選因時間上限中止)。r3 派完看回覆有沒有附加段;連兩輪附不上,收尾時記一筆工具 Issue。
- 席位清理:正確性席的臨時目錄與上層一支 h.py、邊界席放在編排者 scratchpad 的 h.py、t.py、t2.py、__pycache__,編排者確認是這一輪產生、無程序開著後以字面路徑刪除。

## 發現編號

| id | 席 | 一句 |
|---|---|---|
| c1 | 正確性 | 名單外 repo 舊基準搬過來後,基準檔可超過 2 MB → 整份不寫、基準停住、同變化重複補記(修補帶出) |
| i1 | 整合 | 收工讀叢集 SIGTERM 測試只看最後沒孤兒,不看多快結束;開程序旗標不歸零的改壞照綠(major) |
| i2 | 整合 | 計劃〈大小〉〈實務隱患-資源〉「最多 6 個目標、約 1.1 MB」因搬基準變假 |
| i3 | 整合 | 新增 10 支測試沒被任何條款 [test:] 綁定 |
| i4 | 整合 | 計劃〈依據來源〉「整份取代、不能跟舊快取合併」與搬基準字面相反,沒說明範圍 |
| g1 | 通才 | 同 c1(計劃大小上界與搬基準對不上) |
| g2 | 通才 | 有讀的 repo 內被擠出前 6 個的目標,基準仍被刪,回來時當第一次讀、漏比(原有漏查,同 r1 g1 根因) |
| a1 | 架構對齊 | 開程序狀態的鍵名與條件跟收工 lint 鉤子不逐字相同 |
| s1 | 資安 | 陌生專案開叢集保底可讓收工查使用者既有 context(推論,r1 s2 同件) |
| s2 | 資安 | 讀叢集那 5 秒內按 Ctrl-C,這一次收工的擋下被跳過(下次收工重判) |
| s3 | 資安 | 逐筆放棄指令的 id 沒再過字元檢查與引號(要先改待驗收檔,推論) |

邊界席、資源席:clean。資源席另記一個不標的觀察:開程序期間記下訊號後 Popen 丟的不是 OSError(例如 ValueError),會走不到補收那行、訊號被吞(找不到實際進得來的路徑)。

## 編排者機械重現

| id | 命令 | 結果 |
|---|---|---|
| g2(引句) | `grep -n 這次沒選到的目標不搬過來 r2-snapshot.patch` | HIT:在快照第 917 行(引句出自完整快照的未改動上下文,不在主審的修補差異裡) |
| s3(引句) | `grep -n "waive --pending {safe" r2-snapshot.patch` | HIT:快照第 635 行原文是 `lines += [`,席位抄成 `lines = [`,其餘逐字相同 |
| i1 | 整合席在 clone 把開程序後歸零旗標改成 pass,`-k t_deploy_cluster_read_kills` 4 passed、耗時 5.4→9.4 秒 | 採信(修補時先紅) |
| c1 / g1 | 讀程式:`_fb_carry` 搬入的目標不計入上限;`_fb_save` 超過 2 MB 回「整份沒寫」 | 讀碼成立(修補時以大基準檔先紅) |
| g2 | 讀程式:迴圈只對選到的目標設值,其餘不搬 | 讀碼成立(修補時先紅) |

## 先查世界

- PRIOR-ART:(c1、g1、g2、i2、i4 基準保留與上限)查「快取項保留到過期、總量超過上限時淘汰誰」:gatel-core 的 TTL 快取先丟已過期的、仍滿再丟最舊的;cached crate 的 expiring sized store 與 @isaacs/ttlcache 照最快到期的先丟;chie-core 照位元組淘汰、單項超過上限就不收。採用「先過期、再最舊」:沒讀到的目標(不分 repo)原樣保留到 7 天;整份超過 2 MB 時先丟搬過來的目標中時刻最舊的,這次讀到的一律不丟;只剩這次讀到的仍超過才整份不寫(原行為)。不採「照插入順序」:會丟掉仍新鮮的。來源 https://docs.rs/gatel-core/0.1.2/src/gatel_core/ttl_cache.rs.html 、 https://docs.rs/crate/cached/0.53.1/source/src/stores/expiring_sized.rs 、 https://npmjs.com/package/@isaacs/ttlcache
  - 方向:對 — 同一根因(沒讀到就刪)連兩輪出現,r2 換形狀成「只有讀到的目標才更新、其餘保留到過期」一條統一規則,不再分 repo 層與目標層各補;依據同上三個來源與 Kubernetes 1.36 逐物件記最新版本的做法(計劃〈依據來源〉已引);「整份取代」只對這次讀到的那個目標成立,計劃那列補範圍。
- PRIOR-ART:(i1 訊號後要多快結束)vik 的測試對自己送 SIGTERM、斷言 2 秒內關閉;fallow-cli 送 SIGTERM 後斷言子程序 5 秒內不在;signal-hook 用 alarm 設上限。採用:送 SIGTERM 起量到鉤子結束,斷言 2 秒內結束(遠小於讀叢集截止的 5 秒,旗標卡住時必超過)。來源 https://docs.rs/crate/vik/0.1.0/source/src/daemon/signals/tests.rs 、 https://docs.rs/crate/fallow-cli/2.85.0/source/tests/signal_tests.rs
- PRIOR-ART:(資源席觀察、a1)本 repo 收工 lint 鉤子 `_on_sigterm` 與 `_STATE["spawning"]`、`_STATE["pending"]`:同一套做法沿用它的鍵名;補收那步放進 finally,不論 Popen 丟哪種例外都會處理記下的訊號(既有做法的延伸,不另立機制)。

## 處置

- 折入(8):i1 c1 g1 g2 i2 i3 i4 a1;資源席的不標觀察一併在 i1 組處理(補收放進 finally)。
- 放行(3,原報皆 minor,同輪有 major 席,記帳帶逐條來源):
  - s1:同 r1 s2,與第一批讀指令同一信任面,只多一次唯讀查詢、5 秒上限;資安席標推論。
  - s2:收到結束訊號時盡快結束是 hook 逾時預算的規則(逾時走自己的 fail-open、不拖到被外面砍);基準與擋下名額都沒動,下一次收工照常重判,只延後不漏;收到訊號後還去讀收據、組擋下訊息會拉長被砍的窗口。
  - s3:id 由鉤子自己產生(8 個十六進位字元),要先手改待驗收檔才能塞怪字,屬刻意偽造、範圍外;資安席標推論。
- 駁回:無。

## 修補驗證(編排者)

- 先紅:修前 `-k t_deploy_spawn_signal`(ValueError 案)、`-k t_deploy_cluster_other_repo`(c9/gone)、`-k t_deploy_cluster_unselected`、`-k t_deploy_cluster_base_size`(基準沒寫)各自紅;SIGTERM 2 秒那條修前就綠(它抓的是旗標不歸零,見下表 M1)。
- 修後:`-k t_deploy` 879 passed 0 failed;補整條收工大小案例後 `-k t_deploy_cluster_base_size` 5/0。既有 `t_deploy_cluster_first_stop_baseline` 的「清單拿掉的目標刪掉」照新規則改成「8 天前的刪、1 分鐘前的留」。
- 改壞(在 clone 上逐道改、清快取、跑對應子集):13 道 12 道翻紅。

| 改壞 | 結果 |
|---|---|
| M1 開程序旗標不歸零 | 紅(2 秒內結束那條) |
| M2 補收移出 finally | 紅(ValueError 案) |
| M3 搬舊基準不避開這次讀到的 | 紅 8 |
| M4 不搬舊基準 | 紅 10 |
| M5 不看 7 天 | 紅 2 |
| M6 不看未來 | 紅 1 |
| M7 第一版改法 Python 不收(崩潰,不算) → M7b 改成先丟最新的 | 紅 1 |
| M8 丟的時候不避開這次讀到的 | 紅 1 |
| M9 超過上限不丟直接回 None | 紅 2 |
| M10 讀到的目標不記成這次讀到 | 第一次存活 → 補整條收工三 repo 案例後紅 1 |
| M11 讀不到時多建一個空 repo 項 | 存活:等價(空的 targets 不影響比對與大小判斷),不補測試 |
| M11b 名單內 repo 的舊目標不保留 | 紅 6 |
