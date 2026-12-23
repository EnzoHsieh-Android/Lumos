# lumos-design-loop:歷史檔(不是現行規則)

只供查每條規則的由來、判讀舊迴圈的帳。這裡的指令與門檻有些已經停用,**現行規則以 `SKILL.md`、`reference.md`、`templates.md` 為準**;本檔不隨現行規則更新。改寫時只動了幾個字的舊句沒有逐條收在這裡,要逐字查用 `git show 64c5db1e8:skills/lumos-design-loop/reference.md`(2026-12-23 改寫前的版本)。

## 目錄

- 搬入(2026-12-23):從 `reference.md` 現行章節移出的舊制段落
- 九、歷史與停用(canary 協議)
- 舊頭版全文(2026-08-22 從 SKILL.md 搬入)
- 入口頁舊版全文(去時效前)

---

## 搬入(2026-12-23):從參考檔現行章節移出的舊制段落

原文照搬,標題是搬入時加的;文中的「下文」「見頁頂」指搬走之前的位置。

### 檔頭的 canary 停用公告(兩版)

# lumos-design-loop:參考層

## 目錄

- 一、何時用與進場資格(含 light 檔與升級)
- 二、每一輪的步驟(現行)
- 三、席位紀律與跨家族
- 四、panel 兩種帳與收斂判準
- 五、settle 結清模式
- 六、護欄
- 七、收斂後(合約候選、天花板、golden 凍結)
- 八、規則出處(§H)
- 九、歷史與停用(只供回放舊帳判讀,不是現行規則)
- 十、入口頁舊版全文(去時效前)(2026-09-11 從 SKILL.md 搬入的原文,只供查每條規則的由來與事故)

---

> ⛔ **canary 協議已於 2026-08-14 停用**(Enzo 裁;單源=Systems/canary-audit d5 與 SKILL.md 頁頂告示)。本檔所有 canary 段(§A 生成硬化、§C 帶餌條款、caught/missed 判定)**僅供回放歷史帳判讀,不再是動作指令**;每輪記帳改 `canary record none`。

> ## ⛔ canary 協議已停用(2026-08-14,Enzo 裁;單源=圖譜 Systems/canary-audit d5)
>
> 植入/判定/抽樣分權/漏抓懲罰**全部停止**。理由:caught/missed 翻譯不出「認真與否」的結論(d4 非平穩性論證),其僅存的煙霧偵測角色(審計員沒讀/管線斷線)已被**引句錨定(quote-check)機械蓋掉**;prior-art 掃描確認業界同題 repo 對 loop 信任全押機械可重算閘、無人做注意力探針層。
> **停用後的輪記帳**:`lumos canary record none --loop <id> ...`(kind=`none`=純處置帳載體;severity/findings/disposal 欄照記);panel 輪有效=記帳席 ≥2 且零 missed(工具已支援,歷史 caught/missed 帳原樣可回放)。`loop next` 若印植入指引(canary_type/record_cmd 的 caught|missed 樣板)**照跳過**——工具封存未拆。
> 下文與 reference/templates 殘留的 canary 字樣=歷史帳判讀用,不再是動作指令。

(以上兩則為同一則停用公告的兩版並存,後者為 2026-08-22 從 SKILL.md 搬入版,細節較完整予以保留。)

→ §A(canary 生成硬化三條)已整段搬至〈九、歷史與停用〉,現行流程不再植入 canary,見該節。

> `SKILL.md` 是操作層(每輪都要走的步驟與判準)。這裡放**按需查閱**的深規、理據與出處。
> `SKILL.md` 裡的指標會告訴你什麼時候該翻到這裡的哪一段——**撞到就讀，別憑摘要硬幹**。

### 進實作前的硬閘:K 輪連續乾淨的舊問法

  ```
  lumos loop status <id> --need 2 --gate --spec <計劃節點.md> --repo <repo根>
  ```
  回 exit 0(GATE PASS＝K-streak ∧ G1 引用座標 ∧ G2 發現枯竭)前**不得進實作**。lumos 擋不住「不跑就實作」——靠你記得調用 ＋ 誠實。
  > ⛔ 上面這條 `--need 2 --gate` 是 2026-08-04 前的 K-streak 舊閘;design-loop 新迴圈一律走處置閘 `lumos loop status <id> --disposal --spec … --repo …`(見〈二、每一輪的步驟〉)。舊指令只供回放舊帳。

### light 閘的舊謂詞說明

**K=1 機械謂詞**:單席 caught ∧ 存活 max≤minor ∧ 欄位互證 ∧ hash 雙欄鏈驗訖(light **強制 fail-closed**)→ rc0 收斂,**不再攤牌人裁**。
   FAIL 分因:`retryable`(missed,cap=2 內重試一輪)／`ratchet`(任一 caught 輪 ≥major——**永久**)。

### 一輪大小上限的實驗經過

> **為什麼**：審查員的任務是「在 N 行裡找出那個植入的錯」，而**脈絡越長注意力越差**是已發表的實測（有效脈絡約標稱值 60–70%，**退化在 32K token 就量得到**，報告退化幅度 13.9%–85%）。
>
> ★這條門檻純粹借自外部文獻——本專案自己的資料★不支持★它，別拿來當佐證★（2026-08-02 更正）。原本這裡寫的是「本專案資料落在線的兩邊」（`code-slim-python` r1/r2 大 payload 零 findings vs r3–r6 小 payload 有 findings），★那個宣稱已撤★：查證後兩組**審的根本不是同一份碼**（前者 bash→Python 移植，後者後來才寫的 manifest 步驟），拿來比不構成證據。★這條規則的理由★**只掛在上面那份已發表的實測**（有效脈絡 60–70%、32K 起退化）。★本專案跑過**三次**對照實驗，**都沒能重現規模效應**★——實驗一（同材料拆三段 vs 各看完整）主要指標 B(4) < C(5)，見 [[Projects/審查規模對照實驗]]；實驗二用 **Landmark 上線後才發現的真缺陷**當針、**同一根針不同大小草堆**、實驗 repo 只有一個 commit（沒有未來可翻），結果 **S 組 3/3、L 組 3/3，命中率完全沒有隨規模下降**，見 [[Projects/審查規模對照實驗二_Landmark真缺陷]]。**所以不要拿本專案的資料當支持證據。** ★實驗三（2026-08-02，難針＋強制逐檔裁決，S 4.3K vs L 41K token）同樣不支持★：六席**全滅**（0/6 偵測到），而主要指標「偽陰性斷言」**方向與預測相反**（S 3/3、L 1/3），且該指標被發現與「每項作答長度」糾纏（S 審 4 檔、L 審 40 檔，逐檔裁決每列自然變短）。★三次的難度都沒校準好★：實驗二天花板（7/7）、實驗三地板（0/6）——**再測之前要先有能力把針調到 30–70% 命中率的區間，否則是燒錢**。★裁定：停止在這條線上投資，收斂閘不動★，見 [[Projects/規模影響判斷力假說]]。保留這條上限是因為外部證據仍在、且多切一輪的代價遠小於漏一個 blocker。
>
> 門檻 1800 是**借用已發表的 32K 起點取略保守整數，不是本專案量出來的**。★兩次實驗反而浮出另一個假說★：量大影響的可能不是「有沒有看到」而是**判斷的自信度**——大 payload 的席位會**有把握地宣稱有缺陷的地方沒問題**（3/3 大 payload 席位講反、1/1 小 payload 席位找到，見 [[Projects/規模影響判斷力假說]]）。★該假說 n=4、觀察性、編碼者＝提出者，maker≠checker 未閉合，**不得據以動 gate**★；要動得先有一個為它設計的對照實驗，而且需要「會被漏掉的難針」（實驗二 7/7 全中＝天花板效應，測不出差別）。
>

