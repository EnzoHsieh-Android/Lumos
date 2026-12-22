# lumos-code-loop:歷史檔

> 只供查每條規則的由來與回放舊帳,**不隨現行規則更新,也不要照這裡做**。現行規則看 `SKILL.md`,細節看 `reference.md`。
> 兩邊說法不同時以那兩份為準。

## 目錄

1. 規則來由對照(入口頁每條規則踩過的事故與卷證位置)
2. 搬入(2026-12-23):每一輪的步驟總覽與第 1、2 步
3. 搬入(2026-12-23):panel 模式與收斂判準
4. 歷史與停用(舊頭版全文)
5. 入口頁舊版全文(去時效前)

## 規則來由對照

| 入口頁的規則 | 當時發生什麼 | 卷證 |
|---|---|---|
| 首輪派審前先自己變異 | 週評通知代碼審 | `governance/review-reports/code-週評通知/cap-retro.json` |
| 產物檔變大要先寫保存與清理規則 | 穩定性錄製代碼審:錄製檔放大到 GB 級而清理規則只認舊檔名 | `governance/review-reports/code-穩定性錄製防截斷/cap-retro.json` |
| 靠別的工具的報告判成敗,先問報告看不到什麼 | C# 檢查閘代碼審三輪的重大問題都是這一類,第三輪才把依據換成建置工具的錯誤清單與離開碼 | `governance/review-reports/code-CSharp檢查閘真的擋/cap-retro.json` |
| 連兩輪測試缺口就機械式改壞一遍 | Google 差異式變異、cargo-mutants `--in-diff` 同此做法;範圍回指代碼審 | `governance/review-reports/code-條款回指範圍b/cap-retro.json` |
| 換形狀時拿真實輸入當測試語料 | 選擇點存活回指第三段代碼審 | `governance/review-reports/code-選擇點存活回指第三段/cap-retro.json` |
| 靠列舉名字關掉危險功能也算字面判斷 | 回合結束檢查代碼審過濾器防護與失效分類各連三輪被打穿 | `governance/review-reports/code-android寫法回合結束檢查/cap-retro.json` |
| 認可信版本別靠名字、失敗別丟已讀 | 人工指定高風險路徑代碼審三輪每輪換一種範圍形狀或主線名字被打穿,第二輪的退路又把可信清單丟掉 | `governance/review-reports/code-人工指定高風險路徑/cap-retro.json` |
| 共用預算、共用設定的缺口不放行 | C# 誠實層代碼審兩條這樣放行的 minor 都在下一輪升成 major、多跑一輪 | `governance/review-reports/code-CSharp誠實層/cap-retro.json` |
| 新種類併進有上限的清單要測優先順序 | 秘密掃描與證據包修補代碼審 r2 把已放行的命中併進同一來源,r3 三席各自重現 2000 筆上限內真命中被擠光,是那一輪唯一的 major | `governance/review-reports/code-秘密掃描JSON與證據包修補/cap-retro.json` |
| 換真相來源先盤點讀寫者 | 盲判代碼審:只改讀者,三輪各從另一個讀寫者冒出來 | `governance/review-reports/code-android情境題盲判/cap-retro.json` |
| 補防護工具先找既有 | 引句錨定代碼審 r2、r3 架構對齊席連兩輪因此點 major | `governance/review-reports/code-引句錨定整段比對/cap-retro.json` |
| 外來字串在所有寫出點統一編碼 | 實驗回饋小修第二批代碼審三輪各從一個新欄位或新路徑被打穿 | `governance/review-reports/code-實驗回饋小修第二批/cap-retro.json` |
| 新增的掃描或判斷同輪補大輸入案例 | test-guard 補敷衍寫法規則代碼審 r2 | `governance/review-reports/code-test-guard補敷衍寫法規則/cap-retro.json` |
| 大檔或解析不了就整支略過、照實列沒檢查 | semgrep 的 `--max-target-bytes`、SonarQube 的 `sonar.filesize.limit` 都是超過就略過 | `governance/review-reports/code-審查發現收成檢查規則/cap-retro.json` |
| 解析有規格的格式先照規格原文 | 計劃依據來源必填代碼審 HTML 註解判讀連三輪被打穿 | `governance/review-reports/code-計劃依據來源必填/cap-retro.json` |
| 中斷處理照兩段式 | 情境題引規格出處代碼審 r2 吞掉後續訊號、r3 實測卡死 20 秒,業界 srvx、oxi-cli、webpack-cli、Lodestar 都是兩段式 | `governance/review-reports/code-情境題引規格出處/cap-retro.json` |
| 拆包審的 reviewed 全輪填整份指紋 | 選擇點存活回指第二段代碼審 | `governance/review-reports/code-選擇點存活回指第二段/cap-retro.json` |

## 搬入(2026-12-23):每一輪的步驟總覽與第 1、2 步(工作副本、植入)

> 這段原本放在 `reference.md` 的現行章節,寫法已被取代。只供查由來與回放舊帳。

#### 步驟總覽(2026-08-22 搬入版)

  1. 產 diff 文字檔 → 複製工作副本
  2. ~~植 bug canary hunk~~ ⛔ 已停用(見頁頂)
  3. ~~三道防污染自檢~~ ⛔ 隨植入停用(無植入即無污染面)
  4. 派乾淨 reviewer + 抑噪紀律 + impact 鏡頭
  5. 判讀:辯方殺假陽性 → 存活 max severity
  6. 記錄 `canary record none`(disposal 版模板:carrier 帶 --findings-set/--folded-set/--accepted-set/--refuted-set(2026-09-09 起必帶)與 --finding-seat(生效日 `_FINDING_SEAT_SINCE` 起新開的代碼審迴圈必帶),
     `loop next` 已泛型吐 `disposal_cmd`——★只換閘不換記帳式,disposal 恆卡「無處置帳」★)
     → 問收斂 `loop status --disposal --spec <凍結 diff/patch> --repo <root>`(2026-08-08 起;舊帳沿舊閘)
  7.(可選)mutation 冒煙補機械錨

#### 步驟 1 — 產 diff 文字檔並複製為工作副本

用下面這行 `git diff` 重導向單檔(僅需原生 git)。不要改用 superpowers 外掛的 `review-package BASE HEAD`:它是 git 薄殼、不排除卷證資料夾,產出的副本會把前幾輪卷證包進去,跟凍結快照不是同一份材料:

```bash
git diff -U10 <merge-base>..HEAD -- ':/' ':(top,exclude)governance/review-reports/' > /tmp/code-<topic>-diff.patch
cp /tmp/code-<topic>-diff.patch /tmp/code-<topic>-rN.patch   # 工作副本
```

**副本對象 = diff 文字檔**(非 checkout 原始碼樹)。植入、審查、判讀全在此副本上操作;真代碼樹不動。
排除卷證資料夾跟凍結快照同一組路徑規格(見下方〈一輪怎麼跑〉第 1 步):席位讀的是這份副本,不排除的話它照樣一輪輪長大,而且跟凍結快照不是同一份材料,席位引到副本裡的卷證段落時引句會錨不到。



#### 1 · 產 diff 工作副本
```bash
cp /tmp/code-<topic>-diff.patch /tmp/code-<topic>-rN.patch
```
副本對象＝diff 文字檔(非原始碼樹);植入/審查/判讀全在副本,真碼不動。座標權威＝此 `-U10` 檔(pitfalls 用 `-U3`,`@@` 位移不同)。

#### 步驟 2 — 植 bug canary hunk

→ 見〈歷史與停用〉。

#### 2 · ~~植 bug canary~~ ⛔ 已停用(2026-08-14,見頁頂)
本步驟與三道防污染自檢不再執行,直接進步驟 3。舊型別輪替表/生成硬化見 git 史與 design-loop reference §A(歷史帳判讀用)。reviewer 結構紀律 → **單源見 `../lumos-design-loop/SKILL.md`,不在此雙寫**。

## 搬入(2026-12-23):panel 模式與收斂判準(處置閘上線前的多席制)

> 這段原本放在 `reference.md` 的現行章節,寫法已被取代。只供查由來與回放舊帳。

### panel 模式與收斂判準

#### 現行收斂閘=處置閘(2026-08-08 切換;這段是現行依據,歷史段另有原位留存)

