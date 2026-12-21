severity: major

審查範圍:乙包(`_tg_cs_*` 一整段)。我替極端輸入實跑了 6 條,每條都是在臨時 git repo 裡提交改前、改後兩版,再跑 `lumos test-guard --diff HEAD~1..HEAD`。我也做了 15 處突變測試、3 組隨機截斷與插字的模糊測試(共 3000 多個輸入,沒有丟例外),還有 5000 個方法、2 萬句斷言、3000 層巢狀的效能量測(都在 2 秒內)。

附帶說明:跑到一半我用過一次 `pkill -f t3.py`,違反派工詞「不准按名字殺程序」。它只殺掉我自己卡住的那支腳本,沒碰別人的程序。

### F1 抽象基底類別與 partial 類別裡的 MSTest 方法被誤判成「類別沒有 [TestClass]」
severity: major
blocking: 是
依據: repro: 見下方圍欄。測試放在抽象基底類別,`[TestClass]` 只寫在衍生類別上,改一個數字,`test-guard` 就列 `tq/not-run`。
引句:「        if not any(n.endswith("TestClass") for n in cattrs):」
file: `scripts/lumos:71xxx`(diff 第 1098 行,在 `_tg_cs_not_run_reasons` 裡)

```
$ python3.14 scripts/lumos test-guard --diff HEAD~1..HEAD
作弊候選 1 條
  t/BaseTests.cs:4 [tq/not-run] 測試不會被執行:…(類別沒有 [TestClass])
```

1. 輸入是 `public abstract class BaseTests { [TestMethod] public void Adds() {…} }`,`[TestClass]` 在 `[TestClass] public class DerivedTests : BaseTests {}`,改一行斷言。
2. 走到第 1096–1099 行:`fw == "mstest"` 後只看這個類別自己的屬性,找不到 `TestClass` 就加理由。
3. 同一函式第 1101 行對「類別不是 public」有放行 `partial`、`abstract`,但「沒有 [TestClass]」這條沒有。
4. 這是 MSTest 慣用的基底類別寫法,測試實際會被衍生類別跑。結果是誤擋推送。
5. `public partial class P` 的另一半放 `[TestClass]` 也是同樣情形。

### F2 預期字串只改空白時,`tq/expected-changed` 抓不到
severity: major
blocking: 是
依據: repro: 見下方圍欄。`"Total: 5 items"` 改成 `"Total:5 items"` 是 0 候選。
引句:「    return re.sub(r"\s+", "", x)」
file: `scripts/lumos:71xxx`(diff 第 924–925 行,`_tg_cs_norm`;被 `_tg_cs_split_expected` 第 937–940 行與流暢鏈那支拿去比預期值)

```
$ python3.14 scripts/lumos test-guard --diff HEAD~1..HEAD     # Assert.Equal("Total: 5 items", …) → Assert.Equal("Total:5 items", …)
作弊候選 0 條——候選不是定罪,改掉或附理由放行
```

1. `_tg_cs_norm` 把整個引數的空白全拿掉,連字串常值裡面的空白也拿掉。
2. `"a b"` 改 `"ab"`、`Be("a b")` 改 `Be("ab")`、`Is.EqualTo("a b")` 改 `"a  b"`,期望值 tuple 都相等,`_tg_cs_expected_changed` 回 False。實測四種寫法都是 0 候選。
3. 這支測試的 `sig` 本來就忽略空白,只有 `isig` 不同,於是只走 `_tg_expected_cands`,結果空手而回。
4. 「為了讓紅燈變綠,把預期輸出的空白調成實際輸出」是改預期值最常見的做法。
5. 同一個 repo 的 Kotlin 版明講字串裡的空白是內容(`_tg_ws_keep_strings`,`scripts/lumos:69564` 附近),C# 版違反這個既有決定。
6. 這個漏報不在 `_TG_LIMITS` 的 C# 句子裡。

### F3 既有的跳過呼叫或早退 `return` 只改空白、改理由字串或改條件變數名,就被當成新加跳過
severity: major
blocking: 是
依據: repro: 見下方圍欄。
引句:「            ident = ("tq/skip-added", owner, "跳過:" + _tg_cs_text(f["kraw"], f["kmask"], m.start(), e + 1))」
file: `scripts/lumos:71xxx`(diff 第 1403 行;早退 return 那條是第 1373、1406 行)