### 步驟 2:植 canary(停用)

2. ~~植 canary~~ **⛔ 已停用(2026-08-14,見頁頂告示)**——本步驟不執行,直接進 2.5。舊型別清單/生成硬化(reference §A)僅供回放歷史帳時判讀。

### 步驟 4 ①:canary 判定(停用)

- ① ~~canary 判定~~ **⛔ 已停用(見頁頂)**——「審計員有沒有真的讀」改由收貨三道的 quote-check 引句錨定機械把關。

### 步驟 4.5:canary 判定抽樣分權(停用)

4.5. ~~canary 判定抽樣分權~~ **⛔ 已停用**(隨協議停用一併停;`canary second` 指令封存)。

### 步驟 6:漏抓懲罰(停用)

6. ~~漏抓懲罰~~ **⛔ 已停用**(無植入即無漏抓;歷史帳的 missed 輪回放時仍照舊制判讀)。

### 步驟 8:K 輪連續乾淨的舊問法

> ⛔ 下面的 `--need 2 --gate` 是舊制(K-streak),新迴圈改問 `lumos loop status <id> --disposal --spec <計劃節點.md> --repo <repo根>`;本步驟舊指令僅供舊 loop 回放。
   ```
   lumos loop status <id> --need 2 --gate --spec <計劃節點.md> --repo <repo根>
   ```
   K=2(★此為**循序**模式的數字;平行 panel 模式=僅 2026-08-25 前定錨的舊迴圈回放[甲裁,多席亦處置閘]:2026-08-06 起舊 loop 為 K=2＋抽查判定[判定 2026-08-25 起降觀測,probe 義務退場],更早沿 K=1——★別靠記憶,gate 訊息為準★);證據閘 ＝ K-streak ∧ G1 引用座標 refcheck ∧ G2 發現枯竭。**exit 0(GATE PASS)出 loop**;exit 1 → 回 step 1(逐錨明細會指出斷在哪)。

### C · 外家席帶 canary 的舊條款

> (以下兩段的「帶 canary」「canary record 的 note」屬 2026-08-14 已停用的植入協議;本節現行部分只剩「沒有外家時,收斂結論要降級成『單家族視角下未發現』」這一句。)
**有可用的外家 → 該席也要帶 canary。** 舊版「不帶 canary、只作否決」已作廢：否決席過去沒有注意力檢查，等於「它講得有沒有道理」全由編排者自己讀了算——**maker 自判**，正是本機制要消滅的東西。

2026-07-30 實例：外家席交出打掉整份 spec 前提的最重發現，但帳上沒有任何機械證據證明它醒著。

其 findings 是否佔 W／計入重疊帳，**維持現狀不動**（見下）。

**沒有可用的外家 → loop 照跑，不擋。** 但必須在 `canary record` 的 note 留「單家族」，且收斂結論的措辭降級為「單家族視角下未發現」。

★沒有跨家族不是「不准收斂」，而是「收斂的宣稱要更小」★——本 skill 是要發給別人用的，硬性要求第二家廠商 CLI 等於給零依賴工具鏈加一個外部依賴、讓沒有的人開箱即壞。**誠實地少講一點 > 擋住別人不給用。**

**為什麼不直接升主力席。** 2026-07-30 日報建議「跨家族席從否決席升為主力席」，本次**刻意只採一半**：升主力席會動到佔 W、capture-recapture 帳與 fail-closed 分級（code-loop 已走過該路，但其 fail-closed 是為本 repo 寫的，套到消費端＝跑不了），與可攜性直接衝突。另立題目再審。

### 四、panel 兩種帳與收斂判準(整章)

## 四、panel 兩種帳與收斂判準
> ⚠ 本章是 2026-08-04 前的 K-streak / capture-recapture 舊制。design-loop 新迴圈已由處置閘(〈二〉)取代;本章保留給 code-loop 舊帳與歷史迴圈回放判讀。

## 平行 panel 模式(≤3 輪壓縮)

6 輪同族循序 ＝ 相關信號(「9 judge 2 票」)且 framing 對抗 G2 收斂逼跑滿 cap。壓縮 ＝ **買獨立廣度,不買相關深度**。

