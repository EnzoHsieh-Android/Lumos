# lumos-code-loop:代碼對抗審計 loop 參考層(分支終審前的硬閘)

## 目錄

1. 何時用 / 何時跳
2. 每一輪的現行步驟(材料、派工、收貨、辯方、什麼情況該記、翻紅釘、記錄、問收斂、逐條放行 minor、留痕與 CI)
3. 席位紀律與抑噪(含護欄)
4. 編制與收斂(含重疊計數)
5. mutation 與 capture-recapture
6. 真跑優先與 UI 層驗收
7. code-loop 與 design-loop 的差異
8. 參考(需要才讀)

舊制、停用的流程與入口頁舊版全文在 `history.md`,不是現行規則。

## 何時用 / 何時跳

- 分級和各級要派誰,以 `tiers.md` 為準。
- **loop id** = `code-<topic>`(例:`code-payment-retry`、`code-worker-refactor`)。
- 進場可先 `lumos testmap affected --diff <merge-base>..HEAD` 拿建議測試清單(advisory,需先 `testmap build` 過)。
- **gate/守衛類 code 建議 feature branch**:pre-push 對 branch 與 main-direct 同軌檢查(讀 stdin 推送範圍逐 ref 判,非 merge-base)——此為縱深建議非機械強制。

## 每一輪的現行步驟

### 步驟總覽
一輪依序做這幾件,括號是本檔的節名(完整順序與步驟號碼以 `SKILL.md`〈每一輪的八步〉為準;本檔各節沒有號碼,指過來時寫節名):
- 凍結材料:照 `freeze.md` 產 `rN-snapshot.patch`(〈席位讀哪一份材料〉)。
- 派乾淨審查員:抑噪紀律、圖譜鏡頭(〈派乾淨 reviewer〉)。`loop next` 仍會印 `canary_type`、「現在狀態 plant-canary」這類停用協議的字樣,一律略過、不要往審查材料植入錯誤。
- 收貨三道,判讀,辯方殺假陽性(〈收貨三道〉〈判讀 + 辯方〉)。
- 記帳:`canary record none`,載體席帶處置清單(〈記錄〉)。
- 問閘:`loop status --disposal --spec <凍結 patch> --repo <根>`(〈問收斂〉)。
- (可選)mutation 冒煙補機械錨(〈mutation 冒煙〉)。

記帳與問閘要成對:沒有處置清單的帳,`--disposal` 會一直卡在「無處置帳」。

### 席位讀哪一份材料

席位直接讀凍結的 `rN-snapshot.patch`,不另產副本;引句核對(quote-check)、記帳的 `--snapshot` 與問閘的 `--spec` 也都用同一份。各讀各的檔,引句會錨不到、指紋也對不上。
- **拆包審例外**(超過 1800 行拆給多席):席位讀自己那一包,`--snapshot` 與 `--scope-lines` 填該包;`--reviewed` 與 `--spec` 照舊用整份(見 `record.md`(第 6 步))。

- 不要改用 superpowers 外掛的 `review-package BASE HEAD` 產材料:它不排除卷證資料夾,會把前幾輪卷證包進去,跟凍結快照不是同一份材料。
- 座標以這份 `-U10` 的檔為準(pitfalls 用 `-U3`,`@@` 位移不同)。



### 派乾淨 reviewer
Agent tool、`model: sonnet`(升級條件單源見 design-loop 護欄:引句大面積錨不到/通用回應 → 升 opus;★Codex 側改成點名另一席★:程式碼審點 `lumos_reviewer_code`(sol+xhigh),tier=high 點 `lumos_reviewer_max`(sol+xhigh);散文審才用預設的 `lumos_reviewer`(sol+medium)——2026-09-07 實測席位 TOML 的 model 欄位有效,舊的「不能逐席指定模型」已作廢)、指向凍結的 `rN-snapshot.patch`。

**refute framing**(★完整鏡頭以 `../lumos-design-loop/templates.md` §3 為準;2026-08-28 升級=正確性鏡頭從名詞清單改成帶例子的問句+「挑具體輸入走一遍別用名字猜」,借 Meta 半形式推理免費半截★):「你是外部第三方審別人投稿的 diff。逐 hunk 找洞——正確性(邊界:空/單一/溢位;資源:錯誤路徑釋放了嗎;例外/None 接了嗎;冪等併發:重跑/同時進來/同次計算讀兩次/對外送出重試會壞嗎;資料狀態:新舊互讀、寫一半、衍生資料、時間、不可逆;每條講清哪個輸入走到哪行出錯)、逐條標 severity(clean/minor/major/blocker)。附 pitfalls manifest 當鏡頭,命中位置逐條判真隱患/誤報。風格與架構一致性歸架構對齊席;能被利用的洞歸資安席(high 必派、問閘會擋,templates.md §7.8)。」(2026-09-29 補資料狀態五問,[[Projects/代碼審資料狀態鏡頭_計劃]];多席時只留給正確性席,見 templates.md §7)(工具鏈本 repo:資安席只看三類、併發與資源改資源鏡頭、§3 第 1 點併發兩問不問,見 templates.md §7.8〈工具鏈三類〉與 §7.7;跨 repo 派工時看被審 repo 的根自己判;消費專案照舊)

**抑噪紀律(逐字進 prompt)**:
- 「低嚴重度疑慮,給不出具體失敗場景就不要標。」
- 「不能指出具體受影響 file:line,就不准臆測『可能會壞別處』。」
- （不設 findings 硬上限——會藏真 finding。）

