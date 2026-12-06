severity: minor

## 四問結論

**1. 分層與依賴方向:大體對齊,有一處通道不同。**

- 新常數 `_FINISH_ORDER_BACK` 放在 `_FINISH_ORDER` 旁,由 `_finish_order_hint` 讀,依賴方向跟鄰居一樣。
  - file: `scripts/lumos:44170-44190`
- `_kt_bj_carried_from(ent)` 是一支小函式,把現有兩處自己取 `carried_from` 的寫法併成一處,方向正確。
  - file: `scripts/lumos:80199-80201`(check 那處)
  - file: `scripts/lumos:80898-80902`(`_cmd_codeloop_blind_judge` 那處)
- 逐格合併仍只在 `_kt_bj_read` 一處,沿用 `_kt_bj_fold` 與 `_kt_bj_cells_add`「每格只認第一筆」的既有語意,沒有跨層直呼。
  - file: `scripts/lumos:80363-80405`
- 不一致處是 `_codeloop_default_range` 的回傳通道,見 A1。

**2. 命名與錯誤處理:fail-open 的記帳方式跟鄰居一樣,「git remote 失敗」的方向有兩種。**

- 放行走 `_gate_failopen(repo_root, "code-loop", 原因句)`,tier 回 `unknown`,跟「無法取得 HEAD sha」、「算不出 merge-base」兩處一致。
  - file: `scripts/lumos:79094-79106`
  - file: `scripts/lumos:88255-88269`
- 先 `kg.disarm_unseen()` 再放行,跟「merge-base == HEAD」那條一致。
  - file: `scripts/lumos:88265`
- 常數 `_CODELOOP_NO_REMOTE_NOTE` 的前綴跟 `_CODELOOP_MARK_KINDS` 等一致。
  - file: `scripts/lumos:77653`
- 「`git remote` 跑失敗」的方向有分歧,見 A2。

**3. 第二種做法:一般路徑沒有。** 判「沒有遠端」、讀盲判票、手冊與常數同步守衛都沿用既有做法。有兩處要點名:

- A1 是「用字串當暗號」的通道。
- A2 是失敗方向。

**4. 落點:八篇 lands_in 夠用,但做法 14 的寫回清單漏了 2026-12-06 修訂對 `pitfalls-code-loop` 的牽動,見 A3。**

## 不對齊

**A1 範圍預設值用「回傳 `(tip, None, 原因句)` 再靠比對字串」區分放行種類**

severity: minor
blocking: 否

引句:「成立時回 `(版本本身, None, <放行原因句>)`,原因句是一個新增常數 `_CODELOOP_NO_REMOTE_NOTE`」

引句:「check(`_codeloop_guard_verdict` 不帶範圍那段)看到原因句是這個常數時」

- 現有 `_codeloop_default_range` 靠起點的形狀分三種:`tip_sha` 代表沒有自己的改動(放行),`None` 代表算不出來(fail-open),字串代表真範圍。第三格 `_dnote` 只是放行時講的話。
  - file: `scripts/lumos:87814-87838`
  - file: `scripts/lumos:88262-88270`
- 新設計的回傳形狀 `(tip, None, note)` 跟「merge-base == HEAD」那條完全相同。check 與 `_kt_bj_segments` 因此得拿 `note == _CODELOOP_NO_REMOTE_NOTE` 當暗號,才分得出「沒有遠端」與「沒有自己的改動」。
- 這是第三個消費者(`_situation_rule_segments`)還得再認一次的字串相等通道。專案裡沒有先例,鄰居都靠起點或回傳值的形狀。
  - file: `scripts/lumos:80856-80874`
  - file: `scripts/lumos:81704-81720`
- 對齊做法:回 `(None, None, note)` 走既有的 `not mb` fail-open 那條,再把那條硬寫死的 `"算不出 merge-base"` 改成 `_dnote or "算不出 merge-base"`。
  - 現況 `_PUSH_START_UNKNOWN` 路徑已經回 `(None, None, why)`,check 卻丟掉 `why`。
  - 這樣 `_kt_bj_segments` 的「範圍 None」分支也有現成的 `_dnote` 可印。
  - 缺點是原因句要多一個通道,才能讓 `situation-rule` 的 rc 2 與 `--template` 的 rc 0 分得開。這個取捨請編排者判斷(⚠)。

**A2 判「沒有遠端」時 `git remote` 失敗的方向跟專案現有兩處相反**

severity: minor
blocking: 否

引句:「`git remote` 跑失敗(`_lens_git` 回 None 或 rc 非 0)當成有遠端、照舊換成這個 repo 的空樹」