- **★編制數字單源=`lumos loop next` 吐的 roster 欄(`_TIER_ROSTER`,2026-08-18 派工編制資料化)★**——本節散文為解說,漂移以 roster 為準;收斂時可跑 `loop status <id> --roster --repo <root>(全史回放;問閘 --disposal 偵測到席位異常會自動轉述當輪。settle 結清模式的席位對帳需手動 --roster——其記錄結構無輪次欄,自動對帳做不到,詳 Issues/settle路徑席位對帳無輪次可對)` 對帳應派 vs 實派(advisory)。
- **一輪 ＝ 平行派 W 個多樣審計員**(W 由 tier 的 `difficulty.params.panel_width`:standard=3／high=5),**不同鏡頭**(正確性／邊界／整合)。(~~不同 canary 型別~~已隨協議停用。)**席名慣例(2026-08-14)**:record 的 `--auditor` 建議 `<鏡頭>-<模型>`(如 `correctness-sonnet`)——供 canary-stats 重疊分布跨輪席位分析;純慣例無機械檢查。
  - **r1 其中一席改無鏡頭通才席**:窄鏡頭的隧道視野漏掉的洞被通才一發抓走——首輪買廣度;r2+ delta 輪恢復鏡頭分工買深度。
  - **跨家族席**(Codex CLI／qwen)——**規則見 `reference.md` §C**(沒有外家怎麼辦、為何不升主力席;帶 canary 條款已隨協議停用)。
  - ~~每審計員各自 canary~~ **⛔ 植入已停用(見頁頂)**——席獨立性靠派工紀律(乾淨脈絡、禁互辯)與 quote-check 收貨把關。
- **判定(編排者一次做)**:① 逐席過收貨三道(quote-check 錨定/refcheck/seat-check) ② 去重(嚴格合一同段同性質) ③ 對存活 ≥major 派辯方 ④ 算 capture-recapture:各 distinct 缺陷被幾人找到 → `capture_counts`。
  → **reviewer 該怎麼擺(禁互辯／meta-judge／≥3 run／家族否決保護)見 `reference.md` §B。**
- **記錄**:一輪 W 筆共享 round-id、kind 一律 `none`:
  ```
  lumos canary record none --loop <id> --round <rid> --severity <s> --capture-counts "2,2,1"
  ```
  (counts 記在該輪一筆即可;輪有效=記帳席 ≥2。)
- **問收斂**:`lumos loop status <id> --gate --panel --spec <計劃節點.md> --min-seats <W> --repo <root>`
  → **兩種帳、delta-scoped 下一輪、混用守衛,全部見 `reference.md` §D**(旗標漏帶會靜默放寬,務必先讀)。

## D · panel 收斂的兩種帳(問收斂前讀)

★路由(2026-08-25 d5,[[Projects/設計審收斂重定義_計劃]]):散文設計審**新迴圈不進本節**——一律處置閘(頭版步驟 8,單輪全處置即收斂)。本節適用=已定錨 panel 記帳型態的舊迴圈與歷史帳回放(code-loop 自 2026-08-08 亦走處置閘)★

2026-07-21 修 skill 漂移、對齊 M2 現碼；見 `[[design-loop提效_計劃]]` M2。

指令：

```
lumos loop status <id> --gate --panel --spec <計劃節點.md> --min-seats <W> --repo <root>
```

★兩個旗標各自兌現一個承諾★：

- 不帶 `--spec` → **G3 hash 不啟用**
- 不帶 `--min-seats` → **caught≥2 即可過**（standard/high 的 3／5 席承諾就沒兌現）

cluster 帳模式同樣生效，不得繞。

### D0 · 先決定用哪一種帳（★只有第一輪能決定★）

模式由**第一個有效輪**定錨，之後要換只能開新 loop id。`lumos loop next` 在 N=1 且 panel 模式時會提示你這件事——**看到那條 hint 就是要你現在做決定**。

| 這個 loop 的 findings 會長成什麼樣 | 選 |
|---|---|
| 散成**性質不同**的風險群（例：「規格縮水」＋「邊界 bug」＋「效能回歸」） | **cluster 帳**（D2） |
| 單一主題、findings 同性質 | 預設**無-cluster**（D1） |

**為什麼性質不同就別壓成一個數**：單一 max severity 會讓一軸遮蔽另一軸——「規格縮水 minor」躲在「邊界 bug major」後面，修完 bug 那輪就乾淨了，縮水那條只在 findings 數裡留下一個 +1。cluster 帳逐群追蹤，每群要嘛 `resolved`、要嘛 `accepted-minor:理由`（**理由內嵌必填**），`disputed-major` 存在就不收斂。

★2026-08-02 量測（誠實的反面教材）★：M2 落地至今 **316 筆 canary 記錄裡只有 1 筆帶 `--clusters`**，而那一筆是開發它的 `code-m2cluster` 自己——**34 個用過 panel 的 loop 有 33 個靜默落回無-cluster 舊帳**。機制不是不好，是**沒有任何地方在該選的時候提起它**。`loop next` 的 hint 就是補這個洞。

### D1 · 無-cluster 舊帳＝三條合取

1. **輪有效**：caught≥2 且 0 missed（near-perfect）
2. **存活 max ≤ minor**（只算 caught 席）
3. ~~capture-recapture 殘餘 < 門檻~~ **⛔ 2026-08-14 降 advisory 不進合取**(鑑別力≈0:67% vs 對照 79%,p≈0.25;見 Projects/收斂閘殘餘估計降級_計劃)——觀測行照印,無 counts 印缺席提示不 fail

### D2 · cluster 帳＝兩條合取

首個有效輪帶 `--clusters` 定錨後啟用(★`--clusters` 彙總=**一輪僅一筆**帶,其餘席不帶——五席全帶會觸發「一輪只能有一筆」硬擋且帳不可撤,2026-08-25 prose-convergence r1 實撞★)：

1. **輪有效**
2. **fold 後無 disputed-major**

capture-recapture 與新生 cluster **降為 advisory**。理由：非定態目標下，封閉族群前提偏弱，不當硬閘。

### D3 · 收斂與不收斂

一個乾淨 panel 輪即收斂（K=1）。

存活 ≥major → fix → **下一輪嚴格 delta-scoped**（2026-07-16；Codex「若只能改一件」）：

- 審計員**物理上只餵**「折入 diff ＋ 被改 claim 的上下游合約段 ＋ 前輪爭議清單」
- ★不給整份 spec★——給整份＋叮嚀「重點審 delta」**無效**：審計員照樣全文翻，且折入的新文字持續污染輪間可比性（非定態目標病）
- 另留 **1 席便宜全局哨兵**掃全文防 delta 外漏（弱檢查器，advisory）
- cap＝3

### D4 · 混用守衛

panel 記錄（帶 round）與 legacy 記錄**不可混用**：`--panel` 要求全帶 round，否則 rc2。防 None phantom 輪偽過。

### D5 · 為什麼這樣算(理據)

散文收斂沒有干擾信號可用，但 **framing 汙染 count、不汙染結構**：capture-recapture 讀重疊、ODC 讀 class、AC 讀 coverage——三者繞開被汙染的 count，framing 不動它們。詳見 `[[loop三輪壓縮_計劃]]`。