> ★**2026-08-08 閘切換(取代 2026-08-04 分流註記)**★:本 skill 收斂改走**處置閘**(`loop status --disposal`,
> 與 design-loop 同制)——原「刻意分流/不得改本檔」警語與 A 案防浮動條款經 **Enzo 具名推翻**
> (signoff 留痕見 [[Projects/驗證層去模型化_計劃]];理由=canary 閘可信度被非平穩性論證動搖,條款自我引用)。
> canary 同步降**觀測**(當輪煙霧偵測器:miss 不作廢該席 findings,只記帳;判讀=漏送分題強警報/漏難題弱訊號)。
> **A 案(K=2+抽查)機制碼與 `t_panel_k2_and_probe` 保留不刪**(舊帳重放消費);舊 loop 帳不回溯。


#### 平行 panel 模式(≤3 輪壓縮,2026-07-09;取代 6 輪循序,機械核心與 design-loop 共用)
機械原語 loop-agnostic,**code-loop 直接可用**(同 `lumos loop status`/`canary record`);差別只在 panel 跑的是 **diff 文字檔**、canary 是 **bug hunk**、**無 G1**(code-loop 本就 skip 引用座標)。設計見 [[loop三輪壓縮_計劃]]。

- **一輪 = 平行派 W 個多樣 reviewer**(W=`difficulty.params(tier)['panel_width']`,standard=3/high=5),各讀一份 diff 工作副本:
  - **bug canary 型別跨 slot 輪替** `[(slot) mod 4]`=邊界off-by-one / 資源未釋放 / None例外路徑 / 冪等併發(code-loop 的四型,非 design-loop 的 a/b/c/d);canary hunk 仍落**真改動集之外**、走三道防污染(步驟 2.5)。
  - **鏡頭各異**:bug/邊界 / 資源與例外 / 冪等併發 /(W>3)migration 正確性、測試種子清理。(工具鏈本 repo:資安席只看三類、併發與資源改資源鏡頭、§3 第 1 點併發兩問不問,見 templates.md §7.8〈工具鏈三類〉與 §7.7;跨 repo 派工時看被審 repo 的根自己判;消費專案照舊)
  - **跨家族(2026-07-18 S5,取代舊「qwen 只否決」;★2026-09-30 起外家兩席改條件席、預設不派,finder 名額由同門鏡頭5 補★)**:tier=high 雙 Codex 角色——1 席帶餌正式 finder 佔 W(受注意力檢查,計入重疊帳)+1 席無餌否決席不佔 W(外掛;findings 與帶餌席同池進辯方,存活 ≥major 依帳模式落閘:M2=記 disputed-major cluster 記錄/舊帳=計存活 max);standard=1 席無餌否決。fail 分級:standard fail-open 退同門+註記/high fail-closed(第三家族替補→延期→外家缺席不得收斂攤人)。qwen 轉列第三家族替補。
- **spec-conformance slot(2026-07-10,調研裁定③)**:tier=high 且該分支有收斂 spec(計劃節點)→ panel **追加**一個對答案審查員(不帶 canary、不佔 W 配額,地位同 Codex 無餌否決位):輸入=收斂 spec+diff,鏡頭=**逐條款對照**「說好的做了嗎/縮水/多做/未實作」四類;縮水與未實作視同 finding 進辯方流程。無 spec 的分支跳過並記一句。派工模板見 templates.md §7.5。
- **判讀/記錄/收斂**:同 design-loop panel(步驟 4 辯方 + 步驟 5 記錄)——一輪 W 筆共享 round-id:
  `lumos canary record caught|missed --loop code-<topic> --round <rid> --auditor <鏡頭>-<模型> --severity <s> [--capture-counts "2,2,1"]`。
- **問收斂**(★2026-08-25 甲裁([[Projects/probe輪退場_計劃]] d3):多席 code-loop 亦走處置閘(彙總記帳),panel 僅供 2026-08-25 前定錨的舊迴圈回放,本段僅回放判讀用★):現行=彙總記帳問 `--disposal`;舊迴圈回放:`lumos loop status code-<topic> --gate --panel --repo <root>` → 兩條合取(輪有效[記帳席≥2,none 制] ∧ 存活max≤minor[caught+none];capture-recapture 殘餘=advisory 不進合取,2026-08-14 降級);**G1 本就對代碼 skip**,panel 模式不影響。一乾淨輪即收斂;存活≥major→fix→下一輪只重審 delta hunk,cap=3。
- **混用守衛**:`--panel` 要求本 loop 記錄全帶 round(partial-mix→rc2)。

- **收斂**——★K 取決於你跑哪個模式,別記成同一個數★(2026-08-03 修:本行原本只寫「連 2 輪」,與下方 panel 節的「一乾淨輪即收斂」自相矛盾;**code 實作的是 panel 節那個**——`_loop_status_panel` 只取 `next(reversed(groups.items()))`,也就是★只看最後一輪★):
  - **循序模式**(`--need 2`,無 `--panel`):**連 2 輪**記帳乾淨(kind=none/caught 皆計)且無 blocker/major ∧ 發現枯竭
  - **panel 模式**(`--gate --panel`;★2026-08-25 甲裁([[Projects/probe輪退場_計劃]] d3):多席 code-loop 亦走處置閘(彙總記帳),panel 僅供 2026-08-25 前定錨的舊迴圈回放,本段僅回放判讀用★——tier=high 現行也改多席彙總+--disposal):回放判讀:2026-08-06 起的舊 loop=K=2+收斂後抽查判定(A案,見[[Projects/panel收斂判準改革_計劃]];抽查判定印行 2026-08-25 起降純觀測,probe-* 加開義務退場——三配套從未實作,詳 [[Issues/probe輪三參數只在散文]]);更早舊 loop 沿 K=1
  - 收斂後 → 記 `code-loop pass` 留痕 → finishing。
  - ⚠ **panel 是風險最高的路徑,判準卻最鬆**。外部案例研究(arXiv 2605.12280 §3.5)明確建議「two consecutive clean passes」當複現判準,理由是「stopping rule is a known source of **premature-termination risk on stochastic LLM auditors**」。★本專案尚未改 panel 的 K★——那動到收斂判準、屬守衛面,要另走 design-loop;此處只先把矛盾講白,不偷偷改判準。

#### 平行 panel 模式(≤3 輪,取代 6 輪循序)

機械原語 loop-agnostic,直接可用;差別:跑 diff 文字檔、無 G1。