**席位立場+輸出格式(2026-08-29 A+C,`../lumos-design-loop/templates.md` §7.7)**:多席 panel 每席在鏡頭外加「立場+預設姿態」(措辭自己改寫別逐字貼);敘述只寫到讀的人能重現問題為止、不准模稜兩可;★預設姿態不放寬證據要求,抑噪紀律照舊★;單席通才不套立場。

**圖譜鏡頭**:由派工掛鉤附上,做法見 `dispatch.md`(第 2 步)(派工詞留一行 `LUMOS-IMPACT: …`)。派工詞尾端出現 `LUMOS-LENS:` 說明(範圍算不出來)時,才手跑 `lumos impact --diff <range>` 把固定席逐條貼進每一席的派工詞,寫「逐條判此 diff 破不破壞節點合約;固定席必答」。不要只給清單路徑讓席位自己讀([[Projects/impact鏡頭機械化_計劃]] 兩輪設計審否掉了)。完整格式見 `../lumos-design-loop/templates.md` §3 鏡頭 3;手貼時注意兩件事:①來源是 `governance/review-reports/**` 凍結快照 patch 的節點要剔掉(那是審計證物)②「還有 N 篇」的 N 會少報。

**test-layers 鏡頭(有宣告才附)**:派前跑 `lumos test-layers --diff <range> --json`,`hits` 非空 → 附給 reviewer:「diff 碰到 <棧> 且專案宣告 <層> 測試(<cmd>)——判斷此改動需不需要補/跑該層;需要而缺 → 列 finding(severity 依風險自判)」。無宣告檔則略過此鏡頭。

> manifest 現含兩種來源的 claim(`source` 欄區分):regex claim(`source:"pitfalls-builtin"`,讀 `question` 對應提問)與 lint claim(`source:"lint:<driver>"`,來自專案 `.lumos/lint.json` 宣告的社群 linter SARIF,讀 `message`——linter 已是具體診斷、無 question 欄)。reviewer 鏡頭對 lint claim 讀 `message`、對 regex claim 仍讀 `question`。

### 收貨三道

**收貨三道(2026-08-08,plan:[[Projects/驗證層去模型化_計劃]] S2a;前置=派工當下落
`rN-dispatch.json`(`{round,seat,lens,materials,auditor}`,與席報告同目錄同 commit))**:
①`lumos quote-check <席報告> --spec <凍結 patch>`(carrier 報告供 disposal gate 錨定條;其餘席 advisory)
②`lumos refcheck <席報告> --repo <根>`(finding 引的 file:line 機械驗存在/範圍——引了不實指涉當場現形)
③`lumos seat-check <席報告> --dispatch <rN-dispatch.json> --ledger <out-of-scope.jsonl> [--seat <席名>]`(有講沒做對帳,觀測 rc0;輸入壞損與挑不到席 rc2——派工單是 `seats` 陣列而報告檔名不是 `<round>-<席名>` 時帶 `--seat`)

### 判讀 + 辯方
- 「審查員有沒有真的讀」由收貨三道的 quote-check 引句錨定把關。
- **判讀時的最高等級**看辯方裁決後還站得住的發現(只用來判讀,不是帳上的 `--severity`,那一欄見下面)。剝「誤判」要克制——只有能用真 diff file:line 反證才剝,判不準保留。
- **辯方(對每條 ≥major;★2026-09-30 起預設同門★)**:派 1 個辯方(另開 opus 對話,乾淨脈絡、不傳 reviewer 報告結論);要另一家視角時才改派 **Codex 辯方**(`codex exec --sandbox read-only`)。原本預設 Codex(判決單點怕同門盲點),使用者 2026-09-30 為省外家成本改成條件派。framing=「預設此 finding 假,構造反駁證據、必附 file:line(grep/Read 真碼),拿不出則維持」。辯方**明確三選一**([[Systems/finding-refute]]):**agree**(同意是真的→維持)/ **evidence**(拿反證降到 minor/clean+file:line)/ **concern**(拿不出反證只存疑→維持)。只有 evidence 會降;concern 不能單獨殺 finding。
- 辯方工具加 `git log`/`git show`——commit 考古常是決定性反證(發版狀態、先例、時序)。完整派工模板見 `../lumos-design-loop/templates.md` §3-4。
- **辯方順產 fix**:辯方降級時若附「最小修法建議」,直接轉入 fix 佇列(nice-to-have 轉修,不折 finding、不佔 severity)。
- **帳上的 `--severity` 填該席報告宣告的最高等級**,不填辯方降級後的:低於報告宣告會被記帳擋下。辯方把 major 降成 minor,寫進 rN-intake.md,不改這一欄。**降級不改變去向**:原報 major 的照〈major 輪放行原報 minor〉那節處理,看的是原報等級。
- **可機械檢查的發現要標出來**(主人 2026-12-22:「能機械處理的Bug就不要留到AI審查階段」;決策在 [[Projects/審查發現收成檢查規則_計劃]]):折入或放行時,發現若屬可機械檢查的類別(能寫成 lint、測試或守衛規則;類別 id 用 `lumos finding-rules stats --classes` 查),在 rN-intake.md 寫一行 `機檢:<類別 id> <席名>#<報告編號>[,…]`(例 `機檢:path-boundary 邊界-sonnet#F2`,席名照記帳的 `--auditor`)——它會進 `lumos finding-rules candidates` 的規則候選,反覆出現的由人接受成規則。值得做成規則的,再用 `lumos finding-rules note` 補語言、壞例與好例(標記不能代替;條件見 下一節〈什麼情況該記〉)。根除順序 架構/型別 > lint/測試 > 技能規則 > 審查;新規則先只報不擋。

### 什麼情況該記(做成檢查的三關)

