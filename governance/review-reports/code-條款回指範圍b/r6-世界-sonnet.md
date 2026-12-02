severity: minor

## W1 skills 把三類新運算子說成「PIT RemoveConditionals、Stryker LogicalOperator 同此」,對照官方文件名稱與行為都對不上
severity: minor
blocking: 否
file: `skills/lumos-code-loop/SKILL.md` 新增的〈連兩輪測試缺口就機械式改壞一遍〉段。
失敗場景:照這句去查 PIT、Stryker 的文件,會找不到「拿掉 and/or 一邊、子句逐個拿掉、字元類少一字」這類運算子。
- Stryker 的 LogicalOperator 只把 `&&` 和 `||` 對調(`a && b` 變 `a || b`),不拿掉運算元。
- Stryker 的 ConditionalExpression 把整個條件換成 true 或 false,碰不到 `&&` 底下的單一子句。
- PIT 的 REMOVE_CONDITIONALS(EQUAL_IF 等四種)只改等號和比較運算的整個條件,預設還是關的。文件沒有拿掉 `&&` 單邊的運算子。
- Stryker 的 Regex 運算子是整個字元類取反(`[abc]` 變 `[^abc]`),不是少一個字元。

這四類是合理的自訂運算子,本身沒問題。錯的是括號裡的出處說它們「同此」。這是措辭精度問題,不會讓人做錯事。
修法:改成「類似 Stryker ConditionalExpression(條件換成常數)與 LogicalOperator(`&&` 與 `||` 對調)的精神,但這四類是本專案自訂」。
引句:「PIT RemoveConditionals、Stryker LogicalOperator 同此」
出處:
- https://stryker-mutator.io/docs/mutation-testing-elements/supported-mutators/
- https://pitest.org/quickstart/mutators/

## 一致的面(不列發現)

**① 逐測試覆蓋選測試**
- PIT 的作法相同:先量每個測試的行覆蓋,丟掉沒跑到變異行的測試。出處:https://pitest.org/faq/
- Stryker 的 `perTest` 也一樣,文件寫明這個最佳化「不影響變異分數」。出處:https://stryker-mutator.io/docs/stryker-js/configuration/
- 兩者都列了同一個例外:靜態初始化(載入檔案時就執行)的變異不能綁到單一測試。Stryker 對這類變異會跑全部測試,PIT 也承認這類會漏。
- 這對本案有一個提醒,但我拿不到證據,所以不列發現。`_SCOPE_*_RE` 這類模組載入時就執行的正則,屬於這個「靜態」類別。r5-mutation.md 寫的是「逐測試覆蓋量到」。如果覆蓋是在模組只匯入一次的程序裡量的,這幾行只會算在第一支測試上,類別④(40 個)的選測試就可能漏掉真正會殺它的測試。
- 反過來看,類別④殺掉 37 個、只剩 3 個存活。結果沒有顯示漏殺。

**②「存活做差異模糊比對、找不到反例當等價佐證」**
- 文獻的等價變異偵測是 TCE(Trivial Compiler Equivalence)。實證數字是約 30%(C,人工核對)到約一半(Java)的等價變異能被抓出,另外有 7%、21% 的變異被丟掉(等價與重複)。出處:https://orbilu.uni.lu/bitstream/10993/20289/1/ICSE15.pdf、https://orbilu.uni.lu/bitstream/10993/31623/1/07882714.pdf
- 這些數字量的是 TCE 的召回率,不是差異模糊比對的誤判率。我沒找到差異模糊比對的誤判實證,所以沒有證據說它會誤判。
- ⚠「狀態不變式」佔 173 個存活的 105 個(約 61%),我沒在文獻找到可比的分類比例,不能判這個佔比合不合理。這個佔比靠實作者逐條寫理由撐,沒有獨立佐證。

**③ 自然排序與 Unicode 數字**
- 規格原文:`int()` 的字串可以有前導零,0 到 9 可由「任何 Unicode 十進位數字」表示。出處:https://docs.python.org/3/library/functions.html#int
- 3.11 起超過長度上限會丟 `ValueError`。我在 Python 3.14 實測:
  - 預設上限 4300 位。
  - 前導零算進位數,`"0"*5000+"7"` 會丟 `ValueError`。
  - 全形數字 4301 位同樣會丟。
  - 所以 `_clause_id_key` 不轉整數的前提成立。
- 我把 `_clause_id_key` 和 `int(c[1:])` 排序拿去比對:
  - 隨機輸入 20 萬組,混入 ASCII、阿拉伯-印度數字、全形、數學粗體數字和前導零,排序結果全部相同,零個不一致。
  - Python 裡全部 760 個 Nd 字元,`unicodedata.decimal` 和 `int` 的值逐一相同。
  - `\d` 只比對 Nd,上標 `²`、圈號 `①` 兩邊都不收,和 `int()` 一致。
- 同值照原順序,兩邊的穩定排序行為一致。

**④ 計劃〈天花板〉已放行的取捨**:不再報。

最嚴重 severity:minor;blocking 共 0 條