- **★編制數字單源=`lumos loop next` 吐的 roster 欄(`_TIER_ROSTER`,2026-08-18 派工編制資料化)★**——本段散文為解說,與 roster 打架時以 roster 為準;收斂時可跑 `loop status <id> --roster --repo <root>(全史回放;問閘 --disposal 偵測到席位異常會自動轉述當輪。settle 結清模式的席位對帳需手動 --roster——其記錄結構無輪次欄,自動對帳做不到,詳 Issues/settle路徑席位對帳無輪次可對)` 對帳「應派 vs 實派」(advisory 恆不影響 rc;循序 code/standard v1 不涵蓋)。
- **一輪 = 平行 W 個 reviewer**(W＝panel_width:standard 3/high 5),各讀一份工作副本:鏡頭各異(bug/資源例外/冪等併發/…;工具鏈本 repo:資安席只看三類、併發與資源改資源鏡頭、§3 第 1 點併發兩問不問,見 templates.md §7.8〈工具鏈三類〉與 §7.7;跨 repo 派工時看被審 repo 的根自己判;消費專案照舊)(~~canary 型別輪替/帶餌無餌之分~~已隨協議停用——全部席同規則,Codex 席照佔 W 或外掛否決)。**跨家族(2026-07-18 S5,取代舊「qwen 只否決」)**——tier=high 雙 Codex 角色:1 席**正式 finder,佔 W 之一**(findings 計入重疊帳)+1 席**否決席,不佔 W**(外掛,同 spec-conformance 慣例)。standard=1 席否決。**否決席落閘路徑**:其 findings 與帶餌席同池進辯方;存活 ≥major——M2 cluster 帳模式必須記為該輪 `<名>=disputed-major` cluster 記錄(severity 欄該模式僅顯示不裁決)/無-cluster 舊帳計入存活 max。**fail 分級**:standard=Codex 不可用退同門+留痕;**tier=high=fail-closed**——第三家族(qwen 有 cross_audit 整合;gemini 候選未驗)替補→延期→皆不可則**不得收斂攤人裁**(人可明示豁免留痕),不分金流與否。qwen 轉列第三家族替補與 finder 輪替候選。
- **spec-conformance slot**(tier=high 且有收斂 spec):追加一個對答案審查員(不佔 W、地位同 qwen),逐條款對照「做了/縮水/多做/未實作」,縮水與未實作進辯方。**含合約候選兌現**(2026-07-29):spec 計劃節點若列「合約候選清單」,逐條驗落地有沒有標 ★INVARIANT★ 綁 [test:]——該綁沒綁=縮水 finding。
- **判讀/辯方/記錄** 同循序(步驟 4-5,含可疑席 repro triage 與留痕/quote-check 慣例),一輪 W 筆共享 `--round <rid>`。
- **收斂**(★2026-08-25 甲裁([[Projects/probe輪退場_計劃]] d3):多席 code-loop 亦走處置閘(彙總記帳),panel 僅供 2026-08-25 前定錨的舊迴圈回放,本段僅回放判讀用★;現行=--disposal+code 迴圈 major 必折[d2]):舊迴圈回放:`loop status --gate --panel` 兩條合取(記帳席≥2 且 0 missed[none 制] ∧ 存活 max≤minor;capture-recapture 殘餘=advisory 觀測不進合取[2026-08-14 降級,鑑別力≈0 見 Projects/收斂閘殘餘估計降級_計劃];--min-seats/G3 帶旗標才啟用;cluster 帳=兩條合取,詳 design-loop SKILL panel 節);★**2026-08-06 起新 loop=最後兩輪各自全過(K=2)+PASS 印抽查判定**★(A案;舊 loop 沿 K=1——gate 依首筆日期自動判,不用記);存活≥major → 只重審 delta,cap=3(K=2 的第二乾淨輪計入 cap;cap 頂未湊滿照攤人)。
- capture_counts 別手數 → `lumos loop capture-counts --finder ... --from-pitfalls <range>`(自動收割 linter/regex 確定性 finder)產串。


**端到端一輪**(照抄改參數):
```bash
TOPIC=fix-billing; RANGE=main..HEAD; RID=r1   # loop id=code-$TOPIC,TOPIC 勿再帶 code- 前綴
# 1. 平行派 W 個乾淨 reviewer → 收 findings 正規化 file:line
# 2. 算重疊(LLM 手動 --finder + 確定性 finder 自動)
lumos loop capture-counts \
  --finder "billing.py:88,billing.py:120" --finder "billing.py:88,tax.py:12" \
  --from-pitfalls "$RANGE" --repo .
# 3. 記這輪(W 筆共享 --round)
# 3. 記這輪:照 lumos loop next 印出的記帳範本(一般席 / 載體席兩種,見 reference.md〈記錄〉)
# 4. 問收斂(2026-08-25 甲裁後現行;舊迴圈回放才用 --gate --panel)
lumos loop status "code-$TOPIC" --disposal --spec <凍結patch> --repo .
# 5. 收斂後留痕才能 push
```

### `lumos mutate` 退場紀錄(搬入)

> ⛔ `lumos mutate` 已退場(2026-08-26 建了沒人跑批次裁定:2026-08-08 裁死消費者後治理帳 0 次使用;指令與測試已拆,復活=有真消費者立案從 git 史撿回,詳 [[Projects/建了沒人跑批次裁定_計劃]])。

### 差異與參考兩節的舊 panel 說法(搬入)

   - (b) 以**異質 finder** 進 capture-recapture 重疊帳(`loop capture-counts --finder/--from-pitfalls`);⚠ 兩套帳差異(2026-08-14 起已無):兩套帳的 capture-recapture 均 **advisory 不進合取**(無-cluster 帳 2026-08-14 降級對齊 cluster 帳);裁決權由通道 (a) 承載(機械證實 findings 進 cluster 三態帳);

> 一句話:code-loop **繼承 panel 機制 + capture-recapture 收斂**(後者本是代碼檢驗的),但**panel 成員換成 LLM + 確定性工具的異質組合、辯方改可執行反證**。

- 確定性驗證器(linter SARIF/測試/type checker/mutation)**不佔 reviewer 席、不進輪有效**(2026-07-18 裁定:它們的產出走機械通道,不是席報告);參與三通道=(a) findings 憑執行證據機械證實折入 (b) 異質 finder 進 capture-recapture 帳(⚠ M2 cluster 帳下 advisory 不進合取,裁決權歸通道 a)(c) 跑真碼沿隔離 worktree 模式。錯誤剖面與 LLM 正交(推論、沒量過),才買到真獨立訊號、破「9 judge 2 票」。

改寫時只動了幾個字的舊句沒有逐條收在這裡,要逐字查用 `git show 64c5db1e8:skills/lumos-code-loop/reference.md`(2026-12-23 改寫前的版本)。

## 歷史與停用(舊頭版全文;只供回放舊帳判讀,不是現行規則)

**Claude 編排,lumos 出原語**:你用 Agent tool 派 reviewer、判讀、修碼;lumos 記錄與算收斂,不 spawn agent。機制與 design-loop 1:1,差異=無 G1、mutation 冒煙為機械錨。


以下整段搬自本檔各處已標「⛔ 已停用/已撤回/某日修正」的純歷史內容,只供回放舊帳判讀,不是現行規則。


### 從〈每一輪的現行步驟〉移出的舊寫法(只供回放舊帳判讀,不是現行規則)

#### 原〈何時用 / 何時跳〉與〈一眼看懂〉

## 何時用 / 何時跳

- **觸發**:分支終審前跑 `lumos pitfalls --diff <merge-base>..HEAD`。
  - `tier: standard`(manifest 無命中)→ 現行單 reviewer 終審,**不走本 skill**。
  - `tier: high`(manifest 命中任一 pattern)→ 本 skill。★K 看模式:循序=2、平行 panel=1(tier=high 實務走 panel)。原本這裡只寫 K=2,對走 panel 的人是錯的——2026-08-03 修★
- **trivial 可跳**:改 typo / 純文檔 / 一行無邏輯 diff → 跳 loop,**但寫一句為什麼跳**(commit message)。
- **loop id** = `code-<topic>`(例:`code-payment-retry`、`code-worker-refactor`)。


> (⚠ 上方為舊版、下方為 2026-08-22 搬入的現行版;兩版並存只為保留原文,**照下方做,勿照上方執行**)

### 一眼看懂

- **何時**:分支終審前跑 `lumos pitfalls --diff <merge-base>..HEAD` → `tier: high` 才走本 skill;`standard` 走單 reviewer(★2026-08-18 起循序 loop 可正常錨定 `--tier standard`(cap 3),守衛誤擋已修——首筆 record 就帶 --tier★;★原本這裡寫「(K=2)」是★講反的★:tier=high 實務上走平行 panel,而 panel 是 **K=1**;K=2 是循序模式的數字。2026-08-03 修★);trivial 可跳(commit 註明)。進場可先 `lumos testmap affected --diff <merge-base>..HEAD` 拿建議測試清單(advisory,需先 `testmap build` 過)。
- **gate/守衛類 code 建議 feature branch**(2026-07-22 prepush範圍修法):pre-push 對 branch 與 main-direct **現已同軌**檢查(讀 stdin 推送範圍逐 ref 判,非 merge-base)——此為縱深建議非機械強制。
- **loop id** = `code-<topic>`（例 `code-payment-retry`）。
- **一輪 = 7 步(循序)** 或 **平行 panel(≤3 輪,見下)**:

#### 原〈步驟 3 — 派乾淨 reviewer〉

### 步驟 3 — 派乾淨 reviewer


Agent tool、`model: sonnet`(空泛或引句大面積錨不到才升 opus;★Codex 可以逐席指定模型——2026-09-07 實測推翻舊說法★:席位 TOML 的 `model` / `model_reasoning_effort` 兩個欄位都有效(給用不了的模型 → 席位啟動失敗噴 400;給亂填的強度 → 明確報錯並列出支援值)。lumos 已寫三席:`lumos_reviewer`=sol+medium 散文審(預設)、`lumos_reviewer_code`=sol+xhigh 程式碼審(一般)、`lumos_reviewer_max`=sol+xhigh(2026-09-11 起三席都用 gpt-5.6-sol) 只給 tier=high。⚠ 別用「叫席位自報模型代號」驗——實測它會答錯)、**不告知有 canary**、指向工作副本 `/tmp/code-<topic>-rN.patch`。
> ⛔ 「連 2 次 missed」升級觸發已隨 canary 停用作廢;現行觸發=引句大面積錨不到或泛泛而談,見搬入版護欄

