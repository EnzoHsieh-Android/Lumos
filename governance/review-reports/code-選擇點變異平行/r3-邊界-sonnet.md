severity: clean

鎖檔 `…ff9985….json.warming` 我只讀了內容,沒有動它,也沒有刪。內容是 PID 25278、一個時間戳和一串十六進位碼。派工詞說照審查即可,所以我沒做別的處理。

## 對照紀錄(不是發現)

我用 importlib 載入修前 50fe9fdcb 與修後 3b10b4558 的完整 `scripts/lumos`,每個案例兩版各跑一次。這些邊界全部符合修補的宣稱,沒有回歸。已跑的實驗目錄已用指定那一行刪掉。

引句:「沒帶 LUMOS_CHOICE_SHARD_PARENT 的舊三個變數組合不成立:主程序與子程序是同一支 lumos,真的主程序一定會帶,沒帶的只會是殘留或手設的。」

### 1. `_choice_shard_env` 的 `LUMOS_CHOICE_SHARD_PARENT` 邊界
- **claim:** 只有正整數才算合法。
- **case_source:** `_choice_shard_env(environ)`,RUN 標記存在與不存在各測一次;`getppid` 用真實值。
- **expected:** 非正整數一律不成立。
- **before:** 全部 ok=True,parent 欄位不存在,因為修前不看這個變數。
- **after,不成立(ok=False)的輸入:**
  - 未設定、空字串、`0`、`-1`、`abc`。
  - `99999999999`、`12345678901`:超過 10 位。
  - ` 123`、`123 `:前後有空白。
  - 全形數字 `０１２`、`1_0`、`+5`。
  - 帶換行的 `100\n`、`1e2`。
- **after,成立的輸入:**
  - `1`:RUN 在時成立。
  - 等於真實 getppid:不論 RUN 在不在都成立。
  - 不等於 getppid:RUN 在時成立,RUN 不在時不成立。
- **attribution:** 屬於修補新增的行為。修前的「接受一切」是原有漏查,修後已修好。

### 2. 殘留判斷的四種 (PARENT, RUN, getppid) 組合
- **case_source:** 注入 `getppid` 替身。
- **結果(修後):**

| PARENT 與 getppid | RUN 在 | RUN 不在 |
|---|---|---|
| 相等 | 成立 | 成立 |
| 不相等 | 成立 | 不成立 |

- 「RUN 不在、父程序相等」成立,對應 S32 的主程序剛喊停。
- 「RUN 在、父程序不等」成立,交給監看執行緒第一次檢查就停。實測 `gone()` 回 True。
- 父程序相等時 `gone()` 回 False,正常情況不會誤停。
- 組合上再疊其他壞值,全部不成立:`SECS=nan`、`inf`、`-1`,`k>N`(`3/2`),`OUT` 資料夾不存在。
- **before:** 全部成立。
- **attribution:** 已修好的漏查。

### 3. `PYTHON_CPU_COUNT`
`count` 用替身回 8。

| 輸入 | 修前 | 修後 |
|---|---|---|
| `4` | 印覆蓋行 | 印覆蓋行 |
| ` 3 ` | 印覆蓋行 | 印覆蓋行(strip 後是正整數,合理) |
| `0`、`-1`、`default`、`abc`、`1e3`、`+2`、阿拉伯數字 `٣` | 印覆蓋行 | 不印 |
| 空字串 | 不印 | 不印 |

核數都回 8,沒有被覆蓋值改動。這與 Python 本身的行為一致:值不合法時 Python 啟動就會中止,走不到這裡。

### 未驗範圍
- 真實平行執行下 PID 命名空間或 PID 重用的情況。
- cgroup 格式的完整抽查:這輪沒動那段程式,我只讀了 diff。
- 殘留的 RUN 資料夾仍存在時,繼承到殘留環境變數的 shell 會被判為子程序模式,第一次監看就停。要出現這情況,殘留環境變數得連同一天內的暫存資料夾一起殘留,實務上很難發生,我沒有標成發現。

### 三問
- **原問題的修復效果:** 有證據。上面的案例就是同一組輸入,修前後各跑一次。
- **相鄰呼叫路徑:**
  - `_choice_shard_child_env` 把 `os.getpid()` 放進 `LUMOS_CHOICE_SHARD_PARENT`。
  - `_choice_shard_popen` 直接 `Popen`、不經包裝程式、不開新 session,所以子程序的 getppid 就是主程序。
  - `_ChoiceShardWatch.gone()` 用傳進來的 `parent`。
  - 三者互相一致。
- **新發現的修前修後差異:** 沒有新發現。

最嚴重 severity:clean;blocking 共 0 條
