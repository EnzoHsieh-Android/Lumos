severity: minor

這輪沒有找到會讓數字誤導人的 major。有三條 minor 發現,另有「建議」段。我沒執行 diff 的程式。下面第 1 條是讀程式推出的,沒有用測試重現。

## Findings

**1. 放行被殺掉蓋掉、殺掉作廢時一起消失,跟計劃寫的「放行照留」不符**

severity: minor
blocking: no
file: `scripts/lumos:22634`(`del c["last_disp"][key]`),搭配 `scripts/lumos:22654` 與 `scripts/lumos:22444`

失敗場景:一行先被人放行,之後被殺掉,再又存活。
- 殺掉那筆用 `last_disp[key] = ("kill", …)` 直接蓋掉放行。
- 存活時整個 `del`,放行跟著消失。
- 結果這行被算進「沒有處置紀錄」。該行的放行其實還留在 `row_waive`,只是這段統計看不到。
- 「默許」少算,「沒有處置紀錄」多算,讀的人會以為還沒人看過。
- 方向偏保守,不會把沒查的當查過,所以只列 minor。

世界做法:
- 事件溯源的投影要能把「撤銷」回到前一個狀態,不是整筆清空。
- Stryker 的 ignored 是獨立於跑測結果的標記,不會因為某次跑出 killed 或 survived 就消失。

`引句:「殺掉之後又存活:那筆殺掉不再是處置(放行照留)」`
`依據: rule:Stryker 把 ignored 當作與跑測結果無關的獨立狀態,不影響分數但仍留在報告中,見 https://stryker-mutator.io/docs/stryker-js/disable-mutants/ 與 https://stryker-mutator.io/docs/mutation-testing-elements/mutant-states-and-metrics/`

**2. 「默許」這個詞,把「人明確答照這樣」跟「沒回答」放在同一個詞底下談,容易被讀成 AI 做對了**

severity: minor
blocking: no
file: `scripts/lumos:22800`

失敗場景:
- 這行印「默許(人答照這樣)N」,旁邊是「錯了、要改 M」。
- 讀的人會把 N 當成 AI 決定正確的數量。
- 人機協作審計的實務是:接受率本身分不出人是認真確認還是橡皮圖章。
  - 接受只要一個點擊,推翻要寫理由,所以接受數會偏高。
  - 業界建議搭配「植入已知錯誤看有幾個被抓到」或 override precision/recall。
- 要求工程那邊,「沉默」通常算未確認,「明確答覆」是正式確認。
  - diff 的「默許」其實是明確確認。
  - 詞義跟通行用法相反,容易讓人以為「默許」包含沒回答的。
- 只印絕對數、不印比率,已經降低誤導,所以只列 minor。

`引句:「默許(人答照這樣){lists['ok']}、還沒回答 {lists['open']}」`
`依據: rule:接受率單獨看分不出橡皮圖章與模型好,見 https://www.corporatecomplianceinsights.com/human-in-loop-just-another-rubber-stamp/ 與 https://www.edps.europa.eu/data-protection/our-work/publications/techdispatch/2025-09-23-techdispatch-22025-human-oversight-automated-making_en;沉默視為未確認、需明確簽核,見 https://www.sei.cmu.edu/blog/eliciting-and-analyzing-unstated-requirements/(僅間接支持)與 https://techwell.com/techwell-insights/2014/07/ambiguous-sounds-silence-why-you-should-ask-input`

**3. 「還沒回答」把「問了沒答」和「根本沒問到」混成一個數**

severity: minor
blocking: no
file: `scripts/lumos:22746`

失敗場景:
- 排在五題之外、從沒問給人的題,跟問了但人還沒答的題,都算進「還沒回答」。
- 讀的人會以為有這麼多題在等人回覆。
- 實際上有一部分是流程沒問。
- 括號有註明「含排在五題之外、沒問到的」,所以不算誤導,只是把兩類混在一起。

世界做法:
- 問卷研究把「單位未回應」「題項未回應(不知道、拒答)」「不適用或未施測」分開統計。
- 但我沒查到 AAPOR 本身對這幾類的條文,只有 SAGE 百科的二手說明。

`引句:「out["open"] += sum(1 for i in ids if i not in said)」`
`依據: rule:問卷把未回應、題項未回應、不適用分開報告,AAPOR 建議完整揭露,見 https://sk.sagepub.com/ency/edvol/embed/survey/chpt/dont-knows-dks 與 https://www.fcsm.gov/assets/files/docs/IHSNG_cop00proceedingver.pdf(二手來源,未讀到 AAPOR 原文)`

## 四題的結論

**題 1(最新一筆還是累積)**
- 取每個項目最新狀態的做法,跟突變測試工具一致。
- Stryker 增量模式是沿用上次報告的結果,符合「取最新」。
- 但那頁沒有逐字寫「取最近一次結果、不累積」,計劃〈依據來源〉引的是推論,不是原文。
- 缺陷追蹤那邊,reopen 次數是另外累積的一個計數器,票的狀態仍取最新。
- 「殺掉後又存活,殺掉作廢」符合最新狀態語意。
- 但上面第 1 條的放行遺失是實作漏洞。