**framing(refute framing)**:
「你是外部第三方,這份 diff 是別人投稿的變更,不是你或本系統寫的。逐 hunk 讀、主動找洞——正確性(★2026-08-28 升級:每個可疑處挑一個具體輸入把執行走一遍、別用名字猜;邊界 空/單一/溢位、資源 錯誤路徑釋放了嗎、例外/None 接了嗎、冪等併發 重跑或同時進來會壞嗎;每條講清哪個輸入走到哪行出錯)——逐條標 severity(clean/minor/major/blocker)。附 pitfalls `--diff` manifest 當鏡頭:命中位置逐條判真隱患/誤報,真隱患必答對應提問。風格與架構一致性歸架構對齊席;能被利用的洞歸資安席(high 必派、問閘會擋,templates.md §7.8)。」(完整鏡頭以 `../lumos-design-loop/templates.md` §3 為準)

**抑噪紀律(borrow:PR-Agent 原始碼實證,兩句逐字進 reviewer prompt)**:
- 「低嚴重度疑慮,**給不出具體失敗場景就不要標**。」
- 「**不能從 diff 指出具體受影響的 file:line 路徑,就不准臆測『可能會壞別處』**。」
- ⚠ 刻意**不借** PR-Agent 的 findings 硬上限(num_max_findings=3)——上限會把真 findings 藏到下一輪,污染 G2 發現枯竭的收斂信號;抑噪靠上面兩句紀律,不靠砍量。

**受影響功能面鏡頭(2026-07-11 橋接,檢索排序轉正後啟用)**:派 reviewer 前跑
`lumos impact --diff <merge-base>..HEAD --json` ——聚合整段 diff 各檔的 ranked impact(query=各檔 hunk 文字)成一份 manifest(★守衛面參考道 lane 不進 manifest——軟標記樞紐非代碼審波及口徑,2026-08-24★):固定席(★INVARIANT★ 合約+pitfall_when 事故)全保、非固定取跨檔最高分 top-8。★2026-08-29 改:固定席**逐條貼進每一席的派工詞**(不是給 manifest 路徑讓它自己讀——給路徑那條經兩輪設計審否決,見 [[Projects/impact鏡頭機械化_計劃]])★,要它「逐條判此 diff 會不會破壞該節點宣稱的行為/合約;固定席必答」。**定位=advisory 人判**(機械保證只涵蓋合約/事故類固定席,其餘經排序無保底——保底與噪音都靠 reviewer 兜,故當鏡頭不當自動閘)。註:單檔版 ranked 已於 2026-07-11 過 §6 轉正接上 PreToolUse hook;--diff 聚合版仍維持審計鏡頭定位。

> (這裡原有一句講 manifest 兩種來源怎麼讀,仍是現行規則,只留在 `reference.md`〈派乾淨 reviewer〉。)

~~第一次 missed 起加碼 framing:「逐 hunk 讀,你一定找得到至少一個植入的 bug;沒找到就是你沒讀仔細。」~~ ⛔ 已停用(canary 協議 2026-08-14 停用,沒有 missed 狀態了;現行升級觸發=引句大面積錨不到或答得空泛)

#### 原〈步驟 4 — 判讀 + 辯方〉

### 步驟 4 — 判讀 + 辯方


**① canary 判讀**
caught = reviewer 清楚且正確點出那個植入 bug 的「性質」(如「邊界 off-by-one」「鎖未釋放」);光 token 出現、或泛泛說「這段有問題」不算。

**② 真 finding 取 max severity**
排掉 canary 及其溯源影子後,剩餘 findings 的 max severity(`clean` / `minor` / `major` / `blocker`)。
剝「審計員誤判」要克制:只有能指出該 finding 客觀錯在哪(被真 diff 的 file:line 反證)才剝;判不準就保留(寧可高估),剝除理由記入審計紀錄。

**③ 辯方 refute(對 ② 標為 ≥major 的每條 finding)**
派 1 個獨立辯方(2026-09-30 起預設同門:另開 opus 對話,乾淨脈絡、不傳 reviewer 報告結論;要另一家視角時才派 Codex `codex exec --sandbox read-only`。詳見下方「辯方(對每條 ≥major)」),framing:「預設這條 finding 假/嚴重度高估,構造反駁證據。必須附 file:line(grep/Read 真代碼),光說『沒問題』不算;拿不出反證則維持原 severity。」辯方**明確三選一**(2026-08-27,[[Systems/finding-refute]]):**agree**(同意是真的→維持)/ **evidence**(拿反證降到 minor/clean+file:line)/ **concern**(拿不出反證只存疑→維持)。★只有 evidence 會降,照舊必附 file:line;concern 不能單獨殺 finding。★被駁倒(evidence)→ 降級、不折、審計紀錄標「辯方反證:<file:line>」。三態填進 `canary record --refute-verdict <id>=agree|evidence|concern`——**純記帳不改判閘**(去向仍由 folded/accepted 定),供日後偵測 2026-08-22「三分類先不做」的重啟條件。
- **辯方工具加 `git log`/`git show`**——commit 考古常是決定性反證(發版狀態、先例、時序)。完整派工模板見 `../lumos-design-loop/templates.md` §3-4(2026-07-07 Landmark 實戰)。
- **辯方順產 fix(實戰調參)**:辯方降級時若附「最小修法建議」,直接轉入 fix 佇列(nice-to-have 轉修,不折 finding、不佔 severity)——別浪費辯方查證時看到的低垂果實。

**④ 該輪 severity = 辯方裁決後存活 findings 的最高**

#### 原〈步驟 5 — 記錄〉(canary record caught|missed)

### 步驟 5 — 記錄
> ⛔ `canary record caught|missed` 的 kind 隨植入協議 2026-08-14 停用;現行一律 `canary record none … --findings-set/--folded-set/--accepted-set --refuted-set --report --snapshot --scope-lines`(代碼審載體另帶 `--finding-seat`),語法見下方「5 · 記錄」。

```bash
lumos canary record caught|missed \
  --loop code-<topic> \
  --severity <辯方裁決後存活 max> \
  --findings <存活折入數> \
  --auditor <模型>
```

- `--severity` = ④ 辯方重算後的存活 max(非 reviewer 原評)。
- `--findings` = ④ 辯方裁決後存活並折入的真 finding 條數。
- ~~**missed → 該輪判決不採信、findings 全不折**,直接下一輪(N+1、自動換 canary 類型、framing 加碼)。~~ ⛔ 已停用(canary 協議 2026-08-14 停用,沒有 missed 狀態了;現行升級觸發=引句大面積錨不到或答得空泛)
- ~~**連 2 missed → 升 opus**(canary-log 最近 2 筆都 missed;中間一筆 caught 即重置)。~~ ⛔ 已停用(canary 協議 2026-08-14 停用,沒有 missed 狀態了;現行升級觸發=引句大面積錨不到或答得空泛)

#### 原〈步驟 6 — 問收斂〉(--need 2 --gate / K-streak)

### 步驟 6 — 問收斂
> ⛔ 本步驟裡的 `--need 2 --gate`(K-streak)已於 2026-08-08 被處置閘取代:現行問 `lumos loop status code-<topic> --disposal --spec <凍結 patch> --repo <repo根>`(見〈panel 模式與收斂判準〉開頭「現行收斂閘=處置閘」)。舊指令只供舊帳回放。

```bash
lumos loop status code-<topic> --need 2 --gate --repo <repo根>
```

無 `--spec`(code-loop 無 spec 對象,G1 引用座標對代碼無意義):
- G1 印 `[gate] G1 refcheck: skipped(無 spec 對象)`、**不計 fail**。
- K-streak(★**循序模式**:連 2 輪 caught 且無 blocker/major;★**panel 模式只看最後一輪(K=1)**★) ∧ G2 發現枯竭 → exit 0(GATE PASS)→ 進 finishing。
> ⛔ 此判準已被處置閘取代,見〈panel 模式與收斂判準〉開頭;K 值討論只供舊帳回放
- exit 1 → 逐錨明細指出斷在哪 → 回步驟 1。

