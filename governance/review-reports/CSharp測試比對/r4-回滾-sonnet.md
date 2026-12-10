severity: major

審查範圍:r4-delta.patch 全 450 行,再讀全文被牽動的段落(範圍 2、3、6、9、〈回退〉、〈只提醒的類別到期重看〉、〈實務隱患〉、預期值表 S24 與 S44)。我在臨時目錄用 ast-grep 0.51.2 對自造樣本實跑了 3a,用唯讀方式核對了主線程式碼。臨時目錄已刪。

1. `tg-call` 的斷言頭正則不容空白與換行,多行寫法的斷言整句收不到
severity: major
blocking: 是 — 照計劃寫的正則實作,最常見的 FluentAssertions 多行排版會被靜默漏掉,`tq/expected-changed` 看不到 `.Be(1)` 改成 `.Be(2)`,計劃也沒把這件事列進 `_TG_LIMITS`
引句:「錨點照原型原樣(原型就是拿 `AHEAD` 當 ast-grep `regex` 用)」
- 重現:規則 `pattern: $HEAD($$$ARGS)`,`constraints.HEAD.regex` 用原型 `AHEAD` 的錨點加 `global::` 前綴。
- 輸入:
  - `result.Should()⏎    .Be(1)⏎    .And.BeGreaterThan(0);`
  - `result.Should().⏎    Be(2);`
  - `Assert⏎   .Equal(1, 2);`
- 結果:三句的外層呼叫都沒收到。`$HEAD` 的原文帶換行,`\.Should\(\)\.\w+` 與 `Assert\w*\.\w+` 要求點緊接前一個符號。只回了內層沒有引數的 `result.Should()`。
- 後果:Python 端拿不到 `Be(1)` 的引數,期望值位置判不出。
- 對照:把正則改成 `\.Should\(\)\s*\.\s*\w+` 與 `Assert\w*\s*\.\s*\w+` 後,外層整句都收得到。
- 原型量到的 15/15 是單行語料。計劃寫「錨點照原型原樣」,所以這個缺口會被忠實實作出來。
- 範圍 3〈斷言頭的比法〉只在 Python 端正規化,救不了 ast-grep 這一層已經漏掉的呼叫。

2. 放行率的分母用「截掉的筆數」,洪水情境下永遠達不到八成,RETIRE-IF 在最該觸發時觸發不了
severity: major
blocking: 是 — 照這個量法,大量誤擋時算出的放行率必低於門檻,撤除條件形同虛設
引句:「截掉的筆數計入分母、不去重(同一候選在別次沒被截時會重算,分母偏大、放行率偏低;照實寫進 Verification)」
- 事件是一行 4096 位元組,候選清單從尾端丟(主線 `_gate_event_fit`)。每筆候選帶 `rule`、`fp`、`path`,粗估一筆約 100 位元組多,所以一筆事件只看得到約幾十筆。這個數字是我估的,沒有實量。
- 設一次擋下 N 筆候選、事件只看得到前 K 筆、N 筆全被人放行。
  - 分母 = 看得到的 K 筆加截掉的 N−K 筆 = N。
  - 分子只算「分母集合裡、放行檔有紀錄」的指紋。截掉的那 N−K 筆指紋不在任何事件裡,不在集合內,所以分子只有 K。
  - 放行率 = K/N。
- N 超過 K 的 1.25 倍,即使 100% 放行也到不了八成。K 約 30、N=300 時只有約 10%。
- 這正是 RETIRE-IF 要抓的情境:`tq/unparsable` 洪水、整批 API 搬家。
- 計劃把這個偏差當「照實寫進 Verification」接受,但沒有上界。要改成:截掉的筆數不進分母,只當「樣本被截」旗標;或改成只用該範圍最後一筆事件。

