# code-選擇點第四批 r1 收貨紀錄

三席同輪收齊才落地,從逐字稿原樣存。材料 2457 行超過單席上限,拆成程式與測試一包(a)、筆記與帳本一包(b),多派一席整合看 b 包。
收貨:三份引句全錨定、引用位置都存在、已是正規格式;席位沒動 repo(reflog 沒有新動作)。

席:正確性(major,c1、c2)、整合(major,i1–i3)、架構對齊(minor,a1–a4)。同輪有 major,minor 一律折。

## 重現

| 發現 | 怎麼重現 | 結果 |
|---|---|---|
| c1 | 自造 `viewModelScope.launch { items.forEach { if (it.bad) return@launch }; repo.save(items) }` 與 `xs.forEach outer@{ … return@outer … }`,用修前 sbr.yml 掃 | HIT:兩處都零命中 |
| c2 | 修前 ret.yml 掃 `fun empty1(): List<Int> { return mutableListOf() }` 這類 8 行 | HIT:8 行都被命中 |
| i1 | 修前樣本 grep C-79 的 HIT 行,只有 break 與 return;修後樣本上把 continue、return@ 排除掉各一次 | HIT:原樣本沒有這兩種、補後兩種改壞都翻紅 |
| i2 | 讀 Systems/規格閘 那條 WHY 與計劃的 REVISIT 行 | HIT:沒有回頭條件 |
| i3 | 讀 Verification 表格與量法 | HIT:加入後只在閒時量 4 個提交 |
| a1–a4 | 讀被點名的測試與鄰居 | HIT:四處都屬實 |

## 分組與去向

| 組 | 發現 | 一句 | 去向 | 種類 |
|---|---|---|---|---|
| G1 | c1(major) | 跳出標籤指到外層 lambda 也被當成「跳了等於沒跳」 | 折:標籤要等於接這個 lambda 的函式名、而且 lambda 沒自己寫標籤;C-78、C-79 兩份 utils 一起改 | code |
| G2 | c2 | 空的可變集合換成空集合,內容一樣 | 折:List、Set、Map 三列的排除清單都補標準庫的空集合工廠 | code |
| G3 | i1(major) | 不帶大括號的 `continue`、`return@標籤` 沒有測試守 | 折:樣本、樣本標記、合成輸入各補;五種跳出乘兩列全部有 HIT | code |
| G4 | a1–a4 | 測試另寫一套:形狀判準、濾列、取 utils、篩樣本問題 | 折:判準併進 `_cb3_rule_shape`;`_cb4_without` 改走 `_choice_only` 並搬到最早用到的檔;用 `_cb2_util_block`;抽 `_cb4_s5_filter` 加自驗 | code |
| G5 | i2 | 規格閘筆記的舊清單沒東西提醒回頭改 | 折:計劃加一行帶日期的回頭條件 | spec |
| G6 | i3 | 耗時欄寫「每個提交」實際只量 4 個 | 折:20 個提交全部重量(最慢 4.66 秒),表格與量法改寫 | spec |

a1 席位請編排者判要不要升重大:不升。規則形狀照筆記,沒有第二種規則寫法,差別只在測試端判準放三處;已併成一處。

## 出處清單(修前先列)

- G1:sbr.yml C-78、C-79 兩份 utils 與兩條 rule;測試的合成規則 `_cb4_jump_rule`;計劃〈用詞〉;型錄 C-78(C-79 指向上一列);kotlin規則包 第四批 WHY。同形檢查:不帶標籤的 `continue`、`return` 指最近一層迴圈或函式,沒有同樣問題;帶標籤的 `continue@x` 本來就照收。
- G2:ret.yml 三列、測試的合成規則三條、計劃範圍 1 三行、型錄三列。RET 的 Boolean、整數、可空三列比的是字面值,沒有別的空集合寫法。
- G3:C-78、C-79 各乘 break、continue、return、return@標籤、return 值。

## 保留案例

- G1 preserve:`xs.forEach { log(); if (it == 1) return@forEach }`(標籤就是這一層)修前不命中、修後不命中;`x?.let`、`scope.launch(ctx)`、`coroutineScope { … }` 修後不命中。
- G2 preserve:`mutableListOf(1)` 修前修後都命中;`emptyList<Int>()` 都不命中。
- 兩個真實專案全部 `.kt` 重掃:C-74、C-75、C-76、C-78、C-79 命中數修前修後相同。

## 修補自己的驗證

- 測試先補、規則未改時:樣本那支紅(8 行空集合,標籤那幾行也在同一條斷言裡);規則改後 `-k batch4` 339 過 0 紅。
- 逐條改壞 26 處(標籤比對兩份、自己寫標籤的排除兩份、函式名兩種取法各兩份、五種跳出各兩列、8 種空集合)樣本核對全部翻紅;第一次跑時有 4 處存活(直接呼叫的 lambda、自己寫標籤),補樣本後才全紅。
- 輸出量:1000 行早退 C-78 563,106、C-79 521,512 位元組(上限 1MB),命中 1000 處。
- 真編譯:指到外層的標籤原寫法與壞法都編得過、沒有警告;`xs.forEach me@{ if (it == 8) return@forEach }` 報 Unresolved label,證實自己寫標籤後函式名標籤不再指這一層。

## 先查世界

- PRIOR-ART: G1——Kotlin 官方 Returns and jumps(https://kotlinlang.org/docs/returns.html ):隱含標籤就是接 lambda 的函式名;ast-grep 官方 pattern syntax(https://ast-grep.github.io/guide/pattern-syntax.html )與 FAQ(https://ast-grep.github.io/advanced/faq.html ):同名後設變數要比到相同內容、先比到的先綁定。採用:用同名變數比標籤與函式名,不用字面名單。
- PRIOR-ART: G2——PIT 有過濾等價回傳壞法的先例(https://github.com/hcoles/pitest 更新紀錄:1.6.9 起過濾 stream.empty、1.7.3 起過濾 Boolean.TRUE/FALSE),是搜尋摘要看到的,沒有逐字讀原文;它對空清單怎麼做沒查到。採用同一個方向:回傳的本來就是空的就不換。
- PRIOR-ART: G3、G4——專案內既有做法:第三、五批的 `_cb5_s5_filter`、`_cb2_util_block`、`_choice_only`、`_cb3_rule_shape`,照用。
- PRIOR-ART: G5、G6——文件與量測修正,沒有查外部。
