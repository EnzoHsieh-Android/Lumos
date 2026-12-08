severity: minor

# 架構對齊審查報告(第 2 輪,第 2 版修訂稿)

我對照了 `scripts/lumos`、`scripts/test_lumos.py`,以及圖譜裡的 `macrobenchmark-adapter`、`compose-metrics-adapter`、`csharp規則包`。全程唯讀,沒有動 repo,沒有起容器。

## 問 1:分層與依賴方向

大致對齊,有兩個小缺口(F1、F2)。

- **程式放哪裡**:計劃把程式放進主程式那一支,寫成「一個模式函式、由主入口分派」。這跟鄰居一樣。
  - `_macrobench_mode` 在 `scripts/lumos:50489`,分派在 `scripts/lumos:93994-93996`。
  - `_compose_metrics_mode` 在 `scripts/lumos:49381`,分派在 `scripts/lumos:93992`。
  - 說明表是 `HELP_WHEN`,在 `scripts/lumos:92196`,`macrobench` 與 `compose-metrics` 的條目在 `scripts/lumos:92328-92329`。
- **三個轉接**:都是計劃新做的「轉接」,放在同一個模式函式底下,用 `--source` 切換。這沒有跨層直呼。
  - 設定檔放 `.lumos/perf-assumptions.json`,跟 `.lumos/macrobench.json`(`scripts/lumos:49616`)、`.lumos/compose-metrics.json` 同一種位置慣例。
  - 巢狀子指令也有先例:`cochange rules` 走 `args.cccmd`。
- **新節點的 `about_code`**:計劃的〈落地順序〉寫「`about_code` 列新指令所在的程式檔」,也就是 `scripts/lumos`。`macrobenchmark-adapter.md` 開頭也是這樣列(`docs/lumos-toolchain-knowledge/Systems/macrobenchmark-adapter.md:9-11`)。對齊。
- **外部工具的找法**:計劃沿用「先解成絕對路徑、不收落在專案目錄裡的執行檔」的找法。對應的函式是 `_lint_wt_resolve_tool`(`scripts/lumos:47334`)。
  - 它的別的呼叫端在 `scripts/lumos:83815`,用來找 `ast-grep`。
  - 對齊。計劃只寫「既有那支」,沒點名函式。
- **子程序怎麼開、怎麼收**:這一塊計劃沒有交代是沿用還是新寫,見 F2。

## 問 2:命名與錯誤處理

大致對齊,有兩個小缺口(F3、F4)。

- **結束碼與擋下**:計劃只用 0 與 2,擋下訊息走「擋下:」單一出口。這跟 `_macrobench_mode` 一致:設定壞了就 `_say_block(...)` 加 `return 2`(`scripts/lumos:50500-50502`),`_say_block` 在 `scripts/lumos:22869`。既有的 `t_android_e2e_say_single_exit` 也掃過不准另外印「擋下:」(見 `_out_clean` 的說明,`scripts/lumos:22859-22866`)。對齊。
- **指令命名**:`perf-assume` 的子指令都收 `--repo`、`--json`,跟鄰居的 `--repo`、`--json` 形狀一致(`scripts/lumos:93541-93549`)。
- **外來文字**:計劃寫「一律先過既有那支清外來文字的函式,並截到 120 個字」。主程式裡有三支近親,見 F3。
- **嚴格 JSON 讀法**:計劃要求「同一層有重複的鍵」要擋下。`_macrobench_config` 用的是一般的 `json.loads`(`scripts/lumos:49620`)。計劃要的嚴格讀法,主程式已有一支 `_secinv_json_loads`(`scripts/lumos:7685-7708`),見 F4。

## 問 3:有沒有第二種做法

有一個真正新的做法,而且講清楚了。其餘兩處沒講清楚(F2、F4)。

- **第一次連資料庫**:「工具第一次自己呼叫 `psql` 去取數」是專案裡原本沒有的。我對照過,這一條是對齊的。
  - 理由與邊界:spec 開頭欄位有決策 d1,四欄俱全。內文把舊否決的範圍寫清楚了:不跑基準照舊,只翻「只讀結果檔」那一半。
  - 舊筆記已經處理好:`Projects/Macrobenchmark退步提醒_計劃.md:87-88` 把舊的 WHY 標成 `superseded` 並指到 d1,同時拆出「不跑基準照舊」那一行。
  - 範圍內的防線(寫死的查詢、唯讀寫在交易裡、連線資訊只從環境拿)也都有實驗佐證。
  - 這條我沒有判不對齊。
- **子程序執行器**:見 F2。
- **嚴格 JSON 讀法**:見 F4。
- **一個須提醒編排者的點**:d1 的 `why_chosen` 靠編排者轉述使用者的選項題回覆。計劃自己寫了「待使用者複核」,這不算架構問題,也不列 finding。

## 問 4:落點合不合理

合理,不列 finding。

- **既有那篇**:`Systems/csharp規則包.md` 共 149 行,約 35KB,管 40 支檔。
  - 它的 `about_code` 已經把 `skills/csharp-idioms/SKILL.md` 列為自己管的檔。
  - 內文也明寫 SKILL.md「跟型錄同資料夾所以歸這一篇管」(`docs/lumos-toolchain-knowledge/Systems/csharp規則包.md:8-9`;「檔案與分工」節在 `:99-108`)。
  - 〈效能證據怎麼留〉那一節本來就在這裡,新增三節技能檔文字(照假設檔寫查詢預算、造測試資料庫、拿實測校正)是同一個檔的同一類內容。
  - 這一篇只再補一句責任描述,沒有超出範圍,另開一篇反而會把同一個檔切成兩個家。
