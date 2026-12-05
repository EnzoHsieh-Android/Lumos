severity: major

以下是外部審稿的結果。我逐節讀完 r1-snapshot.md 全文,並對照 `scripts/lumos`、手冊與圖譜原文查證。

## 逐項檢驗你點名的幾件事

- **範圍 1 沒有翻掉 about_code 要存在的決定。**
  - 照擋與只改訊息這點成立。
  - 查證:`_about_code_path` 只有 lint、`cmd_append`、`cmd_new` 三個呼叫端,見 file: `scripts/lumos:34722`。
  - 但訊息文字與回頭條件各有一個問題,見 F4、F5。
- **範圍 4 沒有翻掉兩個既有決定。**
  - 一是「實作後補跑不存紅燈版」,二是「不做工具內建暫時工作樹」。
  - 查證:對照 `Systems/規格閘.md` 的兩條 WHY,以及 file: `scripts/lumos:16910`。
  - 補跑說明只是加文字。
  - 治理事件加在 `_spec_gate_low_not_red` 的已綠分支,不碰判紅與留痕。
  - 「現在這條路直接回 1,不寫 spec-gate-run」這句描述屬實。
- **範圍 2 的翻案寫得不夠。**
  - 翻案表只列出兩條被動到的決定。
  - 漏列第三條:設計審手冊 light 檔的硬否決(見 F1)。
  - 另外沒有說要改哪些舊 KEY 行(見 F2)。
- **範圍 3 與 d9、d10 沒有直接衝突。**
  - 〈不做〉只說不要求,沒有拒簽的理由;spec 這個說法屬實。
  - 衝突在統計口徑(F3)與手冊用詞(F2)。

## 固定席逐條判

- **Systems/規格閘**:不破壞空殼與不存紅燈版這兩條 WHY。但該篇多行 KEY 寫著「PASS 不派審,例外只有不做清單」,不會自動更新(見 F2)。
- **Systems/lumos-cli-write**:不影響。about_code 要存在的合約不變,只改擋下訊息與提醒。
- **Systems/design-loop**:不影響其 ★INVARIANT★ 處置閘第五步。範圍 2 的 -std 出口沿用處置閘,沒有改它。
- **Systems/每輪修補差異派工**:不影響。`templates.md` 確實在它的 about_code 裡,改的是範本文字。

## Findings

### F1 範圍 2「輕量審」與設計審手冊的硬否決正面衝突

引句:「規則密集的風險低計劃要推送前一筆輕量設計審:門照判風險低」

引句:「規則密集的錯在本機改得回來,要的是有人在實作前看過公式邊界,一筆輕量審夠,抓到 major 照既有 ratchet 升 -std 完整審。」

- 問題:
  - 這份 spec 在〈依據來源〉裡引 `reference.md` 的「演算法密集」當依據。
  - 同一條在那裡是 light 檔的**硬否決**:演算法密集一律走完整迴圈,理由是洞藏在公式邊界與母體定義,單席加探針接不住。
  - 手冊還寫了兩案實證,都是 light 第 1 輪就 blocker。
  - spec 卻給規則密集計劃單席 light,並說「一筆輕量審夠」。
  - 沒有任何反證,翻案表也沒列這條。
- 失敗場景:
  - 一份金額試算計劃過了單席輕量審,推送閘認定「已審」。
  - 這等於手冊自己證明接不住的那種審查,卻發了通行證。
  - 又因為 light 閘只看末筆是否 ≤ minor,乾淨的單席審會掩蓋缺陷。
- 對照:不做清單那個例外有明文豁免「碰金流就走完整」的限制。見 file: `skills/lumos-design-loop/templates.md:72`。規則密集沒有對應豁免。
- 佐證:
  - file: `skills/lumos-design-loop/reference.md:55`
  - file: `skills/lumos-design-loop/SKILL.md:16`
- 要處理:
  - 要不要保留「輕量審」這個形狀,得先裁定;裁定前不能照字面做。
  - 若保留,必須寫明對 light 硬否決的例外與理由。
  - 否則規則密集應直接指 -std 完整審。

