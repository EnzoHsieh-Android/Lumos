severity: major

**1. 範圍 4 沒列 Systems 筆記,S6 掃的範圍比現有守衛窄**

severity: major
blocking: 是。實作者照清單改完、S6 綠了,現況筆記仍寫著推送前要輕量審。

引句:「4. 說明文字:紀律區塊的範本與兩份專案說明檔、設計審手冊與範本、代碼審手冊、指令手冊、指令參考、心智模型一起改,不留舊規則。」

- 現有的手冊守衛 `_nogo_manual_lines` 連 Systems 筆記一起掃,只排除 Projects、Issues、Verification。S6 改成只掃「範圍 4 列的檔與主程式」,這支守衛又會隨規則刪掉,之後沒有東西盯 Systems。
- file: `scripts/test_lumos.py:93345`
- 舊規則還寫在這些地方:
  - file: `docs/lumos-toolchain-knowledge/Systems/規格閘.md:32` KEY 行寫推送前要一筆輕量設計審。
  - file: `docs/lumos-toolchain-knowledge/Systems/規格閘.md:33` 留痕欄位仍列略過數與略過清單。
  - file: `docs/lumos-toolchain-knowledge/Systems/規格閘.md:261` 整段「不做清單不算進關鍵字」,其後多條 WHY、PITFALL 同主題。
  - file: `docs/lumos-toolchain-knowledge/Systems/design-loop.md:50` KEY 行寫略過了危險詞要走 light 審。
- `lands_in` 列了這兩篇,但全篇沒說哪些行要刪、哪些要標 `[status:superseded]` 加 `[被取代:]`。
- 主程式另有一種說法是「不做清單裡被跳過的危險詞」(留痕過期訊息)。只比「略過了危險詞」的 S6 測試抓不到它。
- file: `scripts/lumos:18552`

**2. ⚠ 刪測試後,筆記裡的 `[test:]` 會懸空,推送會被擋,設計沒提(沒有實跑)**

severity: major
blocking: 是。照設計刪完測試、回寫 Systems 筆記後,推送過不了,設計沒給處理法。

引句:「5. 測試:只守這條規則的刪掉」

- 本 repo 設 `note_shape.test_refs: block`。
- file: `.lumos/config.json:30`
- 只要碰到某篇的內文或摘要,整篇舊行上的 `[test:]` 都要指得到真測試。
- file: `scripts/lumos:67657`
- 我用指令掃出 `[test:]` 名字帶 `nogo` 或指紋守衛的引用數:
  - `Systems/規格閘.md` 15 個名字。
  - `Systems/design-loop.md` 3 個,`Systems/lumos-cli-read.md` 1 個。
  - `Projects/規格閘不把不做節的詞算進風險_計劃.md` 48 個(status doing)。
  - `Projects/規格閘四個卡點修補_計劃.md` 1 個,是標 `[keeps]` 的 `t_prepush_nogo_light_review_required`。
- 這些名字不是每支都會刪(有些改寫保留),實際懸空數以刪完為準。
- 設計需要寫明:刪掉的測試改成 `[test-gone:名稱@提交]`;PITFALL 另補 `[防回歸:]` 或 `[repro:]`;哪幾篇要改。
- 沒碰到的筆記不擋,但 doctor S20 會長期列出。

**3. 原計劃的狀態、決策、回頭條件沒有收法,「不做」還擋住了它**

severity: major
blocking: 是。原決策仍標有效,下一個接手的人會照它把輕量審補回來。

引句:「- 不改歷史計劃、審查卷證與治理帳的舊紀錄。」

- 原計劃仍是 `status: doing`。
- file: `docs/lumos-toolchain-knowledge/Projects/規格閘不把不做節的詞算進風險_計劃.md:3`
- d1「略過了危險詞要一筆輕量設計審」仍是 `valid: true`。
- file: `docs/lumos-toolchain-knowledge/Projects/規格閘不把不做節的詞算進風險_計劃.md:25`
- 專案規定 `decisions:` 裡的決策可以挑戰程式碼,程式違反就照決策修。
- `REVISIT:2027-03-15` 要人數 `nogo-light-review-missing` 擋下事件,撤掉後到期仍會被唸。
- file: `docs/lumos-toolchain-knowledge/Projects/規格閘不把不做節的詞算進風險_計劃.md:185`
- 設計只處理了另一篇計劃的 d3。下列都要寫明:
  - 原計劃用指令把 d1 作廢、關掉兩條 RETIRE-IF 與那條 REVISIT、改狀態。
  - `Projects/雙向門放行_計劃` 摘要與正文裡「推送前要輕量審」的敘述。
  - `Projects/到期回頭條件清理後續_計劃` 第 1 項記成已做。
- 「不改歷史計劃」要改成只指舊紀錄本文,不含決策與狀態欄位。

**4. 未結的 Issue 沒收**

severity: minor
blocking: 否。不影響程式行為,只會留下一張無法重現的未結單。

