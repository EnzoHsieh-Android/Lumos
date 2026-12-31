severity: blocker
# 第三輪審查報告(正確性-sonnet)

## 發現

### F1 撞到訂閱額度的場,會被當成正常結果計分,重啟也不會重跑
**哪一段**:〈對照考題〉的重跑規則;`formal.py`、`run2.py`、`mega.py`。

**問題**:
- 輸入:`claude -p` 在動手那一段撞到額度。本機紀錄裡的實際字樣是「You've hit your session limit · resets …」「You've hit your weekly limit · resets …」「You've hit your Fable limit · resets …」。
- 走到哪:`err=str(res.get('result'))` 拿到這句,交給 `INFRA` 比對。
- 壞在哪:
  - `API Error|rate.?limit|usage limit|5\d\d |…` 一個都比不中。
  - `bad()` 回 False,這一對不重跑,重啟時也當成「兩邊都好」跳過。
  - `score6` 把它算成有效對:沒做完、花費與時間接近 0。
  - 佇列不會停,後面的對會繼續開跑,每場幾秒就結束。

**後果**:全部考題是 100 對、200 場,還要加上談改法那幾段。記憶裡記的量級是五小時約 55 場,中途撞額度幾乎必然。兩組撞到的時點不同時,結論會錯:
- 只有擋一次那邊撞到:判成「沒做完變多」而沒過。
- 撞到的場 `versions` 是空的、花費是 0:第 1、2 條及格線反而往「過」偏。
- 要救回來只能手動刪結果,等於跑到一半改東西。

**佐證**:
- 掃本機對話紀錄,`entrypoint=sdk-cli`(無頭模式)有 3 筆 `error=rate_limit, 429`,字是「You've hit your weekly limit · resets 7pm (As…」。
- 用五種這類字樣跑現行 `INFRA`,全部回 `False`。
- 在臨時目錄用假的 `run2.py`(寫出這句錯誤)驅動真的 `formal.one`:
  ```
  直接給 第 1 次啟動後 bad= False 已重跑次數= 0
  直接給 第 2 次啟動後 bad= False 已重跑次數= 0
  ```
- 把同樣的結果塞進 `score6.judge`(兩對的擋一次那邊),輸出 `沒過 3 沒做完 0 → 2`。
- ⚠ 我沒有叫起模型,所以「無頭模式結果行的 `result` 欄就是這句」是從對話紀錄推的。
- file: `/Users/enzo/.orca/bots/jacob/memory/reports/future-cards/research-78-lab/exam/formal.py:9`
- file: `/Users/enzo/.orca/bots/jacob/memory/reports/future-cards/research-78-lab/exam/run2.py:57`
- file: `/Users/enzo/.orca/bots/jacob/memory/reports/future-cards/research-78-lab/exam/mega.py:81`

引句:「只有模型服務出錯(連不上、額度、伺服器錯誤)才整對重跑,最多兩次」

**建議**:
- 不要只比字串。看結果行的錯誤旗標加狀態碼(429、5xx),或紀錄裡的 `rate_limit` 錯誤類別;字樣至少補上 `hit your .{0,40}limit`。
- 認出是額度時,整個執行器停下或睡到重置,這次不算重跑次數。
- `check_score.py` 補一例用這句原文。

severity: blocker
blocking: 是 — 稿子承諾額度錯誤整對重跑,程式認不出現行的額度訊息,考題結論會錯且封存後改不了。

### F2 重跑不等待,一段額度空窗就把三次機會燒完,之後永久列名
**哪一段**:`formal.py` 的 `one()` 重跑迴圈與 `rerun.log`。

**問題**:
- 輸入:談改法那一段撞額度(或服務過載)。
- 走到哪:`pre_error` 正確標成「前段沒跑成」,`while tries(x)<3` 立刻重開,中間沒有任何等待。
- 壞在哪:
  - 幾秒內三次全失敗。
  - `rerun.log` 是持久的,額度恢復後重啟時 `tries(x)` 已是 3,迴圈不再進去,這一對永久算不到。
  - 佇列裡下一對接著燒。