severity: major
blocking: 是——照字面做會讓推送閘放行一種手冊已實證接不住的審查,並與手冊兩處自相矛盾。

### F2 落點與手冊同步漏列;舊 KEY 行沒有被處理

引句:「[[Systems/design-loop]]:SKILL.md 先判門段補停點與規則密集的輕量審(範圍 2、4)。」

- 問題:
  - 〈落點〉只列 4 篇 Systems 節點,加上 SKILL.md 與 templates.md。
  - 同一句「風險低過了直接實作不派審(例外只有不做清單…)」散落在更多地方。這些都會在實作後跟工具輸出自相矛盾。
  - 範圍 3 的「signoff --expected 只限風險高」說法也散落多處。
  - 範圍 4 的空殼補法在 SKILL.md:13 與推送前訊息裡各有一份,spec 只改 `_spec_gate_low_not_red` 一處。
- 後果:
  - `CLAUDE.md`、`AGENTS.md`、`scripts/templates/graph-discipline.md` 是每個消費專案的 AI 都會讀到的摘要。
  - 它們會繼續說「風險低不派審,只有不做清單例外」。
  - AI 照它跳過審查,推送閘卻擋下。
- 另一個問題:
  - 該專案規定舊 KEY 不追改,但 `Systems/規格閘.md` 有多行 KEY 寫著「PASS 不派審,例外只有不做清單」。
  - spec 只說寫 WHY/RULE,沒說要處理這些舊行(標 superseded 或改寫)。
  - 也沒有 `decision-add` 的步驟。
  - 三個月後讀者會看到新舊兩種說法並存。
- 佐證(每項都是同一說法的另一份):
  - file: `CLAUDE.md:90`
  - file: `AGENTS.md:91`
  - file: `scripts/templates/graph-discipline.md:88`
  - file: `docs/指令參考.md:67`(範圍 3 的說法)
  - file: `docs/指令參考.md:69`(範圍 2 的說法)
  - file: `docs/command-reference.md:67`(英文版,範圍 3 的說法)
  - file: `docs/心智模型.md:185`
  - file: `docs/心智模型.md:188`
  - file: `skills/lumos-project-notes/commands/INDEX.md:19`
  - file: `skills/lumos-project-notes/commands/05-設計審查迴圈.md:12`
  - file: `skills/lumos-project-notes/commands/03-寫回圖譜.md:27`(「計劃不需要簽 → rc 2」,範圍 3 後不成立)
  - file: `skills/lumos-project-notes/reference.md:71`
  - file: `skills/lumos-design-loop/reference.md:535`
  - file: `skills/lumos-design-loop/SKILL.md:13`(空殼補法)
  - file: `scripts/lumos:17753`(推送前訊息裡的空殼補法)
  - file: `docs/lumos-toolchain-knowledge/Systems/規格閘.md:43`、`:46`、`:55`(舊 KEY 與 WHY)
- 另有一處:`業務簽核留痕_計劃` 的 KEY 寫著預期值表簽核只有風險高計劃,範圍 3 後也不成立。

severity: major
blocking: 是——不列全就是漏改同步點,實作者照 spec 做完,主要 AI 入口文件仍講相反的規則。

### F3 自願簽污染 d10 的撤除統計,spec 把決定留給實作時

引句:「`gov --stats` 一類統計若數 expected-signed,會把自願簽也算進去,實作時要看那幾支要不要分開數。」

- 問題:
  - `gov --stats` 目前就是數全部 `expected-signed`,分人簽與 AI 簽。見 file: `scripts/lumos:19195`。
  - `高風險測試證據加嚴_計劃` 的 RETIRE-IF(見 file: `docs/lumos-toolchain-knowledge/Projects/高風險測試證據加嚴_計劃.md:150`)與 REVISIT(2027-02-04)正是看這兩個數:AI 簽連續 90 天佔 100% 就把整道簽核降成只記不擋。
  - 自願簽摻進去,會扭曲那個決定的依據:無終端時記成 AI 簽,人簽的自願簽則稀釋比例。
- 現況:spec 把「要不要分開數」留給實作時決定。驗收條款 S11 到 S15 沒有一條涵蓋它。

