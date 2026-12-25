severity: major

## F1 `#if` 的排除不完整:巢狀 `#if`、第一支空的 `#else`、只接屬性的鏈,仍會產生編不過的刪除
severity: major
blocking: 是,違反計劃〈做法〉與 S6「鏈接在 `#if` 裡的那一串不收」
引句:「鏈接在 #if 裡(SE-0308):語法樹拆成幾句,從指令起頭的那幾句、後面緊接指令的第一句,刪了都編不過」
依據: repro: `printf '%s\n' 'struct V { func a() -> V { self }; var p: V { self }; func begin() {} }' 'func f(v: V) {' '    v.begin()' '    v.a()' '    #if os(macOS)' '        .p' '    #endif' '    v.begin()' '}' > /tmp/m.swift; ast-grep scan -r /Users/enzo/harness/lumos-ios-choice/configs/ast-grep/swift-choice/rules-choice/sbr.yml /tmp/m.swift --json=compact | python3 -I -c "import json,sys;print([(d['range']['start']['line']+1,d['text']) for d in json.load(sys.stdin)])"; swiftc -typecheck /tmp/m.swift && echo orig-ok; sed '4s/v\.a()//' /tmp/m.swift > /tmp/m2.swift; swiftc -typecheck /tmp/m2.swift 2>&1 | grep -m1 error:`
```
[(3, 'v.begin()'), (4, 'v.a()'), (8, 'v.begin()')]
orig-ok            (另有一行 unused 的警告)
m2.swift:6:10: error: value of tuple type '()' has no member 'p'
```
- **走到哪**:`sbr.yml` 的 `precedes` 那條只認「下一個兄弟節點是以 `#if` 開頭的呼叫」。下面三種形狀都不符合,第一句 `v.a()` 照樣被收。
  - 只接屬性(上面的重現)。
  - 巢狀 `#if`:`v.a()` / `#if os(macOS)` / `#if DEBUG` / `.b()` / `#endif` / `#endif`。刪掉 `v.a()` 後,`swiftc -DDEBUG -typecheck` 報 `value of tuple type '()' has no member 'b'`。
  - 第一支是空的:`v.a()` / `#if os(Linux)` / `#else` / `.b()` / `#endif`。刪掉後報 `reference to member 'b' cannot be resolved without a contextual type`。
- **壞在哪**:推送時這一行會落成「壞法編不過」,要人逐行放行。這正是這次修補宣稱已避開的情況。
- **怎麼改**:不要靠兄弟節點的種類判斷。改看原始碼:這一句之後跳過空白、註解與任意多行 `#if`/`#elseif`/`#else` 指令,下一個非空字元是 `.` 就不收。這可以放在 `_choice_edits` 或挑點那一層。樣本檔補上這三種形狀。
- **歸因:有證據的原有漏查(修補沒蓋到)**。
  - 查法:`git show 4965db73:…/sbr.yml > before.yml`,兩版規則各掃同一支檔。
  - 只接屬性:修前、修後都收 `v.a()`。同一支檔裡的 `.p.b()` 修後已排除。
  - 巢狀與空第一支:修前、修後都收。

## 三問

**① 原問題的修復效果有何行為證據**
在複本跑 `env -u FORCE_COLOR python3.14 scripts/test_lumos.py -k t_sw_choice`,161 過、0 敗。再逐項改壞修補,每一項都轉紅:

| 改壞的地方 | 轉紅的斷言 |
|---|---|
| 合約測試閘不帶 `tree` | S10「另開群組的子程序不在了」 |
| 清單檔只看檔名 | S3 `Shop/Models/Package.swift` |
| `Testing` 字尾改回舊式 | S3 `ABTesting`、`AB Testing` |
| 不刪分號 | S6 同一行兩個呼叫 |
| 「沒看過的檔」不濾清單檔 | S3 清單檔 |
| 編譯樣式排除 `Package.swift` | S9 |
| 拿掉 `self.init` 排除 | S4 樣本 |
| 拿掉指令起頭排除 | S4 樣本 |
| 拿掉 `precedes` 排除 | S4 樣本 |

- `#if` 那一項只修好一部分,見 F1。
- `v.a()` 後接 `.p.b()` 的鏈:修前收、修後不收。

**② 正常、錯誤與相鄰呼叫路徑是否仍成立**
- **`#if` 沒有排過頭**:我另寫片段實跑 ast-grep。獨立的 `#if` 區塊裡的呼叫(含 `try`、`await`、`self.log()`、閉包)與前後的獨立呼叫都照收。`try v.a()` 接 `#if .b()` 不收。
- **清單檔的檔頭判定**:Swift 那列是嚴格 UTF-8,讀檔時先去掉位元組順序記號,帶記號的清單檔仍認得(讀碼)。
- **編譯樣式合一**:三處組出來的字串與修前相同(讀碼)。只有 `_KILL_COMPILE_RE` 拿掉了 `Package.swift` 的否定前瞻。
- **轉接指令(讀碼,未實跑)**:`_XctOut.feed` 仍把任何叫 `Package.swift` 的錯誤排除,所以回「沒跑成」、離開碼 2。`choice-kill` 的 `hk.note` 仍會用 `_KILL_COMPILE_RE` 標成編不過,結果沒有壞。S9 的測試用假指令,沒有經過轉接指令這條路。
- **建置資料夾**:`_KILL_WT_LIVE` 的值只有 `_kill_lang_kw` 在用;列印路徑只用鍵。算出的位置與修前相同。
- **改過的既有斷言**:`t_choice_kill_interrupt` 與 `t_cs_choice_r1fix_lang_table_sites` 兩條仍是全等比對,沒有放寬。這兩支我沒有跑。
- **Kotlin、C#**:`delete_semi` 都是 False,行為不變。
- **一處行為改變(不列發現)**:真的清單檔現在會算進回報上限的檔數,修前不算。新測試有意斷言這件事,但計劃的 S3 只寫到「叫 `Package.swift` 的正式碼」要算。

**③ 新發現的同一案例在修前、修後的結果**
F1 的三種形狀在修前、修後都會產生編不過的刪除。

暫存目錄 `/tmp/lumos-seat-work/code-iOS改動選擇點/正確性-sonnet` 已刪。上面重現指令寫出的 `/tmp/m.swift`、`/tmp/m2.swift` 是給複跑用的;我自己的版本放在已刪的目錄裡。

總結:最嚴重等級 major,blocking 1 條。
