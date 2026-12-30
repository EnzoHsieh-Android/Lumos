severity: major

## F1 補漏第一次試驗被寫成「漏的全部當場問」,還說兩次都沒量過「登記成題、列在回覆裡」
severity: major
blocking: 是
引句:「兩次都沒量「登記成題、列在回覆裡」這種放法;第二次的清單是一張頁面,那一頁後來停案了。」
file: `docs/lumos-toolchain-knowledge/Projects/問人之前先補漏檢查_計劃.md:47`
依據: file: `governance/eval/gap-check-2026-12/提示.md:17`
- 同一個合併請求裡,「第一次加進手冊的那一步」逐字寫的是:漏掉的登記進題目清單,「補進來的跟原本的題一起照第 3 點挑著問,沒問到的照樣列給人看」。
- 第 3 點(f56fbe08d 版 `skills/lumos-project-notes/SKILL.md`)就是急的一次問完、其餘最多五題、沒問到的列在回覆裡。所以第一次量的正是「登記成題、列在回覆裡」。
- 同一篇 `:35` 的表頭「第一次:漏的全部當場問」也跟這段提示不合。實際每份問到 17.2 題是量出來的結果,不是做法本身的規定。
- `:54` 的重開條件 2 把「登記成待決題、急的當場問、其他一件一題列在回覆裡」當成還沒量過的樣子。以後的人會以為這是新做法,照它花 72 份題、144 場重量一次。其實第一次已用幾乎同樣的指示量過,而且沒過「最多多 3 題」。重開條件也沒提這一點,72 份的估算只算了「整件沒提」那條門檻。
- 若作者另有依據(例如第一次的補丁實際行為跟手冊文字不同),筆記要寫出來。補丁沒放進 repo,我只能讀提示文字。

## F2 「已決那一步」的重開條件指向一個已經停掉、而且改成不收回答的試做
severity: minor
blocking: 否
引句:「「一頁給人看」的試做版會先照這個方式收。」
file: `docs/lumos-toolchain-knowledge/Projects/已決那一步登記人的回答_計劃.md:288`
依據: file: `docs/lumos-toolchain-knowledge/Projects/動工前給人看的一頁_計劃.md:22`
- 收回答的那一版已停案,只印頁版明寫「不收你的回答」,後來也停案。
- 讀者會以為重開條件第一條「快要成立了」,在等一個不存在的試做。同一批的幾篇停案筆記對此說法不一致。

## F3 「三份稿、四次設計審」的份數對不上
severity: minor
blocking: 否
引句:「三份稿、四次設計審都破在分不清人說過什麼、那句話管到哪裡」
file: `docs/lumos-toolchain-knowledge/Systems/情境出題.md:51`
依據: file: `docs/lumos-toolchain-knowledge/Projects/動工前給人看的一頁-只印頁_計劃.md:35`
- 那張表有四列:收回答、同一份補過、只印頁、只印頁改過。照版本算是四份稿,照文件算是兩份,都不是三。
- 只印頁計劃的開頭 `:20` 也寫「三份稿」。

## F4 one-page 說明檔的「結果」少了最要緊的反例,頁長數字也只是舊版的
severity: minor
blocking: 否
引句:「改成每一項都要有一行後 36 場全對;每頁平均 17.0 與 16.2 項,最多 25 項。」
file: `governance/eval/one-page-2026-12/README.md:11`
依據: file: `governance/eval/one-page-2026-12/perq_expand34-輸出.txt:18`
- 同一資料夾的 `perq_expand34` 顯示:加上「看全部」與改口後,30 場有 10 場內容錯而工具沒退回,也就是替人同意了沒印的項目。要加第三條規則才全對。
- 說明檔只寫到「沒有多記同意」「36 場全對」。照它讀,會以為兩條規則就夠安全。
- 這份說明檔同時服務兩篇計劃,但 17.0、16.2、25 是收回答版的排法。只印頁版全列後是約 24 項、最長 35 項(`r1-改法頁長輸出.txt`)。

