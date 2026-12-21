severity: major

審查範圍:`r2-repair.patch` 的 `scripts/lumos` 與 `scripts/test_lumos.py` 兩段,逐 hunk 讀完。我在臨時目錄用 `beb37b776`(修前)與 `20054b9ce`(修後)兩份 `scripts/lumos` 做對照。每個案例都在臨時 git repo 裡跑 `python3.14 lumos.<版> test-guard --diff <b>..<h> --json`。臨時目錄與我跑測試留下的 gctl 暫存現場已刪。

## 發現

### F1 跳過呼叫的條件裡只改字串常值,修後不再列新加跳過
severity: major
blocking: 是
依據: repro: `Skip.If(env == "CI", "r")` 改成 `Skip.If(env == "", "r")`,對兩版各跑一次 test-guard
引句:「ident = ("tq/skip-added", owner, "跳過:" + re.sub(r"\s+", "", sb[m.start():e + 1]))」
file: `scripts/lumos:71870` 附近(`_tg_cs_test_hits`,patch 第 915 行)

失敗場景:
1. 輸入:既有測試 `[Fact] public void A() { Skip.If(env == "CI", "r"); Assert.Equal(1, F()); }`。改後只動條件裡的字串:`Skip.If(env == "", "r")`,或把 `Env.Get("A") == null` 改成 `Env.Get("B") == null`。
2. `sb` 是 `f["mbody"]`,也就是字串內容已被抹成空白的判讀文字。身分裡的字串內容全被拿掉,「理由字串」和「條件裡的字串」分不開。
3. 兩種改法的身分都跟舊的一樣。修後 test-guard 回 0 條候選,跳過條件被改掉卻不報。
4. 修後的測試和說明文字(`t_tq_guard_cs2_r1_false_alarm` 的 docstring、`test-guard.md` 新加的 PITFALL 那行)都寫「跳過條件本身改了照列」。早退 `return` 那條路徑有留字串(用 `_tg_cs_squash(f["kraw"], …)`),所以 `if (env == "CI") return;` 改字串照列。跳過呼叫這條路徑沒留,兩條路徑互相不一致。
5. 測試只覆蓋 `Skip.If(ci)`→`Skip.If(true)` 這種非字串的條件改動,字串條件沒有案例。

兩版對照(同一案例、同一命令):

```
$ python3.14 lumos.before test-guard --diff b..h --json   # Skip.If(env == "CI","r") → Skip.If(env == "","r")
before [('tq/skip-added', 'c4b6184b47d063b5')]
after  []
$ # Skip.If(Env.Get("A") == null) → Skip.If(Env.Get("B") == null)
before [('tq/skip-added', 'aeb104b37537d18b')]
after  []
$ # 對照:Skip.If(ci,"a") → Skip.If(true,"a")(非字串條件改動)
before [('tq/skip-added', 'e8a5e797314623e1')]
after  [('tq/skip-added', '5ca6593c0fe99b73')]
```

歸因:有證據的修復回歸。修前把原文帶字串的身分當身分,條件字串改動會列(同時也誤報理由字串改動)。修後為了消掉理由字串的誤報,把所有字串一起抹掉,條件字串改動也跟著漏報。

### F2 內插字串「洞」裡的空白格式化,被列成預期值被改
severity: minor
blocking: 否
依據: repro: `Assert.Equal($"{ x } y", F())` 改成 `$"{x} y"`,對兩版各跑一次
引句:「return _tg_cs_squash(text, _tg_cs_string_mask(text), 0, len(text))」
file: `scripts/lumos:71632` 附近(`_tg_cs_nows`,`_tg_cs_norm` 轉呼叫它;patch 第 867、742 行)

失敗場景:
1. 輸入:既有 `Assert.Equal($"{ x } y", F());`,只把 `{ x }` 改成 `{x}`,沒有實質改動。
2. `_cs_strip_spans` 把整個內插字串(含洞裡的程式碼)標成字串,`_tg_cs_squash` 因此保留洞裡的空白。
3. 預期值正規化後兩邊不同,列 `tq/expected-changed`,block 模式會擋。
4. 同理 `$"{x} y"`→`$"{x}  y"` 這類洞外字串內容改動是真改動,列出沒錯。誤報只在洞內純空白。

兩版對照:
```
before []
after  [('tq/expected-changed', '0547b711e63f7c3f')]
```

歸因:有證據的修復回歸。這是新規則「字串裡的空白算內容」的副作用,可用 lint-waive 放行。

