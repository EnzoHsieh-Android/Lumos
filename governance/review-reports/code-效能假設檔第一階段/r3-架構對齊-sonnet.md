severity: minor

我補讀了 `r3-pack-code-docs.patch` 與 `r3-repair-review.patch` 的 `scripts/lumos`、參數登記、測試檔、技能檔與系統筆記各段。修補寫法一律對照 `scripts/lumos` 裡的既有同類函式。修前、修後兩版取自 b2a99a697 與 d06de493b,在臨時目錄對跑。

### 問 1 分層與依賴方向
對齊。
- perf-assume 那一段仍是一組 `_pa_*` 私有函式,由 `_perf_assume_dispatch`(`scripts/lumos:51069` 附近)分派,跟 `_android_e2e_dispatch` 同一種做法。
- 修補只換了它所呼叫的共用工具,都是既有的:
  - `_path_special_chars`(`scripts/lumos:62089`)
  - `_secinv_json_loads` 的選用參數
  - `_out_clean`、`_say_block`、`_json_text_escaped`
- 沒有直呼別的功能的內部函式。
- 旗標改成各子指令各自登記,在 `scripts/lumos:94182` 起的迴圈裡。這跟 `android-e2e` 的巢狀子指令(`aej.add_argument(...)`)一樣,各子指令只登記自己用的旗標。
- 用不到的旗標改走全專案同一個解析器出口,訊息在 `scripts/lumos:93182`。分派函式不再自己另寫一套判斷,修前那個第二種做法已經被移除。

### 問 2 命名與錯誤處理
對齊,另有一個小的內部不一致,見 F1。
- 問檔案在不在改用 `os.lstat` 並接 `(FileNotFoundError, NotADirectoryError)`,跟 `scripts/lumos:46208` 同形。其他 OSError 走「擋下:」回 2。
- 髒字判斷改成 `len(s) > _PA_NAME_LEN or _path_special_chars(s)`。`_json_special_re` 與 `_json_text_escaped` 用的是同一組 `_PATH_SPECIAL_CATS`,所以這是同一組字元類別。
- 提醒前綴改成看級別與子指令(`kind == "budget"`)。budget 的兩種提醒碼 over-limit、grows-with-data 的訊息都自帶「依假設成立」,不會漏前綴。
- `_pa_emit` 的結束碼、標準輸出走法和 `--json` 外殼鍵(`version/kind/basis/findings`)沒有變動。
- 旗標改成各子指令各自登記後,`--json` 對 profile 不再收。技能檔與測試都已寫明 profile 只印 JSON、加 `--json` 回 2。

### 問 3 第二種做法
沒有引入第二種做法,也沒有重寫已有的工具函式。逐項搜過:
- 髒字判斷:改成重用既有謂詞,修前自己組的 `_pa_name(s) != s or _json_special_re()` 已拿掉。
- 偏斜精確加總 `_pa_sum_le_one`:`scripts/lumos` 其他地方沒有 Decimal 加總的函式(grep `decimal` 只有 perf-assume 這段),不是重寫。它用函式內 `import decimal as _d`,跟同段 `import datetime as _dt` 的寫法一致。
- 則數上限:`_PA_FINDINGS_MAX` 由 check 與 budget 共用同一個常數,沒有另立一個。
- 相關回指改成只轉一次集合,是 `_pa_validate` 內部的區域變數,不是新的工具函式。
- 技能檔長例子放範本檔,見上一份報告的結論和下面的 F1。

### 修補鏡頭:原問題(repair)與須維持行為(preserve)的對跑結果
做法是用 `python3.14 <兩版取出的 lumos> perf-assume <子指令> --repo <臨時專案>` 跑,以下是已驗的主張。