- **指令與格式另開一篇**:新開 `Systems/效能假設檔` 管指令與格式,對照 `macrobenchmark-adapter` 與 `compose-metrics-adapter` 各自獨立一篇,對齊。
- **一個小提醒,不判不對齊**:技能節教的是 PostgreSQL 與 psql 角色設定,內容跟 C# 無關。計劃只寫在 csharp-idioms,其他棧(例如 Java、Node 後端)要用時要再抄一份。這是日後的範圍問題,現在專案裡沒有既有做法可對,交編排者知悉。

## Findings

### F1
severity: minor
blocking: 否
引句:「新指令與四個子指令都登記進指令說明表;文件裡寫頂層指令總數的地方跟著改。」
file: `scripts/test_lumos.py:11900-11920`
敘述:計劃的前提過時。既有的 `t_docs_dont_hardcode_command_count` 明令對外文件(README、AGENTS、docs)不准寫死「共幾個頂層指令」,還掃描 `\d+\s*個頂層` 這種寫法。
- 現有的另一支測試只是 `>=60` 的下限(`scripts/test_lumos.py:11739`)。
- 所以「文件裡寫頂層指令總數的地方跟著改」這一步沒有對象,照做還可能踩到那支測試。
- 〈落地順序〉說「數頂層指令總數的那支文件測試……會紅」,也對不上這兩支的現況。
- 修法:把這兩句改成「不新增寫死的總數;要講規模用不隨指令進出而失效的講法」。

### F2
severity: minor
blocking: 否
引句:「每次取數只起一個 `psql` 子程序。固定旗標:不讀啟動檔(`-X`)、不問密碼(`-w`)、安靜、只印資料列、CSV 輸出、出錯就停、錯誤訊息只印五碼錯誤碼。」
file: `scripts/lumos:47381`
敘述:計劃要新寫一個「帶時限、強制結束並等收掉、錯誤輸出要分類」的子程序執行器,卻沒說跟既有的做法是什麼關係。
- 既有的 `_lint_spawn` 是 `scripts/lumos:47381`,它把標準輸出接到檔案、錯誤輸出丟掉、不接標準輸入,所以不能直接拿來用。
- 殺程序群組有 `_kill_proc_group`(`scripts/lumos:29483-29491`)。
- 逾時殺整組的先例是 `_kill_run`(`scripts/lumos:29503`)。
- 開程序時用乾淨環境的做法是 `_choice_shard_scrub_env`(`scripts/lumos:88338`)。
- 計劃只說沿用「找執行檔」那一支,沒說時限與收尾、輸出上限要不要沿用 `_kill_proc_group` 這一套。
- 輸出上限也沒寫:`_lint_wt_fsize_cap`(`scripts/lumos:47355` 一帶)是既有的防子程序無限吐資料做法。
- 這會讓接手的人在「照 lint 那套」與「自己寫一套」之間猜。
- 結構本身沒有跨層,所以判 minor。修法:在範圍 12 補一句「時限、收尾與輸出上限沿用某某函式」,或寫明為什麼不能沿用。

### F3
severity: minor
blocking: 否
引句:「凡是從假設檔、結果檔、量測檔、輪廓檔、資料庫來的名字(表名、欄位名、端點鍵、路由、不認得的鍵名)要印進訊息時,一律先過既有那支清外來文字的函式,並截到 120 個字。」
file: `scripts/lumos:22859`
敘述:主程式有三支近親,計劃沒點名是哪一支。
- `_esc_clean`(`scripts/lumos:22840`)是有損清洗,把控制字元換成空格。
- `_out_clean`(`scripts/lumos:22859`)是它再加清 U+2028 等字元,並拆開 pre-push 的逃逸記號。
- `_kill_esc`(`scripts/lumos:28163`)是無損跳脫成 `\uXXXX`。
- 擋下訊息走 `_say_block` 時已經被包進 `_out_clean`(`scripts/lumos:22869-22871`)。
- 計劃的 S37 只測「不含控制字元、名字被截短」,三支的結果都過得了,所以兩種寫法會長出兩種輸出,也守不住。
- 修法:寫明「訊息走 `_say_block`,名字先過 `_out_clean(…, 120)`」(或 `_kill_esc`,擇一)。

### F4
severity: minor
blocking: 否
引句:「擋下(結束碼 2,訊息印到錯誤輸出、開頭「擋下:」)**:檔案不是合法 JSON、同一層有重複的鍵、最外層不是物件」
file: `scripts/lumos:7685`
敘述:計劃要重複鍵就擋下,但鄰居 `_macrobench_config`(`scripts/lumos:49620`)只用一般的 `json.loads`,不查重複鍵。
- 主程式已有一支嚴格版 `_secinv_json_loads`(`scripts/lumos:7685-7708`),拒絕重複鍵與 NaN、Infinity,正是計劃要的行為。
- 計劃的〈依據來源〉那一列寫了「找外部工具、清外來文字、『擋下:』單一出口都用既有的」,卻沒列這一支。
- 容易有人另寫一份重複鍵檢查。這是「自創而既有已有同功能的工具函式」的邊緣情形,但只是函式層、沒有引入新做法,所以判 minor。
- 修法:在〈依據來源〉那一列補上它,或寫明為什麼不能用。

## 判不準,交編排者

- ⚠ 計劃的〈依據來源〉說「找外部工具……都用既有的」,指的 `_lint_wt_resolve_tool` 名字帶 `lint_wt`(工作樹模式的檢查工具),文件說明也寫「工作樹模式的檢查工具」。
  - 它已有別的呼叫端(`scripts/lumos:83815` 找 `ast-grep`),所以跨用途沿用有先例。
  - 不確定該不該要求改名或抽出共用名。這是鄰居自己的狀況,不是這份設計造成的,我不硬判。

## 起過與移除的容器、映像

沒有起任何容器、沒有拉任何映像。

不對齊共 4 條,其中 major 0 條