### F3 兩個新增的判讀欄位,改壞後測試照綠
severity: minor
blocking: 否
依據: repro: 在 `scripts/lumos` 副本做兩處改壞,跑 `python3.14 scripts/test_lumos.py -k tq_guard_cs2`
引句:「if c in outer or not re.sub(r"[!&|()\s]", "", _TG_CS_TFM.sub("", c)):」
file: `scripts/lumos:71505` 附近(`_tg_cs_body_if_reasons`,patch 第 819 行);`scripts/lumos:71878`(C# 那格的 `"red_light": False`,patch 第 978 行)

失敗場景:
1. 把 `c in outer or` 拿掉:測試 `238 passed, 0 failed`。
2. 影響:方法本身已在外層 `#if DEBUG` 裡、本體又另開 `#if X` 的測試,會多報一條「斷言在 #if DEBUG 裡」(外層條件重複計入)。8 支新測試沒有「外層條件 + 本體巢狀條件」的案例。
3. 把 C# 的 `"red_light": False` 改成 `True`:同樣 `238 passed, 0 failed`。沒有測試證明 C# 不進紅燈版比對。
4. 我沒能造出會讓 `red_light` 翻錯的實際輸入,所以只列為覆蓋缺口。

歸因:有證據的原有漏查。這兩個欄位是這輪新增,新補的測試沒有守到它們。

## 已驗的正向主張

每條都跑了修前、修後同一案例:
- **MSTest 抽象與 partial 類別**:`public abstract class`、`public partial class`、`sealed partial`、`internal abstract` 各一個。before 都列 `tq/not-run`,after 都不列。`public static class` 兩版都照列。
- **預期字串的空白**:`@"a b"`→`@"a  b"`、`"""a b"""`→`"""a  b"""`、含 `'"'` 與跳脫引號的字串,after 都列 `expected-changed`。只改字串外空白(`Assert.Equal( @"a b" , F() )`)不列,`'"'` 字元常值沒被當成字串開頭。before 這些都不列。
- **帶訊息的字面布林自比**:`Assert.True(true,"x")` 新舊都列。`Assert.True(Check(),"x")` 換成 `Assert.True(true,"x")` 在 after 多列 `self-compare`,這是預期行為。具名引數 `message: "x"` 的寫法兩版都不列(沒有被誤判)。
- **測試本體裡的 `#if`**:`#if DEBUG`、`#if RELEASE … #else`、`#elif`、巢狀 `#if`、`#if !DEBUG`、`NET8_0_OR_GREATER && DEBUG` 在 after 都列 `not-run`。`#if` 只包住 `Log(r)`、寫在註解裡或逐字字串裡的不列。before 全都不列。
- **改名成不編譯的副檔名**:`X.cs`→`X.cs.disabled`、`.bak`、`.txt`,after 列 `tq/test-removed`,before 不列。
- **誠實層扣比過的檔**:有 `[Fact]` 的 `src/Foo.cs` 比過後不列沒比過。沒有測試屬性的 `.cs` 和一般 main 檔仍列。`.cs.disabled` 不在宣告副檔名裡,本來就不會列。
- **Kotlin 不變**:expected-changed(含字串空白)、早退、`@Ignore`、2 萬字超長行、40 萬行 `tq/too-large`、含 NUL 的 `tq/unparsable` 這幾個案例,before 和 after 的候選與指紋逐字相同。`_tg_pairs` 的 `key=None` 和新的 `lambda st: pair_key(st, kt)` 等價。
- **放行紀錄**:`.lumos/lint-waivers.json` 沒有任何 C# 的 `tq/skip-added` 紀錄,Kotlin 指紋沒變。
- **效能**:各 2000、8000 個 `#if` 的單方法與多方法輸入,before 耗時 0.04–0.34 秒,after 0.07–0.51 秒,成長仍是線性。

## 三問

1. **原問題的修復效果有何行為證據?**
   - 抽象與 partial 類別、預期字串空白、帶訊息自比、本體 `#if`、改名成 `.cs.disabled` 與誠實層扣比過,都有上面 before/after 的同案例對照。
   - 跳過身分只修了一半(F1)。理由字串與空白的誤報確實消了,條件字串改動也跟著漏報。
2. **修補處的正常、錯誤與相鄰呼叫路徑是否仍成立?**
   - Kotlin 的候選、指紋、說明文字沒變。
   - `_tg_cs_side` 在 `old`/`new` 為 None 時被 `if old` 擋住,不會拿到 None。`body_ifs` 缺鍵時用 `.get(…, ())` 處理,沒有舊解析結果的問題。
   - `_unseen_guard_files` 讓 test-guard、lint-new、代碼審 guard 格三處的扣法一致。
   - 未判定:`_tg_cs_compared` 的「讀不出」那一半我沒能造出實際輸入。檔名非 UTF-8 的路徑本來就在 `good` 篩選時被排除,所以我把「讀不出」判成幾乎等價,沒有行為證據。
3. **新發現的同一案例在修前、修後各是什麼結果?**
   - F1:修前列、修後不列。
   - F2:修前不列、修後列。
   - F3 是測試缺口,我改壞副本驗證:測試照綠,修前沒有這兩個欄位,不適用兩版對照。

未驗範圍:
- 沒在 repo 內跑完整測試(只讀),也沒跑不帶 `-k` 的全套。
- 我只在臨時副本跑了 `-k tq_guard_cs2_r1` 與 `-k tq_guard_cs2`,結果是 77 passed 與 238 passed。
- 這是修後版本的結果,沒有跑修前版的同組測試。

總結:最高等級 major