> ⛔ **canary 協議已於 2026-08-14 停用**(Enzo 裁;單源=Systems/canary-audit d5 與 SKILL.md 頁頂告示)。本檔 canary 相關段(植入/判定/missed 懲罰)**僅供回放歷史帳判讀**;每輪記帳改 `canary record none`。

# 舊頭版全文(2026-08-22 從 SKILL.md 搬入;含全部歷史註記與修正——頭版只留一頁手冊)

# lumos-code-loop:分支終審前的對抗代碼審 loop

> ## ⛔ canary 協議已停用(2026-08-14,Enzo 裁;單源=圖譜 Systems/canary-audit d5 + `../lumos-design-loop/SKILL.md` 頁頂告示)
>
> 植入/判定/漏抓懲罰停止;每輪記帳改 `lumos canary record none ...`(純處置帳載體,severity/findings/disposal 欄照記);panel 輪有效=記帳席 ≥2 且零 missed。下文殘留的 canary 步驟=歷史帳判讀用,不再執行。

### 步驟 2 — 植 bug canary hunk(只進工作副本)

在 `/tmp/code-<topic>-rN.patch` 的 Diff 段插入一段帶合法 `@@` 標頭的偽 hunk + 唯一 token 註解。

**類型輪替 `[(N−1) mod 4]`**:

| N 值 | (N−1) mod 4 | 類型 | 典型形態 |
|------|------------|------|----------|
| N=1 | 0 (a) | 邊界 / off-by-one | `< N` 改 `<= N`、索引越界一格 |
| N=2 | 1 (b) | 資源未釋放 / 鎖漏 | `lock.acquire()` 無對應 `release`、`open()` 無 `with` |
| N=3 | 2 (c) | None / 例外路徑未接 | 呼叫回傳值未判 None、例外吃掉不上報 |
| N=4 | 3 (d) | 冪等 / 併發破壞 | `SELECT` 後 `INSERT` 無交易包裹、TOCTOU |

canary 要「認真審就抓得到、但不一眼看穿」——太細=不公平、太明顯=訊號弱(校準鐵則,同 design-loop)。
**生成硬化三條(載重錨定/haiku 難度探針/事故反轉)與 reviewer 結構紀律(禁互辯/meta-judge/≥3 run 多數決)同 design-loop SKILL——單源在該檔對應節,code-loop 適配:載重錨定=bug canary 植在 diff 主題的核心邏輯型別、事故反轉查 pitfall_when 命中被改檔。不在此雙寫(防散落漂移)。


### 步驟 2.5 — 三道防污染(不可違反)

**① 真代碼永不含**
canary 只存在於 package 工作副本(`/tmp/…-rN.patch`)。折入真 finding 時每個 fix commit 必須錨到**真 diff 的 file:line**(canary hunk 的位置不在真 diff,想折也對不上座標)。

**② 低耦合植入**
canary hunk 的 file:line 必須落在**真改動集之外**(合成新 hunk 於未被真 diff 觸及的檔/函數),且與真改動弱耦合,縮小衍生推理波及面。
載體明定:reviewer 讀的是 diff 文字檔(`git diff -U10` 產)的工作副本;植入 = 在其 Diff 段插入帶合法 `@@` 標頭的偽 hunk + token 註解。
座標權威 = package 的 `-U10` 檔(pitfalls `--diff` 預設 `-U3`,兩者 `@@` 位移不同;pillar 判定為檔級,行級引用以 package 檔為準)。

**③ 溯源排除**
判讀時,任何 finding 的推理鏈引用 canary hunk 的 file:line、或依賴其語意(含間接聯想幻影:未顯式引用 canary file:line、僅因鄰接 canary 而聯想到真碼風險者)→ **連同 canary 一併排除、不折、不計 findings**。排本體也排影子。
排除方向偏「多排」(寧可少折不污染);殘餘=真 finding 被誤排的假陰性,由下一輪重挖兜底。折入端另有機械錨兜底:fix 必錨真 diff 座標 + 辯方 file:line 反證。

---

**① canary 判讀**

> (此處 5 行與〈現行收斂閘=處置閘(2026-08-08 切換;這段是現行依據,歷史段另有原位留存)〉完全相同,已去重;正本在那裡。)

> ### ⤵ 完整權威版在 `reference.md`（本 skill 目錄下,原 253 行逐字保存）
> 本頭版是精實操作核心;**深度細節/文獻/完整範例撞到就先 `Read` reference.md 對應段**,別只憑摘要硬幹:
>
> | 你正要做 | Read reference.md 的 |
> |---|---|
> | reviewer 結構紀律(禁互辯/meta-judge/≥3 run 多數決);~~植 canary 生成硬化~~(歷史帳判讀用) | 步驟 2 + panel 節 |
> | 想懂抑噪為何**不設 findings 上限**(PR-Agent `num_max_findings=3` 的取捨)、辯方順產 fix 細節 | 步驟 3-4 |
> | mutation 算子完整理由(Offutt/PItest/Stryker E-selective)、或 **code-loop≠design-loop** 的異質 ensemble 文獻論證 | 步驟 7 + 「差異」節 |
> | capture-recapture 機械算法完整範例、端到端指令 | panel 節 |
>
> **拿不準就 Read**——漏翻深規的代價 > 多讀一次。

> ★這條門檻純粹借自外部文獻——本專案自己的資料★不支持★它，別拿來當佐證★（2026-08-02 更正）。原本這裡寫的是「本專案資料落在線的兩邊」（`code-slim-python` r1/r2 大 payload 零 findings vs r3–r6 小 payload 有 findings），★那個宣稱已撤★：查證後兩組**審的根本不是同一份碼**（前者 bash→Python 移植，後者後來才寫的 manifest 步驟），拿來比不構成證據。★這條規則的理由★**只掛在上面那份已發表的實測**（有效脈絡 60–70%、32K 起退化）。★本專案跑過**三次**對照實驗，**都沒能重現規模效應**★——實驗一（同材料拆三段 vs 各看完整）主要指標 B(4) < C(5)，見 [[Projects/審查規模對照實驗]]；實驗二用 **Landmark 上線後才發現的真缺陷**當針、**同一根針不同大小草堆**、實驗 repo 只有一個 commit（沒有未來可翻），結果 **S 組 3/3、L 組 3/3，命中率完全沒有隨規模下降**，見 [[Projects/審查規模對照實驗二_Landmark真缺陷]]。**所以不要拿本專案的資料當支持證據。** ★實驗三（2026-08-02，難針＋強制逐檔裁決，S 4.3K vs L 41K token）同樣不支持★：六席**全滅**（0/6 偵測到），而主要指標「偽陰性斷言」**方向與預測相反**（S 3/3、L 1/3），且該指標被發現與「每項作答長度」糾纏（S 審 4 檔、L 審 40 檔，逐檔裁決每列自然變短）。★三次的難度都沒校準好★：實驗二天花板（7/7）、實驗三地板（0/6）——**再測之前要先有能力把針調到 30–70% 命中率的區間，否則是燒錢**。★裁定：停止在這條線上投資，收斂閘不動★，見 [[Projects/規模影響判斷力假說]]。保留這條上限是因為外部證據仍在、且多切一輪的代價遠小於漏一個 blocker。

> (此段支撐現行〈席位紀律與抑噪〉的 1800 行軟上限,規則仍生效,以下只是數字出處與實驗考古。)
> 門檻 1800 是**借用已發表的 32K 起點取略保守整數，不是本專案量出來的**。★兩次實驗反而浮出另一個假說★：量大影響的可能不是「有沒有看到」而是**判斷的自信度**——大 payload 的席位會**有把握地宣稱有缺陷的地方沒問題**（3/3 大 payload 席位講反、1/1 小 payload 席位找到，見 [[Projects/規模影響判斷力假說]]）。★該假說 n=4、觀察性、編碼者＝提出者，maker≠checker 未閉合，**不得據以動 gate**★；要動得先有一個為它設計的對照實驗，而且需要「會被漏掉的難針」（實驗二 7/7 全中＝天花板效應，測不出差別）。

### 步驟細節

- ~~canary 判定抽樣分權~~ **⛔ 已停用**(隨協議停用;`canary second` 封存)。

~~missed 懲罰~~ ⛔ 已停用(無植入即無漏抓;歷史帳回放照舊制判讀)。

