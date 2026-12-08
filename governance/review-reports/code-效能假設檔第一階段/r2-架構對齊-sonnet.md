severity: major

我先檢查了你指定的鎖檔 `4ecf9ce5…json.warming`。它不存在(`ls`、`cat` 都回 No such file),所以沒有鎖要處理,也沒有刪任何東西。

### F1 子指令用不到的旗標另走一套「全部旗標每支都收、分派時再擋」,專案原本的做法是各子指令只登記自己的旗標,不認得的交給統一的解析器擋
severity: major
blocking: 是
引句:「_p = pasub.add_parser(_name, help=_help)       # 四個旗標每支都收,用不到的由分派函式統一「擋下:」回 2(不讓 argparse 吐英文)」
file: `scripts/lumos:94161`(登記處)、`scripts/lumos:51045-51051`(分派函式裡手寫的擋法)
file: `scripts/lumos:94169-94180`(android-e2e 只替每個子指令登記自己的旗標,`aej`、`aes` 各一份)
file: `scripts/lumos:93114`(專案自己的解析器錯誤出口 `def error(self, message)`)

這一條成立,是因為註解寫的理由在這個專案裡是錯的。專案的解析器早就把不認得的旗標轉成中文的「擋下:」並回 2。我在修後版取出的 `scripts/lumos` 上跑了兩條指令:

- 輸入:`python3.14 after.py android-e2e select --results x --repo <r>`
  - 預期:用不到的旗標走專案統一的路徑被擋。
  - 實際:`擋下:不認得這幾個參數:--results x。`,退出碼 2。
- 輸入:`python3.14 after.py perf-assume check --bogus --repo <r>`
  - 實際:`擋下:不認得這幾個參數:--bogus。`,退出碼 2。
- 輸入:`python3.14 after.py perf-assume check --source assumptions --repo <r>`
  - 實際:`擋下:perf-assume check 用不到 --source`,退出碼 2。

同一支 `perf-assume check` 現在有兩種擋旗標的訊息和出口。接手的人要在兩套之間猜。`check --help` 也會列出 `--source`、`--window-seconds`、`--results`,這三個旗標對 `check` 沒用。

所以改法有現成的:照 android-e2e 的寫法,每個子指令只登記自己用得到的旗標,刪掉 `_perf_assume_dispatch` 開頭那段 `given/allowed/extra` 的手寫判斷。

歸因:有證據的原有漏查。我取出修前 `1b361eb33` 和修後 `b2a99a697` 兩版各跑 `perf-assume check --source assumptions`,結果相同,都是「擋下:perf-assume check 用不到 --source」,退出碼 2。這段不是修補造成的。

### F2 自創判斷端點鍵「髒不髒」的函式,專案已有同功能的共用判斷
severity: minor
blocking: 否
引句:「return _pa_name(s) != s or _json_special_re().search(s) is not None」
file: `scripts/lumos:50657-50660`(`_pa_dirty`)
file: `scripts/lumos:62068`(`_path_special_chars`)
file: `scripts/lumos:51083`(`_e2e_relpath_err` 用它擋「控制字元、看不見的格式字元、代理字元」)
file: `scripts/lumos:5574`(`_PATH_SPECIAL_CATS` 的註解寫明這組類別「只有這一份」)

我把全部 0x110000 個碼位逐一代進去比對,單字元時 `_pa_dirty(ch)` 和 `_path_special_chars(ch)` 完全一樣,差異是 0 個。兩者實際只差兩點:
- 長度超過 120 字(`_pa_dirty('a'*121)` 為 True,`_path_special_chars` 為 False)。
- `_out_clean` 會拆開「受波及合約的測試沒過」這類 pre-push 標記字串(`_pa_dirty` 對這串回 True)。這是副作用,不是想要的行為。

類別集合仍然來自同一份單源,所以我判不到「第二種做法」,只是命名與寫法不一致。更貼近專案的寫法是 `_path_special_chars(s) or len(s) > _PA_NAME_LEN`。