## F5 gap-check 說明檔有三處跟資料夾實況不合
severity: minor
blocking: 否
引句:「第一次的 `go.sh` 開頭的本機路徑換掉了,所以跟 `SEAL.txt` 的指紋不同」
file: `governance/eval/gap-check-2026-12/README.md:14`
依據: file: `governance/eval/gap-check-2026-12/第1次/SEAL.txt:1`
- `go.sh` 不在資料夾裡(程式都沒放進來),第 1 次的 `SEAL.txt` 也沒有 `go.sh` 的指紋。這一句講的東西讀者找不到。
- `:9` 寫「主程式的補丁對的是提交 02bab7c23」,但第一次的 `rules.md` 寫前組是 f56fbe08d,02bab7c23 只是第二次的。照它重做第一次會套錯基底。
- `:13` 寫「48 場的逐字紀錄沒有放進來」,但兩次各 48 場,共 96 場。
- 我另外核對過:`rules.md`、`law.json`、題目檔的 sha256 都跟 `SEAL.txt` 相符。

## F6 停案的計劃宣告落在某些 Systems 節點,那些節點沒有寫任何紀錄
severity: minor
blocking: 否
引句:「+  - Systems/lumos-cli-write」
file: `docs/lumos-toolchain-knowledge/Projects/已決那一步登記人的回答_計劃.md:11`
依據: file: `docs/lumos-toolchain-knowledge/Systems/情境出題.md:50`
- 這次只改了 `Systems/情境出題`,加的是補漏與一頁兩條 WHY。
- 「已決那一步」的停案在任何 Systems 節點都沒有一行,它的 `lands_in`(lumos-cli-write、細節出處檢查)是空頭。只印頁計劃列的細節出處檢查也一樣。
- 之後有人改 `question-set` 或 `spec-origin`,系統推給他的家筆記看不到「試過、為什麼不做」,容易重提同一個做法。

## F7 Issue 裡的「24 份真流程、249 題」在 repo 找不到出處
severity: minor
blocking: 否
引句:「有第二回合的 24 份真流程、249 題有建議的題裡,真的沒選的幾題在第二回合都還留在待人。」
file: `docs/lumos-toolchain-knowledge/Issues/建議沒選任何一項也能照建議改成已決.md:30`
依據: file: `governance/review-reports/已決那一步登記人的回答/r3-intake.md:1`
- 我在 `governance/` 與圖譜找 249,只有這一句;沒有指到哪一批資料或輸出檔。
- 這句是「還沒看到真的被誤標」的唯一根據,以後的人無法複核,可能據此降低這篇的優先度。

## 已核對、沒有問題的部分
- **兩次試驗數字**:61→32、47→33.5、11.6→17.2、13.1→9.6、18→11.5、16→8.5、9→44.5、16/138=11.6%、清單 17.3 與 27、71.1→84.1、76.9→84.6、73.6→68.3、秒數、2%~49%、31% 與 26%、門檻過與沒過,都跟兩份結果檔一致。
- **重抽估算**:72 份時 95%/8%、24 份時約兩成誤過,跟 `要幾份題-輸出.txt` 一致。
- **審查件數**:31、29、23、17、5,以及已決那一步的 27/16、23/14、16/5,跟各收貨紀錄一致。
- **只印頁依據**:48 到 122 件、平均 12.8 與 12.6、696/660/36、156/152、391/364、約 24 與最長 35,跟輸出檔一致。
- **Issue 描述的漏洞**:是真的。我在臨時目錄照 repro 做了一次:`question-add`、`decision-add`、`question-set … status=已決` 都收下,`lint` 0 error(只有缺 `lands_in` 的無關提醒),規格閘「待決問題 ✓」。四段齊全。
- **小出入**:`scripts/lumos` 的 `_pq_rule_problems` 除了查有沒有 `decision`,還查它存在且沒作廢,比 Issue 寫的「只查必填欄位」多一點,不影響結論。
- **格式**:四篇計劃與 Issue、情境出題 `lint` 都是 0 問題。停案寫法(`status: superseded`、開頭橫幅)跟鄰居相近。
- **公開內容**:沒看到信箱、憑證或私人專案名稱。有一份席報告含本機路徑(含使用者名稱),但 repo 既有卷證早就大量如此,不另列。

臨時目錄 `/private/tmp/lumos-seat-work/code-missing-topics/arch` 已刪除;repo 沒有改動。
