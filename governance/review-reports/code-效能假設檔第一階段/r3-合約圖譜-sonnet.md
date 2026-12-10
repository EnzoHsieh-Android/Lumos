severity: minor

這份是整份重交,取代前一份;先前的 F1 保留,另加 F2。

我這次讀完了 `r3-pack-docs-plans.patch` 的所有檔案區塊,也讀了修補差異裡技能檔與範本檔的兩段。含 ARCHITECTURE.md、兩篇計劃、`Macrobenchmark退步提醒_計劃.md`、五篇系統筆記、04 手冊、INDEX、reference、技能檔與範本檔。修補差異裡 `scripts/lumos` 與 `scripts/test_lumos.py` 的 hunk 沒有逐行讀,我另以 diff 比對修前、修後的函式清單。

### F1 系統筆記的責任範圍沒列到新搬進來的 T3
severity: minor
blocking: 否
引句:「與測試範本(T1 端點授權、T2 資源擁有者,含 T2 的〈再收一種:破壞測試證據〉)」
file: `docs/lumos-toolchain-knowledge/Systems/csharp規則包.md:6`

- **內容:** `Systems/csharp規則包` 把 `skills/csharp-idioms/test-templates.md` 列為自己的家,但範本只點名 T1 和 T2。這一輪新增的 T3 沒被點名。
- **為何是 minor:** 照文件做不會出錯,算措辭精度。
- **歸因:** 有證據的修復回歸。T3 是這次搬動才進範本檔的,修前沒有。這條只靠讀 patch,沒有跑兩版對照。

### F2 筆記寫了三個 JSON 出口,程式只有一個出口函式
severity: minor
blocking: 否
引句:「[[Systems/效能假設檔]] 的三個 JSON 出口也用它;不給參數時行為不變」
file: `scripts/lumos`(修後版的 `_pa_print_json`,函式說明自己寫「三個子指令寫 JSON 的單一出口」)

- **內容:** `Systems/loop-retro` 的 WHY 寫成「三個 JSON 出口」。實際上只有 `_pa_print_json` 一個出口函式,三個子指令共用它,呼叫處有 check/budget 共用的 `_pa_emit` 與 profile 兩處。
- **接手風險:** 接手的人會去找三個呼叫點,找不到。
- **同族(測試):** 測試 `t_perf_assume_dirty_endpoint_keys` 的說明也寫「三個寫 JSON 的出口」,它實際只驗了 check 與 profile 兩條路徑。budget 走 `_pa_emit`,同一個出口。
- **歸因:** 未判定。這是修補前後都可能存在的措辭問題,我沒取修前版的筆記對照。

### 已驗項目

**1. 頂層命令數(ARCHITECTURE.md)**
- 修前版 `lumos --help` 數出 104 個,修後 105 個。
- ARCHITECTURE.md 三處與 reference.md 兩處都寫 105。
- `python3.14 scripts/test_lumos.py -k command_count` 為 6 passed、0 failed。
- INDEX.md 長 4499 字,上限 4500,守衛測試的條件是小於或等於 4500。
- 04 手冊與 reference 新增的表格列,直線字元數與鄰列一致,沒有撐破。

**2. 系統筆記 `效能假設檔.md` 的九行 WHY 與 `[test:]`**
- 九個測試名全部存在。
- 逐一打開讀過,測試都確實守那句話:
  - `t_perf_assume_budget_over_limit_reminds`:守 budget 的提醒帶「依假設成立」、結束碼 0。
  - `t_perf_assume_check_number_and_date_validity` 與 `t_perf_assume_io_edges`:守 1e999999 擋下與算術例外歸成擋下。
  - `t_perf_assume_unused_flag_rejected`:守旗標各自登記後的擋下。
  - `t_perf_assume_r2_linear_shapes`:守四萬項回指在 3 秒內、budget 套 1000 則上限。
  - `t_perf_assume_r2_small_edges`:守 1000 位加總的精確比對、目錄進不去回 2。
  - `t_perf_assume_not_regular_file_blocked`:守具名管道回 2、不卡住。
  - `t_perf_assume_dirty_endpoint_keys`:守髒字整類當格式錯。
  - `t_perf_assume_correlation_scale_and_cap`:守同名只看一次、跟自己相關算沒成對、1000 則上限。
