severity: minor

## W1 淺複製下「第一次進 git 的日期」不是讀不到,而是讀到錯的較晚日期
severity: minor
blocking: 否(這套判新舊的機制是沿用〈依據來源〉的,不是這份新增的。這份只是把錯誤的前提又抄進〈用詞〉和 Systems/規格閘 的 WHY)
引句:「本機與 CI 淺複製判新舊可能不同(淺複製讀不到第一次進 git 的日期時只看 `created`)」

1. 世界怎麼說:淺複製裡所有檔案的時間戳都會變成「最舊那個可見提交」的日期,比真實日期新(https://kiwix.lema.org/stackoverflow.com_en_all_2023-11/questions/73900314/git-getting-a-consistent-time-stamp-across-machines)。用「最早提交日」當建立日的做法,在淺複製的 CI 上也會踩到同一個坑(https://dev.to/seblandwehr/valid-createdat-and-updatedat-dates-with-nuxt-content-after-clones-using-the-git-history-i0h)。業界的解法是 `fetch-depth: 0` 或先 unshallow(https://discourse.gohugo.io/t/problems-with-gitinfo-in-ci/22480)。
2. 我們的寫法:`_plan_sources_is_new` 取 `created` 與 git 第一次進入日期中較晚者(`scripts/lumos:15118`)。
3. 情境:
   - 舊計劃 `created: 2026-11-20`。
   - CI 用 `--depth=1` 或 `--depth=50` 淺複製,截斷邊界提交落在 2026-12-20。
   - `git log --diff-filter=A` 在淺複製裡不會失敗。它會把這份計劃回成邊界提交的日期,因為在被截斷的歷史裡,那個提交就是它第一次出現的地方。
   - 較晚者取到 2026-12-20,不早於生效日 2026-12-15,於是舊計劃被判成新計劃。
   - 結果:本機把它當舊計劃只印 ⚠,CI 卻在推送前範圍覆蓋這道檢查把它擋下。
4. 計劃寫的前提是「讀不到時只看 created」,實際上不是讀不到,而是讀到截斷邊界日期。這份只對計劃自己動到的檔擋,影響面不大,所以列 minor。
5. 建議:
   - 把 WHY 裡的措辭改成「淺複製下第一次進 git 的日期會被截斷邊界取代,通常偏新」。
   - 在 CI 偵測到 `.git/shallow` 時,新舊只看 `created`,或要求 `fetch-depth: 0`。
   - 補一支「模擬淺複製」的測試,守住這個差異。

## W2 範圍編號是順序號,重排後回指會悄悄指錯項,機械檢查抓不到
severity: minor
blocking: 否(這是已承認的取捨,只是缺一條回頭條件)
引句:「子項(縮排的 `1.`、`-`、①這類圈號)歸它的上層,不另算一項。編號就是項的身分。」

1. 世界怎麼說:層級式或順序式的需求編號,在重構時一定會變,變了追溯就斷(https://issues.omg.org/issues/SYSML16-204)。標準做法是追溯用不變的 ID,順序號只當顯示用(https://danieleades.github.io/requiem/core-concepts/traceability.html)。IBM RequisitePro 的例子也顯示,重編一項會讓周圍的編號跟著移(https://www.ibm.com/support/pages/node/95551)。
2. 情境:
   - 新計劃範圍有 1–4 項,條款 S2 標 `[scope:2]`,S3 標 `[scope:3]`。
   - 作者把第 2 項與第 3 項對調,或把一項搬到前面,總數不變。
   - 每個 `[scope:N]` 都還指到存在的項,覆蓋仍然全綠,但 S2 驗的已經是另一件事。
   - 刪一項再補一項時也一樣。
   - 只有「總數變多或變少」才會因為指到不存在的項而被抓到。
3. 計劃〈天花板〉第 1 點只講了「條款寫得夠不夠完整」,沒講這個重排漏洞。
4. 建議:至少在〈天花板〉補一條,並附回頭條件(依鐵則 4 寫成 `REVISIT:` 一行)。若要機械守住,可以讓 `[scope:N]` 帶範圍項標題前幾字的指紋,或讓規格閘在範圍項標題變動時提示。

## W3 新計劃裡「沒有任何 `[scope:]` 的條款」不被點名,只擋反方向
severity: minor
blocking: 否
引句:「新計劃條款全沒標 `[scope:]` 時照樣逐項列、擋下——刻意的。」

1. 世界怎麼說:Spec Kit `/analyze` 同時報兩個方向,一是沒有任務的需求,二是沒有對應需求或故事的任務(https://www.mintlify.com/github/spec-kit/commands/analyze)。NASA 的指引也說,雙向追溯裡沒有來源的孤兒項要由團隊與保證人員逐一審視(https://swehb.nasa.gov/x/x4AIAw)。
2. 情境:
   - 新計劃的範圍 1–3 都被 S1–S3 覆蓋。
   - 作者另外加了 S4,忘了標 `[scope:]`,或這條條款驗的是範圍根本沒寫的事。
   - 規格閘全綠。
   - 這條條款是驗證端的孤兒,工具看不出來。
   - 同樣的作者疏漏,在範圍端會被擋,在條款端不會。
3. 計劃只做了「範圍到條款」加上「條款指到不存在的範圍項」。
4. 建議:若不想擋,至少在新計劃對「沒有 `[scope:]` 的條款」印一行 ⚠,效果等同 Spec Kit 的孤兒任務表。`situation-rule` 自動插入的條款要排除,天花板第 4 點已提到。

## 各面結論(沒有構成發現的部分)

**面 1:需求追溯矩陣與雙向覆蓋**
- 查了:NASA 軟體工程手冊的雙向追溯(https://swehb.nasa.gov/x/x4AIAw)、Parasoft 的 DO-178C 追溯頁(https://www.parasoft.com/learning-center/do-178c/requirements-traceability/)。
- 世界怎麼說:
  - 雙向是指「前向」(需求到實作與驗證)和「後向」(實作與驗證回到需求),同一張矩陣可以兩個方向一起看。
  - 孤兒項要審視,不要求一律消滅。
  - Parasoft 明說追溯本身不證明需求有被滿足。
- 搜尋結果沒有引到 IEEE 29148、DO-178C、ISO 26262 的條文,所以「不需要驗證的需求怎麼處理」這題沒有查到一手依據,只能判不準。
- 對照:前向做得到位;`[noclause:理由]` 加上理由門檻,等於把「刻意不驗」明文化,方向和業界一致。後向只做了一半(見 W3)。天花板第 1 點也已承認追溯不證明驗得夠完整,這和 Parasoft 的說法一致。
- 結論:一致,附 W3。

**面 2:SDD 工具(Spec Kit、BMAD、Kiro、OpenSpec)**
- 查了:Spec Kit analyze 的第三方鏡像(https://www.mintlify.com/github/spec-kit/commands/analyze)、Kiro 官方文件與 cc-sdd(https://kiro.dev/docs/specs/best-practices/)。
- 世界怎麼說:
  - Spec Kit 的覆蓋表是「需求鍵、有沒有任務、任務代號」,覆蓋率是「至少有一個任務的需求」佔比,並另列孤兒任務。
  - Kiro 官方文件沒找到「`_Requirements:_` 回指寫錯」的已知 issue。它的處理方式是改完需求後用 Refine 與 Sync Files 重生下游。
  - cc-sdd 規定需求沒有數字 ID 就停下來要求先補。
  - BMAD 與 OpenSpec 這輪沒查到可對照的處理規則,也沒找到相關 GitHub issue,屬於判不準,不影響結論。
- 對照:我們比它們嚴格(機械擋,不是 AI 推斷),且在同一份筆記裡可重算,不需要 Sync 這種重生步驟。唯一沒學到的是孤兒方向(見 W3)。
- 結論:一致。

**面 3:回指標記放驗證端還是需求端**
- 世界怎麼說:
  - Kiro 與 cc-sdd 放在任務端;BMAD 放在故事端的 `covers`;追溯矩陣是獨立的對照表。
  - 業界的已知坑是順序號重排(見 W2)。
  - 合併衝突方面,ESLint 團隊拒絕把行號放進 suppressions 檔,理由是行號在 git 合併後又會失效(https://eslint.org/blog/2025/04/introducing-bulk-suppressions/)。
- 對照:標記放在條款定義行,是同一行的內嵌標記,和同一行的 `[test:]` 並排,合併衝突的面積比獨立對照表小,也沒有行號依賴。
- 結論:放置位置一致;編號身分不一致(見 W2)。

**面 4:生效日與「只擋新的」漸進導入**
- 查了:SonarQube 的 New Code 文件(https://docs.sonarsource.com/sonarqube-server/latest/user-guide/about-new-code/)、ESLint bulk suppressions(https://eslint.org/docs/v9.x/use/suppressions)。
- 世界怎麼說:
  - SonarQube 的天數視窗會隨日曆移動,視窗過後的舊問題就變成整體程式碼。
  - ESLint 存的是「每個規則每個檔的計數」,不是行號。
  - ESLint 有 `--prune-suppressions` 處理過期項,而且有人要求「過期不要退出失敗」(同上連結)。
- 對照:
  - 我們的做法是固定生效日加計劃自己的建立日,不隨日曆滑動,所以沒有「視窗過後舊項被悄悄重分類」的問題。
  - 我們只查「這次推送改到的計劃」,等同 SonarQube 的 reference branch 模式,方向一致。
  - 沒有 baseline 檔,所以沒有 stale-suppression 與合併衝突的問題。
  - 唯一的坑是日期的來源在淺複製下會漂移(見 W1)。
- 結論:大致一致,附 W1。

Sources:
- [Spec Kit analyze(鏡像文件)](https://www.mintlify.com/github/spec-kit/commands/analyze)
- [SonarQube about new code](https://docs.sonarsource.com/sonarqube-server/latest/user-guide/about-new-code/)
- [NASA SWEHB 雙向追溯](https://swehb.nasa.gov/x/x4AIAw)
- [Parasoft DO-178C 追溯](https://www.parasoft.com/learning-center/do-178c/requirements-traceability/)
- [Kiro best practices](https://kiro.dev/docs/specs/best-practices/)
- [ESLint bulk suppressions 公告](https://eslint.org/blog/2025/04/introducing-bulk-suppressions/)
- [ESLint suppressions 文件](https://eslint.org/docs/v9.x/use/suppressions)
- [OMG SysML 階層 ID 議題](https://issues.omg.org/issues/SYSML16-204)
- [Requiem 追溯文件](https://danieleades.github.io/requiem/core-concepts/traceability.html)
- [IBM RequisitePro 重編號](https://www.ibm.com/support/pages/node/95551)
- [淺複製時間戳(stackoverflow 鏡像)](https://kiwix.lema.org/stackoverflow.com_en_all_2023-11/questions/73900314/git-getting-a-consistent-time-stamp-across-machines)
- [淺複製與建立日(dev.to)](https://dev.to/seblandwehr/valid-createdat-and-updatedat-dates-with-nuxt-content-after-clones-using-the-git-history-i0h)
- [Hugo GitInfo 在 CI 的問題](https://discourse.gohugo.io/t/problems-with-gitinfo-in-ci/22480)

我沒建過臨時目錄,不需要刪。
