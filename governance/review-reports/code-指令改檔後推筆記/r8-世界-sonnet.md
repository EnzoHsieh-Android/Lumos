severity: minor

### F1 [S20] 沒寫停完之後怎麼算:要重新累積三次,還是第一次失敗就再停

severity: minor
blocking: 否
依據: file: `scripts/hooks/claude/command-notes-hook.py:409`
引句:「連續沒看成時,第二次不應重講、第三次應講先停 10 分鐘,中間補拍成功的從那條重新算」
歸因:有證據的原有漏查。修前條款(patch 的刪除行)是「連續第二次不重講,第三次講停下」,同樣沒寫停完怎麼算;這次正式程式沒有改。查法是讀 `r8-snapshot.patch` 的 [S20] 刪除行與新增行,沒有另外實跑。

業界規格會把「停完之後第一次怎麼判」單獨寫明,而且常見做法跟本程式相反:
- Azure 的說明:半開狀態下任何一次失敗就立刻回到停用,重新計時。https://learn.microsoft.com/en-us/azure/architecture/patterns/circuit-breaker
- Fowler 的說明:停完後放一次試探,失敗就重新開始逾時。https://martinfowler.com/bliki/CircuitBreaker.html

現在的程式在停下時就把次數歸零(`st.update(find_fail=0, find_until=…)`)。所以停完後第一次失敗會重新講「這條指令改了哪些檔沒看到」,要再連敗三次才會再停。

條款只點名「補拍成功」會重新算。照字面做、又套用常見斷路器的人,會保留次數,停完第一次失敗就再停 10 分鐘;寫成 `== 3` 的人,則之後永遠不再停、也不再講。兩種都跟現在的程式不同。考題的 `want()` 用 `fails %= 3` 固定了現在的行為,「停下三次、時間過了、再失敗」那幾種順序擋得住改錯,所以只算 minor。

同一句還漏了停的期間做什麼。程式是整條不看、也不講(`if st and time.time() < st["find_until"]: return`)。條款只寫了「停下的 10 分鐘內不拍」。

最小改法是在 [S20] 那句後面補:「停的期間不看也不講;停完次數從零算,再連續三次才再停」。

### 兩個網址(第 2 問)
`r7-intake.md` 寫的內容跟原頁一致,沒有發現。
- https://martinfowler.com/bliki/SpecificationByExample.html :原文是「Examples only highlight a few points, you have to infer the generalizations yourself」,以及它不能是唯一的需求手法。
- https://cucumber.io/docs/bdd/examples/ :原文主張例子要具體、不要抽象。
- 「這兩頁沒談文字跟例子不一致時怎麼辦」:抓回的內容裡沒看到相關段落。抓取工具回的是摘要與摘句,不是逐字全文。

### 看過判為沒問題
- **怎麼算連續、何時歸零:**「看成就歸零」由「連續」兩字可推得;「補拍成功從那條重新算」跟 `shoot` 的 `find_fail=0` 一致。
- **第二次、第三次講什麼:** 跟 `look` 一致。第二次不講,第三次只講停下那句。
- **拿不到鎖:** 這條路每次都講、不計次數,歸 [S14] 管,沒有列為發現。
- **失敗次數用時間窗口來算(Azure 的做法):** 屬於設計取捨,不是缺陷。
- **圖譜固定席:** 依派工詞由別席做,我沒做。

### 第七輪重大問題與沒驗的部分
- **x1:** 新條款已拿掉「有快照時恢復後講先前那段沒看到」。對照 `look`、`advance` 和考題的 `want()`,改後的寫法相符。這是讀碼結果,我沒有跑考題,所以沒有行為證據。
- **弄壞別的行為:** 快照裡只有計劃筆記的差異。
- **沒驗:** 沒跑任何考題或實驗,沒建暫存資料夾,也沒改任何檔。系統性變異結果與 `r7-intake.md` 的對照表不在我這席的兩問內,沒有逐項查。

總結:兩個網址沒問題;[S20] 有一處 minor,沒寫停完之後的次數怎麼算。

Sources:
- [Circuit Breaker pattern(Azure)](https://learn.microsoft.com/en-us/azure/architecture/patterns/circuit-breaker)
- [CircuitBreaker(Martin Fowler)](https://martinfowler.com/bliki/CircuitBreaker.html)
- [SpecificationByExample(Martin Fowler)](https://martinfowler.com/bliki/SpecificationByExample.html)
- [Examples(Cucumber)](https://cucumber.io/docs/bdd/examples/)