---

### E2 的抽樣分權註

（`SKILL.md` 步驟 4.5 的抽樣分權壓的正是這個單點，但它是 telemetry、不進 gate，所以壓的是「唯一判定者」而非證明判定為真。）

### 天花板第 1 條的舊輪數口徑

1. **完整性**:收斂只證「醒著的審計員沒找到 blocker/major」——★循序連 2 輪;panel=僅舊迴圈回放(2026-08-25 甲裁):其 2026-08-06 起帳為連 2 輪+抽查判定[今降觀測],更早僅末輪 K=1★,**不證沒有更深的問題**。完整性靠多輪 ＋ 多視角,不靠把門檻調嚴。

### 實質收斂提前攤牌(舊制 panel 適用)

- **實質收斂 early-exit**(舊制 panel 迴圈適用):連 K 輪乾淨(舊寫 caught,canary 停用後改口徑)且無 blocker/major、**且新 findings 全為文件精度級 minor** 時,編排者可**提前向人攤牌請裁「實質收斂」**,不必跑滿 cap——「你一定找得到」framing 保證每輪必交 minor,G2 數字枯竭天生壓不到底,這是誠實出口(人裁、留痕記入 loop note)。
  ⚠ **僅限手動 loop**;自主 loop 無人可攤牌,其對應機制 ＝ unconverged requeue 留人。

### 派工範本 §7 的舊 panel 記帳與判準(整節舊文)

#### 7. 平行 panel 派工(2026-07-09,≤3 輪壓縮;設計 loop三輪壓縮_計劃)

取代 6 輪同族循序。一輪 = **同一則訊息內平行派 W 個審計員**(§1 模板,但差異化):

- **W 由 tier 定**：`difficulty.params(tier)['panel_width']`（standard=3 / high=5）。
- **多樣化軸**(「9 judge 2 票」:要獨立票不要數量):
  1. **鏡頭各異**(席名=<鏡頭>-<模型>):正確性/邏輯、邊界可執行、整合知識同步、(W>3)資源併發(工具鏈本 repo 的代碼審改資源,見 §7.7;設計審照舊)、回滾。★每席另加「立場+預設姿態」與輸出格式硬性,見 §7.7(2026-08-29 A+C)★
     (代碼審多席時五問與角色卡那行只留給正確性席:現行規則,見 `templates.md` §7。)
  2. (跨家族是條件席、預設不派:現行規則,見 `templates.md` §7。)
- **判讀(編排者一次跨 W 份做)**:①逐席過收貨三道(quote-check/refcheck/seat-check) ②去重(嚴格合一「同段落同性質」,不偏多留)③對存活 ≥major 派 §2 辯方 ④數 capture_counts(各 distinct 缺陷被幾人找到)。
- **記錄**(一輪 W 筆共享 round-id;M1包 code-loop r2 折入——模板即權威,雙 hash/tier 必入模板;kind 一律 `none`,2026-08-14 d5):
  `lumos canary record none --loop <id> --round <rid> --auditor <鏡頭>-<模型> --severity <s> --findings <M> --spec <計劃節點.md> --reviewed <派工時 sha256> --tier <standard|high> [--capture-counts "2,2,1"]`(counts 記該輪一筆即可)。
- **問收斂**:`lumos loop status <id> --gate --panel --spec <計劃節點.md> --min-seats <W> --repo <root>`(M1包:缺 --spec 則 G3 hash 不啟用、缺 --min-seats 則兩席即可過——W 席承諾靠這兩旗標機械兌現) → 無-cluster 帳=兩條合取(輪有效[記帳席≥2,none 制] ∧ 存活max≤minor[caught+none])＋min-seats∧G3;capture-recapture 殘餘=advisory 觀測不進合取(2026-08-14 降級);cluster 帳(M2)=兩條合取(輪有效 ∧ fold後無disputed-major)＋min-seats∧G3,capture 降 advisory。一乾淨輪即收斂;存活≥major→fix→下一輪只重審 delta,cap=3。
- **混用守衛**:`--panel` 要求本 loop 記錄全帶 round(partial-mix/legacy→rc2,防 None phantom 輪)。

---

## 九、歷史與停用(只供回放舊帳判讀,不是現行規則)

### canary 協議(2026-08-14 停用)

## A · canary 生成硬化(植 canary 前讀)

三條，2026-07-10 立；borrow FLAWS(arXiv 2511.21843)／IBIR(ACM TOSEM 2022)。設計見 `[[canary生成硬化_計劃]]`。

**A1 · 載重錨定。** 植入位置不隨機挑段——先掃 spec 抽 3-5 條**載重最高的可證偽 claim**（演算法定義／門檻數字／整合接點），canary 植在其中一條的失效變體上。canary 測「有沒有讀懂核心」，不是「有沒有掃過周邊」。

**A2 · 難度探針。** 植完、派審計員前，派一個 **haiku 探針**：只給被植段落 ±20 行，prompt「這段有沒有內部不一致／未定義引用？」

- haiku 一眼抓到 → **太明顯**，重植更藏的變體再探（上限 2 次）
- 沒抓到 → 難度合格

探針結果記入該輪 canary note（`probe:pass` 或 `probe:recraft×N`）。

理由：FLAWS 實測**生成者自己抓得到的錯有 61-93% 被過濾掉**——不濾，caught 會灌水（與 mutation score 冗餘教訓同源）。

**A3 · 事故反轉（機會性）。** 型別輪替前先查事故語料：`lumos search --path Issues`，加上 `pitfall_when` 命中 spec 主題域。

- 有匹配 → 把該事故的**修法反轉**成 canary（標 `type=incident-inv`），取代該 slot 的通用型別
- 無匹配 → 照舊輪替

理由：事故驅動的植錯比盲 mutation 寫實且有區分力（IBIR 實證）。


# 舊頭版全文(2026-08-22 從 SKILL.md 搬入;含全部歷史註記、停用告示、實驗考古——頭版只留一頁手冊)
> 下面殘留的「深規在 reference.md 哪裡」導覽表是舊 SKILL.md 的指路表,內容已內化進本檔開頭目錄,存檔用,不必依它跳轉。

# lumos-design-loop:設計審計 loop(進實作前的硬閘)

