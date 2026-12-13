# r1 收貨紀錄

preflight-4: ran

## 前掃(haiku 一席,固定清單四項)

命中 10 項,全部直接修真檔(沒有動到裁定,不升級成正式 finding):

- 未定義的詞 3:收手判斷有兩道而〈實測〉只寫一道 → 兩道的式子都寫進〈實測〉;「型別表」沒指名 → 寫明 `_GOV_FIELD_TYPES` 與 `_situation_rule_event_parts`;覆蓋初始化腳本版本沒指名 → 補 `_CHOICE_COV_INIT_VER`。
- 壞引用 2:REVISIT 指到 S11、應是 S12 → 改;S12 裡的 S14、S6 是實驗專案計劃的條款號 → 寫明是哪份計劃的。
- 範圍自相矛盾 3:〈白話〉「一點進度都留不下來」與〈為什麼〉「只有兩支」打架 → 改成每次多兩支;〈實務隱患〉首句「只會變嚴」與同段承認的放寬打架 → 改寫;「最多一半時間」漏了只補覆蓋回指的例外 → 補。
- 語意宣稱 2(修改前 → 後):
  - 前:「續跑快取永遠只有兩支,重跑幾次都一樣」。查到:`_KillCovBase.cached` 命中的會進基準、`_kill_measure_singles` 跳過已有基準的,所以每次呼叫新量兩支、快取每次多兩支。後:「每次呼叫只新量兩支就收手(已在快取的沿用),續跑快取每跑一次只多兩支」,並註明這是讀程式推的、實跑核對放 S8 與 S12。
  - 前:「做完才清舊資料夾」。查到:`_choice_cov_dir` 現在拿到資料夾就呼叫 `_choice_cov_prune`。後:寫明要把這個呼叫移到複製之後。
- 另補:〈用詞〉寫明 `_clause_body_of(line, keep_code=True)`。

機械排乾:refcheck 1 條宣稱、0 不存在;prose-lint 0;pitfalls --check 有節。

## 收貨(六席,2026-12-12)

- 六份席報告從逐字稿原文存檔(完成通知會把角括號轉成跳脫字);正確性、整合、資源併發、回滾四份跑過 `lumos report-normalize --write`(只把等級那一行搬成獨立行,不改內容)。
- 收貨三道:quote-check 六份全數錨定;refcheck 六份 0 不存在、0 超出行數;seat-check 六份都只有一條觀測(報告沒寫出快照檔名,引句都錨在快照上)。`git status` 與 `git reflog` 確認工作目錄沒被席位動過。
- 條數(機器數每份的 severity 行、扣掉檔首那一行):正確性 8(major 4)、邊界 12(major 5)、整合 5(major 1)、資源併發 5(major 3)、回滾 6(major 4)、架構對齊 4(major 1);合計 40 條、major 18。

發現編號:c=正確性、b=邊界、i=整合、r=資源併發、k=回滾、a=架構對齊,數字照各份報告裡的順序。

## 機械重現(編排者自己跑)

| id | 指控 | 怎麼試 | 結果 |
|---|---|---|---|
| c1 b3 | 預期值表 S2 的排序寫錯,照算法是 S1、S3、S2 | 用原稿的切法離線算三條對條款文字的 Dice | HIT:S1 0.6471、S2 0.0625、S3 0.0645,S3 在 S2 前;原稿寫 [S1, S2, S3] 是錯的。全形輸入在原稿裡被打成半形、`.upper()` 對沒有英文字母的字串無效,也成立 |
| a1 c7 b2 | 另寫切詞跟既有的 `_rank_tokenize` 重複;空白標點沒定義 | 讀 `_rank_tokenize`;改用它(先 NFKC)重跑兩個真實案例 | HIT:既有函式同一套切法,漢字以外的字元天然是分隔。改用後 Kotlin 正解 0.37 對 0.19 排第 1、C# 正解 0.26 對 0.24 排第 1,名次不變 |
| c3 b4 | 測試判法會把正式程式當測試 | 呼叫 `_choice_is_test` 餵 `app/src/main/kotlin/com/acme/testing/Fixtures.kt`、`.../spec/Rules.kt`、`.../A.kt` | HIT:前兩個回 True、第三個 False |
| c2 | 沿用快取會連綠基準一起沿用 | 讀 `_KillCovBase.cached` | HIT:命中快取時把那支的基準 setdefault 進 baselines |
| r3 | `--reach-only` 用光時限後分析一律判時間不夠 | 讀 `_KillPrep._analyze` 開頭的時間門 | HIT:剩下的時限少於「分析上限加一支平均」就回「時間不夠」 |
| i1 | 既有測試的「過期」案照新規則會翻 | 讀 `t_situation_rule_point_parent_from_reach` 那一案 | HIT:那一案只把 cov_sha 改成 16 個 0、其餘照抄,照原稿規則是「程式那一半沒變」 |
| k4 i1 | 舊計劃 S5、S7 與綁定測試釘著舊行為 | 讀舊計劃兩條定義行與兩支測試的斷言 | HIT:兩條都寫「應 寫成最後一條頂層條款…no-reach / no-scope」,測試斷言 rc 0 |
| c4 | 空字串指紋的事件會被當成可用 | 讀 reach 事件寫入處與原稿〈用詞〉 | HIT:算不出指紋時記空字串,原稿三個條件沒排除它 |
| b1 | S8 夾具「只夠兩三支」做不出多於 2 支 | 照一半規則手算 | HIT:要量到 3 支,進入時剩下的時限得落在 4 到 6.5 支的時間之間,原稿沒定數字 |
| r1 c5 | 建議的時限值在一半規則下仍量不完 | 手算 | HIT:量基準只能用一半,加上估計還要的秒數不夠 |
| b5 r2 k1 k2 等 | 沿用快取的複製、併發、溯源、開關 | 沒有逐條實跑(邊界席自己也標了未實跑) | 不需要:整項拿掉(見下面第三組),不靠這幾條各自成立與否 |