歸因:有證據的修復回歸。`diff` 修前與修後的新指令那一段,`_pa_dirty` 是修後才加的(修前版沒有這個函式)。修前版的 `_pa_date` 反而被換成專案既有的 `_secinv_date`,方向對。

### 三問

1. **分層與依賴方向:對齊。**
   - 新碼放在 `_macrobench_mode` 之後、`_android_e2e_dispatch` 之前,不需要圖譜,和鄰居同層。
   - 它呼叫的都是共用底層:`_say_block`、`_out_clean`(它的註解已把 perf-assume 列為共用者)、`_regular_own_fd`、`_read_fd_capped`、`_secinv_json_loads`、`_secinv_date`、`_json_text_escaped`。
   - 沒有碰別的功能的內部函式。對 `_secinv_json_loads` 與 `_json_text_escaped` 只加了選用參數,不給參數時行為不變。
   - 讀檔 `_pa_load` 的做法和 `scripts/lumos:1920` 與 `scripts/lumos:93042` 一致(`_regular_own_fd(follow=True)` 加有界讀)。`_macrobench_config` 用 `Path.read_text`,這是較舊的寫法,兩種並存,我不列為不對齊。

2. **命名與錯誤處理:大致對齊,除 F1 外有一處我判不準(⚠)。**
   - 「擋下:」一律走 `_say_block` 從標準錯誤輸出,和 `_macrobench_mode` 的 `scripts/lumos:50589` 一致,設定壞了回 2,有警告回 0。
   - 旗標名稱前綴 `pa_repo` 與 `pacmd`,對照 `e2e_repo` 與 `e2ecmd`,一致。
   - `--json` 用 `_json_text_escaped(indent=None)`,對照 `scripts/lumos:42320`、`scripts/lumos:77941`,一致。
   - ⚠ 交編排者:`check` 遇到格式錯時,逐筆印「格式錯:…」到標準輸出並回 2,不走「擋下:」。`macrobench --check-config` 遇到同類問題走 `_say_block` 回 2(`scripts/lumos:50589`)。`check` 一次要列多筆發現,專案裡沒有完全對得上的同類指令,所以我不硬判。

3. **第二種做法:有兩處,就是 F1(主要)和 F2(次要)。**
   - 日期驗證已改用既有的 `_secinv_date`,沒有自己再寫一套。
   - 清字串用既有的 `_out_clean`。
   - 小數讀成十進位精確數(`parse_float=Decimal`)是專案原本沒有的數字表示。它是以選用參數加在共用函式上,計劃裡有交代理由,我不列為 finding。

### 已驗的正向主張(repair 與 preserve 分開報)

- **repair,具名管道:**
  - 輸入:把 `.lumos/perf-assumptions.json` 換成 `mkfifo` 建的具名管道,跑 `perf-assume check --repo <r>`。
  - 預期:擋下並回 2,不卡住。
  - 修前版 `1b361eb33`:被 8 秒的 `alarm` 殺掉(rc 142),沒有輸出,代表卡住。
  - 修後版 `b2a99a697`:`擋下:效能假設檔讀不了:檔案讀不了(不存在、沒有權限,或不是一般檔案)`,rc 2。
  - 兩版可以比較。
- **preserve,正常假設檔(最小例):**
  - 修前與修後各跑 `check`,都是 rc 0 且沒有輸出。
  - 修前與修後各跑 `profile --source assumptions`,都是 rc 0,輸出同形狀的輪廓 JSON(開頭都是 `{"version": 1, "kind": "profile", …`)。
  - 兩版可以比較。
- **未驗範圍:**
  - 端點鍵的髒字元與超過 120 字(原問題②)、很長的相關欄位清單(③)、自己相關(④)、空檔提醒(⑤)、文件一致性(⑥)。我只讀了程式差異,沒有逐條跑。這一席只判寫法,這些留給別的席,我標未判定。
  - 我沒跑 `test_lumos.py`,因為這一席不判測試。測試的慣例我只看了 `_pa_run` 對 `_mb_run` 的命名,一致。

臨時目錄已用派工詞第二行的字面指令刪除,只刪了自己那一層,上層仍在。

不對齊共 2 條,其中 major 1 條