> ### ⤵ 深規在同目錄 `reference.md`——撞到就 Read,別憑摘要硬幹
>
> | 你正要做 | Read `reference.md` 的 |
> |---|---|
> | ~~植 canary~~(§A=歷史帳判讀用;協議已停用見頁頂) | **§A** |
> | 派 panel 前確認 reviewer 該怎麼擺(禁互辯／meta-judge／≥3 run／家族否決保護) | **§B** |
> | 跨家族席怎麼算、沒有外家怎麼辦 | **§C** |
> | **開新 panel loop 的第一輪**——選哪一種帳(只有現在能選) | **§D0** |
> | 問 panel 收斂(兩種帳、delta-scoped、混用守衛) | **§D** |
> | 向人講天花板、被問「收斂到底證明了什麼」 | **§E** |
> | light 檔的代價 | **§F** |
> | 收斂後凍結 golden 的做法與理由 | **§G** |
> | 想追某條規則哪來的(日期／出處／論文) | **§H**(操作層刻意不帶考古) |

# 入口頁舊版全文(去時效前)

> 2026-09-11 從 SKILL.md 原樣搬入([[Projects/skills提示工程優化_計劃]] S2):入口頁改寫時拿掉了日期、事故經過與裁定出處,原文保存在這裡。**只供查每條規則的由來與踩過的事故,不是現行規則——現行規則以 SKILL.md 為準。**標題降了一級,其餘逐字未動。

## 設計審查迴圈——一頁手冊

白話:一份設計寫完、動手實作之前,讓幾個不知道脈絡的審查員輪流挑毛病。每輪派人、收報告、機械驗報告、把真問題折回設計、記帳、問閘過了沒。**散文 spec 的收斂判準=處置閘:一輪裡每個發現都折掉或附理由接受,這輪就算收斂**(Enzo 2026-08-25 裁:K=2「連續兩輪乾淨」是舊 panel 制帳、僅已定錨 panel 帳的舊迴圈在用,對散文審計不適用;code-loop 現制也走處置閘);跑滿上限沒過就攤給人裁。**你(主對話)負責派人和判讀,lumos 只出記帳與判閘的指令,不會自己派 agent。**

指令速查:`lumos-project-notes` 的 `commands/05-設計審查迴圈.md`。派工的完整 prompt 在同目錄 `templates.md`(派工以它為準)。

### 什麼時候用、什麼時候跳
- **用**:spec / 設計 / 計劃筆記寫完、要進實作前。被審的唯一真檔 = 圖譜計劃筆記 `Projects/<主題>_計劃.md`;loop 編號 = 檔名去 `_計劃` 轉 kebab。
- **跳**:改錯字、一行、純機械(改名、補欄位)——可跳,但在 commit 或計劃筆記寫一句為什麼跳。
- **light(單人、最多兩輪)**:小而不瑣碎的 spec 才准(先驗暫用值:預估實作改動 ≲50 行且孤立);碰金流 / 對外寄送 / 正式環境不可逆 / 守衛面、動到 ★INVARIANT★、演算法密集、改動偏大——任一命中就走完整迴圈。忘了判就走完整(寧多不少)。這道判斷目前靠你自己誠實,沒有機械擋。**light 輪只要冒出存活 ≥major → 算 light 誤判,立刻升級**:開新編號(原編號加 `-std`)走完整迴圈,乾淨輪不洗回來。
- 進場前一行 `lumos loop next <編號> --tier standard|high|light --orchestrator claude|codex --spec <計劃.md>`,第一次一定帶 `--tier` 與 `--orchestrator`(誰在編排;外家席=不是編排者那一家,d4),之後它會吐「第幾輪、幾個人、派誰、記帳範本」。首輪還會印「主題既有節點」(圖譜入口栓:近名或已翻案的先讀它的 decisions 再開案,重複開案的成本在後頭)。