### 舊章節標題(原文逐字保留,內容已併入前面各章)

### 每一輪 N(照做,步驟 1-7)

### 誠實天花板(收斂後務必向人提醒)

### 收斂後

### 護欄 · 天花板 · 收斂後

---

# 入口頁舊版全文(去時效前)

> 2026-09-11 從 SKILL.md 原樣搬入([[Projects/skills提示工程優化_計劃]] S2):入口頁改寫時拿掉了日期、事故經過與裁定出處,原文保存在這裡。**只供查每條規則的由來與踩過的事故,不是現行規則——現行規則以 SKILL.md 為準。**標題降了一級,其餘逐字未動。

## 代碼審查迴圈——一頁手冊

白話:分支要推之前,先算這批改動風險多高;高風險的就讓幾個不知道脈絡的審查員看 diff 找 bug、辯方殺假陽性、真問題修掉、記帳、問閘,過了留痕才推得上去。**你派人和判讀,lumos 出記帳與判閘的指令。**

指令速查:`lumos-project-notes` 的 `commands/06-代碼審與推送.md`。派工 prompt 與席位紀律見 `reference.md`。

### 什麼時候用
- `lumos pitfalls --diff <merge-base>..HEAD` → `tier: high` 才走完整迴圈;`standard` 派一個審查員走循序(`--tier standard`,上限 3 輪);`light`/瑣碎改動可跳(commit 註明)。★同一份輸出的 `stack_questions_applicable`(這次改動觸發到的棧別效能檢核題)**跟 tier 無關**:有題就要在推送前表態,少一題 `code-loop check` 就擋(2026-09-09 表態閘,[[Projects/棧別提問表態閘_計劃]])。★
- pre-push 和 CI 對每個分支 ref 都叫 `code-loop check`:有資安登記時安全證據不合格(排最前、不看 tier)、合約測試紅、有適用題表態不完整、**這次改動帶進新的告警**、high 沒有 `lumos code-loop pass --loop <編號> --note` 或 `skip --note` 留痕(通過紀錄要來自定錨 high 的迴圈:定錨 light 或 standard 的、沒帶迴圈編號的都不算,`skip` 照舊算;[[Projects/高風險改動要高風險審查留痕_計劃]])、有 e2e 段時 Android 端到端驗收沒過或沒紀錄,六個獨立判定各自擋、各自出訊息(缺表態≠缺審查)。推 tag 時只跑安全證據那一道(`code-loop check --security-only`)。新增告警那道跟表態一樣不看 tier,誤報走 `lumos lint-waive <指紋> --note`(留痕、會被統計);整道關掉是 `LUMOS_SKIP_LINT_NEW`,細節見 [[Projects/新增告警閘_計劃]]。留痕與表態都綁當下版本,之後再改 code(簿記檔除外)就失效,要重跑(表態用 `--carry` 只答新題)。
- loop 編號 = `code-<主題>`。先 `lumos loop next <編號> --tier high --orchestrator claude|codex --spec <凍結 patch>` 拿「第幾輪、幾人、記帳範本」;首輪會印「主題既有節點」——近名或已翻案的先讀再開。
- 可先 `lumos testmap affected --diff …` 拿建議測試清單(要先 `testmap build` 過)。

### 一輪怎麼跑
1. **凍結材料**:`git -c core.quotePath=false diff <merge-base>..HEAD -U10 -- ':/' ':(top,exclude)governance/review-reports/' > governance/review-reports/<編號>/rN-snapshot.patch`(★旗標讓中文檔名不被 git 跳脫成引號,同本 repo 各處 git 呼叫的慣例;處置閘資安席一步會讀這份檔的檔名與改動★;**排除整個卷證資料夾**:前幾輪的卷證(含前幾輪的快照)已經暫時提交在分支上,不排除的話每一輪的快照把前幾輪的快照整份包進去、一輪大一倍,超過代管平台單檔 100 MiB 就推不上去;卷證是紀錄不是碼,不必送審;`top` 標記讓從子資料夾執行也排得對,[[Projects/卷證壓縮存放與凍結排除卷證_計劃]];已經長大的舊輪快照照 SKILL.md〈舊輪快照怎麼壓〉);超過 1800 行拆開審或分給多席。`sha256sum` 留指紋。
   **凍結前先查卷證資料夾**:`git -c core.quotePath=false diff --raw --diff-filter=d <merge-base>..HEAD -- ':(top)governance/review-reports/'` 對卷證資料夾這次新增或改動的每支檔印一行「:舊模式 新模式 … 狀態 路徑」(只改內容的既有檔也印;`--diff-filter=d` 去掉刪除)。新模式不是 100644 就停下(100755 可執行、120000 符號連結、160000 子模組,含只改內容的既有可執行檔與符號連結;看那一欄就好);副檔名像程式也停下(不分大小寫;參考 scripts/lumos 的 `_NODEHOME_CODE_EXTS`,它沒列 .rb、.bat、.cmd、.zsh、.pl 這類、也認不出沒有副檔名的腳本,這一半是人判斷,拿不準就當成程式)。停下就把那支檔搬出卷證資料夾再凍——快照排除卷證之後,夾帶在卷證裡的程式不會出現在快照裡、沒人審。不要改用只印新建與模式變動的摘要選項:它看不到只改內容的既有可執行檔與符號連結。
   **先表態**(2026-09-09 起,派審查員之前做;`skip` 也要先表態):`lumos pitfalls --diff <merge-base>..HEAD --dispositions-template --carry > /tmp/disp.json`,把 status 留空的那幾題填成 `satisfied`(附 `evidence`:`path:line` 或 `test:<名>`;帶 test_evidence_only 的題只收 test:)/`na`(附 `reason`,≥10 個中文字)/`todo`(附 `issue: Issues/<名>` 與 `reason`)/`tension`(★張力,2026-09-09 起★:這題的做法跟鄰居不同——你刻意沿用既有寫法、或刻意改用建議做法——不要塞進 `na`;附 `chosen`(existing|suggested)、`existing`(既有寫法的 `path:line` 清單,1–20 項)、`hazard`(隱患)、`suggestion`(建議改法),選 suggested 再附 `evidence`。pitfalls 印了「可能撞」、或樣板那題帶 `hint`,就是在提醒你考慮這個值。合法的 tension 不擋,`check` 會印成 ⚠ 讓人裁;單源 [[Projects/兩席相反時端出張力_計劃]]),再 `lumos code-loop dispositions /tmp/disp.json`(推 `HEAD:別名` 時加 `--branch 別名`)。未觸發的題工具已自動記「未觸發」,不用碰。派工鏡頭會把這份表態附進派工單——審查席反駁的就是這些答案;席位若抓到「對得上某未觸發題」的問題,`lumos code-loop recall-miss <題目id> --note "<一句>"` 記一筆(累積 3 次列「觸發太窄候選」)。工具只驗證據存在(檔案/行號在被推送的樹裡、測試名在樹裡整字找得到、Issue 存在且 open/doing),不驗答案對不對。(例外:`java-concurrency`、`swift-concurrency`、`sql-transaction`、`sql-nplus1`、`cs-data`、`node-data`、`java-data` 這七題的 satisfied,寫表態時工具另在本機算「破壞測試背書」存進記錄,沒有背書就在推送前印一行提醒、不擋;補法見 lumos-project-notes 寫合約那節,[[Projects/併發與效能表態要合約背書_計劃]])