severity: major
blocking: 是——另一份計劃的撤除依據會被默默污染,而 spec 沒有定義要怎麼分開。

### F4 S2 要求 append 訊息帶「先不帶 --code 建節點」,這對 append 是誤導

引句:「當 `lumos append <節點> about_code <不存在的檔>` 時,指令應擋下、檔案不變,且訊息應含跟 S1 同一句(取自同一個常數)」

- 問題:
  - 共用常數的字面是「先不帶 --code 建節點,檔寫出來後再 lumos append…」。
  - 對 `append` 來說,使用者的節點已經存在,「先不帶 --code 建節點」是無法照做的指示。
  - 該做的只是「等檔寫出來再 append」。
  - S2 把這個誤導文字鎖進測試。
- 查證:file: `scripts/lumos:34781`(append 只在已有節點上跑)。

severity: minor
blocking: 否——是措辭問題,不影響行為,但會誤導使用者並被測試鎖死。

### F5 範圍 1 的 RETIRE-IF 沒有資料來源

引句:「或連續 90 天 gov 沒有一筆 new/append 因「找不到」被擋」

- 問題:`cmd_new` 與 `cmd_append` 擋下時只印訊息、回 2,不寫治理事件。
- 查證:file: `scripts/lumos:34781`、`scripts/lumos:36361`,兩處都沒有 `_gate_event` 或 `_append_governance_log`。
- 對照:範圍 4 為了讓回頭條件數得到,明確新增了事件。範圍 1 同樣有這個需求,卻漏了。

severity: minor
blocking: 否——撤除條件現在量不出來,但不影響功能行為。

### F6 規則密集的「審查綁定指紋」沒定義正規化

引句:「綁定:不做清單那條照舊比快照裡被略過的那幾行」

- 問題:
  - 訊號計數有明確的正規化(拿掉方括號標記與日期)。
  - 但「快照算出的條款定義行加預期值表指紋」沒說包不包含 `[test:…]` 等標記。
  - 若包含,實作中改一個測試名就讓已通過的審失效;若不包含,表或條款文字被改又不會失效。
- 場景:
  - 審查通過後,實作者為了通過 lint 重新命名一支測試,推送前就擋。
  - 此時規格閘留痕已過期,補跑又需要換空殼,出口很繞。

severity: minor
blocking: 否——是需要定義的細節,實作者會自己選一種,風險是可用性,不是放行錯誤。

### F7 範圍 3「風險低或生效日之前」只出現在做法,其他地方沒有

- 問題:
  - 〈做法〉範圍 3 寫的條件是「是不是風險低(或生效日之前)而且有條款」。
  - 但範圍清單、驗收條款 S11、S12 與〈不做〉都只講風險低。
  - 沒有測試涵蓋「風險高但生效日之前」。
  - 新增的分支也繞開 `Systems/規格閘.md` 那條 WHY(判要不要簽只由 `_expected_requirement` 一支給),卻沒在決定表交代。
- 查證:file: `scripts/lumos:14838`、`Systems/規格閘.md:55` 的 WHY。

severity: minor
blocking: 否——實作者很可能照做法節做;缺的是一致性與測試,不是行為錯誤。

## 逐節結論

- **白話、既有刻意決定表、範圍 1 做法、範圍 4 做法**:已讀,除上列外無 finding。
- **誤報估算**:已讀,無 finding。
  - 判低 45 份裡命中 0 份,表示規則在本 repo 沒有實證樣本。
  - spec 自己承認,並設了 REVISIT,我不另報。
- **回退**:已讀,無 finding。

## 實務隱患(風險類逐類)

- **金流、對外送出、不可逆**:無。全在本機改訊息與判斷,spec 已列已排除理由,我查證屬實。
- **守衛面**:會動到推送前規格閘出口,屬實。
  - 讀帳失敗時沿用既有 fail-closed。
  - 新增的 `dense` 與 `voluntary` 是追加欄位,舊程式不讀,回退說法成立。
- **併發**:不審。
- **多語系**:只有中英文,無。

最嚴重 severity:major。blocking 共 3 條(F1、F2、F3),另有 4 條 minor。