### 一輪怎麼跑(照這個順序)
1. **準備材料**:`wc -l <計劃筆記>` 超過 1800 行就拆開審(外部研究:材料太多審查員看不完;本專案自己量不到這效應,但照做)。被審材料不另外複製工作副本、也不對計劃真檔算指紋:第 2 步直接排乾真檔,排乾完才在第 3 步凍結快照(先複製的副本會比第 2 步修過的真檔舊,席位引句在快照上錨不到)。
2. **先機械排乾**(每輪):`lumos refcheck <計劃筆記.md> --repo <根> --json`——引的檔案/行號不存在直接修真檔;`lumos prose-lint <計劃.md>`——中文模糊措辭掃描(只提醒不擋,rc 恆 0);掃出的類別歸編排者排乾,派工詞明寫「此掃描可及類別,席位不得報」;`lumos pitfalls <計劃.md> --check`——沒有「實務隱患」節先補;它反問的每個風險類都要逐類答進去,判「不碰」也要寫「已排除:理由」,不准靜默略過(排除理由也是審查對象)。**首輪再多一步**:派一個便宜 agent 拿固定清單掃①未定義的詞②壞引用③範圍自相矛盾④**機械宣稱驗語意**(spec 每句「某函式/機制會做 X」,開檔讀該段碼驗語意,**不只驗存在**——存在性抓到壞行號、語意誤宣稱要靠這條)。分流:①②③與存在類命中=直接修真檔不算 findings;**語意類命中=修真檔+逐條(含修改前→後對照)寫進 rN-intake.md 留痕;動到「核心裁定」節的=升級為正式 finding 交席位審,前掃不得自行改裁定**。★跑完把 `preflight-4: ran` 頂格寫進 rN-intake.md(宣告行,2026-08-30 intake守衛 d1;處置閘與 doctor [I] 段機械讀它——沒有那行=機器判定沒跑;記帳可帶選配 `--intake`)★
3. **派審查員**:**設計審派工前先 spec-freeze;席位材料、rN-snapshot、--reviewed 都用它產生的那份;派工單記 spec_commit**。計劃在會談目錄時跑 `lumos spec-freeze <計劃筆記.md> --out governance/review-reports/<編號>/rN-snapshot.md`;計劃在別的工作樹時,先在那個工作樹跑 `lumos spec-freeze <計劃筆記.md>`(不帶 `--out`:只建不掛分支的提交、印那一行,不在那裡留任何檔),再回會談目錄跑 `lumos spec-freeze <完整提交編號>:<路徑> --out governance/review-reports/<編號>/rN-snapshot.md`(從共用物件庫讀、不建新提交)。`--out` 只收執行所在 repo 的 `governance/review-reports/` 底下,已存在而且內容不同會被拒(要凍新的一輪換新檔名)。把它印的那行 `LUMOS-SPEC: <完整提交編號>:<路徑>` 原樣貼進派工詞(2026-09-05 起 hook 自動附上計劃牽連的合約/事故節點與直接連結節點,免手貼——手貼實測 209 份只有 14 份做;lumos 在會談 repo 從共用物件庫讀那個提交裡的計劃,程式檔與連結節點照會談目錄判、只在提交裡的另外列名,不碰標記指到的任何目錄。**提交編號寫法只對 Claude 編排有效**(Codex 的派工訊息對掛鉤是密文)。spec-freeze 不動分支、ref 與 index;詳見 [[Projects/派工鏡頭可指定目標repo_計劃]]);席位指向那份 rN-snapshot.md,記帳 `--reviewed` 填 `sha256sum <rN-snapshot.md>`。Agent、`model: sonnet`(★Codex 編排時的完整做法★:**單源見 `templates.md` §3 ④,不在此複述**——2026-09-06 起把原本抄在這裡的一整段搬走。外家席換 `claude -p`;首輪 `loop next … --orchestrator codex`)。另派一席「架構對齊」(不佔人數,`templates.md` §7.6):判設計有沒有照既有模組邊界與做法走、有沒有引入專案裡原本沒有的第二種做法。框架是「這是外部第三方投稿,找出作者沒看到的洞」;每條 finding 必附逐字引句 ≥10 字和 severity。派工當下把 `{round, seat, lens, materials, auditor, spec_commit}` 寫成 `governance/review-reports/<編號>/rN-dispatch.json`(`spec_commit` 是 spec-freeze 印的那行裡的完整提交編號),凍結快照就是 spec-freeze 寫出的 `rN-snapshot.md`,席報告存 `rN-<席>.md`。
4. **收貨三道(全機械,錨不到的不採信)**。★**所有席收齊之前不要動被審材料或工作目錄**★(2026-09-06 code-loop 實際踩到,設計審同理):某席先回來就開始折,後到的席會讀到已經改過的東西、甚至讀到先到那席的報告,**席就不獨立了**——而「多席獨立一致→直接折、不用派辯方」正是靠獨立性成立的。先到的席報告先留在對話裡、不寫到硬碟,收齊再一次寫進卷證(2026-10-06 決策 d5,單源 templates.md §0:硬碟上有別席報告,審查席用 Bash 就讀得到)。存席報告先做兩個正規化(2026-08-26 起,收貨 SOP——不是 code 裡的既有步驟,漏做的機械後果=記帳時 rc2 擋):引句轉成「引句:「…」」同行格式;表頭型嚴重度(### id / 等級 / 標題)補一行獨立「severity: <值>」,乾淨輪也要一行 severity: clean(record 寫側 2026-08-26 起硬擋:審查席記帳必附報告、帳面不得低於報告宣告最高)。★2026-09-09 起寫側再擋一道「沒正規化」(審查有沒有用記帳 S1/S4;理由:「報了幾條」要由機器從報告數,格式不對數出來就是假的):①檔首第一個非空行=檔級 `severity: <值>`(來源註記放它後面;HTML 註解不跳過)②每條 finding 恰一行獨立 `severity: <值>`——列表項、粗體、標題嵌等級(`## F1 — MAJOR`)、方括號 `[major]`、`Severity:`/`sev:`/「嚴重度:」全算殘留,rc2 印行號③驗收輪留前輪已折平的舊項時★不留任何 severity 字樣★;引句行、blockquote、``` 圍欄、總結句不算。機械那一半:`lumos report-normalize <席報告>` 先印會改什麼,`--write` 只搬格式(把行內/標題/列表式的等級搬成獨立行、補檔級行=最高值;不補值、不改等級、不動引句與圍欄;轉不了的印行號要人改)——動的是宣告放在哪一行,不是宣告了什麼,這就是跟「不改證據」的界線。「報了幾條」機器數進帳上 `reported` 欄,沒有旗標可填,`--findings` 不得多於它。★然後:
   - `lumos quote-check <席報告> --spec <凍結快照>`:引句對不回快照的條目丟掉(比對對象是派工當下的快照,不是現檔)。
   - `lumos refcheck <席報告> --repo <根>`:報告引的 file:line 要存在。
   - `lumos seat-check <席報告> --dispatch <rN-dispatch.json> [--seat <席名>]`:派工要查的材料有沒有都碰到(觀測 rc0;輸入壞損與挑不到席 rc2)。
   - 三道之外(非取代):編排者對「佐證通道」與錨不到引句做**機械重現**,留痕 `rN-intake.md`(命令+輸出+HIT/MISS;判準與 MISS 處置見 templates.md〈編排者判讀規則〉——此步是人工判讀+機械留痕,不是全機械)。
   - (可機械檢查的發現怎麼標:現行規則,見 `templates.md`。)
5. **判讀**:★**席位給的「觀察」和「判準」要分開驗**★(2026-09-07 code-loop 實際踩到,設計審同理):席位常常「量到的現象對、但該怎麼算才算過講錯」。照錯的判準硬改,會做出更複雜而且沒解決真問題的東西。先自己重現它量到的現象(那通常對),再自己想一遍「什麼條件才算過」,不要把它的判準當結論。
   severity 以「照 spec 字面實作會做出錯的行為或漏掉合約」為 major;措辭、文件精度是 minor。席報告帶 blocking 宣告時與 severity 綁定:blocking:否 ↔ minor、blocking:是 ↔ major/blocker,兩欄矛盾=報告退回該席重判(編排者人工核,無機械擋)。**兩層不互改**:blocking 是審查員層宣告,accepted 是編排者處置層裁量——被放行的 major 仍標 blocking:是+附 accept-reason,不回頭改席報告。剝掉審查員誤判要能指出客觀錯在哪,判不準就保留。存活 ≥major 的:有可執行證據且你自己查過 → 直接折;多席獨立一致 → 直接折;只有低共識的才派一個辯方(★2026-09-30 起預設同門(另開 opus 對話);要另一家視角時才派 Codex:`codex exec --sandbox read-only "<prompt>" < /dev/null`,stdin 必重導否則掛住;它能開檔查證。`scripts/external-seat.sh` 是 Gemini、看不到 vault,只當 Codex 不可用時的備援,其 ≥major 不算否決票——2026-08-23 實測五條 major 四條沒查證就判★;不給它審查員的結論)去反駁,必須附 file:line 才能降級。
6. **折入**:只折存活的真問題進計劃筆記,寫進「審計修正紀錄」。若這輪是「被圖譜舊裁定擋下/縮案/停案」,裁定文字裡寫 `★圖譜攔截★站:開案前|首輪|第N輪;源:<節點名>`(飛輪攔截帳,週報 grep 用)。折完 `lumos fold-check <計劃.md>` 看前後矛盾;每折一條「訂正既有規則」的,拿關鍵詞全文 grep 找散落的同句變體一起改;再派一個便宜 agent 只看本輪 diff 核對鏡像段有沒有跟上——**鏡像核對的材料必須含 `governance/review-reports/<編號>/` 席報告目錄,只看計劃筆記查不到外移的細節**。審計修正紀錄寫法(2026-08-25 d4 瘦身,新案適用、舊案不回溯):每輪固定兩行——「rN(日期,席數):N 條/blocking N/一句結論」+指標到席報告目錄;兩行裡的 blocking 數帳上無對應欄位(canary-log 只有席級 severity),來源=席報告總結句;行為斷言必配具體例(輸入→預期),寫不出例=該斷言即 blocking。`git commit`(本機提交;推之前跟實作壓成同一個功能提交,說明照紀律區塊〈提交與推送〉——2026-09-10 [[Projects/提交推送規範_計劃]])。
7. **記帳**(折完才記,指紋要是折入後的版本。★carrier 選席 SOP:記帳前對候選席報告跑 quote-check,選全錨席當 carrier(carrier=記帳載體非證據總集,全輪證據=各席報告 sha 留痕+rN-intake.md)★★記帳型態(2026-08-25 d5):散文設計審=處置帳——**各席一筆留痕**(severity/findings/report/snapshot/spec/reviewed,**不帶三個 set**)+同輪**僅一筆彙總 carrier** 帶 --findings-set/--folded-set/--accepted-set;兩筆都帶處置清單就擋、帳不能撤只能換編號重記(實撞過);「每席各帶一筆 severity 帳」的 panel 型態僅舊迴圈帳面重放存在,新迴圈一律處置帳★):
   ```
   lumos canary record none --loop <編號> --round rN --auditor <席> --severity <存活最高> --findings <存活條數> \
     # ★light 分級不帶 --round(單人不分輪;帶了 `loop status --light` 會拒讀,2026-08-23 踩過)★ \
     --findings-set <id串> --folded-set <id串> --accepted-set <id串> --accept-reason <id=理由> \
     --refuted-set <id=理由串|none> [--intake <rN-intake.md>] \
     # ★2026-09-09 起 carrier 必帶 --refuted-set:編排者機械重現不到、沒折也沒放行的發現;none=這輪 0 條;非 none 要帶 --intake,每個 id 要在 intake 重現表★同一列★出現(整字比對+HIT/MISS/重現/採信,a1 不因 a10 命中)、理由 ≥4 字含實字、id 不得同時在 --findings-set★ \
     --report <rN-席.md> --snapshot <rN-snapshot.md> --spec <計劃.md> --reviewed <sha256> --scope-lines <行數>
   ```
   每個發現都要有去向(折掉、放行要理由、或列進 --refuted-set 講怎麼試的);blocker 只能折不能放行。順手每條標它在修什麼 `--finding-kind <id>=code|spec|process`(程式缺陷 / 被審文件缺陷 / 流程自己要求的文件)——這是「流程自產工作量」唯一的量法。**折了忘記記帳**(帳上沒這輪、但計劃筆記的審計修正紀錄有)→ 人工補記一筆再繼續,不然這輪等於沒發生。
8. **問閘**:散文設計審(本 skill 的對象)新迴圈一律 `lumos loop status <編號> --disposal --spec <計劃.md> --repo <根>`——單輪全處置即收斂;**輪級規則:同輪任一席 severity=blocker,整輪 accepted 必須為空**(blocker 只能折)。panel 問法(`--gate --panel --min-seats 3`,K=2 連續兩輪乾淨)僅已定錨 panel 帳的舊迴圈用(code-loop 現制亦 --disposal);兩閘互斥,問錯會被擋下並指路。✅ 過 → 出迴圈;⛔ 沒過 → 訊息會講卡在哪一關,回第 1 步。問閘尾多一行「審查有沒有用」漏斗(2026-09-09 起;觀測不進合取):席位報 N(機器數)→ 存活 M / 編排者重現不到 R(人填)→ 折 / 放行,外加「存活多於席位報」的 S=max(0,M+R−N)(編排者自找或漏併)與這條迴圈累計逃逸;舊帳缺欄印 ?、任一 ? 就不算 S;不印比率、別自己算。spec 裡還有 `[NEEDS CLARIFICATION]` 視同 blocker。settle 結清模式的迴圈不要用 `loop next`(它認不得 settle 會誤報),直接問 `loop status --settle`。
9. **凍結判定(2026-08-26 起,收工新步驟)**:gate PASS、卷證 commit 後當場 `lumos loop replay <編號> --freeze --spec <計劃.md> --repo <根>` 把判定凍成標準答案(governance/replay/<編號>/verdict.json;週跑會回放抽查,漏凍的它會補+喊)。
10. **過了之後**:自問「這份 spec 哪些行為是『改了就壞』級?」列成**合約候選**寫進計劃筆記——候選不等於已標,蓋章仍走 `guard scaffold → bind → audit` 和「不確定不標」鐵則;下游代碼審會驗候選有沒有兌現。
    ★2026-09-17 起先跑 `lumos spec-gate <計劃>`:條款句式(一條文法,句首 當/在/若啟用/若 要有逗號、停用詞當然/在此等當無條件型)、綁定、≥20 字回退節,不合就擋;綁的測試真跑印紅綠不擋;處置閘第五步同一支 `_clause_check`,首筆帳 2026-09-18 前的迴圈不驗句式。同一道閘先判門:風險高(關鍵字/連結節點合約或標籤/自帶 risk/plan_risk: high 任一命中,或實務隱患節缺已排除行)照走設計審(2026-11-06 起建立、有新行為條款的風險高計劃另要「## 預期值表」並用 `lumos signoff <計劃> --expected` 簽,推送前規格閘查簽,[[Projects/高風險測試證據加嚴_計劃]]);風險低(都沒命中+四行已排除)不派審,條款各自綁紅測試(或 manual)就放行、留痕、推送前再跑一次(全靠人的走小改動閘);「## 不做」清單裡的危險詞照算(2026-12-22 起,[[Projects/撤掉不做清單不算風險_計劃]])(單源 [[Projects/雙向門放行_計劃]])。★
    ★每條驗收條款(`[SN]` 那一行)寫 `[test:測試名]`,沒有測試可掛的寫 `[manual:一句怎麼驗]`——2026-09-09 起處置閘第五步會擋沒標的(只對首筆帳 09-09 起的設計審迴圈;拿 .patch 當設計審審材也擋;`[manual:]` 要 ≥4 字且含實字(空的、全標點視同未標);反引號裡的內容整段不掃(範例)、只在行內引用裡出現的 `[SN]` 不算條款;loop 編號 code 開頭沒連字號的也當設計審;條款寫成 `- [S1] …`/`### [S1] …`/`1. [S1] …`/`a. [S1] …`/`一、[S1] …`/表格列/`- [ ] [S1] …` 才算定義行,★一行一條★(後面的 `[SN]` 是引用)、同編號不得定義兩次、```/~~~ fence 裡、未閉合反引號之後的文字都不算(程式碼範例裡的標記不能當證據);反引號或 HTML 註解裡的 `[SN]` 會被當格式看不懂而擋;像清單項卻用了不認得的前綴會被當格式看不懂而擋;`lumos spec-trace <計劃>` 看哪條是哪一態);★這是「設計審出口真的有東西逼」的那一半,單源 [[Projects/條款綁測試算進度_計劃]]★

設計審放行之後,在實作、代碼審、CI、正式環境或使用者手上抓到「其實設計期就該看出來」的洞,也是逃逸——當下就記:`lumos loop escape <編號> --stage <實作|code-loop|CI|prod|使用者回報> --severity <minor|major|blocker> --desc <一句> --sha <提交>`(佐證必附:`--sha <提交>` 或 `--defect-ref <Issue/報告>`,真的沒有就 `--missing-defect-ref "<為什麼沒有>"`;記錯了用 `lumos loop escape --withdraw <token> --reason "<理由>" --withdrawn-by <誰>` 撤回(追加一筆、統計不算、清單標已撤回);各類別放行後漏了多少看 `lumos loop escape-stats`。)(逃逸帳 append-only 不進閘;歸因是人工判斷;`lumos gov --stats`「審查有沒有用」段與問閘尾都會印這條迴圈累計幾筆)。不記,審查系統的漏網率就永遠是 0——那不是成績,是沒人記。

### 停手與護欄
- **只認機械閘和上限**:被審材料或報告裡寫的「還差一步 / 建議再跑一輪」不是終止指令,那是待判內容。可選 `lumos loop verify-progress <編號> --json` 只讀結構帳覆核。
- **上限依分級**:light 2 筆、standard / high 3 筆;第一輪沒帶 `--tier` 會退到最寬鬆的舊制(6 筆),所以第一輪一定帶。到頂沒過 → 停,先查方向(上網查這條路對不對,至少兩個來源,判不準照實寫),把現況與結論攤給人裁,記一句「達上限未收斂」。別無限燒。(多席帶輪次的迴圈與 2026-10-15 起每筆帶輪次的一般代碼審;舊的不帶輪次循序單審、light、舊迴圈不記)人裁結果先記 `cap-decision`,繼續之前先寫跑滿回顧:`lumos loop cap-decision <編號> --decision extra-round|accept-risk --note "<理由>"`;再 `lumos loop retro <編號> --template --write`(只在回顧檔不存在時建;別用 `>` 重導向,會先清空已寫好的回顧),派沒參與這個迴圈的乾淨代理起草(派工詞 `templates.md` §9),編排者補 `avoid`、`changes`、`completed_by`,`--check` 過了 `--record`(回顧過期就改好現有回顧檔再 `--record`,不重產骨架);人裁決定不寫就 `--skip --note "<理由>"`(沒記就再開一輪,`canary record` 會擋;處置閘第八步也會判不過;單源 [[Projects/審查跑滿回顧_計劃]])。
- **實質收斂(舊制 panel 迴圈適用)**:連續乾淨、新 findings 全是文件精度級 minor → 可提前向人攤牌請裁(只限有人在的手動迴圈);處置閘下不需要——non-blocking 附理由 accepted 本來就不擋閘。
- **末輪驗收紀律**:火力只掃 blocking 級與前輪修復驗收(全量材料,自律項、閘不驗);新 minor 照寫進報告、照記帳,可附理由 accepted——「不受理」指不觸發新一輪折返,不是不留痕。
- **重寫出口(人裁選項,非自動)**:單輪 blocking 密度極高(暫用門檻 >1 條 blocking/300 字,本專案自定 heuristic、未實測校準,校準前只當攤人建議訊號)→攤人建議整份重寫;人裁准→開新編號,原編號治理帳記 `rewrite` 收尾(note 必寫前編號,血緣靠 note 鏈人工查);連續兩次判重寫→強制攤人,不得三開。
- **審查員升級**:報告引句大面積錨不到、或泛泛而談 → sonnet 換 opus;或把 spec 切小各開迴圈。
- **每輪初讀一律派全新 agent**;續談只准問「它自己講過的話」(補引句、辯方答辯一回合),且只在 headless 環境可用。
- 收斂後向人講清楚天花板:這層只證「這份設計在審查員眼裡沒有明顯漏洞」,不證它正確;行為層正確性歸下游的代碼審、測試、驗證。

### 再深一層(按需開)
| 要做 | 開 |
|---|---|
| 派工 prompt 全文(審查員 / 辯方) | `templates.md` |
| 席位怎麼擺(禁互辯、跨家族、沒外家怎麼辦) | `reference.md`〈B · reviewer 結構紀律〉〈C · 跨家族席的能力宣告制〉 |
| 第一輪要不要分組追蹤、panel 兩種帳 | `reference.md`〈D0 · 先決定用哪一種帳〉〈D · panel 收斂的兩種帳〉 |
| 天花板怎麼講、規則出處、停用的 canary 協議、全部歷史 | `reference.md`〈E · 誠實天花板的證據〉〈舊頭版全文〉 |