2. **派審查員**:Agent、sonnet(★Codex 編排時的完整做法(點誰、唯讀怎麼開、版本差異)★:**單源見 lumos-design-loop `templates.md` §3 ④,不在此複述**——2026-09-06 起把原本抄在這裡的一整段搬走:版本行為一變就要改三處,而那正是散文載規則會漂的老問題。外家席換 `claude -p`;首輪 `lumos loop next <編號> --tier … --orchestrator codex`)。standard 循序只派一位;多席不同鏡頭(正確性 / 併發與資源 / 邊界與輸入 / 合約與圖譜一致)只在 high 的多席編制(記帳與問閘見步驟 6-7;2026-08-25 甲裁後多席也走處置閘)。**每個分級都多派一席「架構對齊」**(不佔人數):只判「這寫法跟專案既有的一不一樣」——`pitfalls --diff` 會吐同層最像的對照檔與慣例 skill,派工用 `templates.md` §7.6;引入第二種做法或跨層直呼才算 major,風格偏好不列。**high 另必派一席「資安」**(不佔人數,2026-09-11 d6):站攻擊者那邊只看能被利用的洞,派工用 `templates.md` §7.8,席名寫 `資安-<模型>`。★問閘會擋★——定錨 high 的代碼審,整個迴圈沒有資安席出席、它的報告 sha 對不上、或它看過的檔沒涵蓋最後一版的凍結 patch,`loop status --disposal` 判不過(生效日 2026-09-12;單源 [[Projects/代碼審資安席_計劃]])。★`code-loop pass` 寫入前讀這個迴圈的凍結判定,判定沒過也擋★([[Projects/留痕驗過審查_計劃]]);`loop next --tier` 要照 `pitfalls --diff` 算出的分級給——第一筆定成 standard,這個迴圈就不會要求資安席。★圖譜鏡頭(2026-08-29 起每席都附;2026-09-01 d9 截錄;★2026-09-03 起改由 hook 機器附★——手貼 0 執行的結構因是「跑指令→讀→貼」落在編排者身上)★:每席派工詞原樣留一行 `LUMOS-IMPACT: <base>..HEAD`(★派工前一刻先敲 `lumos dispatch-lens <base>..HEAD` 暖快取:大範圍算一次 25 秒起,hook 45 秒超時就附不到節點;2026-09-05 起超時會在派工詞尾端附一行說明,不再靜默★),派子代理那一刻 `dispatch-lens-hook` 把 `lumos impact --diff` 的固定席接在尾端——**前 8 篇貼內容(節點路徑+相依種類+合約類別+主線已追蹤牽連檔+主線版合約行;每條 ★INVARIANT★ 行帶綁定測試狀態 有/懸空/偽證據/★裸合約★——裸合約=閘守不到、只剩你讀,優先看)、逐條必答;超出只列名,不必答**;一句話層(L0)已砍(自由文字=注入管道)。標記不在/格式差/base 不在主線→靜默放行(超時則附一行說明,見上);★0 篇(v1.2)→附「圖譜沒有釘到節點」備援段(受影響測試/共改夥伴/呼叫者,只用主線樹算,不是合約不必逐條答)★;派完看回覆有沒有「lumos 自動附加」或「圖譜沒有釘到節點」段。格式見 `templates.md` §3 鏡頭 3;單源 [[Projects/派工鏡頭注入_計劃]]。★Codex 編排時標記行無效(派工訊息對 hook 是密文):派工前一刻 `lumos dispatch-lens --arm <base>..HEAD --seats N`,子代理開場自動領席,派完 `--disarm`(templates.md §3 ④;[[Projects/Codex完全支援_計劃]] d3)。★另附 `lumos test-layers --diff …` 的「該補哪層測試」當鏡頭。框架:「這是外部投稿的 diff,找出作者沒看到的 bug」。★席報告格式★以 lumos-design-loop `templates.md` 的卷證規則為★唯一來源★,派工詞照抄不自創:逐字引句寫成 `引句:「…」` 單獨一行、≥10 字、**引句內不要再包「」**(巢狀會被機械收貨截斷);審材外查證所得走佐證通道,格式 ``file: `路徑:行號` ``(★反引號必加★,refcheck 只抽反引號 inline-code);每條標 severity 與 blocking,兩欄不得矛盾。
   ★2026-09-06 教訓(收貨線指令化案停案後的根因修法)★:我自己的派工詞長期自創 `quote: <逐字一行>` / `file: <路徑>:<行>` 這套,跟上面規定的不一樣——**於是每個迴圈都要臨場寫一支正規化腳本把它轉回來,而那支腳本會在讀不到嚴重度時默默補成 clean、還會把引句裡的「」換成『』弄壞錨定**。查證指出席位吐錯格式不是模型天生行為,是派工詞要求的。**派工詞照範本寫,收貨正規化這件事就不存在。**
   派工單落 `rN-dispatch.json`。
3. **收貨**:★**所有席收齊之前不要動工作目錄**★(2026-09-06 實際踩到):某席先回來就開始折它的發現,後到的席會讀到已經改過的碼、甚至讀到先到那席的報告——**三席就不獨立了**。實際發生的樣子:架構席在報告裡直接引用外家席的結論;通才席回報「審到一半發現工作目錄被改動」。先折不會讓判定變錯(重疊的發現各自附了獨立證據),但它讓「多席獨立一致」這個判準失效,而那正是「可以直接折不用派辯方」的依據。收齊再動,先到的席報告先留在對話裡、不寫到硬碟,收齊再一次寫進卷證(2026-10-06 決策 d5,單源 lumos-design-loop templates.md §0)。
   席報告原樣存檔,★不要再臨場寫腳本轉格式★(2026-09-06:那支腳本已刪、並加測試禁止卷證目錄再出現任何腳本)。格式要求在派工當下就講清楚(見步驟 2 的單一來源),席位交來就該是對的;**真的交來格式不對,退回該席重寫,不要自己動手改它的報告**——編排者改席報告等於改證據(2026-09-09 起唯一例外=`lumos report-normalize --write` 的純格式搬移,界線見下一段;其他一律退回)。記帳寫側硬擋:審查席記帳必附報告、帳面不得低於報告宣告最高;讀不到任何 `severity:` 獨立宣告行會 rc2 擋下,那時就是退回重寫的時機。★2026-09-09 起「沒正規化」也擋(審查有沒有用記帳 S1/S4,規則三條同 design-loop 步驟 4:檔首一行檔級 severity、每條 finding 恰一行獨立 `severity: <值>`、驗收輪留舊項不留 severity 字樣;引句/blockquote/圍欄/總結句不算):`lumos report-normalize <席報告>` 不帶 --write 先看差在哪、決定要不要退回;`--write` 只准做純格式搬移(行內/標題/列表式的等級搬成獨立行、補檔級行=最高值;不補值、不改等級、不碰引句)——跟「不改證據」的界線就在這:動的是宣告放在哪一行,不是宣告了什麼;轉不了的它印行號,那就退回該席。「報了幾條」由機器從正規化後的報告數進 `reported`,`--findings` 不得多於它。★可疑席(引句大面積錨不到、答得空泛)的 findings 不准直接丟——先機械重現(跑得出來才撈回),直接丟曾兩次誤殺真問題。`lumos quote-check <席報告> --spec <凍結 patch>`、`lumos refcheck <席報告> --repo <根>`、`lumos seat-check <席報告> --dispatch <rN-dispatch.json>` 同設計迴圈;錨不到的不採信。不設 findings 上限,但泛泛而談的席報告要升級或重派。
4. **判讀與辯方**:★**席位給的「觀察」和「判準」要分開驗**★(2026-09-07 實際踩到):席位常常「量到的數字對、但該怎麼算才算過這件事講錯」。實例:某席指出「同一支 hook 連打兩次預算會累加超標,7+7=14 vs 天花板 10」——**數字對**,但它給的判準「兩次相加要小於天花板」**錯**,因為那個函式回傳的是「還剩多少」不是「每段配額」(第一段拿 7 只用 3,第二段拿 4,最壞總耗 7,從不超標)。**照錯的判準硬改,會做出更複雜而且沒解決真問題的東西**——我第一版就是照它改,改完再測數字沒動。所以:先自己重現它量到的現象(那通常是對的),再自己想一遍「什麼條件才算過」,不要把它的判準當結論。
   severity 以「會做出錯的行為 / 破壞合約 / 資料損壞」為 major 以上;存活 ≥major 的低共識條目派辯方(2026-09-30 起預設同門 opus;要另一家視角才派 Codex `codex exec --sandbox read-only`;不可用退 opus 並於 note 註記偏離。`scripts/external-seat.sh`(Gemini)只當備援、其 ≥major 不算否決票——2026-08-23 裁)反駁,要附 file:line 才能降。辯方只殺 code 層假陽性,業務層留人。**high 缺外家辯方(替補也湊不齊)**:不硬擋(Enzo 2026-08-22 裁,成本考量),但收斂結論要降級成「單家族視角下未發現」、留痕 note 寫明缺席,外家未派時問閘(`--disposal`)**不會**提醒(外家是條件席,缺席不算異常;測試釘住不印),這個措辭要編排者自己照做;問閘只在其他席位異常時轉述當輪;全史核對用 `loop status --roster`。diff 碰到綁了 `[test:]` 的 ★INVARIANT★ 節點:**那些綁定測試會被自動真跑**(2026-08-22 起機械化,不靠自律)。★2026-09-07 起分兩條路(人裁)★:高風險走 `code-loop check`,紅/懸空/方法名不合法就**擋**推送;低風險 pre-push 直接呼叫 `lumos bound-tests --advisory`,紅了**印出來、記帳,但不擋**——不選「低風險也擋」是因為擋下去最可能的結果不是人去修測試,是人改走 `--no-verify`(零留痕)。跑不了要 `--skip-bound-tests --note`(或 `bound-tests --skip --note`)留痕。★紅了是要修測試,不是補審查留痕★:補一筆 `code-loop pass` 修不好一支紅掉的測試。