引句:「連同它的 -std 出口、擋下事件與「不走全套的計劃也重判一次」那條路」

上面這句內含引號,改引下一行:

引句:「2. 推送前:拿掉「略過了危險詞要一筆輕量設計審」整道檢查」

- `Issues/輕量設計審紀錄只在本機帳乾淨clone推送誤擋` 仍是 `status: open`,撤掉整道檢查後它描述的誤擋不再存在。
- file: `docs/lumos-toolchain-knowledge/Issues/輕量設計審紀錄只在本機帳乾淨clone推送誤擋.md:3`
- 它的「怎麼繞」與「什麼條件算修好」都會變成錯的指示。設計應寫明用什麼狀態結掉。

**5. 「借這條規則當情境」的測試清單漏列**

severity: minor
blocking: 否。設計已要求逐支寫下守什麼,代碼審還有一次攔截機會。

引句:「借這條規則當情境、實際守別的東西的(git 替身與 grafts、帳只讀一次、零寬字元測試的第三段)改用別的情境留下來」

- `t_nogo_shared_helpers_used` 名字帶 nogo,實際守 `_under_root` 是唯一接路徑寫法、`_prov_read` 共用雜湊。它的第⑤項依賴要刪的 `_nogo_is_arch_seat`。`Systems/design-loop.md` 第 92、209 行綁著它。整支當成規則測試刪掉,路徑守衛就沒了。
  - file: `scripts/test_lumos.py:92901`
- `t_prepush_spec_gate_done_stale_still_checks_nogo` 的第②段守「done 計劃過期只提醒」,範圍 2 明說這行為要保留。
  - file: `scripts/test_lumos.py:126805`
- `t_scope_marker_parsed_and_stripped` 直接讀 `j["nogo_skipped"]` 並傳給 `_clause_block_sha`,拿掉參數後會紅。
  - file: `scripts/test_lumos.py:182119`

**6. 英文版文件沒點名**

severity: minor
blocking: 否。S6 若照現有守衛掃英文說法會抓到。

引句:「指令手冊、指令參考、心智模型一起改」

- `docs/mental-model.md` 第 187 行的圖片替代文字與第 190 行正文、`docs/command-reference.md` 第 70 行也寫著這條規則。
- file: `docs/mental-model.md:187`
- S6 要明寫中英兩種說法都掃。兩張規格閘 SVG 圖我 grep 過,沒有這條規則的字。

**7. 消費專案已注入的紀律區塊沒有交代**

severity: minor
blocking: 否。舊文字只會多叫人做一次審查,方向偏嚴。

引句:「紀律區塊的範本與兩份專案說明檔」

- 範本改了之後,消費專案的 `CLAUDE.md` 與 `AGENTS.md` 要重新注入才會更新。在那之前仍寫「推送前要一筆輕量設計審」,而工具已經不查。
- file: `scripts/templates/graph-discipline.md:90`
- 設計應寫一句:合併後要不要通告各消費專案更新。

**8. 撤除條件沒有量法,也沒有回頭日期**

severity: minor
blocking: 否。不影響實作,但這條條件不會有人回頭看。

引句:「RETIRE-IF: 撤掉之後六個月內,有 3 份以上計劃只因為」

- 撤掉後留痕不再有略過欄位,門的訊號也只記行號與詞,不記在哪一節。「只因為不做清單」要靠人重掃。
- 專案鐵則 4 要求這類條件另立帶日期的 `REVISIT:` 行並寫明怎麼數,本篇沒有。

**各節**

- 白話、為什麼、用詞、需求原話:已讀,無 finding。789 筆與 551 篇兩個數字我沒有重量。
- 舊否決比對、做法、驗收條款、預期值表、依據來源、回退、天花板:已讀,除上列外無 finding。

**實務隱患的風險類**

- 併發:無,只刪讀帳與判定路徑,沒有新寫入。
- 效能:無,少掉快照重讀與輕量審查表。
- 資源:無,沒有新的檔案或程序。
- 回滾:撤除期間寫的低風險留痕本來就沒有危險詞,舊版算出的指紋相同,設計的說法成立(讀程式判斷,沒有實跑)。若照第 2、3 條改了筆記,還原功能提交會一併還原。
- 遷移順序:刪測試與改筆記綁定要在同一次推送(見第 2 條)。
- 守衛面:判定方向變嚴,同意設計的說法。

**沒做的事**

- 第 2 條原本要在臨時複製品實跑 `note-shape` 確認,那條指令沒有執行,目錄也沒建出來,沒有需要清理的東西。結論來自讀 `scripts/lumos` 與設定檔。
- 沒有跑任何測試。

總結:最嚴重是 major,blocking 3 條(Systems 筆記沒列進範圍且 S6 掃不到、刪測試後筆記綁定懸空會擋推送〔⚠ 沒有實跑〕、原計劃決策與回頭條件沒收),另有 5 條 minor。