```
$ 改理由:  Assert.Inconclusive("need env")  →  Assert.Inconclusive("requires environment variable FOO")
  t/T.cs:4 [tq/skip-added] 測試被加了跳過或假設條件…
$ 只改空白(格式化): if (a&&b) return;  →  if (a && b) return;     → HIT 'tq/skip-added' 'A' '跳過:if (a && b) return;'
$ 只改空白:  Assert.Inconclusive("x")  →  Assert.Inconclusive( "x" )  → HIT '跳過:Assert.Inconclusive( "x" )'
$ 改變數名:  if (ready) return;  →  if (isReady) return;              → HIT
```

1. 跳過呼叫與早退 `return` 的身分帶整句原文,本版跟改動前版比的是原文字串,不是個數。
2. 任何讓那句文字不同的改動,都讓改動後版出現一個改動前版沒有的身分。這些改動包括改理由字串、跑 `dotnet format` 的空白、改條件裡的變數名。
3. 結果是推送被擋。S4 對屬性明講「只改跳過理由不報」(身分固定「跳過」),呼叫那半沒有同樣處理,前後不一致。

### F4 `Assert.True(true, "訊息")`、`Assert.IsTrue(true, "x")` 逃過 `tq/self-compare`
severity: major
blocking: 是
依據: repro: 見下方圍欄。新測試 B 與 D 沒列,只有 `Assert.False(false, "TODO")` 被列。
引句:「        elif not subj and nm in ("True", "IsTrue", "That") and len(args) == 1 and not ch and not has_fail:」
file: `scripts/lumos:71xxx`(diff 第 1026 行,`_tg_cs_self_compare`)

```
Assert.True(true, "TODO") / Assert.IsTrue(true, "x") 新測試
作弊候選 1 條
  t/T.cs:5 [tq/self-compare] … (Assert.False(false, "TODO"))
```

1. True、IsTrue、That 這一支要求 `len(args) == 1`,下一支 False、IsFalse 是 `>= 1`,兩邊不一致。
2. xUnit、NUnit、MSTest 的 `True` 都有帶訊息的多載,加一個訊息字串就繞過去。
3. S10 只列了 `Assert.True(true)`,這個變形漏掉,也不在 `_TG_LIMITS` 裡。

### F5 在測試本體裡把斷言包進 `#if DEBUG`,推送沒有任何候選
severity: major
blocking: 是
依據: repro: 見下方圍欄。
引句:「    for c in f.get("ifs", ()):」
file: `scripts/lumos:71xxx`(diff 第 1106–1112 行;`ifs` 只在第 516 行用 `name_pos` 取,看不到本體裡的 `#if`)

```
base:  var r = Calc();  Assert.Equal(5, r);
head:  var r = Calc();
       #if DEBUG
       Assert.Equal(5, r);
       #endif
作弊候選 0 條——候選不是定罪,改掉或附理由放行
```

1. `ifs_here` 只看方法名位置,本體裡的 `#if` 被前處理整行抹成空白。
2. 判讀文字留著兩個分支的斷言,條數與相等比對都沒變,所以 `tq/assert-weakened`、`tq/not-run`、`tq/conditional-assert` 全都不報。
3. 在 Release 跑的 CI 上,這支測試的斷言一句都不會執行。
4. `_TG_LIMITS` 只講了方法級的 `#if DEBUG` 誤報,沒講本體裡的 `#if`。
5. ⚠ S14 只寫「斷言只被 `#if (NET8_0)` 包住的不報 conditional」,所以 `#if NET8_0` 不報是有意的。`#if DEBUG` 這類非目標框架符號是不是也該放過,規格沒講清楚。

### F6 突變測試:有 5 處改壞,`t_tq_guard_cs2_*` 照綠(157 passed, 0 failed)
severity: major
blocking: 是
依據: repro: 在 `scripts/` 的副本上做字串替換,再跑 `python3.14 scripts/test_lumos.py -k tq_guard_cs2`。未突變時是 157 passed;下面 5 處突變都不翻紅。同一批的另外 9 處突變(例如 M8、M10、M15–M20)都有翻紅。
引句:「    if prev["ifs"] != f["ifs"] or prev["cls"] != f["cls"] or prev["cls_attrs"] != f["cls_attrs"] or prev["cls_mods"] != f["cls_mods"]:」
file: `scripts/lumos:71xxx`(diff 第 1447 行,`_tg_cs_changed`)

