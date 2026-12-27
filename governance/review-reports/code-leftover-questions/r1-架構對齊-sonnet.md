severity: minor

## F1 待決問題的提醒借用了出處檢查的生效日和覆寫變數
severity: minor
blocking: 否
引句:「or not _plan_sources_is_new(env, rr, rel, since=_so_since()):」
依據: 同支檔裡各檢查都用自己的生效日常數和覆寫變數;`_so_since` 的說明與覆寫訊息都只講〈需求原話〉。

- `_pq_unregistered_hint` 屬於待決問題那一組,卻用 `_so_since()` 判新舊計劃。
- 結果是設了 `LUMOS_SPEC_ORIGIN_SINCE`,會連待決問題的提醒一起改。覆寫時印出的訊息仍只說改了〈需求原話〉生效日。
- 鄰居是分開的:依據來源用 `_plan_sources_since`,範圍覆蓋用 `_scope_cover_since`。
- 計劃〈依據來源〉表寫「沿用原本的生效日」,理由是「同一句提醒的適用範圍沒變」。我判這個理由講的是原話提醒,S9 這句是新提醒。⚠ 是否算刻意沿用,交編排者。

file: `scripts/lumos:19111`
file: `scripts/lumos:23069`
file: `scripts/lumos:20273`
file: `scripts/lumos:17218`
file: `scripts/lumos:17641`

## F2 規格閘的新行為寫進了別篇筆記,規格閘那篇沒更新
severity: minor
blocking: 否
引句:「只提示不擋 [出處:[[Projects/沒擠進五題的照樣列出來_計劃]]] [因:真流程裡有場次寫了〈待裁決〉」
依據: 既有做法是待決問題在規格閘的行為寫在 `Systems/規格閘` 的〈待決問題的擋法〉,該篇的〈管到的檔〉明列 `_spec_gate_pending`。

- 這次改了 `_spec_gate_pending`,新增 `_pq_unregistered_hint`,說明卻寫進 `Systems/細節出處檢查`。
- 那一篇的〈邊界〉只管 `_so_`、`_sd_`、`_sa_` 開頭的函式。
- `Systems/規格閘` 不在這次 diff,計劃的 `lands_in` 也沒列它。
- 那篇現有一行 WHY 寫「規格閘不讀計劃正文的〈待決問題〉一節」,並寫了不選列舉寫法補正則。新碼正是用正規式比對內文的「## 待決…」標題。
- 新碼只看標題、只提示,資料來源仍是開頭欄位,所以我不算它是第二種做法。
- 但接手的人讀規格閘那篇,看不到這個例外和它的界線。建議在那一節補一行。

file: `docs/lumos-toolchain-knowledge/Systems/規格閘.md:350`
file: `docs/lumos-toolchain-knowledge/Systems/規格閘.md:355`
file: `docs/lumos-toolchain-knowledge/Systems/細節出處檢查.md:108`
file: `scripts/lumos:19105`

## 三問

**1. 分層與依賴方向:對齊。**
- 新提醒掛在 `_spec_gate_pending` 裡,由 `_spec_gate_front` 呼叫。
- 它只呼叫共用的 `_h2_section_lines`(`scripts/lumos:16522`)和 `_plan_sources_is_new`(`scripts/lumos:17580`),沒有另寫找節或判新舊的邏輯。
- 多傳一個 `rr` 參數,跟 `_so_gate_line(env, rel, text, rr)` 的傳法一致。
- `_so_gate_line` 改用 `_so_quote_section`,是既有的單節讀法,沒有跨層。
- 骨架文字和建檔提示共用同一個常數 `_PQ_NEXT_STEP`,放在既有的 `TEMPLATES` / `NEW_HINT` 區。

**2. 命名與錯誤處理:大致對齊,生效日一項見 F1。**
- `_PQ_BODY_H2_RE`、`_PQ_HOWTO` 沿用既有的 `_*_H2_RE`、`_*_HOWTO` 命名(`scripts/lumos:16335`、`scripts/lumos:92282`)。
- 輸出前綴 `[spec-gate] 待決問題: ⚠`,接一行可照貼的指令,跟同函式既有的 `✗` 訊息同形(`scripts/lumos:19118` 起)。
- 指令裡的計劃名用 `_sh_quote(stem)`,跟 `_spec_gate_voluntary_sign_line`、`_so_gate_line` 一致。
- ⚠ 新提醒沒包 `try`。`_so_gate_line` 有包,理由是附帶資訊不能讓規格閘崩;`_spec_gate_sources_part` 呼叫 `_plan_sources_is_new` 則沒包。鄰居本身不一致,不列發現。
- ⚠ 新提醒不先過 `_plan_sources_applies`。依據來源和範圍覆蓋兩道有過濾,`_so_gate_line` 沒有。同樣是鄰居不一致,不列發現。
- 測試檔命名 `test_need_quotes.py`(不帶編號)和檔頭,跟 `scripts/lumos_tests/test_new_project.py:1-5` 的規定一致。它重用了 `_so_repo`、`_so_plan_text`、`_mk_spec_gate_repo`,沒有自造夾具。

**3. 有沒有第二種做法:沒有引入。**
- 找二級節、讀原話、判新舊、截斷顯示文字,全部重用既有函式。
- `_so_gate_line` 重讀一次原話,`_so_print` 則從 `rep` 取 `quotes`、`bad_quotes`。兩邊底層都是 `_so_quote_section`,差別只在是否要濾掉〈AI 提案〉的壞筆,跟計劃寫的理由相符,不列發現。
- 內文標題比對只觸發提示,不構成待決問題的第二個資料來源;筆記沒同步的部分見 F2。

本席的派工詞沒有附表態記錄的 tension 題,也沒有「[目標架構]」段,所以都照鄰居比。我只讀了被審 repo,沒跑測試,也沒建臨時目錄,因此沒有需要刪除的東西。

不對齊共 2 條,其中 major 0 條。
