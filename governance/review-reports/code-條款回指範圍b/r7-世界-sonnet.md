severity: minor

## W1 「刪碰不到的分支」寫成無條件規則,沒要求上游保證要由程式或測試強制
severity: minor
blocking: 否
file: `skills/lumos-code-loop/SKILL.md`(r7-repair-review.patch 該段)

這次的刪除本身沒錯。證據:`clause_bindings` 在 `scripts/lumos`(ab3df27dc 版)用 `int(m.group(1))` 建 `f"S{cid}"`,所以送進排序的條款號一定是半形整數。`_scope_cover` 兩個呼叫端(約 15568、15619 行)的 rows 都來自 `_scope_rows`,它接住超長條款號的 `ValueError`。`_spec_trace_scope` 外面有 `except Exception`,`_choice_scope_hint` 由唯一呼叫端接例外。所以 `int(c[1:])` 在這三處只收得到規整過的值,超長條款號不會帶 traceback。r6 新增的測試也釘了「條款號已規整」這個上游保證。

問題在 SKILL 新寫的通則本身。它只寫「存活落在碰不到的分支(輸入在上游已規整或已丟例外)時刪掉那段程式」,沒要求先確認上游保證是程式強制的,也沒要求補一條釘住上游保證的測試。這次碰巧有補,規則沒寫。

具體失敗場景:函式收外部傳入的參數(例如 `_scope_cover(text, rows)` 的 `rows`),上游規整只是呼叫端慣例,沒有程式保證。這時存活的變異就是真實的契約缺口,照規則刪掉防護會改成崩潰。

引句:「存活落在碰不到的分支(輸入在上游已規整或已丟例外)時刪掉那段程式,不補測試也不只寫等價理由」

建議在句尾加一條:刪之前要指出上游哪行程式強制這個保證,並補一條釘上游保證的測試。這樣規則才不依賴作者碰巧有做。

## 世界鏡頭結論(其餘面向一致)

**①「碰不到的存活變異就刪碼」:大方向有文獻支持,但依據要說準。**
- 等價與死碼的文獻:Yao、Harman、Jia 的 ICSE 2014 研究(A Study of Equivalent and Stubborn Mutation Operators using Human Analysis of Equivalence)指出,因死碼造成的等價變異很少見。最大宗是連弱變異都殺不掉的那類。
  - 白話:「等價變異多半是死碼」這個前提並不普遍。
  - 本案的證據不是靠文獻,而是靠實際追過上游:`clause_bindings` 確實規整了條款號。
  - SKILL 括號裡寫的「上游已規整或已丟例外」正是這種實證,不是泛稱,這點是對的。
- TCE(Papadakis 等,ICSE 2015)用編譯器最佳化辨識等價與重複變異,這屬於另一條路,與「刪碼」不衝突。
- PIT 官方 FAQ 沒有談 NO_COVERAGE、存活或等價變異的處置,所以沒有業界工具文件可以引來支持或反對。
- 反例就是 W1:防禦性程式碼在信任邊界上該保留。

**②「在輸入端規整、後面只處理規整過的值」:做法一致,但保證形式較弱。**
- King 的 parse, don't validate 主張:在邊界解析一次,下游靠型別信任,不再重複防禦。
- 改回全檔一致的 `int(c[1:])`、不另寫排序鍵,方向一致。
- 差別在 Python 沒有型別承載保證,這裡只靠字串格式 `S<整數>`。所以這次補的「條款號已規整」測試很關鍵,W1 的建議就是把它變成規則。
- 除上述外,沒有發現會做錯的地方。

**③ SKILL 改寫的運算子出處:名稱與描述對。**
- Stryker ConditionalExpression:官方表格是把比較換成 `true`/`false`(例如 `if (a > b)` 變成 `if (true)` 或 `if (false)`)。「整個條件換成常數」正確。
- Stryker LogicalOperator:只列 `&&` 與 `||` 對調,以及 `??` 換成 `&&`。「且或對調」正確,也沒有「拿掉單邊運算元」,所以「都不拿掉單邊運算元」成立。
- PIT RemoveConditionals:官方原文是「remove all conditionals statements such that the guarded statements always execute」,並有 EQUAL_IF、EQUAL_ELSE、ORDER_IF、ORDER_ELSE 特化版。「整個比較條件換掉」大致正確。
  - 兩點措辭上的出入,都不會讓人做錯:預設關閉;基本版只動等號判斷。
- 把「`and`/`or` 拿掉其中一個運算元、字元類拿掉一個字元」標成本專案自訂的運算子,與以上文件一致。

出處:
- https://stryker-mutator.io/docs/mutation-testing-elements/supported-mutators/
- https://pitest.org/quickstart/mutators/
- https://pitest.org/faq/
- https://discovery.ucl.ac.uk/id/eprint/1508140/1/icse14-xy.pdf(搜尋結果的描述;我自己抓 PDF 時沒能讀出文字)
- https://lexi-lambda.github.io/blog/2019/11/05/parse-don-t-validate/(原文網址來自搜尋結果的轉述,我沒有直接抓取)

臨時目錄已用派工詞指定的那一行刪除。

最嚴重 severity:minor;blocking 共 0 條
