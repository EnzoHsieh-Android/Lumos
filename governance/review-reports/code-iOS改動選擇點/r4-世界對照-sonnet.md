severity: minor

## F1 換行寫的具名尾隨閉包沒被擋,刪掉前半句後編不過
severity: minor
blocking: 否(只多出一筆編不過、要人處置的壞法,不會把沒抓到的判成抓到;這種排版少見,頻率沒量 ⚠)
引句:「沒有 #if 的鏈語法樹本來就是同一句」
依據: repro: `printf 'struct V { func two(a: () -> Void = {}, b: () -> Void = {}) {} }\nfunc done() {}\nfunc run(_ v: V) {\n  v.two { done() }\n  b: { done() }\n  done()\n}\n' > a.swift; swiftc -typecheck a.swift; ast-grep scan -r /Users/enzo/harness/lumos-ios-choice/configs/ast-grep/swift-choice/rules-choice/sbr.yml --json=compact a.swift`,再把 `v.two { done() }` 刪掉重跑 `swiftc -typecheck`
```
原檔 swiftc -typecheck:rc=0
ast-grep 命中句子:'v.two { done() }'、'done()'
刪掉 'v.two { done() }' 後:
error: labeled block needs 'do'
```
- **輸入**:合法的多重尾隨閉包(SE-0279),第二個標籤 `b:` 換到下一行寫。中間夾 `//` 註解也一樣。
- **走到哪**:語法樹只把 `v.two { done() }` 當一句,`b: { … }` 被拆出去。`_SW_CHAIN_CONT_RE` 只認 `#if` 與 `/*`,所以 `_choice_delete_edits` 照刪。
- **壞在哪**:刪完剩下 `b: { done() }`,一定編不過。我用真的 `_choice_delete_edits` 跑過,結果相同。
- **不是這次修壞的**:修補前的規則只認點,同樣擋不到。引句那句話對 `.成員` 的鏈成立,對這種接法不成立。
- **改法**:跳過空白與註解後,若是「識別字 + `:` + 空白 + `{`」也不刪。要注意別誤放掉下一句的迴圈標籤(`name: for`、`name: while`),這兩種冒號後面不是 `{`,上述形狀不會誤中。

## 查證結果(沒有問題的部分)
- **拿掉「認點」沒有造成退步**:我試了約 25 種沒有 `#if` 的點鏈,都沒出現「刪掉前半句、留下後半段」而編不過的情形。涵蓋行註解、巢狀註解、空行、CRLF、`?.`、`!`、尾隨閉包後接點。
- **換行接運算子沒問題**:`??`、`&&`、三元運算、`as`、`!=`、`==`、`...` 換行寫時,前半句不會被單獨刪掉。
- **來源相符**:
  - swift-book 原文寫多行註解允許巢狀。
  - SE-0308 寫第一個 `#if` 分支要以點開頭,之後可接其他後綴。
  - `ParseExpr.cpp`(release/6.0)有 `pound_if` 的後綴分支。
- **小出入**:表格引的論壇接受公告沒有寫版本號,「Swift 5.5 起」不是那一頁說的。提案檔頭的版本欄我沒有核到,不列發現。
- **沒有驗**:「583365 句裡 273 句」這個語料數字。

## 參考(不標等級)
- `mk()` 換行 `is Int` 是合法寫法,語法樹拆成兩句,刪 `mk()` 後編不過。實際程式幾乎不會這樣寫。
- `#warning` 或 `#sourceLocation` 夾在鏈中間時,原碼本來就編不過,不是問題。
- 搜尋結果顯示用 SwiftSyntax 的變異工具是整個刪掉語法上的一句(看到的多半是 Muter 的衍生版本,上游原始碼沒有核到)。這樣不需要看原文,但計劃已否決引入 SwiftSyntax,不建議改。

## 查詢字與網址
- **查詢字**:
  - `SE-0308 postfix if config expressions parser rule "#if" followed by leading dot member`(結果無關)
  - `mutation testing remove void method call operator skips when result is uncompilable Stryker CompileError mutant PIT VoidMethodCall Muter RemoveSideEffects`
  - `Muter RemoveSideEffects operator SwiftSyntax CodeBlockItemList remove function call statement source`(extended)
  - `tree-sitter-swift multiple trailing closures on new line parsed as separate statement issue`(沒找到對應的 issue)
- **抓過的網頁**:
  - https://raw.githubusercontent.com/swiftlang/swift-book/main/TSPL.docc/ReferenceManual/LexicalStructure.md
  - https://raw.githubusercontent.com/swiftlang/swift/release/6.0/lib/Parse/ParseExpr.cpp(只讀了前 100000 字元)
  - https://raw.githubusercontent.com/swiftlang/swift-evolution/main/proposals/0308-postfix-if-config-expressions.md
  - https://forums.swift.org/t/accepted-se-0308-postfix-if-config-expressions/47780
- **只看到搜尋摘要**:
  - https://stryker-mutator.io/docs/stryker-net/technical-reference/mutant-schemata/
  - https://github.com/muter-mutation-testing/muter/pull/356
  - https://github.com/Joseph-Cursio/SwiftMutator/pull/52

## 環境備註
- **磁碟快滿**:審查中途一度因磁碟空間不足,指令跑不起來,當時只剩 129 MiB,稍後回到約 1.2 GiB。我沒有為此刪任何東西,請告知使用者。
- **暫存**:我只刪了自己的 `/tmp/lumos-seat-work/code-iOS改動選擇點/世界對照-sonnet`,沒有改 `/Users/enzo/harness` 底下的檔。

最嚴重等級:minor,blocking 0 條。
