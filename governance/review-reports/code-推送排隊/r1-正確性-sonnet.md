severity: minor
模型:Claude Sonnet 5.6(`claude-sonnet-5-6`)

正確性這個鏡頭只找到一條 minor,沒有找到會讓推送行為出錯的輸入。

### F1 新增的負載等待測試在沒有 push_queue.py 的消費專案會紅,不會記成略過
severity: minor
blocking: 否
引句:「拿到鎖之後負載超過核心數 3 倍就再等;剛好 3 倍不算;5 分鐘或總上限先到就放行並講明(假時鐘、假負載)」
file: `scripts/test_lumos.py:149741`
依據: repro: 把 `scripts/lumos` 與 `scripts/test_lumos.py` 複製到空目錄的 `scripts/`,再跑 `HOME=<假家目錄> timeout 300 python3.14 <空目錄>/scripts/test_lumos.py -k t_push_queue_load_wait`

```
t_push_queue_load_wait
  ✗ t_push_queue_load_wait EXCEPTION: [Errno 2] No such file or directory: '.../正確性-sonnet/c/scripts/push_queue.py'
0 passed, 1 failed
```
1. `_VENDORED_TOOLKIT` 會把 `test_lumos.py` 裝進消費專案,`push_queue.py` 不會裝。
2. 這支測試第一行就呼叫 `_load_push_queue()`。其他排隊測試都先呼叫 `_pq_need()`,會記成略過,只有這支漏掉。
3. 結果是消費專案跑整套測試時多一支紅的。推送掛鉤只在工具鏈本體跑測試,所以不會擋到推送。修法是開頭補 `_need_src("scripts/push_queue.py")`。這支用假時鐘,不需要檔案鎖那半的檢查。

## 追過、沒有發現問題的路徑
- **小程序與掛鉤的交接(讀碼推演,沒有實跑掛鉤測試):**
  - 小程序是掛鉤的直接背景子行程,父程序編號比對成立。
  - 它忽略 SIGINT,但掛鉤的 INT 陷阱經 `jobs -p` 會對它送 TERM。
  - 狀態檔先寫暫存檔再換名。
  - 「沒回報就結束」「超過硬上限」「回 none」三條都會繼續往下跑檢查。
  - 全檔沒有不帶參數的 `wait`,不會卡在等握鎖的小程序。
- **等待算術:** 等待秒數 0、3600、看不懂的值,以及負載等待受總上限截斷,結果都符合說明。掛鉤硬上限 3700 秒大於最大總等待。
- **自主迴圈那半:** 仍只吃程式檔的關鍵字,守衛檔提早回傳時 `code` 是空清單,行為跟修改前相同。
- **挑測試的決定性:** 不看時鐘,集合只用來查成員,排序鍵都以名字收尾,所以各片會挑出同一批。
- **實跑本分支範圍(`05a34df3e..59e8442ed`):**
  - 抽到 186 個關鍵字,沒有一個因太泛被丟掉。
  - 5166 支測試選中 239 支,估 20.0 分,略過 2174 支。
  - 改到的測試全部選中。唯一沒選中的 `t_zzfan_held` 是字串裡的假測試。
  - 挑選本身在忙碌機器上約 25 秒,每一片各花一次,不算在 20 分上限內。

## 圖譜鏡頭(前 8 篇)
| 筆記 | 判定 |
|---|---|
| code-loop守衛main-direct盲區 | 不破壞:逐 ref 迴圈沒改,排隊插在迴圈之前。 |
| bound-tests-gate(合約) | 不破壞:`code-loop check` 的呼叫與離開碼處理沒改。 |
| pitfalls-code-loop | 不破壞:JSON 欄位相同,只有 `affected_keys` 變多,`autoloop_full` 算法不變。 |
| lumos-cli-read(search 合約) | 不影響:diff 沒碰 search。 |
| guard-kill(rc 與 JSON 合約) | 不影響:diff 沒碰 guard kill。 |
| 測試執行器 | 不破壞:子集先挑再分片,挑選是決定性的。 |
| loop-convergence-recording | 不影響:`scripts/lumos` 的改動只在錨點清單與挑測試那幾個函式。 |
| lumos-cli-lifecycle(re-inject 合約) | 不影響:diff 沒碰注入邏輯。 |

機器一分鐘負載約 53,我只單獨跑了兩支測試:F1 那支(紅),以及在同一個仿消費專案目錄跑 `t_keys_select_source_guards`(3 條全過)。自己的實驗目錄已刪,repo 裡沒改任何檔。