- 有談改法那段的正是前四種情境的 76 對。有效對要至少九成五(95 對),丟 6 對整場就不算數。
- 只修 F1 的字樣比對、不處理等待,F1 的場也會走進這條。

**佐證**:同一支驅動程式的「定案」情境:
```
定案 第 1 次啟動後 bad= True 已重跑次數= 3
定案 第 2 次啟動後 bad= True 已重跑次數= 3
```
file: `/Users/enzo/.orca/bots/jacob/memory/reports/future-cards/research-78-lab/exam/formal.py:37`

引句:「重跑前的現場留著;還是不行就列名、不算」

**建議**:
- 重跑前遞增等待。
- 額度類不計次,直接讓整個執行器停下,等人或等重置後續跑。
- 把這個行為寫進封存清單。

severity: major
blocking: 是 — 一次額度空窗就能讓考題永久缺對、判「不算數」,而改 `rerun.log` 或程式等於封存後動手。

### F3 按 Ctrl-C 或關終端機後,`claude` 變孤兒,會污染重跑的那一場
**哪一段**:`versions.say` 的訊號處理、`formal.py` 的中斷再啟動。

**問題**:
- `claude` 開在自己的程序群組,執行程式只接 SIGTERM。
- 收到 SIGINT 或 SIGHUP 時,執行程式死掉,`claude` 繼續跑。
- 重啟時舊資料夾改名、新的一場用同一路徑。孤兒的掛鉤拿的是絕對路徑 `GATE_LOG`、`GATE_DIR`、`SNAP_DIR`,會寫進新的那一場。
- `gate.log` 的列不帶會談編號,`stuck()` 會把兩場混在一起數。

**佐證**:用 `sh`、`sleep` 代替 `claude` 實跑:
```
SIGINT(Ctrl-C) 執行程式結束碼 -2 代替 claude 的子程序還活著: True
SIGHUP(關終端機) 執行程式結束碼 -1 代替 claude 的子程序還活著: True
SIGTERM 執行程式結束碼 143 代替 claude 的子程序還活著: False
```
file: `/Users/enzo/.orca/bots/jacob/memory/reports/future-cards/research-78-lab/exam/versions.py:63`

引句:「中途中斷再啟動時,兩邊都好的那對跳過,只要缺一邊就兩邊一起重跑」

**建議**:`say` 與 `formal.py` 對 SIGINT、SIGHUP 走同一套停程序群組的處理。

severity: minor
blocking: 否 — 要剛好用這兩種方式中斷、孤兒又還在跑才會污染。

### F4 ⚠ 改出「跑不完」的版本,會被歸成編不過,不算弄壞
**哪一段**:〈少重工的及格線〉第 3 條、`score6.broke`、`versions.judge`。

**問題**:
- 程式編得過,但藏起來的測試卡住(例如死鎖)超過 60 秒時,`go()` 回「跑太久」,整份輸出丟掉,`grade` 是空的。
- 這時 `broke` 回 False,該版本在 `versions` 裡記成「編不過」,第 2 條與第 3 條都看不到它。
- 第 3 條另有「沒做完最多多 1」的寬限,所以擋一次那組多出一場這種結果仍會過。
- ⚠ 題目裡有沒有會卡住的規則,我沒開題目,判不出。

**佐證**:`go()` 的逾時分支回 `1,'跑太久,停掉了'`;`grade()` 只從輸出行抓 PASS/FAIL。
file: `/Users/enzo/.orca/bots/jacob/memory/reports/future-cards/research-78-lab/exp/check.py:31`

引句:「編不過的算沒做完,不算弄壞,免得同一場算兩次」

**建議**:分開「跑太久或跑到一半死掉」與「編不過」,前者且規則測試沒全過時算弄壞;或封存前確認 12 題沒有這種題型。

severity: minor
blocking: 否 — 只影響特定題型,且「沒做完」那條仍部分擋得住。

