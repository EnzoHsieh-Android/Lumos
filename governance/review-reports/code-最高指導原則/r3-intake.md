# 第 3 輪收貨紀錄(複看第 2 輪的修補)

一席 claude-sonnet-5-6(從逐字稿核對)。引句全部錨到,報告存自逐字稿最後一則回覆,沒有改字。沒有動過 repo。單家族視角:沒有派別家模型。

## 重現

| 編號 | 席 | 結果 | 怎麼重現 |
|---|---|---|---|
| c22 | 單reviewer F1 | HIT | 讀 `_codeloop_marker_skipped`:說明寫「只跳代碼審留痕要求這一步」,呼叫端只有 `_codeloop_review_block`;合約測試已被跳過時它還會拒絕生效 |
| c23 | 單reviewer F2 | HIT | `toolkit_problems` 只被新專案檢查總表用到,推送前、提交前、雲端都沒有呼叫 |
| c24 | 單reviewer F3 | HIT | 掃描名單沒有 `.claude/output-styles`;修好後同一種檔在測試的假專案裡點名得到 |
| c25 | 單reviewer F4 | HIT | 波浪號圍欄、縮排圍欄、沒收尾的註解,修前回沒有問題;修好後三種都紅 |
| c26 | 單reviewer F5 | HIT | 「**可**」修前判錯;修好後不誤報,「**可**」寫在沒有開關的那一道照樣紅 |
| c27 | 單reviewer F6 | HIT | 修前的樣式只認 `python `,也不看雲端有沒有設略過變數;修好後兩種都讀得出來 |
| c28 | 單reviewer F7 | HIT | 讀 `code-loop pass`:記通過前會先跑一次選擇點 |

歸因:c22、c26、c27 是第 2 輪的修補造成的(那一欄與比對都是那次新加的);c23、c25、c28 修之前就有;c24 修之前也有(更早的名單更短)。

另外兩個「沒查到對應程式」的說法我自己補查:「寫進新條款要附人的原話」在 `lumos situation-rule`,沒有互動終端又沒帶原話就拒收;部署後驗收是 AI 要收工時擋一次,同一批不重複擋。

機檢:stale-text 單reviewer-sonnet#F1,F2,F7
機檢:test-gap 單reviewer-sonnet#F3,F4,F5,F6

## 分組與修法

1. **對照表寫錯**(c22、c23、c28;第三輪有這一組):
   - 「單次略過」多一個值「部分」,登記表寫明每個變數是整道不跑還是只跳過一項;十一個關得掉關卡的變數我這次逐一讀過主程式,只有代碼審那一個是部分,其他十個都是整道不跑。
   - 「不適用」定義成「它本身不擋」,工具檔完整改成這個;測試多一條:推送前的閘不准寫成不適用。
   - 我把表上每一列「它真的會擋嗎」重新對過一遍:其餘寫「可」「部分」「不可」的,各自都找得到擋下的地方。
2. **測試漏抓或誤報**(c24、c25、c26、c27;第三輪有這一組,這輪都是小問題):找抄本改問 git 有哪些檔,不再自己列資料夾;圍欄照 Markdown 規格認;比對前去掉粗體與反引號;雲端那欄連「設了略過變數」一起看。

全部折入,沒有放行。

逐行改壞用最後一版重跑,結果見 `r3-mutation.txt`。

## 先查世界

- 組 1 PRIOR-ART: ESLint 外掛圈的 eslint-doc-generator 從規則的程式資料產生規則表,`--check` 在有差異時紅。採用「能算的欄位由程式比」;不採用整張自動產生,因為「證據」「誰能放行」程式裡沒有資料。https://github.com/marcalexiei/eslint-doc-generator https://unpkg.com/eslint-doc-generator@3.7.0/README.md
  方向:對 — 同樣的問題業界就是把能算的欄位交給檢查;剩下的人寫欄位只能靠人審,表的說明已照實寫。https://github.com/marcalexiei/eslint-doc-generator https://www.gitbook.com/blog/keep-technical-documentation-accurate
- 組 2 PRIOR-ART: CommonMark 規定圍欄可用反引號或波浪號、最多縮排三格、沒收尾就到檔尾;照做。行首註解沒收尾到檔尾那一條這次的搜尋沒有查到原文,依我對規格的認識寫的。https://spec.commonmark.org/0.29/changes.html

preflight-4: ran