- 常數與 WHY 內容對得上:`_PA_NUM_MAX` 為 10 的 15 次方、`_PA_SUM_PREC` 為 1000、`_PA_FINDINGS_MAX` 為 1000、`_PA_CAP` 為 4 MiB、`_PA_NAME_LEN` 為 120。
- 其他系統筆記的新增 WHY(`android-e2e-acceptance`、`安全證據閘`)所指測試存在,也守該句說的事。`安全證據閘` 那條「不給參數時行為不變」由 `t_perf_assume_r1_small_edges` 驗。
- 指向 `Projects/效能假設檔直接取數與校正_計劃#d1` 的決策 d1 確實存在。

**3. 計劃條款與預期值表(修後版實跑)**
- 我跑了第一階段約 50 列,結果全部與預期一致:
  - 輸入與格式類:S1、S2、S3、S4、S5。
  - 擋下類:S27。
  - 格式與邊界類:S28 的負數、日期、`peak_rps`、`engine`、路由寫法。
  - 輪廓類:S6、S7,含六個端點 600、150、60、15、30、30 與預設 86400 秒。
  - 預算類:S8、S9、S10、S29。
  - 訊息清理:S37。
  - 讀檔規則:S45 的 BOM、二十萬層巢狀、5 MiB、NaN、5000 位整數、`2e6`。
  - 輸出分流:S46、S49。
- S20 的三支指令無假設檔時各一行、結束碼 0。`profile` 的說明行走錯誤輸出,與 S46 一致。
- 條款編號分屬兩篇計劃,沒有重複。第一階段每條條款都有預期值列,兩篇計劃的條款加起來涵蓋 1 到 49,只缺 S43。S43 在兩篇與計劃正文裡都沒出現。這與計劃寫的搬走清單一致,不算矛盾。
- 計劃用的代號清單與程式一致,沒有多或缺。

**4. 〈要人裁〉第 18 項與〈審計修正紀錄〉代碼審 r2 段逐句對**
- 解析器統一擋下:`check --window-seconds 60` 回 2,訊息是「擋下:不認得這幾個參數:--window-seconds 60」。
- 時間窗補零:`05` 被擋,`999999999` 放行,`1000000000` 擋下。
- 目錄進不去:`check` 與 `profile` 都回 2。
- 專案目錄不存在,或 `.lumos` 是檔案:照舊當沒有假設檔,回 0。
- 技能檔寫的過期提醒只對假設與估算:我用 `measured` 加很舊的日期實跑,沒有提醒。
- 放行與不報的項目與程式一致:U+3164、U+2800、`#`、`//`、`{}`、空表名都不被擋;全形與上標數字會被當成純數字段而提醒。
- r1 段「年份太極端也不收」屬實:0001-12-31 擋下,0002-01-02 放行,未來年份走「晚超過一天」。
- 〈要人裁〉第 17 項「沒有假設檔又沒給 `--results` 時 budget 回 2」我實跑屬實。
- r2 段與 r3 計劃寫的行數:技能檔 693 行屬實,修後 `-k csharp_idioms` 為 893 passed、0 failed,`-k perf_assume_section` 為 19 passed、0 failed。

**5. 搬例子這件事**
- 技能檔本體的行數、「指到範本檔」的字面、範本檔 T3 兩段 JSON 與測試範例,與計劃 S11 條款、預期值列和測試斷言一致。
- 我把 T3 兩段 JSON 原樣餵給三支指令,結果與文字相符。`check` 回 0 且無輸出,`profile --json` 回 2,`budget` 回 0,`--json` 都收。
- 範本檔 T3 提到的 `CommandCounter` 與 `RunAsync`,技能檔〈效能證據怎麼留〉裡都有定義,回傳形狀也對得上。
- `-k templates` 為 422 passed、0 failed,`-k security_catalog` 為 19 passed、0 failed。

