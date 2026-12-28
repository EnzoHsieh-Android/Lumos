severity: minor

## F1 兩次真流程補漏試驗沒有開 Verification 紀錄
severity: minor
blocking: 否
引句:「兩次都沒過事先封存的門檻,沒有上線。結論與重開條件看那一篇」
file: `governance/eval/gap-check-2026-12/README.md:3`
依據: file: `docs/lumos-toolchain-knowledge/Systems/情境出題.md:21`
- 同一節點先前的量測都有 `Verification/` 紀錄,並掛在 `verified_by`。「沒擠進五題」那次沒到九成,也照樣開了 `Verification/沒擠進五題的照樣列出來_真流程_2026-12-27`。
- 這次兩次共 96 場的結果只寫在一篇 `status: superseded` 的計劃和節點的 WHY 行裡。
- 後果:沿 `verified_by` 查「問人規則量過什麼」的人看不到這兩次;停案計劃在搜尋裡預設又是藏起來的。

## F2 封存指紋檔用的檔名跟資料夾裡的檔名對不上,說明檔沒交代
severity: minor
blocking: 否
引句:「封存的規則(`rules.md`)、封存時的指紋(`SEAL.txt`)、標準答案(`law.json`)、題目、結果。」
file: `governance/eval/gap-check-2026-12/README.md:7`
依據: file: `governance/eval/leftover-questions-2026-12/README.md:4`
- 兩份 `SEAL.txt` 記的是 `problems.json`,資料夾裡沒有這個檔,實際叫 `題目-已用過.json`。鄰居的檔名跟指紋檔一致。
- 我算過雜湊,兩次的 `problems.json`、`law.json`、`rules.md` 指紋都對得上,所以只是少一句對照。
- 後果:要核對封存的人會以為題目檔沒放進來。

## F3 小實驗資料夾只放輸出,沒放提示與輸入
severity: minor
blocking: 否
引句:「這裡只放輸出;程式是一次性的,沒有放進 repo,指紋在」
file: `governance/eval/one-page-2026-12/README.md:3`
依據: file: `governance/eval/risk-words-2026-12/README.md:22`
- 鄰居 `risk-words`、`leftover-questions` 與同批的 `gap-check`,都放了提示和輸入(`prompts.md`、題目、計劃)。`gap-check` 的說明還寫「跟其他實驗一樣只留規則、題目與結果」。
- `one-page` 沒有展開整批回答的提示與那 12 句話,也沒有急不急判讀的提示。
- 後果:說明檔裡「36 場全對」「30 場有 10 場記錯」這些數字,只看 repo 重算不了。停案計劃的重開條件與縮法以後要引用時,只能照抄數字。

## F4 補漏的重開條件在節點和計劃各寫一份
severity: minor
blocking: 否
引句:「重開三個都要:主人同意、先有新做法、至少 72 份全新題」
file: `docs/lumos-toolchain-knowledge/Systems/情境出題.md:50`
依據: file: `docs/lumos-toolchain-knowledge/Projects/問人之前先補漏檢查_計劃.md:19`
- 同一組條件在計劃的〈重開條件〉有完整版,例如「新做法不能是把該人定的事移到清單」、「不要照原樣再量」。節點這行是縮寫版,少了這些限定。
- 後果:日後只改一邊就分岔。只讀 WHY 行的人,可能以為換個清單做法就算「有新做法」。
- 改法:節點只指到那一節,或把限定帶全。

## F5 兩條新 PITFALL 的 repro 只是「去看某個輸出檔」
severity: minor
blocking: 否
引句:「[repro:看 governance/review-reports/動工前給人看的一頁-只印頁/r2-重現輸出.txt]」
file: `docs/lumos-toolchain-knowledge/Systems/情境出題.md:53`
依據: file: `skills/lumos-project-notes/commands/03-寫回圖譜.md:113`
- 手冊寫的是沒有測試就寫 `[repro:指令]`。
- 第 52、53 行兩條的 repro 都只是叫人看歷史輸出。同節點第 55 行的鄰居寫的是「照某提示重跑」,附了預期結果。
- 這兩條實際上沒有可重跑的步驟,照手冊比較像 `[防回歸:無 <理由>]` 加出處。

## F6 只印頁的驗法教訓放在情境出題節點
severity: minor
blocking: 否
引句:「PITFALL:窮舉與反例全過,給人看的那一頁仍有 5 個會做錯的洞」
file: `docs/lumos-toolchain-knowledge/Systems/情境出題.md:53`
依據: file: `docs/lumos-toolchain-knowledge/Systems/細節出處檢查.md:6`
- 那一頁是 `spec-origin --page` 的設計,只印頁計劃〈範圍〉第 1、2 條寫明落在 `Systems/細節出處檢查`。那個節點也是現在 `spec-origin` 的家。
- `情境出題` 管的是量測、風險面表和問人規則的由來,不管任何輸出頁。
- 後果:日後改 `spec-origin` 印出內容的人,讀自己那支指令的家看不到「每個標題要寫反例」。可以移過去,或在那邊放一條 `SEE:`。

## F7 四篇停案計劃只有一篇記了停案決策
severity: minor
blocking: 否
引句:「★收掉:量了兩次都沒過事先封存的門檻,沒有上線」
file: `docs/lumos-toolchain-knowledge/Projects/問人之前先補漏檢查_計劃.md:19`
依據: file: `docs/lumos-toolchain-knowledge/Projects/審查帳節點映射_計劃.md:29`
- `已決那一步登記人的回答_計劃` 有 `decisions:` d1。`問人之前先補漏檢查` 與兩份「動工前給人看的一頁」同樣是協調者代裁、待主人複核,卻沒有決策紀錄,只有橫幅。
- 既有停案計劃兩種寫法都有,所以不算違規,是這次提交自己前後不一。
- 後果:用 `lumos decisions <節點>` 查「為什麼停、翻案了沒」,三篇是空的。主人複核若翻案,也沒有決策可以作廢。

## 核對過、沒發現問題的項目
- 停案計劃用 `status: superseded`、開頭橫幅、「不要照著實作」、寫 `lands_in`,跟既有停案計劃一致。
- 問題單的四段(症狀、根因、現在怎麼繞、什麼條件算修好)與開頭欄位,跟既有 Issues 一致。
- `lumos-cli-write` 新增的 WHY 行放在對的家,格子齊全。
- 三個新資料夾裡,說明檔點名的檔都存在;只印頁引用的 `r2-重現輸出.txt` 有進版控。
- 停案設計正文裡的設計缺陷,照指示沒有報。
- 沒有跑 `lumos lint` 或 `lumos doctor`。