**題 2(分母拿不到)**
- 只印絕對數、不印比率,有業界支持。
- 階段攔截率的定義需要「抓到的加漏到後面的」當分母,見計劃引的 isixsigma 與 SEI。
- 我只看了這兩個來源的標題與搜尋摘要,沒逐字核對。
- 業界有估計分母的低成本替代,見下面「建議」。

**題 3(默許與沒回答)**
- 沒查到有通行定義會把「明確答照這樣」和「沒回答」併成同類。
- 所以 diff 把兩者分開是對的。
- 問題只在用詞,見第 2 條。

**題 4(人機決策審計指標)**
- 現成的指標有接受率、推翻率,以及 override precision 與 override recall。
- diff 的「默許、錯了要改、還沒回答」大致對應 accept、override、unreviewed,分類對得上。
- 缺的是看接受是否出於認真審的機制(見建議)。

## 建議(不列 finding)

- **用 defect seeding 補分母。**
  - 在樣本規格裡植入已知的 AI 自補決定,看有幾個被列出來。
  - 這樣可以估「漏掉多少」,不用等封存實驗。
  - 公式見 McConnell:總數 = 植入數 ÷ 找到的植入數 × 找到的原生數。
  - 限制是植入的缺陷要像真的,而且要在被量的檢查之前植入。
  - 來源:https://stevemcconnell.com/articles/gauging-software-readiness-with-defect-tracking 與 https://users.ece.cmu.edu/~koopman/dsnwdb/wdb02_boehm.pdf。
- **capture-recapture 現在用不上。** 研究指出檢查者少於 4 個時所有模型都不準,這裡只有一個審查者。來源:https://publica.fraunhofer.de/handle/publica/197040。
- **兩半窗口不同。** 清單不分 `--since`,選擇點照 `--since`。標頭有寫明,兩半也沒相加,所以不誤導。以後若要合計,先對齊窗口。
- **等價放行要留意。** 研究指出人判等價容易錯,誤判會把真漏洞排除。diff 把「等價」單獨列成「人判不算決定」,方向正確。來源:https://homes.cs.washington.edu/~rjust/publ/equi_mutants_ems_issta_2024.pdf。

## 查了哪些詞、看了哪些網址

**搜尋詞**
- Stryker mutant states and metrics survived killed ignored mutation score incremental last result
- event sourcing projection latest state vs cumulative history reopened issue metrics Jira resolution reopen count
- defect detection percentage denominator unknown escaped defects capture-recapture estimate inspection defects remaining
- AAPOR nonresponse item nonresponse "don't know" vs acquiescence bias survey definitions
- human override rate AI decision support metric automation bias rubber-stamping acceptance rate human-in-the-loop audit
- requirements elicitation silence is not consent stakeholder no response implicit approval vs explicit sign-off confirmation
- defect seeding error seeding estimate remaining defects review effectiveness without denominator
- Stryker mutation testing "ignored" mutant excluded from mutation score vs equivalent mutant human reviewed

**實際讀全文的網址**
- https://stryker-mutator.io/docs/stryker-js/incremental/

**只看到搜尋摘要、沒讀全文的網址**
- https://stryker-mutator.io/docs/mutation-testing-elements/mutant-states-and-metrics/
- https://stryker-mutator.io/docs/stryker-js/disable-mutants/
- https://stryker-mutator.io/docs/mutation-testing-elements/equivalent-mutants/
- https://www.corporatecomplianceinsights.com/human-in-loop-just-another-rubber-stamp/
- https://www.edps.europa.eu/data-protection/our-work/publications/techdispatch/2025-09-23-techdispatch-22025-human-oversight-automated-making_en
- https://sk.sagepub.com/ency/edvol/embed/survey/chpt/dont-knows-dks
- https://www.fcsm.gov/assets/files/docs/IHSNG_cop00proceedingver.pdf
- https://www.sei.cmu.edu/blog/eliciting-and-analyzing-unstated-requirements/
- https://techwell.com/techwell-insights/2014/07/ambiguous-sounds-silence-why-you-should-ask-input
- https://stevemcconnell.com/articles/gauging-software-readiness-with-defect-tracking
- https://users.ece.cmu.edu/~koopman/dsnwdb/wdb02_boehm.pdf
- https://publica.fraunhofer.de/handle/publica/197040
- https://homes.cs.washington.edu/~rjust/publ/equi_mutants_ems_issta_2024.pdf

## 未驗範圍

- **事件溯源投影:** 沒找到直接談「撤銷後回到前一狀態」的來源,第 1 條對事件溯源的類比是我推論的。
- **缺陷逃逸率:** 計劃引的 isixsigma、SEI、testmuai 三個網址沒逐字核對。
- **AAPOR 原文:** 沒查到 Standard Definitions 本文,問卷那邊只有二手百科。
- **沒讀的檔案:** 沒讀 `scripts/test_lumos.py` 的測試,沒讀 Verification 與 Systems 兩篇節點。
- **第 1 條的重現:** 沒實跑「放行→殺掉→存活」的帳列來確認,是讀程式推出的。
- **規則名稱:** 沒讀程式裡引用的內部規則(`_gov_choice_counts` 之外的函式),也沒查那些函式的行為。

暫存目錄 `/tmp/lumos-seat-work/code-統計AI決定翻出與攔下/世界鏡頭-sonnet` 我沒有建過,已照字面指令跑過 `rm -rf`,沒有輸出錯誤。

總結:這輪最高等級 minor
