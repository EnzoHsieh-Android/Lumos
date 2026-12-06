severity: minor

我讀完 `r2-pack-C1.patch`、`r2-repair-C.patch`、`r2-repair-T.patch` 和案例表。規則包在修前 07e659930 與修後 beffb40f6 各解到我自己的臨時目錄,用 ast-grep 0.51.2 對同一批 .cs 樣本實掃。我找到 2 條 minor,沒有 major 或 blocker。

## 整體結果
- 規則包自檢 `check.py --choice-pack ...(--sample-ext .cs)` 在修後版本是「選擇點表 47 列,乾節點規則 3 列,問題 0 個」,rc0。
- `t_cs_choice_r1fix_serilog_arid`(9 項)與 `t_cs_choice_r1fix_named_out_arg`(2 項)修後全綠。
- 這兩支測試的判準是獨立的。測試只靠真的 ast-grep 命中位置判斷,不抄實作。我把兩條規則的修補退回修前版本實掃,測試要的結果都變紅(見 G5、G6 的修前欄),所以它們抓得到改回去。
- 修前 → 修後的規則檔差異只有 `arid.yml`(多一條 Serilog 樣式)和 `error.yml`(out 引數排除多認具名前綴)。api、sbr、ror 等規則兩版一樣,所以我對它們的行為證據是「兩版輸出逐行相同」,不是修補效果。

## finding

**1. CA-1 的 Serilog 認法漏掉 `Log.ForContext<T>()` 鏈,日誌呼叫仍被當成可刪的陳述**
severity: minor
- blocking: 否
- 引句:「Serilog 的等級方法(Verbose…Fatal 與帶等級參數的 Write;靜態 Log 與 ILogger 介面同名):接收者照上一行的字表,另認 Log.Logger、Serilog.Log」
- 失敗場景:輸入 `Log.ForContext<A>().Information("x");`。呼叫文字以 `Log.ForContext<A>()` 開頭,不符 `^(Serilog\s*\.\s*)?...(Verbose|...)\s*\(`,CA-1 不命中,CS-15 照樣挑它(L16)。
- 後果:刪掉這句日誌,測試一定不紅,於是報「存活」,是假警報。`Log.ForContext<T>()` 是 Serilog 很常見的寫法。型錄 CA-1 的文字也沒有宣稱涵蓋它,所以這是修補範圍之外的空缺,不是修補寫錯。
- 歸因:有證據的原有漏查。修前、修後同一輸入都是只中 CS-15(`p1.before.txt` 與 `p1.after.txt` 的第 16 行一致)。
- file: `configs/ast-grep/csharp-choice/rules-arid/arid.yml:22`