3. 分子要求人確認過,在 AI 代跑的專案裡分子趨近零,放行率量得到、但永遠不達標
severity: minor
blocking: 否 — 多半是 AI 在跑的消費專案裡撤除條件長期不會成立,但不會做出壞系統,人看 Verification 另列的筆數就知道
引句:「AI 自己放、還沒人看過的不算(量的人在 Verification 另列這類筆數,不併入撤除判斷)」
- file: `scripts/lumos:46177` `_lint_waiver_ai_unacked`:`origin == "ai"` 且 `acked` 不是 true 就不算人確認。
- file: `scripts/lumos:46208` 附近:`--ack` 只有互動終端答 y 才算。
- 無人看顧的專案,放行幾乎都是 `origin: ai`、`acked: false`。到期那天分子約為零,最小樣本又只數分母,所以會判成「樣本夠、放行率低、不達標」,擋下的規則照擋。
- 計劃沒有規定「量之前先請人 `--ack`」,也沒有「AI 放行比例過高就交人裁」的出口。

4. 整段撤回會連帶撤掉另算的 `tq/unparsable`、七類提醒與誠實層,沒有「三條全降成提醒」的自動出口
severity: minor
blocking: 否 — 屬撤除策略的過度,人到期時還能手動分次降級,不是實作會做錯
引句:「整段撤回優先,不再逐條降級」
- RETIRE-IF 寫「`tq/unparsable` 另算、不併進撤回判斷」。但整段撤回走〈回退〉全部十步,第 9 步會把它自己的到期重看 `[closed:]`,連同七類提醒與 `unseen` 回報一起拆掉。
- 誠實層文字也改回「只講沒比過」(第 2 步)。
- 三條擋規則都被放行八成以上,拆掉的卻是與它們無關的提醒類與沒檢查到的回報。
- 保留提醒與誠實層的做法只有手動把三條各降一次,RETIRE-IF 沒把它當選項。

5. 重判的資料窗口與「不足」的終點都沒定義
severity: minor
blocking: 否 — 影響第二次以後到期的判讀一致性,不影響第一次
引句:「不足或分母為 0 → 那一條這次不判、延到下一個到期日」
- 「讀整本帳」沒說第二次到期是累計還是只看最近 12 週。
- 累計時,已降級規則的舊事件與已被〈放行檔清理〉刪掉的放行會混進比值。
- 樣本不足沒有終點。接上不到 2 個專案時,到期日永遠加 12 週。
- 「達標」、「不足」、「判了但沒達標」三種結果,沒寫第三種那一行 REVISIT 怎麼處理。