`lumos finding-rules` 把「看程式碼就能判斷對錯」的問題一路收成檢查。條件全文只寫在這裡,別處都指過來;決策在 [[Projects/檢查規則收錄條件與通道_計劃]]。

**第 1 關 注意到:出現一次就記**(`finding-rules note`)。四項都要成立:
- 確認是真問題:已折入修正,或有人確認過(`--confirmed`);整輪被駁回的不收。
- 只看程式碼就能判斷對錯,不用知道業務規則。
- 寫得出一段會中的壞例、一段不該中的好例(改寫過的最小片段,不貼真的金鑰或個資)。
- 標明語言。類別表沒有的種類就自己取個短名稱,照收。

來源不只審查:有人當場糾正 AI(`--from 糾正`)、上線後才發現(`--from 上線`)、CI 或測試才抓到(`--from CI`)都能記。走過審查才漏掉的,另記 `lumos loop escape`(那本帳量審查漏了多少,不收例子)。

**不收**(`finding-rules note --skip <原因>`,寫了理由下次不再問):`業務規則`(寫進專案圖譜)、`喜好`、`看上下文`(要靠上下文判斷的設計取捨)、`已有檢查`(編譯器或已打開的 lint 會抓)、`不是問題`。

**第 2 關 候選:跳出來請人看**(`finding-rules candidates`)。任一項:
- 同語言同類別有 2 個以上不同來源(不同代碼審,或不同的其他來源;`--also <專案根>` 可合計別的專案,只讀)。
- 後果嚴重,一次就算:`--impact 金額|資料遺失|資安個資|當機`。
- 現成工具已有對應規則,打開就能抓:`--tool <規則>`。
- 主人點名要收:`--named`。

**第 3 關 收成規則**(`finding-rules decide <類別> --lang <語言> --accept …`,在工作專案裡跑)。全部成立:
- 做法照順序選:架構/型別 > 現成 lint 規則 > 自寫 lint 規則或測試 > 筆記(技能文字)。先查現成工具,再查 `configs/ast-grep/*/rules-unwired/` 裡寫好沒接的,看它為什麼沒接。
- 有測試:壞例會中、好例不中。
- 至少在一個真實或實驗專案唯讀試跑,記命中數與人工判過的誤報數;誤報超過一成先收窄。
- 人或編排者決定並記帳;先只提醒不擋,兩個月後看數字再談擋。

### 修與翻紅釘

**⑤ 存活真 finding 修進真代碼**
fix commit(含必要的新測試)。測試收口分兩級:
- 隱患屬業務合約級 → 另寫圖譜 ★INVARIANT★ 並 `[test:]` 綁定(Check T 掃圖譜合約綁定才接住)。
- 非合約級的實作測試進套件靠回歸守,不經 Check T、不硬掛圖譜。


- **修進真碼**:fix commit + 必要新測試。**修 bug 標配「還原翻紅釘」**——把 bug 還原回去、綁定測試必須翻紅的回歸測試(存在且全綠的測試可能什麼都沒驗;「存在」騙得過、「翻紅」騙不過)。
  - ★**翻紅釘必須配一條「現場成立」前置斷言**★——證明**被測那條路真的被執行到**。翻紅釘對「現場走不到被測分支」這一型★完全瞎★:布置錯的現場下,把修法還原回去,測試照樣全綠(2026-08-01 實例:要驗 `rmdir` 的例外處理,現場卻布置成「父目錄非空」→ `rmdir()` 根本不會被呼叫)。前置斷言失敗 ＝ 這條測試根本沒在測它宣稱要測的東西,**比主斷言失敗更該優先修**。寫法:
    ```python
    check("★前置★ 現場成立:rmdir 這一步真的拋了例外(輸出有『順帶清理』字樣)", "順帶清理空目錄" in out, out)
    ```
  - **寫測試/審測試前對照 [[Systems/測試假綠形態]] 八型清單**(恆真斷言/斷言太鬆/驗寫法不驗行為/現場走不到被測分支/fixture 無鑑別力/根本沒去驗/白名單過寬/依賴環境巧合)。⚠ **對照過清單 ≠ 測試夠格**——清單是提示器不是偵測器,且★一定有第九型★。
  - 業務合約級隱患 → 另寫圖譜 ★INVARIANT★ 綁 `[test:]`;非合約級測試進套件靠回歸守。
- **修正關卡**(只提醒不擋;[[Projects/代碼審修正關卡第0步_計劃]]):修完先提交、寫 `rN-fix.json`(每組根因、修了哪些檔的哪些地方、哪幾支測試守著;`lumos loop fix-check <編號> --round rN --record-template` 產骨架),派下一輪全新席之前或到上限要推之前,在背景跑 `lumos loop fix-check <編號> --round rN`。它只驗「修正後是綠的」與受波及合約測試,不驗「修之前會紅」——還原翻紅釘照舊要自己做。

### 記錄
完整旗標以 `lumos loop next` 印出的記帳範本與 `record.md`(第 6 步)為準;同輪分兩種席(`<席>` 寫成「鏡頭-模型」,例 `正確性-sonnet`;只寫模型名,各席的統計會混在一起):

**一般席**(同輪其餘各席,只記嚴重度與條數):
```bash
lumos canary record none --loop code-<topic> --round rN --auditor <席> \
  --severity <該席報告宣告的最高等級> --findings <該席存活條數> \
  --scope-lines <這一席那一包幾行> --report <席報告路徑> --snapshot <審查快照路徑>
```