**2. CA-1 的 `Write` 太寬,接收者叫 `log` 的一般寫檔呼叫會被當成日誌而不挑壞法**
severity: minor
- blocking: 否
- 引句:「(Verbose|Debug|Information|Warning|Error|Fatal|Write)\s*\(」
- 失敗場景:輸入 `log.Write(stream);`(`log` 是自己的 StreamWriter 之類)。修後 CA-1 命中第 22 行,CS-15 的候選被乾節點略過。修前不命中,照常挑 CS-15。
- 後果:真有行為的寫檔陳述失去被檢查的機會。只會少報,不會多報。
- 歸因:有證據的修復回歸。同一輸入修前不中、修後中。這是型錄「接收者叫 `log`」加上 `Write` 的取捨,所以降到 minor。
- file: `configs/ast-grep/csharp-choice/rules-arid/arid.yml:22`

## 兩種結果分開報

repair(原問題的修復效果)的證據欄位是 claim、input、expected、case_source、before、after、attribution。

| 組 | input | expected | before | after | 歸因 |
|---|---|---|---|---|---|
| G5 | 依序放 `Log.Information("x", a);`、`_logger.Information("y");`、`Log.Logger.Error("e");`、`Log.Write(...)`、`Log.Debug("d");`、`Log.Warning(ex, "x");`、`this.log?.Debug("d");`、`Serilog.Log.Fatal("f");`、`_logger.Verbose("v");` | 命中 CA-1 | 全部不命中 | 全部命中(`p4` 實掃:第 2–8 行都中) | 有證據的修復效果 |
| G6 | `Foo(x: out List<int> z1);`、`Foo(  x : out List<int> z2);`、`Foo(@out: out List<int> z3);` | 不命中 syntax-error | 三句都中(誤擋) | 三句都不中 | 有證據的修復效果 |

preserve(正常與相鄰路徑仍成立)的兩版證據如下。

| 組 | input | expected | before | after | 歸因 |
|---|---|---|---|---|---|
| G5 反例 | `Log.CloseAndFlush();`、`report.Error("x");`、`Validator.Error(name);`、`logger.BeginScope(...)`(自己的樣本與 arid.cs) | 不命中 CA-1 | 不命中 | 不命中 | 兩版一致 |
| G5 | `Save(x);` | 照舊挑 CS-15 | 挑 CS-15 | 挑 CS-15 | 兩版一致 |
| G6 | `Foo(out List<int> z)`,以及真的剖錯形狀 `F(a < b, c > d)`、`c >= d`、`c > -d`、`(a) - b`、`(a) && b` | 前者不中,後者照舊中 | 前者不中、後者中 | 前者不中、後者中 | 兩版一致,僅 z1~z3 差異(上表) |
| sbr、api 全體 | `p2` 的 sbr 邊界樣本、`p1` 的 api 樣本 | 沒有行為變動 | | | 兩版輸出逐行相同(`p2.before.txt` 與 `p2.after.txt` 相同,`p1` 只差上面兩組) |

## 三問
1. **原問題的修復效果**:Serilog 乾節點(G5)與具名 out 引數(G6)都有行為證據,見上表。
2. **修補處的正常、錯誤與相鄰路徑**:`Log.Write`、`log.Write(stream)` 與具名 out 邊界已走過,找到的退化只有 finding 2。
   - 以下形狀在兩版都不命中 syntax-error,所以不能算修補造成,也沒有新風險:`out /*c*/ List<int>`、`out` 後換行、`ref List<int>`。
   - 以下是修補之外的觀察,不是 finding:`await Log.Information("z")` 不被視為乾,因為 `has` 只看直接子節點。日誌通常不 await,所以我不報。
3. **新發現的同一案例兩版結果**:finding 1 是兩版相同;finding 2 是修前不中、修後中。

## 其他鏡頭

**sbr.yml(CS-15)邊界**
- 區塊唯一一句、只剩註解的區塊、無大括號 if 本體、switch 分段、lambda 與區域函式的唯一一句,都被略過。
- 兩句以上都會挑;await 呼叫會挑;巢狀的陳述與外層呼叫會重疊候選,但那是型錄行為。
- `#if` 底下的陳述沒被挑,屬少報。
- 效能:5000 句呼叫約 0.17 秒,3000 個 if 區塊約 0.14 秒,5000 行 `_logger.LogInformation` 約 0.34 秒,400 層巢狀約 0.04 秒。沒有輸出爆量。

**api.yml 位置限定**
- 以下形狀都照註解行為:`recv?.First().Bar`、`recv?.Foo.First(arg)`、`recv?.Foo?.First(arg)`、`recv!.First(arg)`、`(recv as dynamic).First(arg)`。
- 命中與不命中也都照註解:`recv?.First.Foo(arg)`、`recv.Foo(recv.First)`、`(recv.First)(arg)`。

**pitfalls manifest 4 條**(`scripts/lumos`,以 beffb40f6 為準)
- 第 28388 行 `_kill_src_read`:`with open(path, "rb")`,誤報。
- 第 28399 行 `_kill_src_write`:`with open(path, "wb")`,handle 正確關閉,誤報。
- 第 31071 行:`with open(t, "wb")`,並被 `except OSError` 包住,誤報。
- 第 83066 行 `_choice_sg_rss`:`with open(/proc/.../statm)`,誤報。
- 附帶觀察:`_kill_src_write` 先截斷再寫,中斷時原檔可能被截短,但上層有還原與比對內容的流程。這屬原有設計,不是這包的問題。

**圖譜鏡頭**
- 我這包只有 `rules-*.yml` 與 `samples/*.cs`,沒碰 `scripts/lumos`、`scripts/test_lumos.py`、`check.py`。
- 固定席的 guard-kill、lumos-cli-read、bound-tests-gate、lumos-cli-lifecycle、design-loop、測試假綠形態各節點的合約,都綁在 `scripts/lumos` 或測試檔的行為上,這包不影響它們。
- 規則 yml 只被 ast-grep 讀,`kotlin規則包` 的 check.py 讀表邏輯沒變。
- 殘留段:我在 snapshot 的 `docs/.governance-log.jsonl` 區塊搜過,沒有 residual 相關字樣。這包不產生新殘留,也沒有換編號或改字重問的證據。我沒有逐條翻 `governance/residual-index.json`,這部分屬未判定。

## 未驗範圍
- 沒跑 `lumos` 完整選擇點流程與 `dotnet` 實測。
- 沒審 `scripts/lumos` 與 `test_lumos.py` 的其他 hunk(不在我這包)。
- 沒另外對 Serilog 泛型呼叫 `Log.Information<T>(...)` 驗證:regex 要求名稱後面接 `\s*\(`,依規則推論不中,但我沒實跑。
- 臨時目錄 `/tmp/lumos-seat-work/code-CSharp選擇點回指b/規則包-sonnet` 已刪除。

severity: minor