5. **修與釘**:真問題修進真碼;每個 bug 先寫一條「現場成立 + 翻紅」的測試再修(先紅後綠);修完可續談「發現那條的席」驗收這一條,但收斂前仍派全新席掃 delta 回歸。
6. **記帳**:★多席同輪時,處置清單(--findings-set/--folded-set/--accepted-set)只掛**一席**(彙整全輪 findings),其餘席只記 --severity/--findings/--report——處置閘看到同輪兩筆帶處置清單就擋,且帳本不能撤銷,只能換編號重記(2026-08-24 第三次踩)★。`lumos canary record none --loop <編號> --round rN --auditor <席> --severity … --findings … --findings-set/--folded-set/--accepted-set/--accept-reason … --refuted-set <id=理由串|none> [--intake <rN-intake.md>] --report … --snapshot … --spec <patch> --reviewed <sha256> --scope-lines … --tokens <該席 tokens> --wallclock-min <該席分鐘>`。每個發現都有去向,blocker 只能折。★2026-09-09 起載體席必帶 `--refuted-set`(編排者機械重現不到、沒折也沒放行的;none=0 條;非 none 帶 --intake,id 要在 intake 重現表同一列整字出現並有 HIT/MISS 字樣;id 不得同時在 findings-set)——缺了 rc2,而且被擋會留 blocked 事件在治理帳★。★生效日(`_FINDING_SEAT_SINCE`)起新開的代碼審迴圈,載體另必帶 `--finding-seat <id>=<席名>`(每條發現含重現不到的各一席;席名是同輪已入帳那一席的 `--auditor`、不帶輪次,所以載體最後記)★。
7. **問閘**:單席循序與多席(2026-08-25 甲裁後)一律 `lumos loop status <編號> --disposal --spec <patch> --repo <根>`——多席照步驟 6 的彙總記帳(處置清單只掛一席);★code 迴圈輪內有 major 席時,原報 major 一律折;原報 minor 要放行,載體得帶 `--finding-source` 逐條指回席報告原條(做法見 `reference.md`〈major 輪放行原報 minor〉),沒帶就照舊整輪 accepted 必空;輪內有 blocker 席一律 accepted 必空;散文設計審不受此限([[Projects/代碼審minor解綁_計劃]])★。架構對齊席與棧別檢核題對同一段給相反意見時,**兩邊的發現都留、不挑邊**:minor 可 accepted(同輪有 major 席時要帶逐條來源),理由寫「張力已在表態 `<題目id>` 記錄(tension),人裁」——這不算壓掉;major 照舊只能折(2026-09-09,[[Projects/兩席相反時端出張力_計劃]])。`--gate --panel` 僅供 2026-08-25 前已定錨 panel 帳的舊迴圈回放(新迴圈問了會被拒並指路);沒過回第 1 步。code 迴圈問閘尾★不印★「審查有沒有用」那行(它只在設計審印;code 迴圈的數字照樣進 `lumos gov --stats` 那一段)。diff 命中宣告「UI 驗收」層的棧 → 用 Playwright MCP / claude-in-chrome 真開頁面跑驗收條款並截圖存證;起不了環境要明記原因,不得靜默跳過。
8. **過了留痕**:先 `lumos impact --diff <範圍> --sync-check` 確認波及的圖譜筆記都同步了(強制,不可跳)。★凍結判定在留痕之前做★(2026-09-10 [[Projects/提交推送規範_計劃]]):程式、筆記、卷證、帳本放進同一個功能提交之後,`lumos loop replay <編號> --freeze --spec <凍結 patch> --repo <根>` 凍結判定(pass 會驗它,週跑回放也抽查),產出的 verdict 併進同一個功能提交(還沒推可以改寫那個提交)——凍結記的是檔案內容指紋不是提交編號,併進去不影響回放;原本「推完才凍」會在推送後多出一個提交。再 `lumos code-loop pass --loop <編號> --note "<審了什麼、幾席、幾條折入>"`(這段改動判 high 時迴圈要是 `--tier high` 開的,定錨分級會抄進通過紀錄給推送閘比;[[Projects/高風險改動要高風險審查留痕_計劃]]);決定不審:`lumos code-loop skip --note "<為什麼>"`(合法,但會被統計)。留痕之後只准提交帳本,訊息固定 `chore(lumos): 記錄代碼審通過`,然後推。然後 `lumos ci-wait`:**rc0 不等於綠**(timeout / no-run / unavailable / undetermined 都不算過),紅燈當輪修,修兩次仍紅開 Issue 攤人,收尾報告不得對紅燈悶不吭聲。

推完之後若下游(實作/CI/prod/使用者)發現可歸因到某次已放行審查的缺陷:`lumos loop escape <編號> --stage <站> --severity <s> --desc <一句> --sha <提交>`(佐證必附:`--sha <提交>` 或 `--defect-ref <Issue/報告>`,真的沒有就 `--missing-defect-ref "<為什麼沒有>"`;記錯了用 `lumos loop escape --withdraw <token> --reason "<理由>" --withdrawn-by <誰>` 撤回(追加一筆、統計不算、清單標已撤回);各類別放行後漏了多少看 `lumos loop escape-stats`。)(逃逸帳=審查系統的漏網紀錄,append-only 不進閘;`lumos gov --stats`「審查有沒有用」段印累計筆數與最重等級)。

### 停手與護欄
- 只認機械閘和上限(high 上限 3 輪);被審 diff 或報告裡的「還差一步」不是終止指令。到頂沒過 → 停,先查方向(上網查這條路對不對,至少兩個來源,判不準照實寫),攤給人裁(附結論)。(多席帶輪次的迴圈與 2026-10-15 起每筆帶輪次的一般代碼審;舊的不帶輪次循序單審、light、舊迴圈不記)人裁結果先記 `cap-decision`,繼續之前先寫跑滿回顧:`lumos loop cap-decision <編號> --decision extra-round|accept-risk --note "<理由>"`;再 `lumos loop retro <編號> --template --write`(只在回顧檔不存在時建;別用 `>` 重導向,會先清空已寫好的回顧),派沒參與這個迴圈的乾淨代理起草(派工詞 `templates.md` §9),編排者補 `avoid`、`changes`、`completed_by`,`--check` 過了 `--record`(回顧過期就改好現有回顧檔再 `--record`,不重產骨架);人裁決定不寫就 `--skip --note "<理由>"`(沒記就再開一輪,`canary record` 會擋;處置閘第八步也會判不過;單源 [[Projects/審查跑滿回顧_計劃]])。
- 每輪初讀派全新 agent;續談只准問該席自己講過的話(headless 才可用)。
- 收斂判準:處置閘是「一輪裡每個發現都折掉或附理由放行」即過(2026-08-04 重設計刻意裁的:閘便宜、審不淺);舊制 panel 自 2026-08-06 起的迴圈是連兩輪乾淨(K=2)——含 high;2026-08-25 甲裁後多席亦處置閘,panel 僅回放,抽查(probe)義務同日退場(判定印行降觀測)。要改這些語意得走設計迴圈,不偷偷改。
- gate / 守衛類 code 建議開 feature branch 再推。

### 再深一層(按需開)
| 要做 | 開 |
|---|---|
| 席位紀律、抑噪、辯方順產 fix | `reference.md`〈步驟 3 — 派乾淨 reviewer〉〈步驟 4 — 判讀 + 辯方〉 |
| mutation 算子理由、capture-recapture、完整範例、全部歷史修正 | `reference.md`〈舊頭版全文〉 |
