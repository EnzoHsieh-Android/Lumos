severity: minor

### F1
severity: minor
blocking: no
引句:「r = subprocess.run(["git", "-C", str(Path(__file__).resolve().parent), "rev-parse", "--path-format=absolute", "--git-path", "objects/pack"],」
依據:
- **問題**:數連網次數只是輔助線索,但問 git 的這一步沒接住「指令根本跑不起來」的錯誤。
- **對照**:同一支執行器裡性質最像的 `_write_now_file`(`scripts/test_lumos.py:541-549`)遇到 `OSError` 就吞掉,註明寫不進去只少一個線索、不影響測試。新的 `_fetch_pack_dir`(`scripts/test_lumos.py:521-525`)只處理 git 回非 0,沒處理 `OSError`。
- **會怎樣**:機器上找不到 `git` 時,它在第一支測試開跑前就丟 `FileNotFoundError`,整個執行器停掉。
- **影響範圍**:這種機器上多數測試本來就會紅,所以實務影響很小。這是讀程式推出來的,我沒有實跑。
- **建議**:接住 `OSError` 後回 `None`,沿用現成的「不在 git 專案就不數」那條路。

### 三問

**1. 分層與依賴方向:對齊。**
- 兩支新的取數函式與一支列印函式放在 `_write_now_file` 旁邊,屬於執行器本體,呼叫者只有 `main()` 的測試迴圈與 `_fanout_report`(`scripts/test_lumos.py:1001-1019`)。
- 各片寫進自己的機讀摘要,再由 `_fanout_total`(`:884-903`)加總,跟 `failed_names`、`skipped_names` 走同一條路。
- 沒有繞過摘要檔去跨程序傳資料,也沒有新的跨層直呼。

**2. 命名與錯誤處理:大致對齊,只有上面 F1 一處。**
- `_FETCHES`、`_fetch_*`、`_print_fetches` 的命名跟 `_PER_TEST`、`_DURATIONS`、`_fanout_*` 一致。
- 彙總端對形狀不對的值直接略過,跟 `_fanout_total` 原本「只收合格型別」的做法一致。
- 輸出用 `print`,跟鄰居相同。

**3. 第二種做法:沒有引入。**
- 「數 `.promisor` 檔」原本就在 `scripts/lumos_tests/test_068_cap_retro.py:564` 這樣用,執行器本體沒有現成的同功能函式可借。
- 機讀摘要是在原有字典多一個鍵,沒有另開檔案或另一套格式。
- 新測試沿用 `_fan_box`、`_fan_run` 與原本的假測試模式開關,跟 `t_runner_now_file` 同一個寫法。

### 另外核對:會不會讓測試變紅、執行器當掉或被別的工具誤讀

以下都是讀程式核對,沒有實跑。

- **變紅:不會。** 新碼不碰 `FAIL`、`SKIP` 與離開碼。
- **當掉:只找到 F1 那一種情況。**
- **推送前掛鉤:不會誤讀。**
  - 它加總時抓含 `passed,` 的行。新增那行沒有這個字串,測試名也不可能帶逗號。
  - 它列紅的測試抓 `✗ FAILED t_`(`scripts/hooks/pre-push:1082-1084`),新行也不會命中。
- **CI 日誌判讀:不會誤讀。** `.github/workflows/ci.yml` 抓的是開頭 `✗` 或「N failed」,新行都不符。唯一差別是尾端 25 行裡多佔一行。
- **`scripts/ci_all_green.py`:不受影響。** 它只取固定幾個鍵(`:80-94`),多出的 `fetches` 會被忽略。
- **`scripts/cloud_run.py`:不受影響。**
  - 摘要只取 `per_test` 與 `skipped_names`(`:357-364`)。
  - 判紅原因只認 `TIMEOUT`、`EXCEPTION`、`FAILED` 三種標記(`:326-332`)。

**不對齊共 1 條,其中 major 0 條。**

本席沒有建立暫存資料夾(查過,不存在),所以沒有東西要刪;repo 內沒有改任何檔案。