**載體席**(同輪恰一席,彙整全輪處置;這輪有任何發現就必帶處置清單,帶了 `--findings-set` 沒帶 `--refuted-set` 會被擋下 rc2):
```bash
lumos canary record none --loop code-<topic> --round rN --auditor <席> \
  --severity … --findings … --scope-lines … --report … --snapshot … \
  --findings-set <id,…> --folded-set <id,…> --accepted-set <id,…> \
  --accept-reason <id=理由> \
  --refuted-set <id=理由,…|none> [--intake <rN-intake.md>] \
  --finding-seat <id>=<席名>
```
`--accept-reason` 放行幾條就給幾個;`--finding-seat` 每條發現(含重現不到的)各一個,同一條多席報就給多次(範本行尾都接 `\`,整段貼進 shell 是同一條指令)。
`--finding-seat` 是生效日(`_FINDING_SEAT_SINCE`,目前 2026-11-22)起新開的代碼審迴圈必帶:席名照那一席記帳時的 `--auditor` 抄、不帶輪次(寫 `正確性-sonnet`),而且那一席要已經入帳——其他席先記、載體最後記;給了就要涵蓋全集。沒帶、缺 id、席名不在同輪帳上都 rc2 不寫帳([[Projects/代碼審發現記出處席位_計劃]])。
folded/accepted/refuted 沒有項目都寫 `none`(等於空集合),不能跟其他 id 寫在一起。

**留痕慣例**:席報告落 `governance/review-reports/<loop-id>/<round>-<席>.md`,審查快照存同目錄(`<round>-snapshot.patch` 或逐席一份);record 帶 `--report`/`--snapshot` 讓 sha 落帳可重算。



**翻紅釘證據制(S3)**:blocker/major 折入採信=必附「先紅後綠」——一條當下翻紅的測試(或可執行重現指令+輸出),
修完轉綠才記 folded,處置帳 note 記測試名/紅綠 rc;捏造的 bug 寫不出會紅的測試。文件精度 minor 豁免;
「真但沙盒不可重現」→ accepted 明文理由。★誠實定位:v1=證據形式紀律+note 留痕,採信仍編排者;
結構化欄位+讀側重跑=v2★。
派工模板本就要求逐字引句(§3 錨定紀律),收貨端機械化:錨不到的條目=弱證據,判讀時要求補引句或降權;報告一旦過錨定,
capture-recapture 的 finder 串也有了可信座標來源。

★**可疑席的 findings 不得直接丟——先過機械 repro triage(2026-08-05 正式化;停用制下觸發改為
「quote-check 大面積錨不到/通用回應」的席)**★:逐條試以真碼/真跑證實(repro 腳本/grep 實查/
測試重現);證實的走通道 a(執行證據)折入,record note 記「機械證實,非席信用」;repro 不出的才丟
並記 triage 結果。實證:2026-08-04 T8 終審 r1 + 2026-08-14 Landmark code-crossclaim r4,
可疑席各交出真 major 靠 repro 撈回——直接丟=結構性誤殺,「撈」是硬步驟不是裁量。

> **`--scope-lines` 為什麼要填**:外部實測指出**東西越多越抓不到**是最主導的因素(arXiv 2606.15689:抓得到合成缺陷**不可靠地預測**抓得到真實缺陷,且 **diff 大小是主導混淆變數**)。本專案十輪 code-loop 的 diff 從 332 到 2770 行,**在帳上長得一模一樣**——不填就永遠答不出「小 diff 上的 caught 是不是灌水」。**不進收斂判定**;`wc -l <patch>` 即可,拆包審填那一席自己那一包(派工單只給一包卻填整份會被擋)。

### 問收斂
```bash
lumos loop status code-<topic> --disposal --spec <凍結 patch> --repo <根>
```
rc0 = 通過,去留痕;rc1 = 照逐錨明細修,回第 1 步。


**誠實天花板**(收斂後必向人講):
> 回報遵 CLAUDE.md「對人回報用白話」規則(mutation 之類術語首次出現給一句人話,如 mutation=故意改壞代碼看測試接不接得住)。
1. pattern 掃描是提示器非偵測器(N+1/race 多形態 regex 抓不到);漏網靠 reviewer + 測試。
2. 收斂只證「這批 reviewer 挖不出新的」,不證乾淨;findings 存廢仍由編排者判,無外部 oracle。
3. mutation 3-5 個是抽樣非覆蓋;死光≠測試充分;flaky 污染訊號。
4. code-loop 的處置閘不驗引用座標(代碼沒有 spec 座標可錨);mutation 全滅這類機械錨還沒進閘。

### major 輪放行原報 minor(逐條來源)

2026-10-15 起([[Projects/代碼審minor解綁_計劃]]):代碼審某輪有 major 席時,原報 major 照舊一律折;原報 minor 可以附理由放行,但載體要帶 `--finding-source`,把每個 id 指回席報告原條,工具直接讀原報等級、不信自填。沒帶就照舊整輪 accepted 必空;輪內有 blocker 席照舊全折。

1. **拿序號**:`lumos report-normalize --items <本輪各席報告…>`(要在 repo 裡跑、報告要先正規化)。序號=檔首那一行檔級宣告之後第幾個 `severity:` 宣告,**clean 也佔序號**、圍欄內的不算——跟「報了幾條」(不數 clean)口徑不同,別拿 `reported` 對。它最後替每條原報 major 印一行範本。
2. **寫來源**:每條原報 major 都要有一個**折入**的 id 指它(可多個折入 id 指同一條);每個放行的 id 要指到至少一條原報 minor、不能指到原報 major 或只指 clean 條;一條原報只撐一個放行,折入與放行不能共用同一條原報。同一件事多席都報了,同一個 id 可以指多條。
3. **載體最後記**:同輪各席先記,載體最後記。載體帶 `--finding-source` 記完後,再記同輪的席帳 rc2(指路記到下一輪)。
4. **記帳當下就核對**:寫側把本輪帳上各列加這一筆組起來,跟處置閘跑同一支核對;不過就 rc2、不寫帳,改正後重記同一輪即可。這輪不需要逐條來源(非代碼審、本輪含這筆沒有 major 席、沒放行任何一條、或有 blocker 席)帶了也 rc2。
5. **去向**:放行理由除了既有的「至少 4 字含實字」,寫明不修的理由,或延後到哪個 Issue——機械不驗,靠人。

不能走逐條放行、要照舊全折的情況:
- 本輪某份報告檔級是 major、但各條宣告裡沒有 major(major 寫在散文或標題裡,工具看不到;`--items` 會標出來)。
- 有原報 major 列進重現不到清單(`--refuted-set`):它不在發現清單、沒人指得到,核對第 4 點會擋。
- 席位交了更正版、撤回某條 major:舊報告那條照樣要被一個折入的 id 指到;做不到就這輪全折(刻意不改成「只看最新版」,不然重記就能洗掉原報 major)。

閘端才失敗(載體已入帳之後,報告被改、sha 不符或帳被手改):一輪只能有一筆載體、帳撤不掉,這輪照舊全折,下一輪記帳不帶 `--finding-source`,會多用一輪。

完整範例(正確性席報 2 條:第 1 條 major、第 2 條 minor;載體是邊界席,報 1 條 minor):

```bash
lumos report-normalize --items governance/review-reports/code-x/r1-正確性-sonnet.md governance/review-reports/code-x/r1-邊界-sonnet.md
lumos canary record none --loop code-x --round r1 --auditor 邊界-sonnet --severity minor --findings 1 \
  --findings-set c1,c2,b1 --folded-set c1 --accepted-set c2,b1 \
  --accept-reason c2=錯字不影響行為,不修 --accept-reason b1=延後到 Issues/某議題 \
  --finding-source c1=governance/review-reports/code-x/r1-正確性-sonnet.md#1 \
  --finding-source c2=governance/review-reports/code-x/r1-正確性-sonnet.md#2 \
  --finding-source b1=governance/review-reports/code-x/r1-邊界-sonnet.md#1 \
  --finding-seat c1=正確性-sonnet --finding-seat c2=正確性-sonnet --finding-seat b1=邊界-sonnet \
  --refuted-set none --report governance/review-reports/code-x/r1-邊界-sonnet.md --snapshot … --spec … --reviewed …
```

處置閘第九步「逐條放行」會對判定輪全部帳列再核一次(讀報告、驗 sha);沒帶來源的輪印「—」不判。

### 留痕與 CI 判讀


`lumos loop status` exit 0 → 向人回報收斂 + 上述天花板 → **必須先記 code-loop pass 留痕** → 再交 **finishing-a-development-branch** 進合併流程。

**強制步驟（不可跳）：**
```bash
lumos impact --diff <merge-base>..HEAD --sync-check   # 落成核對:受影響功能的節點動了沒?未同步清單逐條判(漏了就補,不用就心裡有數)
lumos loop replay code-<topic> --freeze --spec <凍結 patch> --repo <根>   # 先凍結判定,pass 會驗它
lumos code-loop pass --loop code-<topic> --note "<收斂理由，例:2 輪、5 席、折 7 條、無 blocker>"
```

> **為什麼**：pre-push hook 已升級為 **blocking**——tier=high 分支若無有效的 `pass`（或 `skip`）留痕，`git push` 會被硬擋（rc1）。`loop status` exit 0 只代表審計收斂，留痕要另外寫一次才閉環。`skip` 是假陽性逃生閥（繞行也留痕），正常收斂後用 `pass`。合併請求合進主線後，主線 CI 會認合進來那一側的留痕（2026-10-07 起）——前提是分支合併前已跟上主線、合併提交不手改；壓成單一提交（squash）的合併不適用，主線那邊要補審或補記。

> 設計全文見 `docs/design/2026-07-04-pitfalls-code-loop.md` ### ③ `lumos-code-loop`。



**收斂後(強制,不可跳)**:
```bash
lumos impact --diff <merge-base>..HEAD --sync-check   # 落成核對:受影響節點動了沒
lumos loop replay code-<topic> --freeze --spec <凍結 patch> --repo <根>   # 先凍結判定,pass 會驗它
lumos code-loop pass --loop code-<topic> --note "<收斂理由>"       # pre-push blocking:無 pass/skip 留痕 → push 硬擋
```
- **push 後拉回 CI 結論（僅當專案 `.lumos/config.json` 宣告 `ci` 區塊時；未宣告＝此條不存在）**：`lumos ci-wait` → 綠且 `verdict=green` 才收工；**rc1（紅）＝當輪修**（讀它印的失敗步驟＋log 尾段 → 修 → 推 → 再等，上限 2 次，仍紅則寫 Issue 攤給人）；rc0 但 verdict 是 `timeout`/`no-run`/`unavailable`/`undetermined` **不算綠**（分別是：還沒跑完要手動查／此 sha 沒觸發任何 workflow／環境缺 gh／跑完了但結論既非成功也非失敗——`cancelled`·`action_required`·`stale`，要人判）。**紅燈不過夜**：修不完也要在收尾報告明講「main 上有紅燈未解」，不得靜默收工。⚠ **這是觀測不是強制**：`ci-wait` 擋不了 push、也擋不了 merge，工具缺席／config 壞損一律 fail-open rc0；要「紅燈進不了 main」得在 GitHub 設 branch protection required check（本工具不碰 GitHub 設定）。
存活未修的 minor findings **逐條一句接受理由**(併入 pass --note 或審計紀錄)——沒理由不得 pass(同 design-loop 收斂節,2026-07-17 外部評審吸收)。
**棧別效能檢核(2026-07-19 紀律層 → 2026-09-09 表態閘機械化)**:pitfalls manifest 的 `stack_questions_applicable`(這次改動的增刪行觸發到的題;`stack_questions` 仍是命中棧的全表)有題時,推送前每一題要有機器讀得懂的表態(`lumos code-loop dispositions <檔>`:satisfied 附證據(帶 test_evidence_only 的題只收 test:)/na 附理由/todo 連 Issue/tension 附既有寫法 path:line 清單+隱患+建議+選了哪邊——2026-09-09 起,架構對齊與檢核題相反時用它,不擋、check 印 ⚠ 交人裁),**`code-loop check` 會擋,tier 不再是條件**(kt/swift/vue 的典型改動幾乎永遠 standard,原本「pass --note 建議含答案」在治理帳 178 筆 pass/skip 留痕裡只有 19 筆提到、題表內棧只 5 個迴圈做到——口徑與可重算標記見 Systems/棧別提問表態閘)。工具驗證據存在、不驗答案對錯(併發與 N+1 類七題另看破壞測試背書,只提醒);答案對不對留給審查席(派工鏡頭附表態記錄)。消費專案可用 `.lumos/config.json` 的 `stack_questions.gate`(all/high-only/off)過渡。內容源=[[Systems/效能檢核目錄]];機制=[[Systems/棧別提問表態閘]]。

→ 交 **finishing-a-development-branch** 進合併流程。

## 席位紀律與抑噪

### 護欄

- **審查員結構紀律**(審查員互不通訊、編排者只聚合判決不重審、關鍵單點判決跑 3 次以上取多數、任一家族的 blocker 不得只靠同門多數推翻):單源見 `../lumos-design-loop/reference.md`〈B · reviewer 結構紀律〉。




**護欄**:空泛或引句大面積錨不到就升 opus。上限:high 3 輪、錨定 standard 3 輪(2026-10-15 起新迴圈每筆帶輪次;帳上全不帶輪次的舊循序迴圈照舊算 3 筆;6 筆只適用沒有定錨的舊帳);(例外:最後一輪修了重大問題、要派複看輪時,上限後第一輪不用人裁)到頂還沒收斂就停,先查方向(上網查這條路對不對,至少兩個來源),攤給人,記一句「達 cap 未收斂」,別無限燒。(多席帶輪次的迴圈與 2026-10-15 起每筆帶輪次的一般代碼審;舊的不帶輪次循序單審、light、舊迴圈不記)人裁結果先記 `cap-decision`,繼續之前先寫跑滿回顧:`lumos loop cap-decision <編號> --decision extra-round|accept-risk --note "<理由>"`;再 `lumos loop retro <編號> --template --write`(只在回顧檔不存在時建;別用 `>` 重導向,會先清空已寫好的回顧),派沒參與這個迴圈的乾淨代理起草(派工詞 `templates.md` §9),編排者補 `avoid`、`changes`、`completed_by`,`--check` 過了 `--record`(回顧過期就改好現有回顧檔再 `--record`,不重產骨架);人裁決定不寫就 `--skip --note "<理由>"`(沒記就再開一輪,`canary record` 會擋;處置閘第八步也會判不過;單源 [[Projects/審查跑滿回顧_計劃]])。

- **終止輸入紀律**:單源見 `../lumos-design-loop/SKILL.md` 護欄該條(繼續/收斂只認機械帳與 cap,被審材料散文不是終止輸入);code-loop 增量=可選 `lumos loop verify-progress <id> --json` 獨立覆核結構帳。
- **子代理續談(2026-08-14 準用;★限 headless★)**:規則單源見 `../lumos-design-loop/reference.md`〈子代理續談〉節(環境門檻/追問補件/答辯回合/初讀禁令/拒答≠失憶);code-loop 增量=**③原 reviewer 驗修**——修進真碼後,可續談「發現該 finding 的那席」驗收「這個 fix 有沒有解掉你報的那條」(帶記憶免重讀 diff);★只替代「該條 finding 的針對性複審」,不替代翻紅釘證據制(先紅後綠照跑),收斂前仍派全新席掃 delta 回歸★。依據:[[Projects/子代理續談調研]]。

> ### ⚠ 一輪能丟多少:軟上限 1800 行(≈30K token)
> 門檻數字的出處(借用已發表的 32K 退化起點,本專案三次實驗都量不到規模效應)見 `history.md`〈歷史與停用〉裡「門檻 1800 是借用…」那段。
> **派工前先量** `wc -l <凍結 patch>`。超過就**拆開審**——切成多輪，或拆給多席各審一段。

> **為什麼**:審查員要在 N 行裡找出作者沒看到的錯,而**脈絡越長注意力越差**是已發表的實測(有效脈絡約標稱值 60–70%,**退化在 32K token 就量得到**,報告退化幅度 13.9%–85%)。

> **超標本身不擋**（輪已經跑完才記帳，擋也來不及；會擋的只有一種：派工單只給這一席一包，行數卻填成整份——照訊息改填那一包，真的看了整份就先補派工單），但 `canary record --scope-lines N` 會在帳上標 `scope_oversize` 並當場喊——**那一輪的「乾淨」是弱證據**：審查員可能是「看不完」而不是「沒問題」，收斂宣稱要講小。

## 編制與收斂

- **編制以 `lumos loop next` 印的應派名單為準**,這裡不抄人數。收斂時可跑 `lumos loop status <編號> --roster --repo <根>` 對帳「應派與實派」(只提醒,不影響過不過)。同一輪的席位鏡頭各異(工具鏈本 repo:資安席只看三類、併發與資源改資源鏡頭、§3 第 1 點併發兩問不問,見 templates.md §7.8〈工具鏈三類〉與 §7.7;跨 repo 派工時看被審 repo 的根自己判;消費專案照舊)。
- **收斂以處置閘為準**(`loop status --disposal`):一輪裡每個發現都有去向就過,不用為了湊「連兩輪乾淨」再跑一輪;但這輪折入改了程式時,收斂前仍要派全新席掃這次修補的差異(見 `fix.md`(第 5 步));原報 major 照規則一律折。`--gate --panel` 只供 2026-08-25 前定錨的舊迴圈回放,做法在 `history.md`〈歷史與停用〉與它前面的 panel 段;回放用的程式與測試(含 `t_panel_k2_and_probe`)保留不刪。
- **外家席是條件席**:預設不派、缺席不擋收斂。什麼時候加派、沒派時結論怎麼寫,見 `intake.md`(第 4 步)。
- **spec-conformance 席**(high 而且有收斂的 spec 才派,不佔人數):輸入是收斂 spec 加 diff,逐條款對照「做了/縮水/多做/未實作」,縮水與未實作視同發現進辯方。計劃列了「合約候選清單」時,逐條看落地有沒有標 ★INVARIANT★ 並綁 `[test:]`,該綁沒綁算縮水。沒有 spec 的分支跳過並記一句。派工見 templates.md §7.5。

### 異質 finder → capture_counts 的機械算法(別手數重疊)
一輪跑完,把每個 finder 找到的 finding-key(正規化成 `file:line` 或 `section:nature`)收齊,機械算重疊:
```
lumos loop capture-counts \
  --finder "app.py:12,svc.py:40"   # LLM reviewer A
  --finder "app.py:12,util.py:9"   # LLM reviewer B
  --finder "app.py:12"             # SARIF linter(pitfalls --diff 命中)
  --finder "svc.py:40"             # 測試失敗 / mutation 存活
# → capture_counts=… + 殘餘估計 + 可直接貼的 `canary record … --capture-counts <串>`
```
- 重疊計數(同洞被幾個 finder 中)是 capture-recapture 核心輸入,**人手數易錯 → 該機械化**。
- **linter 免手貼:`--from-pitfalls <range>` 一鍵收割**——`loop capture-counts --finder "<LLM A>" --finder "<LLM B>" --from-pitfalls main..HEAD --repo <根>` 會自己跑 `pitfalls --diff`、按 source 分組(每個 linter driver / pitfalls 內建各一個確定性 finder)、把命中的 `file:line` 併進來一起算重疊。手動 `--finder` 留給 LLM reviewer,確定性 finder 自動來。
- 拿到 `--capture-counts` 串 → 記帳時加 `--capture-counts <串>`(同一輪記一筆就好)。它只是觀測,不影響過不過;canary-stats 的重疊分布段也吃它。

## mutation 與 capture-recapture

### mutation 冒煙(可選機械錨,高風險分支建議)

在隔離 worktree 對 diff 涉及模組機械植少量變異(運算子翻轉 / 邊界 ±1,3-5 個)→ 跑該模組測試 → **活下來的變異 = 測試沒接住的洞**,列為發現,回〈判讀 + 辯方〉。
零污染:不經 reviewer、不碰真樹。

**算子速查(borrow:Offutt E-selective / PItest / Kurtz FSE 2016)**:
- 預設植 **ROR(關係算子 `<`↔`<=`↔`==`)+ LCR(邏輯連接子 `and`↔`or`)**——最防禦得住的兩類;計算密集 diff 加 AOR(算術)。**無普適最優集,跟著 diff 的代碼形態選**。
- 同一個比較式(如 `i < 42`)**非冗餘變異只有 3 個:`i <= 42`、恆 `true`、恆 `false`**——植這 3 個以外是浪費名額(PItest subsumption)。

**結果判讀(borrow:Stryker 語意)**:
- **timeout → 記 `skipped(timeout)`,不算 finding 也不算存活**(無限迴圈=CI 事實上會接住;兩派工具語意殊途同歸)。
- 活變異**分兩桶,處置不同**:**Survived**(測試跑到該行但全綠)= 斷言缺口,補斷言;**NoCoverage**(該行根本沒被執行)= 測試整個缺,**更強的 finding、優先補**。判別零成本:變異行改成 `raise` 試跑一次即知有無被執行。

誠實邊界:3-5 個手植變異是抽樣不是覆蓋;活變異=測試缺口的存在證明,死光≠測試充分;flaky 測試會汙染訊號(跑前先確認套件綠)。

---

- 多席編制下,**mutation 冒煙**也當一個確定性 finder(不佔席,參與方式見〈code-loop 與 design-loop 的差異〉的三通道):活變異 = 一條發現,進重疊計數。


## 真跑優先與 UI 層驗收

**UI 層驗收(2026-08-05,MCP 接驗證層;Enzo 靈感立慣例、不綁案)**:diff 命中 UI 棧
(test-layers 宣告 layer 含「UI 驗收」)時,終審驗收=★agent 真開頁面★——用 Playwright MCP
(乾淨瀏覽器)或 claude-in-chrome(需真登入態如 LIFF)逐條執行驗收條款(真點/真填/真看),
證據=截圖+關鍵 console/network 摘要,存 `governance/review-reports/<loop-id>/ui-evidence/`
並由 Verification 節點引用。哲學同 quote-check:證據可重放,不是口頭宣稱「看起來對」。
缺 MCP 或瀏覽器時先列出工具名稱、來源、版本、會改到什麼,人同意才裝(無人值守也一樣,寫法見 `lumos-project-notes` 的 `reference.md`〈`lumos guard`〉的「工具缺席」)。
無法起環境(lab 不在/需登入而無 session)或沒同意安裝 → 明記「UI 層未驗+原因」,不得靜默跳過。
**真跑優先(2026-07-18 S1,紀律層規則非機械閘)**:diff 經 `lumos impact --diff` 命中綁 `[test:]` 的星標合約節點時,pass 前**只跑該綁定測試**(非全套)且須綠,結果記入 pass --note——LLM 判官意見不能替代這一跑(信任階梯:真跑>機械查>LLM 判官>自報)。`[test:]` 存的是測試名非指令,解析順序=①合約節點/專案圖譜記載的完整指令 ②依該棧慣例組指令(`dotnet test --filter`/`python3 scripts/test_lumos.py -k` 等)③歧義/查無 → **不得靜默跳過**:退跑該測試檔/模組級,再不行跑全套,留痕記「解析歧義」——「解析不了所以沒跑」不構成放行理由。機械化留 v2(動 gate code 另立計劃)。

## code-loop 與 design-loop 的差異

**編排者(Claude 或 Codex)編排,lumos 出原語。** 你(主對話)用 Agent tool(Codex:spawn_agent)派 reviewer、判讀、修代碼;lumos 出 `canary record none`/`loop status` 記錄與算收斂。lumos 不 spawn agent。

跟設計迴圈共用:乾淨審查員、辯方殺假陽性、處置閘。差異:① 審的是 diff,沒有 spec 引用座標可驗 ② mutation 冒煙是可選的機械錨。


### ⚠ code-loop 與 design-loop 的關鍵差異(2026-07-09 交叉查文獻;別全盤沿用)
程式碼有散文沒有的東西——**可執行 + 可靜態分析**。文獻(見 [[loop三輪壓縮_計劃]] 的 code-loop 差異節)證 code review 最佳解是**異質 ensemble**,非「多個多樣 LLM」:
1. **找問題的人要異質,不只多樣 LLM**(borrow:AutoSafeCoder arxiv 2409.10737;Multi-Agent Code Verification via Information Theory arxiv 2511.16708 只當旁證——它的四個代理是無 LLM 的靜態分析模組,四個全上 72.4% 輸給最佳兩個的 79.3%,不證「異質各加獨立資訊」)。**確定性驗證器的參與方式=三通道,不佔席位**(它們的產出走機械通道,不是席報告;2026-07-18 裁定):
   - (a) 其 findings 憑執行證據依辯方路由「機械證實」直接折入;
   - (b) 以**異質 finder** 進重疊計數(`loop capture-counts --finder/--from-pitfalls`):只觀測,不影響過不過;要折的走通道 (a);
   - (c) 需跑真碼的(測試套件/type checker)沿 mutation 冒煙的**隔離 worktree** 模式。
   - 具體 finder:專案 `.lumos/lint.json` 宣告的社群 linter(SARIF)/測試套件/type checker/mutation 冒煙。
   - **為何**:linter/測試/type 的錯誤剖面**與 LLM 正交**(真獨立資訊;本手冊的推論、沒量過,原引論文撐不起來,見 Systems/heterogeneous-finder-ensemble〈引用更正〉),直擊「9 judge 2 票」——純 LLM panel(即使多樣)仍相關,摻確定性工具才買到真獨立訊號。
2. **辯方可執行 falsification**(borrow:Greptile TREX / CodeRabbit sandbox「grep 沒東西≠證明有 bug,先跑再信」):design-loop 辯方用 grep/Read 論證;**code-loop 辯方應能跑測試/repro/mutation 確認-或-殺一條 finding**——可執行反證 > 論證反證。lumos 已有種子:mutation 冒煙 + pre-push 測試 gate。
3. **capture-recapture 跨異質 finder**:LLM findings ∪ linter findings ∪ 測試失敗的**重疊**——LLM 與工具都指同一洞 = 更強收斂信號(且 capture-recapture 本就生於軟體檢驗,回娘家)。
4. **審法該隨審的東西調**——文獻(PBR/defect-type mapping)支持這點,但實證 PBR 增益不穩,**重點在異質驗證器的組合,不在 LLM 鏡頭數**。
> 一句話:收斂看處置閘,重疊計數只觀測;代碼審跟設計審的差別在**找問題的人是 LLM 加確定性工具的異質組合、辯方改可執行反證**。


## 參考(需要才讀)

**出處**:抑噪兩句 borrow PR-Agent;mutation 算子 borrow Offutt E-selective / PItest / Kurtz FSE2016;Survived/NoCoverage borrow Stryker;異質 ensemble borrow AutoSafeCoder(arxiv 2409.10737)、Greptile TREX / CodeRabbit(2511.16708 只當旁證,見上方第 1 條)。派工模板見 `../lumos-design-loop/templates.md` §3-4/§7.5。設計全文 `docs/design/2026-07-04-pitfalls-code-loop.md`。

**code-loop ≠ design-loop 換名字**(2026-07-09 文獻;設計見 `[[loop三輪壓縮_計劃]]`):代碼可執行+可靜態分析,最佳解是**異質 ensemble** 非「多個多樣 LLM」——
- 確定性驗證器(linter SARIF/測試/type checker/mutation)不佔席位,參與方式見〈code-loop 與 design-loop 的差異〉第 1 點的三通道。
- 辯方用**可執行 falsification**(跑測試/repro/mutation 確認或殺一條 finding)> 論證反證。