### F5 兩組都在用的掛鉤與主程式是現場工作樹的版本,封存沒蓋到
**哪一段**:〈封存什麼〉。

**問題**:
- `run.py` 寫死 `REPO` 指向這個工作樹,兩組的 `impact-hook.py`、`command-notes-hook.py`、`scripts/lumos` 都從那裡執行。
- 考題要跨很多小時。期間任何人改這個工作樹,例如開始寫正式版或併主線,行為就中途變了。
- `sealed()` 只核對清單裡列的檔。

**佐證**:file: `/Users/enzo/.orca/bots/jacob/memory/reports/future-cards/research-78-lab/exp/run.py:5`

引句:「原型、判寫檔、執行、照相、計分這幾支程式與 12 題題目的指紋」

**建議**:把 `REPO` 指到固定提交的另一份工作樹,提交編號寫進封存清單。

severity: minor
blocking: 否 — 同一對的兩組同時跑,中途有人改檔才會出事。

## 查過沒問題的修正
- `check_score.py`:在臨時目錄用假的題號清單實跑,21 個情境加 2 個 `net` 檢查全過(錯 0)。
- 編譯排隊時間:單檔場的 `check.py` 呼叫 `/private/tmp/r78/bin/build-and-test.py`,有寫 `BUILD_WAIT`,排隊扣得到。
- `fill()` 的補值方向對擋一次最不利;弄壞的新定義與稿子文字一致(F4 除外)。
- 原型的 `SENT` 前綴與最後一次請求的切法:本會談紀錄裡 `api-request` 列排在工具結果之後、下一則工具呼叫之前,和設計假設一致。
- `short()`:有「還沒看到」的檔時,別的檔查失敗不再整條放行。
- 交叉引用:稿中帶資料夾的筆記連結都存在;`Systems/改檔前先擋一次` 是要新開的落點。

## 風險類
| 類別 | 判斷 |
|---|---|
| 併發 | 記號用硬連結搶佔,本輪改動沒弄出新洞;考題端的孤兒程序見 F3 |
| 效能 | 本輪只多一次最多 0.3 秒的重讀,無新隱患 |
| 資源釋放 | 中斷時程序沒收乾淨,見 F3 |
| 回退 | 本輪沒動回退節;原型只掛在考題場地,不需回退 |
| 舊資料相容 | 結果資料夾綁封存指紋,舊結果混不進來 |
| 注入(筆記當指令) | 本輪只改框外固定句與檔名清理,短擋訊息的檔名有過 `clean()`,無新隱患 |
| 不可逆、對外送出、金流 | 不碰,全在本機快取與臨時目錄 |
| 外部服務依賴 | 有,見 F1、F2 |

## 附帶節點
| 節點 | 判斷 |
|---|---|
| `Issues/紀律區塊說動手改之前就看得到筆記` | 不破壞:計劃要改那句並結案 |
| `Systems/指令改檔偵測` | 不影響考題:只在工具前加一段,被擋的不執行;「不可說成你改的」那條 RULE 管的是改完後推的訊息 |
| `Systems/改檔前推播` | 不影響:原型另掛一支,推名字那支照舊 |
| `Systems/hook信任邊界` | 不破壞:固定指示在框外、筆記內容在框內;「零筆記內文」的舊裁定由範圍 13 改裁 |
| `Systems/codex-harness` | 不影響:Codex 直接跳過 |
| `Systems/代理繞閘問人` | 不影響:只沿用解析做法,不改那支的行為 |
| `Systems/回合結束寫法檢查` | 不影響:沒動收工流程與 `_hookshared` 的既有行為 |
| `Systems/掛鉤存活事件` | 不影響:只多記一筆 `off`,不記成效 |

## 其他
- 我沒跑測試總檔、沒叫起模型、沒改程式庫。
- 只刪了自己的臨時目錄 `/tmp/lumos-seat-work/改檔前先擋一次附規則/r3-正確性-sonnet`。

**總結:最高等級 blocker,blocking 2 條(F1、F2)。**
