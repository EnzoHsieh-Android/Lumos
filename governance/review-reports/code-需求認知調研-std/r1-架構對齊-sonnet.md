severity: major

### F1 動工前改成一頁十二條,沒交代主人 2026-12-24 親裁的五題上限與分批規則

severity: major
blocking: yes
引句:「主人 2026-12-17 裁的是動工前、寫完後各問最多五題,見」
依據:
- file: `docs/lumos-toolchain-knowledge/Systems/細節出處檢查.md:92` 的決策 d2 是主人 2026-12-24 親裁,`valid: true`。內容是挑給人的題(spec-origin、choice-points)一次最多五題的上限不變,超過就分批,會影響程式的題都問完、答完,才寫受影響的部分。
- file: `docs/lumos-toolchain-knowledge/Projects/決定分類與等價證據與有值斷言_計劃.md:23` 是主人 12-21 那批的現行挑題法,寫明題數上限不變。
- 被審筆記的決策 d1(file: `docs/lumos-toolchain-knowledge/Projects/需求沒弄懂就自己決定_調研.md:40`)與第 171 行只說取代 2026-12-17 那一筆。全篇沒提 12-24 與 12-21 這兩筆,也沒說新的一頁跟分批規則怎麼併:十二是否取代五、其他時點的五題是否照舊。
- 決策 d2 與表格末列的「沒回的題停下來等」,是同一篇家節點 d1、d2 已裁過的規則。這裡另記成一筆新裁定,沒有連回原決策。
- `細節出處檢查` 那一篇沒有任何指向這次改裁的標示。

建議:在新筆記交代跟 12-24 d2 的關係,並在該決策所在的節點照專案做法標一筆。還沒做出來,所以不必現在就把舊決策改成 `valid: false`。

### F2 代裁項目只寫在正文表格,沒進決策欄位

severity: minor
blocking: no
引句:「**Oreo 代裁**的是協調這次工作的 AI 定的,不是主人,待主人複核。」
依據:
- 鄰居把 AI 代裁也記在開頭欄位的 `decisions`,並註明待複核。
  - file: `docs/lumos-toolchain-knowledge/Projects/動工前給人看的一頁-只印頁_計劃.md:18`
  - file: `docs/lumos-toolchain-knowledge/Projects/沒講定的決定改成直接列_計劃.md:23`
- 被審筆記的 `decisions` 只有主人裁的三筆。第 1、2、6、7 項代裁只出現在〈建議與裁定〉表(第 197 到 203 行),`lumos decisions` 查不到。

### F3 選擇點路線只加了改裁段,第 3 步與撤除條件仍以直接問主人為前提

severity: minor
blocking: no
引句:「測試檢查與推送擋下照舊。見 [[Projects/需求沒弄懂就自己決定_調研]] d3」
依據:
- file: `docs/lumos-toolchain-knowledge/Projects/選擇點對應需求路線_計劃.md:64` 第 3 步仍是「存活翻成業務問題交人」。
- 同檔第 76 行的 `RETIRE-IF` 用「交人的存活」與人裁回答比例當撤除條件。d3 做出來之後,存活不再直接問主人,這些數字量不到。
- 第 31 行的改裁段沒說第 3 步與這條撤除條件要怎麼處理。
- ⚠ 改裁尚未實作,要現在改還是等實作計劃再改,交編排者判。

### 三問

**1. 位置與連結方向**
- 位置與命名跟鄰居一致:`Projects/<主題>_調研`。
- 抽查的 `related` 與正文連結,目標檔都存在:`AI補`、`選擇點路線`、`標明細節`、`沒講定`、`問人之前`、`只印頁` 等。
- 〈跟剛停案的一頁是什麼關係〉轉述了只印頁那篇的重開條件,但它是在逐條判斷成不成立,也有連回原篇,不列為第二份來源。
- 舊裁定的標示:`標明細節` 與 `選擇點路線` 有在正文加改裁段。12-24 那筆沒有標,見 F1;選擇點路線內部沒改完,見 F3。
- 對照:file: `docs/lumos-toolchain-knowledge/Projects/標明細節是誰說的_計劃.md:45`、`docs/lumos-toolchain-knowledge/Projects/選擇點對應需求路線_計劃.md:31`。

**2. 命名、欄位、前綴、章節、回頭條件**
- 開頭欄位、標籤、`FACT`/`WHY` 的必有鍵、`PRIOR-ART`、`RETIRE-IF`、帶日期的 `REVISIT`、〈依據來源〉表都跟規則一致。編排者給的 `lumos lint` 0 問題,我重跑結果相同。
- 對照:file: `docs/lumos-toolchain-knowledge/Projects/iOS效能檢查工具_調研.md:20`、`CLAUDE.md`〈寫筆記時〉。
- 唯一的落差是代裁的記法,見 F2。

**3. 第二種做法**
- 沒有引入新的筆記寫法。「改裁」「另裁」的正文標示與「代裁、待複核」的說法,專案裡都有前例(file: `docs/lumos-toolchain-knowledge/Projects/排程鎖換核心檔案鎖_計劃.md:118`、`docs/lumos-toolchain-knowledge/Projects/合併前查審查留痕_計劃.md:58`)。
- 跟既有裁定有一處沒交代的矛盾,見 F1。

證據包沒有任何項目(`items` 是空的),以上發現都來自自己開檔核對。我沒有建暫存目錄,也沒有改任何檔。

不對齊共 3 條,其中 major 1 條