**6. 兩篇計劃之間**
- 沒有互相矛盾,也沒有指向不存在的段落。
- 範圍 9、10、12、13 與拆出時留下的接縫都有對應。被兩篇共用的 S20、S27、S37、S45、S46、S49,在拆出的那篇裡也寫明由原計劃擁有。

### 圖譜鏡頭(派工詞尾端自動附加的固定席筆記)
我對照修前、修後 `scripts/lumos` 的 diff,函式層級的改動只有新增的 perf-assume 段、`_secinv_json_loads` 加選用 `parse_float`、`_json_text_escaped` 加選用 `default`、`HELP_WHEN` 加四條、`main` 加解析與分派。

| 固定席節點 | 判定 | 理由 |
|---|---|---|
| lumos-cli-read(search 預設排除 superseded) | 不影響 | 沒動 search 的過濾與排序程式。 |
| guard-kill(rc 優先序、`--json` 純度) | 不影響 | 沒動 guard 這條線。 |
| bound-tests-gate | 不影響 | 沒動閘邏輯。新增測試不改既有綁定。 |
| lumos-cli-lifecycle(re-inject 位元組相等) | 不影響 | 沒動 re-inject。 |
| 測試假綠形態(還原翻紅釘要配前置斷言) | 不影響 | 新測試帶「★前置★」斷言。例如 1e999999 確實換進去、T3 一節確實存在。 |
| pitfalls-code-loop、loop-convergence-recording | 不影響 | 沒動 pitfalls 或收斂記帳。 |
| design-loop(計劃條款需有存在的綁定測試) | 不影響 | 第一階段條款的測試都存在。第二階段條款的測試名指不到,計劃已寫明規格閘只提醒。 |

殘留問答(這次新增的殘留):
- 修前到修後的範圍內,`governance/residual-index.json` 零變更。
- `docs/.governance-log.jsonl` 新增的 45 行裡沒有任何 residual 條目。
- 所以沒有換編號、改字重問或第二個代理被當成另一個代理的情形。
- 這條只能由差異推得,派工詞附的殘留清單本身標示算不出來。

### 三問
- **① 原問題(repair)的修復行為證據:** 我實跑確認的有解析器統一擋下、補零不收、目錄無權限回 2、年份極端訊息、過期只對假設與估算、行數 693。回指線性、budget 發現上限、偏斜加總三項,我只讀了測試與斷言,沒自己用大輸入複跑。
- **② 修補處的正常、錯誤與相鄰路徑:** 上面兩個小節的實跑都成立。具名管道的實跑沒做,這台機器沒有 `timeout` 指令,只讀了測試。
- **③ 新發現同一案例在修前、修後各是什麼結果:** F1 和 F2 都是措辭問題,我沒有取修前版的筆記對照,所以標為未判定。

### 未驗範圍與備註
- 沒做的驗證:
  - 第二階段的預期值列(S12、S13、S14、S15、S21、S30)沒跑,因為程式還沒實作。
  - 修補差異裡 `scripts/lumos` 與 `scripts/test_lumos.py` 的程式 hunk 沒有逐行讀。
  - 程式碼審 r1 與 r2 段寫的「改壞驗證」次數,我沒重做。
- 順帶觀察,不算發現:`Macrobenchmark退步提醒_計劃.md` 的 `updated: 2026-10-21` 落後 git 最後改動約 49 天。這只會觸發體檢的「只列出、不擋」提醒,兩篇效能計劃只落後一天,不在列出範圍。
- 臨時目錄已用 `rm -rf /tmp/lumos-seat-work/code-效能假設檔第一階段/合約圖譜-sonnet` 刪除。

共 2 條,最高 minor。