6. 「長流暢串裡的非斷言呼叫不收」對含斷言頭前綴的串不成立,輸出仍是平方
severity: minor
blocking: 否 — 只是說明文字與實測不符,極端輸入由輸出上限擋、歸 `cs-scan-timeout`
引句:「長流暢串裡的非斷言呼叫不收(第二輪擔心的 `a.B().C().D()…` 平方輸出不再成立,」
- 原型 `AHEAD` 裡 `\.Should\(\)\.\w+` 與 `\.(Received|DidNotReceive)…` 兩支沒有結尾錨點,串前段出現一次就讓後面每一層呼叫都比得中。
- 實跑:`x.Should().Be(1)` 後接 N 個 `.Foo()`。
  - N=300:回 302 筆,共 275,726 字元。
  - N=600:回 602 筆,共 1,091,426 字元。
  - 串長加倍,輸出約四倍。
- 純 `b.A()…A()` 與 `Assert.Equal(1, b.A()…)` 確實線性,和 S24 兩列一致。
- S24 沒有「斷言頭在前、非斷言呼叫在後」的樣本。
- 〈實務隱患〉效能條只把平方歸給「同一串接很多斷言」,這一類沒列。

7. 約束式移出後,NUnit 的「相等比對」計數沒交代來源
severity: minor
blocking: 否 — 影響 `tq/assert-weakened` 對 NUnit 約束式的提醒是否成立,只提醒不擋
引句:「`Assert.That` 照舊算一句斷言(範圍 6 的斷言計數與相等比對數照數)。」
- 原型的 `strong()` 對 `Assert.That` 是另用 `STRONG_NU` 在整句原文上找 `Is.EqualTo` 等。
- 計劃範圍 6 只寫「照原型的 `STRONG` 名單(…`Is.EqualTo` 這類)」。
- 只照 `STRONG` 對呼叫頭比,頭是 `Assert.That`,不會中。那樣 `Assert.That(x, Is.EqualTo(1))` 換成 `Assert.That(x, Is.Not.Null)` 時相等比對 1→0 不會出。
- 預期值表 S14 沒有 NUnit 約束式的列,測試抓不到這一點。

已讀,無 finding:

- **`no_baseline` 不退的理由:**
  - 主線 `_lint_new_guard` 本來就建這個鍵(`scripts/lumos:47820`)。
  - 讀者在 `_lint_new_guard_new`(47785)、`_cl_say_lint_ok`(89612)、`_cl_say_lint_guard_notes`(89652)。
  - `cmd_test_guard --json` 主線原本沒有這個鍵,留著符合〈回退〉的說法。
  - `tq_wiring_problems` 只驗規則 id 在不在 `_TG_WHY`,新增四列不用改它,也成立。
- **放行檔欄位:** `_lint_waivers_add` 確實寫 `key`、`rule`、`file`、`origin`、`acked`,缺 `origin` 當人放的也與 `_lint_waiver_ai_unacked` 一致。放行率定義與〈放行檔清理〉篩 `rule` 和 `file` 的做法都對得上。
- **回退與 REVISIT:** 主線支援 `[closed:日期 理由]`(`scripts/lumos:63318`)。第 9 步(甲)13 行、(乙)5 行、(丙)3 行我數過與文中 REVISIT 一致。`_isolated_worktree_sweep`、`_ISOLATED_WT_STALE_SEC` 主線都存在。
- **事件記帳:** 主線沒有 `("lint-new","blocked")` 與 `noted`。`blocked` 帶 `hard=True` 進版控帳、`noted` 帶 `hard=False` 進本機帳,與 `_gov_routes_local` 的分流一致。
- **NUnit 約束式移出:** 全文已無 `tg-constraint` 與 `guard-blocked`、`guard-run`、`_TG_WHY_CS` 的現行殘留(只剩審計紀錄裡的歷史描述)。兄弟計劃 [[Projects/CSharp測試約束式判讀_計劃]] 存在、狀態 `todo`、自己的 RETIRE-IF 與 REVISIT 已綁本計劃的撤回,所以本計劃〈回退〉沒另列它不構成斷鏈。除了 finding 7,無殘留依賴。
- **3a 其餘項目:**
  - 實跑確認 `var ex = Assert.Throws<…>`、lambda 內層斷言、`global::` 與命名空間前綴、泛型斷言頭、字串與註解裡的假呼叫都符合計劃預期,沒有誤收或漏收。
  - FluentAssertions 單行串各節都比得中,屬計劃已承認的平方。
  - 純非斷言長串輸出為零。

風險類逐類答:

| 風險類 | 回答 |
|---|---|
| 金流 | 無,理由成立,這輪折入沒有碰收費或扣款。 |
| 對外送出 | 無,理由成立。ast-grep 與 git 都是本機。 |
| 不可逆 | 計劃寫「唯一的永久寫入是彙總事件」,不完整。使用過程另會在消費專案寫入 `.lumos/lint-waivers.json` 的放行條目,而且 `lint-waive` 沒有移除選項。〈回退〉的〈放行檔清理〉已涵蓋手改,所以不另編 finding,但〈實務隱患〉的「已排除:不可逆」那句應補上這一項。 |
| 守衛面 | 這輪折入的 `blocked` 事件進版控帳,`gov` 的「閘的動作」會數到。計劃已寫明。 |

圖譜鏡頭:
- **`Systems/test-guard`:** 沒有 INVARIANT 之類合約行。本輪折入不改既有「比對出錯記成沒跑完並擋下」的行為。關閘時比對照跑(WHY 行 19)沿用 `_lint_new_off`,C# 候選併進既有 `skipped` 計數,不破壞宣稱。
- **`Systems/規格閘`、`Systems/pitfalls-lint-adapter`、`Systems/pitfalls-code-loop`:** 我沒讀完全文。三篇都沒有 INVARIANT、IRREVERSIBLE、CHECKPOINT 合約行(grep 無)。本輪折入只動事件 kind 名稱、`_isolated_worktree_sweep` 的呼叫與回退文字,不影響它們宣稱的行為。

最嚴重 major;blocking 共 2 條(第 1、2 條)。
