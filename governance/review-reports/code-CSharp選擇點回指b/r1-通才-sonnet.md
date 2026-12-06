severity: minor

審查範圍:`r1-pack-C.patch`(csharp-choice 規則包、`samples/`、`check.py` 的改動)。

**未涵蓋與已跑項目**
- 鏡頭 1(pitfalls manifest):未涵蓋。manifest 在 `lumos-seat-staging`,Read 與 Bash 都被 guard 擋下。
- 鏡頭 2(圖譜):派工詞說鏡頭計算超時、沒附固定席節點,所以沒有節點可逐條答。
- 自檢指令跑過:`選擇點表 47 列,乾節點規則 3 列,問題 0 個`,rc=0。Kotlin 的 `check.py --catalog-only` 也是 0 個問題。
- `-k cs_choice_catalog_selfcheck` 14 項全過。
- 另外自寫 `.cs` 用 ast-grep 實跑。涵蓋 `>>`、`>>>`、`>=`、`is >`、`switch >`、`??=`、`a?[0]`、`a?.b?.c`、`x ? y : z`、後綴 `!`、`-a * +b`、巢狀區塊、單句區塊、無大括號 if、switch 分段、lambda 與 `await ...ConfigureAwait`。這些的命中與不命中都符合規則註解與型錄的說法,沒找到會做出錯行為的 major。
- 效能:20000 行、每行多個選擇點的檔,掃描 1.7 秒。

**八個角度的結論**
- 角度①②③(逐行、被刪行為、呼叫者):Kotlin 預設路徑沒有變鬆。`_choice_row_re("C-")` 與舊的 `^\|\s*C-\d+\s*\|` 等價。新參數都有預設值,舊呼叫端 `choice_tables(text)`、`choice_sample_problems(sg, tables)` 的行為不變。`foreign` 判斷只在非預設前綴時才開。
- 角度④(重用):`check.py` 的 `choice_cond_access_at` 與 `scripts/lumos` 的 `_choice_cond_access_at` 內容相同,是兩份。註解說由 `t_cs_choice_edits` 守,講不出具體失敗情境,所以不列。
- 角度⑤⑦(簡化、修的深度):沒找到講得出失敗情境的項目。
- 角度⑥(效率):見第 3 條。
- 角度⑧(慣例):沒找到能逐字引出條文又能指出違反行的項目。

**發現**

1. 乾節點規則 CA-1 不認 Serilog 風格的記錄呼叫。
   - 實跑 `Log.Information("x", a);`、`_logger.Information("y");`、`Log.Logger.Error("e");` 都只命中 CS-15(刪陳述),沒命中 CA-1。
   - 後果:用 Serilog 的專案,每個記錄呼叫都會變成「刪掉這句」的壞法。測試通常不看 log 內容,這些壞法大多殺不掉,產生沒人要補的存活。
   - 型錄 CA-1 與計劃都沒提 Serilog,看起來是漏列,不是刻意排除。
   - 重現:把上面三行放進任何方法,用 `ast-grep scan --config configs/ast-grep/csharp-choice/sgconfig.yml` 掃。
severity: minor
   - blocking: 否
   - 引句:「# 接收者叫 logger、log(可帶底線與 this.)的 Log(…)、BeginScope 不收」
   - file: `configs/ast-grep/csharp-choice/rules-arid/arid.yml:15`

2. syntax-error 規則會誤收「具名引數加 out 加泛型型別」的宣告。
   - 規則只排除 `^out\s` 開頭的引數。`Foo(x: out List<int> z);` 的引數文字以 `x:` 開頭,於是 `List<int> z` 被判成剖錯形狀。
   - 實跑確認它命中 `syntax-error`。依規則檔的註解,與它重疊的選擇點(包括外層那句 CS-15)會被略過。
   - 後果:這種呼叫少一個壞法,屬於漏檢方向,範圍很窄。
   - 重現:`Foo(x: out List<int> z);` 命中 `syntax-error`;沒有 `x:` 的 `Foo(out List<int> z);` 不命中。
severity: minor
   - blocking: 否
   - 引句:「inside: {kind: argument, regex: '^out\s'}」
   - file: `configs/ast-grep/csharp-choice/rules-syntax/error.yml:20`

3. `$A + $B` 這類二元列遇到長鏈運算式,掃描輸出是 O(n²)。
   - 每個巢狀的二元節點都連同整段文字與後設變數輸出。
   - 實測:單一運算式 3000 項的 `a0 + a1 + …`,掃描 0.28 秒,但 `--json=stream` 輸出 170MB。
   - `check.py` 的 `_choice_scan_hits` 用 `capture_output=True` 全吞進記憶體,`scripts/lumos` 的掃描也是同一種讀法。
   - 這是樣式命中設計本來就有的特性,Kotlin 也一樣,不是這次改動才有。不過 C# 這包新增了 `+ - * / %` 五條會吃到,且 `strict` 路徑沒設輸出上限。
   - 條件:只有掃到超長串接鏈(約千項以上)的檔才會碰到,多見於產生碼。
   - ⚠ 未實跑 lumos 端在大輸出下的行為,只量到 `ast-grep` 這端。
severity: minor
   - blocking: 否
   - 引句:「r = subprocess.run([sg, "scan", "--config", str(cfg), "--json=stream", str(target)], capture_output=True, text=True, cwd=str(HERE),」
   - file: `configs/ast-grep/kotlin-android/check.py:1834`

沒有 blocker 或 major。暫存目錄已用 `rm -rf /tmp/lumos-seat-work/code-CSharp選擇點回指/通才-sonnet` 刪掉。

最高嚴重度：minor