| 主張 | 輸入 | 修前 | 修後 | 結論 |
|---|---|---|---|---|
| ① 回指檢查不是平方級 | 3 萬欄各指向同一欄 `zz`,`zz` 清單列 3 萬欄(2.9 MB) | `check` 回 0,5.8 秒 | `check` 回 0,1.4 秒 | 修後明顯較快,兩版都沒有發現 |
| ② budget 套同一個則數上限 | 1500 個端點各自量到次數隨資料量增加 | 3000 則全列,回 0 | 1001 則(1000 則提醒加一則說明「還有 2000 則沒列」),回 0 | 已修復 |
| ③ 偏斜加總略大於 1 | `[0.5, 0.5000000000000000000000000000001]` | 回 0(放行) | 回 2(格式錯) | 已修復 |
| ③ 單一值略大於 1 | `[1.0000000000000000000000000000001]` | 回 0 | 回 2 | 已修復 |
| ③ 合法加總 | `[0.5, 0.5]` 與 `[0.5, 0.4999999]` | 回 0 | 回 0 | 照樣放行 |
| ③ 位數過多 | 1100 位小數 | 回 0 | 回 2 | 這是修補新增的行為,見測試裡的取捨 |
| ④ 用不到的旗標 | `check --source assumptions`、`profile --json`、`budget --source assumptions` | `擋下:perf-assume check 用不到 --source`,回 2 | `擋下:不認得這幾個參數:--source assumptions。`,回 2 | 已改走全專案同一句 |
| ⑤ 目錄無權限 | `.lumos` 權限設為 000 | `這個專案沒有效能假設檔`,回 0 | `擋下:效能假設檔讀不了:沒有權限看它在不在(所在的目錄進不去)`,回 2 | 已修復 |
| ⑥ 時間窗補零 | `--window-seconds 0900` | 回 0(收) | 回 2 | 已修復 |
| ⑦ 極端年份 | `confirmed` 為 `0001-01-01` | 回 2,訊息沒講原因 | 回 2,訊息加了「年份太接近西元 1 年或 9999 年的也不收」 | 已修復 |
| ⑧ 表名叫「依假設成立」 | 該表過期 | 輸出無前綴 | `提醒:依假設成立:…` | 已修復 |
| preserve:正常假設檔 | 最小例 | 三支指令輸出相同 | 三支指令輸出相同 | 輪廓裡只有時間戳不同 |
| preserve:端點鍵髒字判斷 | 零寬、方向覆寫、分行字元(U+2028)、孤立代理字元、131 字長鍵 | 回 2 | 回 2 | 判斷一致 |
| preserve:剛好 100 字的鍵 | 路由 100 字 | 回 0 | 回 0 | 判斷一致 |
| preserve:專案目錄不存在或 `.lumos` 是檔 | (用修補的測試檔核對,沒有自己實跑) | 當沒有假設檔 | 當沒有假設檔 | 未獨立驗,依測試 `t_perf_assume_r2_small_edges` 的聲明 |

- ⑨、⑩ 是技能檔的字面核對:主張是過期提醒只對假設與估算,以及技能檔本體回到 700 行以內。我查到 `SKILL.md` 現在 693 行,文字也有「量過的不提醒」。
- ⑨、⑩ 沒有做修前修後的行為對跑,因為這兩條只改文件。
- 以上各列的「修前」在 b2a99a697,「修後」在 d06de493b。
- 沒驗的有四項:
  - 具名管道擋下。
  - 專案目錄不存在的回 0。
  - 結果檔的路由髒字略過列。
  - `profile` 的 `--source` 缺漏訊息。
  
  這些我沒自己跑,沒有證據,不下結論。

### F1 範本檔開頭的說明沒跟著更新,T3 的性質與檔案宣稱的定位不一致
severity: minor
blocking: 否
引句:「這一節不是資安檢查,型錄的〈資安涵蓋〉不會指過來。」
file: `skills/csharp-idioms/test-templates.md:3`
file: `skills/csharp-idioms/SKILL.md:10`

- 範本檔第 3 行仍寫「之後再有 C# 的行為測試範本就接著編 T2」。T2 早已存在,T3 又是型錄不會指過來、性質不同的用法說明,開頭說明跟檔案現況對不上。
- 下一個接手的人在「T<n> 是型錄指過來的行為測試範本」與「T3 其實是用法說明」之間要猜。
- 歸因:有證據的修復回歸。T3 是第二段(搬例子)新加的。我用 `git show ea3e31a15:skills/csharp-idioms/test-templates.md` 與 `d06de493b` 的同一檔比對:修前只有 T1、T2,修後多出 T3。
- ⚠ 交編排者:要不要為這類用法與例子另開一支參考檔,專案沒有明文規定。鄰居的做法是 `security-scans.md` 按主題分檔,Kotlin 的 `test-templates.md` 全是測試範本,所以我不硬判成第二種做法。

### 未驗範圍
- 我沒有改壞任何一行 `scripts/lumos` 去驗測試會不會翻紅,作者宣稱的「24 處改壞全翻紅」不採信也不駁。
- 我沒有跑 `t_perf_assume_*` 測試。
- 沒有對 `.lumos` 帶 NUL 字元的路徑做實測,`os.lstat` 對 NUL 會丟 `ValueError`,而修前的 `lexists` 會吞掉它。這條沒有輸入重現手段(命令列參數放不進 NUL),所以不列發現。

不對齊共 1 條。