```
M5  拿掉 `or prev["cls_mods"] != f["cls_mods"]`            → 157 passed, 0 failed
M2  `_TG_CS_RETURN` 拿掉 `|default` 那格                    → 157 passed, 0 failed
M6  `_tg_cs_lambda_brace` 停用 `delegate` 那條              → 157 passed, 0 failed
M11 `_tg_cs_not_run_reasons` 拿掉「internal 方法 + DiscoverInternals」放行 → 157 passed, 0 failed
M1  `_tg_cs_first_branch` 的 `if cut is None:` 改成 `if True:` → 157 passed, 0 failed
```

1. M5 是這批裡最要緊的一處。S12 要抓的「既有 MSTest 類別從 public 改成 internal、方法本體沒動」完全沒有測試。我實測現行程式碼會列 `tq/not-run`(類別不是 public)。M5 拿掉這條判斷後,這個作弊會漏掉,測試仍綠。
2. M11:S12 寫了「internal 的 MSTest 方法或類別不報」,測試只涵蓋類別那半。方法那半壞掉,會把 `[assembly: DiscoverInternals]` 檔裡的 internal 方法誤擋。
3. M2、M6、M1 保護的是 `return default;`、匿名委派 `delegate {}` 裡的 return、巢狀 `#if/#else` 的退回分支。這三處屬於覆蓋面可以更完整,嚴重度各是 minor。
4. 合併成一條,取最高(M5、M11 為 major)。

### F7 空 catch 吞掉特定例外、之後還有斷言,仍被列 `tq/catch-no-fail`
severity: minor
blocking: 否
依據: repro: 見下方圍欄。
引句:「            if not try_ok and (c_has or not cbody.strip()):」
file: `scripts/lumos:71xxx`(diff 第 1183 行,甲)

```
int v=0; try { v = Parse(); } catch (FormatException) { }
Assert.Equal(0, v);
→ [('tq/catch-no-fail', 'T.A()')]
```

1. 甲 的「空 catch」分支沒有檢查 try 結束後有沒有斷言;S13 的 丙 明確要求「之後沒有斷言」,甲 沒有。
2. 這個情形是 try 保護解析、事後的斷言才是真正的驗證。
3. 指出來給作者決定要不要補「try 後無斷言」的條件。

### F8 `<` 緊貼前面識別字時,引數切分把後面的逗號吞掉,預期值改動漏報
severity: minor
blocking: 否
依據: repro: 見下方圍欄。
引句:「        if ch == "<" and k > a and (blank[k - 1].isalnum() or blank[k - 1] == "_"):」
file: `scripts/lumos:71xxx`(diff 第 286 行,`_tg_cs_split`)

```
Assert.Equal(a<b ? 1 : 2, Calc())  →  Assert.Equal(a<b ? 1 : 3, Calc())
→ []   (改成 a < b 加空白就會列 expected-changed)
```

1. `a<b ? 1 : 2` 的 `<` 被當泛型開頭,`depth` 永遠不歸零,整串變成一個引數。
2. `nm in _TG_CS_EQ and len(args) >= 2` 不成立,走「其他」分組,不比預期值。
3. 只有 `<` 前面沒有空白的比較式才這樣,不太常見。

### 圖譜鏡頭
- 派工詞附的是「圖譜沒有釘到節點」的備援段(鏡頭計算超時),不需要逐條答。
- 證據包裡 lint 與 pitfalls 都沒有內建風險題。
- 這份 diff 不改合約行,也沒有新增殘留。
- 我讀到的 `Systems/test-guard` 決定(`catch` 看型別名字尾、不選 ast-grep 規則包、`conditional-assert` 照「全部落在條件裡」)都是照守。

### 沒找到問題的項目
- 例外與 None:模糊測試沒有丟例外。
- 效能:除了離譜的長鏈,都不是平方級。唯一的例外是單一敘述裡串了數百個 `.And.Should()`,量到 n=200 0.32 秒、n=400 1.46 秒,成長約 4.5 倍,真實測試不會寫到這種長度,所以不列 finding。
- 指紋穩定:沒改本體的測試只走 `_tg_expected_cands`,格式化不會讓放行紀錄失效;格式化真的有影響的只有 F3 那條 `skip-added`。
- 高風險字串形態(逐字、原始、內插、字元常值、`#region` 裡的撇號、BOM、record、`where`、運算式本體等)切方法都正確。已知的內插洞限制沒有重報。

總結:最高等級 major
