severity: minor

審查席:架構對齊(sonnet)。我沒有在 repo 或別的工作樹改任何檔,也沒有起容器或映像。我沒建 `/tmp/lumos-seat-work/效能假設檔與查詢預算/架構對齊-sonnet`,所以沒有東西要刪。

## 問 1:分層與依賴方向

對齊,有幾處計劃沒講清楚。

- 既有的同類指令都是 `scripts/lumos` 裡的一個 `_xxx_mode` 函式,由 `main` 用 `args.cmd == ...` 分派。
  - 例子:`compose-metrics` 在 `scripts/lumos:93992`,`macrobench` 在 `scripts/lumos:93994`。
  - 有子指令的先例也有:`security list`(`scripts/lumos:92624`)、`android-e2e select`。
  - 新指令 `perf-assume` 分成 check、profile、budget、calibrate 四個子指令,結構一樣。
- 設定檔放 `.lumos/`,既有的有 `.lumos/macrobench.json`(`scripts/lumos:49616`)和 `.lumos/compose-metrics.json`(`scripts/lumos:49388`)。
  - 計劃的 `.lumos/perf-assumptions.json` 位置一致。
  - 那兩個檔是「宣告目錄」的設定,假設檔是專案寫的資料。放哪裡仍對得上,`macrobench-thresholds.json` 也是資料型。
- 轉接只讀專案產生的檔,不呼叫別人,和 `Systems/macrobenchmark-adapter` 與 `Systems/compose-metrics-adapter` 同形。
  - 第三階段的 `--live` 是新做法,放在問 3 談。
- 沒有看到跨層直呼。
- 計劃沒寫新程式放進哪支檔。只能從「`about_code` 列新指令所在的程式檔」推出多半是 `scripts/lumos`,既有同類節點也都這樣列。這屬於 F3 的補寫範圍。

## 問 2:命名與錯誤處理

大體對齊,有幾處和鄰居不一致。

- 結束碼:
  - 鄰居的慣例是設定或格式壞了回 2,訊息前綴「擋下:」、印到 stderr。
  - 例子是 `scripts/lumos:49406`、`scripts/lumos:49410`,以及 `t_macrobench_exit_codes`(`scripts/test_lumos.py:18321`)。
  - 計劃只寫「非零」,沒指定是 2(F2)。
- 輸出旗標:
  - 鄰居用 `--json` 切換文字與 JSON,用 `--repo` 之類的旗標指專案。
  - 例子是 `args.compose_metrics_repo`、`args.as_json`,見 `scripts/lumos:93993`。
  - 計劃的 profile 一律輸出 JSON,沒有說明旗標(F3)。
- 設定檢查:
  - `macrobench` 的設定自檢是 `--check-config` 旗標(`scripts/lumos:93994` 一帶)。
  - 計劃另開 `check` 子指令,命名風格不同,但結構沒問題。
- 子指令說明:
  - 既有的指令說明表在 `scripts/lumos:92328`、`scripts/lumos:92329`。
  - 計劃沒提要登記。
- 外來文字:
  - 鄰居的單一出口是 `_say_block` 和 `_out_clean`(`scripts/lumos:22859`、`scripts/lumos:22869`),macrobench 的訊息用它清外來字(`scripts/lumos:49609`)。
  - 計劃的 S3、S24、S25 用「根本不回顯」處理,比鄰居更嚴。
  - 但表名、欄位名、端點鍵、正規化查詢文字會出現在輸出裡,計劃沒說過不過 `_out_clean`(F4)。
- 測試命名:`t_perf_assume_*` 對 `t_macrobench_*`、`t_csharp_idioms_*`,一致。

## 問 3:第二種做法

整體有交代,另有一處沒講清楚。

- 工具第一次自己連資料庫(`--live` 呼叫 `psql`):
  - 這是專案裡的新做法,但計劃交代得夠清楚。
  - d1 決策有四欄,〈舊否決比對〉講了為什麼這次不同。
  - `Systems/macrobenchmark-adapter` 的舊行「只讀結果檔」已標 `[status:superseded]` 並指到 d1(`Projects/Macrobenchmark退步提醒_計劃.md:87`),「不跑基準」那一半另拆成一行(`:88`)。這部分對齊。
  - 「工具對外呼叫」本身不是第一次,`lint-watch` 已用 `urllib` 和 `curl`(`scripts/lumos:49110`、`scripts/lumos:34516`),`dotnet build` 也有(`scripts/lumos:72036`)。