- 專案裡讀 `git remote` 的現有三處,失敗一律當成「沒有遠端」(空清單):
  - file: `scripts/lumos:78014-78019`(`_codeloop_pass_choice`)
  - file: `scripts/lumos:62227-62228`
  - file: `scripts/lumos:67909-67910`
- 三處都是行內寫法,沒有共用函式。新設計再加第四處行內寫法,這一點跟鄰居一樣。
- 設計自己寫明失敗方向相反,理由是「放行是少查,不能因查詢失敗換來少查」。理由站得住腳,但同一個專案裡對同一個問題出現兩種失敗語意,下一個讀者會被絆到。
- 建議二選一:
  - 抽成共用小函式,例如 `_lens_remote_names(rr)` 回清單或 `None`(失敗),讓各呼叫端自己決定怎麼處理 `None`。
  - 或在 `_codeloop_pass_choice` 與新處的註解互相指向,講明為什麼方向不同。
- 現在是「結構對、錯誤處理不一致」,判 minor。若編排者認為這已構成「另一套判沒有遠端」,可升 major(⚠)。

**A3 做法 14 的寫回清單漏了 2026-12-06 修訂對 `Systems/pitfalls-code-loop` 的牽動**

severity: minor
blocking: 否

引句:「2026-12-06 修訂另補:兩份手冊〈合回主線再推〉的「main 某段整段沒有盲判票時沿用原分支同一段身分的票」與 [[Systems/棧別提問表態閘]] 講「目標分支整段沒票才沿用」的 WHY 改成逐格(做法 17);三篇 2026-12-06 議題照修法結案。」

- 做法 14 的修訂補充只列手冊與 `棧別提問表態閘`(都屬做法 17)。做法 15 的「沒有遠端放行」與做法 16 的「回第 ② 步」沒有指定寫進哪一篇。
- 需要寫進 `Systems/pitfalls-code-loop` 的有:
  - `_codeloop_default_range` 與 check 的出口家是這篇,第 112 行那條 WHY 要補「一個遠端都沒有時放行」。
    - file: `docs/lumos-toolchain-knowledge/Systems/pitfalls-code-loop.md:112`
  - 第 120、121 行兩條 PITFALL 的根因寫「遠端沒有主線時起點是空樹」,與新出口有交集(合成 repo 若完全沒有遠端,現在是放行不是空樹)。
    - file: `docs/lumos-toolchain-knowledge/Systems/pitfalls-code-loop.md:120-121`
  - 該篇另有講 `_FINISH_ORDER` 與 `_finish_order_hint` 的段落,要確認有沒有「回第 ③ 步」的舊說法。
    - file: `docs/lumos-toolchain-knowledge/Systems/pitfalls-code-loop.md`
- `棧別提問表態閘` 因為 `_kt_bj_segments`、盲判樣板、`_situation_rule_segments` 都是「沒有遠端」出口的消費者,也牽動。
  - file: `docs/lumos-toolchain-knowledge/Systems/棧別提問表態閘.md:94-96`
  - 第 94 到 96 行的 WHY 與「合約候選」那行寫的都是「整段沒票才沿用」,要一起改成逐格。
  - 第 95 行的合約候選綁 `t_blind_judge_follows_carried_branch`,逐格後語意要重核,不只改字。
- 建議在做法 14 補一句:`pitfalls-code-loop` 的 WHY 與 PITFALL 因做法 15、16 改寫,`棧別提問表態閘` 因做法 15、17 改寫。
- 八篇 lands_in 不需要另開新篇,也不必加篇。`每輪修補差異派工` 是兩份手冊的家,已涵蓋。

**A4 新守衛測試的形狀少了既有守衛的「改壞複本」對照**

severity: minor
blocking: 否

引句:「任一處(hint 或手冊)還含舊句「折入改了非簿記檔、或要再壓提交,回第」就紅並點名那一處。」

- 鄰居 `t_finish_order_docs_match` 除了正向比對,還有 ③④ 兩條「改壞複本」:少一步、對調兩步,確認守衛真的會紅。
  - file: `scripts/test_lumos.py:162494-162515`
- 新設計只講「含舊句就紅」,沒有指明「把手冊那句改壞、複本要點名」的負向案例。「圈號正規化成阿拉伯數字」是新的轉換邏輯,最容易靜默漂移。
- 建議照鄰居補兩條負向案例:
  - 手冊裡的句子少一個圈號數字或改錯數字,要紅。
  - hint 與手冊各自單獨改壞,要點名那一處。
- 這是「測試寫法跟鄰居不同」,不是結構問題,判 minor。

不對齊共 4 條,其中 major 0 條