沒有重現不到而不採信的發現(refuted 0 條)。

## 判讀與分組(依根因)

1. **排序的切法與預期值**(a1、c1、c7、b2、b3):全折。改用既有切詞加 NFKC;S2 的例子換成分數拉得開的三條並實算;全形案例真的寫全形。
2. **過期回指怎麼用**(k3、c4、b6、b7、i4、a2、a4):全折。席位給的判準有兩種(回滾席:一律擋下請人指定;或把新欄位接進統計),自己重想一遍:原稿第三條 WHY 說「提示在無人看顧時沒人讀」,第一條卻靠一行提示自動帶,自相矛盾——採「只列不帶」,連帶不需要新帳欄(b7、a4、i4 的統計白名單問題一起消失)。c4 的初始化腳本版本那一半帳上偵測不到:自動帶拿掉之後它只影響列給人看的清單,寫進〈實務隱患〉與〈不做〉。
3. **只差測試檔時沿用覆蓋快取**(c2、c3、c8、b4、b5、b10、r2、r4、r5、k1、k2、k5、i5 的沿用那一半):全折,折法是整項拿掉、列為後續。13 條裡 7 條 major,各要一個新機制才補得起來(基準不沿用、測試判法另寫、原子複製加完成標記、分片鎖、帳上逐筆標記、開關);派工原話是「時限或增量量測要處理」,時限那一半由範圍 4 處理。
4. **量不完繼續量**(r1、r3、b1、b9、c5):全折。一般跑法與只補覆蓋回指用同一條一半規則;訊息改估「還要跑幾次」、不給精確時限值;「一半」抽成小函式用假時鐘測(S7 重寫成五案),S8 的夾具定成 6 支、每支 3 秒、時限 19 秒。
5. **舊測試、舊條款與過期文字**(i1、i2、i3、k4、k6):全折。範圍 6 列出要改的兩支既有測試與哪幾案、舊計劃 S5、S7 句尾加取代說明(repo 先例:Android 行為測試那份計劃的 S2)、說明文字清單;補救提示照留並進 S6。
6. **輸出與驗收細節**(a3、c6、b8、b11、b12、i5 的前置那一半):全折。提示走標準錯誤;限量顯示寫成〈用詞〉一條(恰好 5 條、30 個怎麼數、沒有條款時);S11 加 `--branch` 與不帶參數兩案;S12 寫明從哪個提交起、先清快取。

## 先查世界

- PRIOR-ART:(第 1 組)查「Lucene CJKBigramFilter bigram tokenization Chinese」:Lucene 的 CJK 分析器對中文就是相鄰兩字切一段、落單的字照單字出( https://lucene.apache.org/core/8_5_1/analyzers-common/org/apache/lucene/analysis/cjk/package-summary.html )。採用:跟 repo 既有的 `_rank_tokenize` 同一套,直接重用。
- PRIOR-ART:(第 2 組)查「CLI guidelines did you mean suggest closest match」:PatternFly 命令列手冊的錯誤訊息範例是列出「Did you mean」建議( https://www.patternfly.org/content-design/writing-guides/cli-handbook ),Nix 的命令列指引也是列清單( https://nix.dev/manual/nix/2.25/development/cli-guideline );都是列出、不替人執行。採用:過期回指的候選只列不帶。clig.dev 本文這次搜尋沒有抓到對應段落,不引。
- PRIOR-ART:(第 3 組)查「PIT incremental analysis history assumptions limitations」:PIT 文件自承這些最佳化「introduce a degree of potential error」、底層假設「currently unproven」,只認父類別與外層類別這兩種依賴( https://pitest.org/quickstart/incremental_analysis/ );Stryker 增量模式明寫測試檔以外的變動偵測不到( https://stryker-mutator.io/docs/stryker-js/incremental/ )。不採(這次):業界做了也自承有誤差,而我們的版本還多五個自己的洞;排除「連基準一起沿用」這個做法。
- 方向:(第 3 組,同一項裡 major 最集中)要換 — 這次不在這份計劃裡做跨版本沿用,改靠「寫回不必先重量」與「量多少存多少」;來源同上兩個網址。這個換法在派工原話「時限或增量量測要處理」的二擇一之內,無人值守照建議裁。
- PRIOR-ART:(第 4 組)查「Stryker dryRunTimeoutMinutes initial test run timeout incremental resume」:Stryker 對不帶壞法那一輪只給一個可調的絕對時限(預設 5 分鐘),文件沒有講逾時會不會留下進度( https://github.com/stryker-mutator/stryker-js/blob/74bcc74b7fe4ea661c6b466e40f6b88dfdc8320a/docs/configuration.md )。沒有現成的「量一半存起來」做法可借;自己的續跑快取已經有,只差不提前收手。訊息不給精確時限值也是因為查不到站得住的公式。
- PRIOR-ART:(第 5、6 組)文件同步與輸出格式是 repo 內部慣例,沒有上網查;依據是 repo 先例(舊條款句尾加取代說明、提醒走標準錯誤)。