- 找外部執行檔:
  - 既有有兩種做法。
  - 一是較嚴的 `_lint_wt_resolve_tool`(`scripts/lumos:47333`),它拒絕 PATH 裡的空項、`.` 和相對路徑,也拒絕解到 repo 裡的檔。
  - 二是 `dotnet` 那邊直接用 `shutil.which`(`scripts/lumos:72036`)。
  - 計劃沒說 `psql` 要用哪一種。S23 的測試用「假 `psql`」放在搜尋路徑上,這正是 `_lint_wt_resolve_tool` 設計要防的情境。
  - 這是潛在的第二套找執行檔邏輯,記為 F1。
- 自訂的結果檔格式:
  - 既有轉接讀的都是官方格式,例如 Macrobenchmark 的 `benchmarkData.json`、Compose 編譯器的 metrics。
  - 這份計劃的 `budget --results` 讀的是自己定義的格式(範圍 4)。
  - 檔案形狀(JSON 還是 CSV、外層結構)沒寫,也沒指定寫進哪份格式文件(F5)。

## 問 4:落點

合理,有一個小缺口。

- 新開 `Systems/效能假設檔` 放指令、格式與轉接:對齊。
  - 既有鄰居都是一個轉接一篇節點(`Systems/macrobenchmark-adapter` 69 行,`Systems/compose-metrics-adapter` 50 行)。
  - 節點名沒有 `-adapter` 後綴,但 Systems 裡命名本來就不一致,不列 finding。
- 技能檔那兩節寫進既有的 `Systems/csharp規則包`:合理。
  - 該篇 149 行、`about_code` 列 40 支檔,`skills/csharp-idioms/SKILL.md` 已在其中。
  - 它的 `responsibility` 已逐條列出「技能文件的〈資安分析器配方〉…〈效能證據怎麼留〉」,先例是 `〈效能證據怎麼留〉` 和 `〈指標當驗收證據〉` 已住在這裡。
  - 新增〈照假設檔寫查詢預算〉和〈造一個有鑑別力的測試資料庫〉兩節屬於同一類。
  - 缺口是計劃沒說要同步改那篇的 `responsibility` 逐條列舉,落地時要補,不另立 finding。
- 這一問不需要另開第三篇。

## Findings

F1
severity: minor
blocking: 否
引句:「工具自己呼叫 `psql` 去撈」
file: `scripts/lumos:47333`
計劃沒指定怎麼找 `psql` 執行檔。專案裡已有較嚴的 `_lint_wt_resolve_tool`,另有 `dotnet` 那邊的 `shutil.which`(`scripts/lumos:72036`),兩套本來就不一致。建議在計劃寫明沿用哪一套,免得實作時再長出第三套。
⚠ 鄰居自己兩套不一致,沒有唯一的既有做法可對,交編排者裁。

F2
severity: minor
blocking: 否
引句:「格式錯回非零結束碼;只有提醒回 0。」
file: `scripts/test_lumos.py:18321`
鄰居的設定或格式壞了一律回 2,訊息以「擋下:」開頭印到 stderr(`scripts/lumos:49406`)。計劃的 check 只寫「非零」,其他子指令對「結果檔讀不了」也沒指定碼。應明寫 2,並說明是否沿用「擋下:」前綴。

F3
severity: minor
blocking: 否
引句:「不管來源,一律輸出同樣兩張表(JSON):」
file: `scripts/lumos:93992`
既有同類指令有 `--json` 和 `--repo` 旗標慣例,分派函式叫 `_xxx_mode`,並登記在 `scripts/lumos:92328` 的說明表。計劃沒說程式放哪支檔、旗標是否沿用、說明表是否登記。

F4
severity: minor
blocking: 否
引句:「應 列出那張表與原因並回非零結束碼」
file: `scripts/lumos:22869`
鄰居的錯誤訊息經過 `_say_block` 和 `_out_clean` 單一出口。計劃只對路由鍵、密碼、連線資訊定了不回顯規則,表名、欄位名、端點鍵等其他外來字沒說。這些字是否過 `_out_clean`,計劃沒講。

F5
severity: minor
blocking: 否
引句:「結果檔由專案自己的測試產生(Lumos 不起資料庫、不跑測試),每列:路由樣板、方法、資料量標記(小或大)、這次請求發了幾道查詢。」
file: `docs/lumos-toolchain-knowledge/Systems/macrobenchmark-adapter.md:1`
既有轉接讀的都是官方格式,這份是自訂結果檔格式。計劃只列了欄位,沒寫檔案外層形狀、也沒寫格式說明文件放哪一篇。範圍 5 的技能節與新節點都可以放,但要明寫。

不對齊共 5 條,其中 major 0 條
