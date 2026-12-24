severity: major

## F1 `#if` 條件或同一行註解跨行時,第一句仍被刪,刪後編不過

severity: major

blocking: 是(會產出編不過的壞法,跟上一輪是同一類後果;其中兩種形狀修前不會產出)

引句:「_SW_CHAIN_CONT_RE = re.compile(rb"(?:\s|//[^\n]*|/\*(?s:.*?)\*/|#if\b[^\n]*)*+\.")」

依據: repro: 在 repo 根跑下面這支(我跑的是等價版本,`rp.swift` 放在自己的席位資料夾)

```
mkdir -p /tmp/lumos-seat-work/rp && python3.14 -c 'import sys,re,subprocess
sys.path.insert(0,"scripts"); import test_lumos as T
m,t=T._sw_tables()
for c in ["(os(macOS)\n    || os(iOS))", "os(macOS) /* 桌面\n   版 */"]:
    s="import Foundation\nfunc t(v: V) {\n  v.a()\n#if "+c+"\n  .b()\n#endif\n  print(1)\n}\nstruct V { @discardableResult func a() -> V { self }; @discardableResult func b() -> V { self } }\n"
    p=m._choice_file_points("Sources/Shop/A.swift",s,[3],T._sw_scan(m,s),t)
    mu=p and p[0]["mutant"]
    for name,x in (("orig",s),("mutant",mu and T._cse_apply(s,mu["edits"]))):
        if x:
            open("/tmp/lumos-seat-work/rp/rp.swift","w").write(x)
            r=subprocess.run(["swiftc","-typecheck","/tmp/lumos-seat-work/rp/rp.swift"],capture_output=True,text=True)
            print(name,mu["row"] if mu else None,"swiftc rc",r.returncode,re.findall("error: (.*)",r.stderr)[:1])
    if not mu: print("no mutant")
'
```
```
after  (d14f48a25)
orig SW-23 swiftc rc 0 []
mutant SW-23 swiftc rc 1 ["reference to member 'b' cannot be resolved without a contextual type"]
orig SW-23 swiftc rc 0 []
mutant SW-23 swiftc rc 1 ["reference to member 'b' cannot be resolved without a contextual type"]
before (7e3ebe4ff)
orig None swiftc rc 0 []
no mutant
orig None swiftc rc 0 []
no mutant
```

- **輸入**:`v.a()`,下一行是 `#if (os(macOS)`、換行 `|| os(iOS))`,再接 `.b()`、`#endif`。另一種是 `#if os(macOS) /* … 換行 … */`。
- **走到哪**:file: `scripts/lumos:106568`。`#if\b[^\n]*` 只吃掉指令的第一行,下一個字是 `||` 或註解的尾段,不是點,於是照刪。
- **同根的第三種**:`#if` 前或區塊裡夾巢狀區塊註解 `/* a /* b */ c */`。`.*?\*/` 停在第一個 `*/`,修後刪了編不過,修前不產出。
- **歸因:有證據的修復回歸**。修前的 `precedes: … regex '^#if\b'` 排得掉這三種(上面的 before 輸出;巢狀註解另跑兩版,結果相同)。例外是條件跨行又只接屬性 `.p`:兩版都照刪且編不過,屬原有漏查。
- **怎麼改**:
  - 不用單一正則吃 `#if` 那一行,改成小掃描器:`#if` 後讀到「括號深度 0 的換行」為止,區塊註解按巢狀配對、當一個整體跳過。
  - 只把 `precedes` 那條加回來並不夠,它蓋不到屬性那種。
  - 測試補上「條件跨行」「指令行尾的多行註解」「巢狀註解」三例。
- **連帶的文件**:計劃依據表與新的 `WHY:` 行都寫「編譯器也用同一條規則」,就這三種輸入而言不成立。

## F2 巢狀區塊註解裡有點時,獨立的一句被當成鏈而漏挑

severity: minor

blocking: 否(漏挑一個壞法,不會擋錯;輸入很少見)

引句:「一句後面跳過空白、註解與 #if 指令行(可以連著好幾行),下一個字是點:點接的是這一句」

依據: repro: 同一支 `_choice_file_points` 對下面的原文跑兩版

```
原文:  v.a() / 換行 /* 舊碼 /* 見 */ .b() */ / 換行 v.a()
fp-after   ['none']
fp-before  ['mutant']
```

- **原因**:非貪婪比對停在內層的 `*/`,註解裡剩下的 `.b()` 被當成真的點。
- **刪了本來沒事**:同形狀的原文刪掉第一句後 `swiftc -typecheck` 通過(兩種定義組合都 rc 0)。
- **歸因:有證據的修復回歸**。改法同 F1,註解按巢狀配對。

## 其他查過、沒發現問題的

- **效能**:樣式對長行註解、長區塊註解、未收尾區塊註解、連續 `#if`、長空白各跑到 8 萬單位,最慢約 0.01 秒,呈線性。
- **第一句回 None 之後**:挑點流程會照常換下一個候選或節點。整行沒有候選時狀態是「沒有壞法」,不在要處置的 `mutant`/`not_unique` 之內,所以不擋推送。差別只是這種行現在會被列出並計入「有選擇點的行」,修前不列。
- **抽出來的函式**:Kotlin、C# 的 `chain_cont_re` 是 None,行為跟抽之前相同。
- **測試守得住**:逐一拿掉行註解、區塊註解、`#if` 分支、佔有量詞,或把區塊註解改成貪婪、單行,`t_sw_choice_edits` 都會紅。`#if\b` 放寬成 `#\w+` 不會紅,但我舉不出編得過的輸入讓兩者行為不同。
- **既有斷言**:沒看到被放寬。樣本兩處 `MISS` 改 `HIT`,跟排除移到主程式一致。
- **測試結果**:`-k t_sw_choice` 為 169 passed、0 failed。
- **手冊**:SW-23 那一列的敘述仍對得上。

## 三問

1. **原問題修好了嗎**:常見形狀修好了,跨行形狀沒有。
   - 指令:把各輸入交給 `_choice_edits`,再對「原文」和「刪後」各跑 `swiftc -typecheck`。
   - 修後不再刪的有:單行條件、巢狀三層、CRLF、中文註解、`try await`/`await` 開頭、閉包內、`?.` 後接 `#if`、`!`。這些若照刪,在鏈接生效的定義下都編不過。
   - 跨行條件與跨行註解仍會刪(F1)。
2. **正常、錯誤與相鄰路徑**:
   - 正常:獨立的一句、空的 `#if` 後另一句照刪,`t_sw_choice_edits` 通過。
   - 錯誤:未收尾註解不會卡住。
   - `#else`、`#elseif` 起頭才有點的輸入,刪前刪後的編譯結果相同,沒有新增失敗。
   - `#sourceLocation`、`#warning` 插在中間的輸入,原文本身就編不過,不算。
   - 相鄰:Kotlin、C# 不變。
3. **新案例兩版結果**:F1、F2 的輸入、指令與輸出如上。F1 是修前不產出、修後產出編不過的壞法(`.p` 那種兩版皆壞)。F2 是修前挑得到、修後漏挑。

我的席位資料夾已刪除,沒有改動 `/Users/enzo/harness` 底下任何檔案。

總結:最嚴重等級 major,blocking 1 條(F1);另有 minor 1 條(F2)。
