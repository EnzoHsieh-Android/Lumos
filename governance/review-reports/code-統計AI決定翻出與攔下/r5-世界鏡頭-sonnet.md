severity: minor

以下三條都是 minor。四題查下來,這份 diff 的主要做法和世界做法一致,沒有會讓人得出錯結論的地方。

**Finding 1:放行與殺掉兩格的「誰比較新」,混用了兩種時鐘**

severity: minor
blocking: no
file: `scripts/lumos:22445`(放行格寫入)與 `scripts/lumos:22761`(兩格比序號)
- 失敗場景:
  - 放行格是照時間戳挑「最新一筆」,序號卻只記讀入順序;殺掉格只有讀入順序。
  - 帳上列順序和時間戳不一致時(例如合併、時區混用),放行格可能保留較舊序號,拿去和殺掉序號比,最新處置就判反。
  - 另一個情形:AI 放行之後,人又裁殺掉(寫回規格),之後又存活。殺掉那格作廢、放行照留,於是這行印成「AI 放行」。但人其實在放行之後明確表態過不同意。
  - 兩種情形都只影響分類歸屬,不會把沒查的當查過;「AI 放行」格可能略多算。
引句:「elif w is None or (kl is not None and kl[0] > w[0]):」
依據: rule:變異測試工具的狀態是依序跑的結果,取每個壞法最近一次的狀態。Stryker 的 Ignored 是設定,不是歷史事件,不計入分數(https://stryker-mutator.io/docs/mutation-testing-elements/mutant-states-and-metrics/);事件溯源的做法是依事件序重播出目前狀態,序要單一來源(https://tacnode.io/glossary/event-sourcing)。

**Finding 2:選擇點那一半的「默許」混進了「人放行不是需求」**

severity: minor
blocking: no
file: `docs/lumos-toolchain-knowledge/Projects/統計AI決定翻出與攔下_計劃.md`(範圍 2 與〈白話〉「默許」定義)
- 失敗場景:
  - 清單那一半的「默許」是人明確答「照這樣」。
  - 選擇點那一半把「人放行:不是需求」也併進同一個詞。這是人判定該行為不需要規格,不是人同意 AI 的選擇。
  - 讀者把兩半的「默許」加起來,會高估「AI 的決定被人認可」的數量。
  - 輸出有分項列出(人裁寫回、人放行「不是需求」),所以不會誤導成錯的結論。
引句:「默許(人明確答照這樣;只代表人點頭,看不出 AI 判得對不對)」
依據: rule:問卷方法學把「同意」(acquiescence,受訪者不管內容都傾向答同意)和「無意見、不知道」(item nonresponse)分成兩個指標,語意不同的答案不合併(https://sk.sagepub.com/ency/edvol/embed/survey/chpt/acquiescence-response-bias、https://sk.sagepub.com/ency/edvol/embed/survey/chpt/dont-knows-dks)。

**Finding 3:「還沒回答」把「問了沒答」和「根本沒問到」併成一格**

severity: minor
blocking: no
file: `scripts/lumos:22800`
- 失敗場景:
  - 問卷實務把「呈現了但沒答」(item nonresponse)與「根本沒呈現」(skip logic、未問)分開記。
  - 這份 diff 因為帳上沒記問過哪幾題,拆不開。輸出已照實講「分不開」和原因,所以不算把沒查的當查過。
  - 數字大時,讀者仍可能解讀成「人不理會的比例」,實際上可能多半是沒問到。
引句:「問了沒答與排在五題之外、還沒問到的分不開:先問的五題每次照還沒答的重挑」
依據: rule:問卷把 item nonresponse(題呈現了但沒答)與未呈現分開處理,前者是 satisficing 的指標(https://www150.statcan.gc.ca/pub/12-001-x/2022001/article/00001/05-eng.htm、https://reference-global.com/download/article/10.2478/jos-2022-0044.pdf)。

## 四題的結論(都沒到 finding)

1. **取最新還是累積:一致。**
   - Stryker 的壞法狀態是每個壞法最近一次的結果(Killed、Survived、Ignored 等),報告以最新狀態算分數。
   - 事件溯源是由事件序重播出目前狀態,必要時另保留歷史。
   - 這份 diff 每行只取最新處置,殺掉之後又存活就作廢殺掉那格,方向對。
   - 放行與殺掉分兩格,等於把「設定面的放行」和「結果面的殺掉」分開,比 Stryker 的 Ignored 更細。
   - 唯一值得注意的是 Finding 1 的邊角。
2. **分母拿不到時的做法:只印絕對數有依據,不誤導。**
   - 世界上補分母有三條路:缺陷植入(bebugging),用 R = K·(N−M)/M 估剩餘缺陷;多審查者的 capture-recapture;內外部發現率比。
   - 植入法有效性爭議大。Boehm 與 Port 寫過,它因為植入的缺陷不像真缺陷而退出實務。capture-recapture 的估計多半偏低、不穩。
   - 所以「不印比率、印算不出來」是保守且合理的做法。這輪的世界鏡頭席建議過植入已知決定,這份沒做,也合理。
3. **默許與沒回答:**
   - 世界上把兩者分開:同意偏誤(acquiescence)是答了同意;不知道或沒答是 item nonresponse。
   - 這份 diff 把「照這樣」印成默許,並註明「只代表人點頭」,對得上。
   - 問題只在沒回答那格不夠細,見 Finding 3。
4. **人機決策的覆核量法:能對上,但缺條件分母。**
   - 文獻(https://arxiv.org/html/2401.15356v4、https://arxiv.org/html/2304.08804)用「依 AI 是否正確分別看」的適當依賴度:AI 對時被接受、AI 錯時被推翻。單一推翻率本身有歧義。
   - 這份的「錯了要改」就是推翻數,「默許」就是接受數,可以對上。
   - 因為不知道 AI 對錯的底牌,只能是絕對數,而「0 個推翻」可能表示 AI 全對,也可能表示人在橡皮圖章。EU AI Act 第 14 條的自動化偏誤討論(https://www.cambridge.org/core/journals/european-journal-of-risk-regulation/article/automation-bias-in-the-ai-act-on-the-legal-implications-of-attempting-to-debias-human-oversight-of-ai/C97C85015056C09326944DE55CBC4D2C)也指出,這種證明很難。
   - 輸出已寫明「看不出 AI 判得對不對」,足夠。

## 建議(不列 finding)

- 低成本補分母:隔一段時間在 AI 決定清單裡混進幾題已知答案的決定(植入),看被翻出幾題。這能估「漏掉的」,但植入要像真的才有效,要另開實驗。
- 記帳時多記一筆「這次問了哪幾題」,就能把「還沒回答」拆成問了沒答與沒問到。這需要新事件,與這份計劃「不新增事件」的限制衝突,留給日後。
- 放行與殺掉的比序,可改成兩邊都用同一種序(都用讀入序,或都用時間戳)。

## 查了哪些詞、看了哪些網址

- 查的詞:
  - Stryker mutant states Survived Killed NoCoverage Ignored。
  - defect containment effectiveness unknown escaped defects denominator capture-recapture。
  - acquiescence bias vs nonresponse don't know。
  - human override rate AI-assisted decision overreliance。
  - event sourcing projection latest state vs history,同一搜尋也帶了 Jira reopen rate,但結果只回了事件溯源,Jira 沒查到。
  - defect seeding bebugging。
  - rubber-stamping human oversight EU AI Act。
- 讀了的網址:
  - https://stryker-mutator.io/docs/mutation-testing-elements/mutant-states-and-metrics/(用 WebFetch 讀了全文)。
  - 其餘引用的網址只看到搜尋摘要,沒有讀全文:
    - https://sk.sagepub.com/ency/edvol/embed/survey/chpt/acquiescence-response-bias
    - https://sk.sagepub.com/ency/edvol/embed/survey/chpt/dont-knows-dks
    - https://www150.statcan.gc.ca/pub/12-001-x/2022001/article/00001/05-eng.htm
    - https://arxiv.org/html/2401.15356v4
    - https://arxiv.org/html/2304.08804
    - https://tacnode.io/glossary/event-sourcing

## 未驗範圍

- Jira 與缺陷追蹤系統如何處理票重開的取狀態做法:這輪沒查到,Q1 只有 Stryker 和事件溯源兩個來源。
- 缺陷攔截率「分母不可得」的業界明文處理:沒找到直接討論這件事的文獻,只能引植入與 capture-recapture 當替代。
- 「默許」在需求確認領域的專有定義:只查到問卷方法學的對應概念。
- Finding 1 的時鐘混用:沒造帳實跑,也沒讀 `r5-snapshot.patch` 全文與完整測試,只讀了修補差異和該處程式的行號。
- 沒讀 r1–r4 報告、intake、fix.json、cap-retro*.json;沒跑任何測試;沒動 repo。
- 清理已照指令跑完:`rm -rf /tmp/lumos-seat-work/code-統計AI決定翻出與攔下/世界鏡頭-sonnet`。

總結:這輪最高等級 minor
