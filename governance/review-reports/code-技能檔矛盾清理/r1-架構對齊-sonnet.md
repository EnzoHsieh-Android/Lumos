severity: minor

## F1 讀 history.md 的測試沒把它列進來源檔守門
severity: minor
blocking: 否
引句:「ht = (repo / "skills" / "lumos-code-loop" / "history.md").read_text(encoding="utf-8")」
file: `scripts/test_lumos.py:79513`
說明:同檔的慣例是,測試要讀的技能檔先逐一列進 `_need_src` 或存在性判斷,缺了就記成略過。三支測試新讀 `history.md`,守門清單卻沒跟著加:
- `t_data_state_lens_doc_sync`:存在性判斷仍只有 `(ref, skill, tpl)`。
- `t_skill_entry_pages_no_dated_history`(約 81243 行):只列兩支 SKILL.md。
- `t_toolchain_lens_scope_doc_sync`(約 122020 行):沒列 `history.md`。

結果是缺這支檔時會直接丟讀檔例外,跟鄰居的行為不同。
依據: file: `scripts/test_lumos.py:146`

## F2 計劃寫的落點跟實際寫入現況的筆記不一致
severity: minor
blocking: 否
引句:「  - Systems/每輪修補差異派工」
file: `docs/lumos-toolchain-knowledge/Projects/技能檔矛盾清理與拆檔_計劃.md:11`
說明:⚠ 交編排者。專案規定 `lands_in` 寫現況落在哪幾篇。計劃只寫 `Systems/每輪修補差異派工`,但描述這次新編排的 WHY 行(舊制只放 `history.md`、凍結指令只寫一處)落在 `Systems/pitfalls-code-loop`。前者只多了一條 `verified_by`。這個計劃還有後兩段沒做,可能之後才補寫。
依據: file: `docs/lumos-toolchain-knowledge/Systems/pitfalls-code-loop.md:146`

## F3 代碼審參考檔的現行段落還留著一條退場紀錄
severity: minor
blocking: 否
引句:「> ⛔ `lumos mutate` 已退場(2026-08-26 建了沒人跑批次裁定:」
file: `skills/lumos-code-loop/reference.md:71`
說明:本次定下的做法是停用流程與經過搬進 `history.md`,參考檔只留現行規則。這一條帶日期、裁定經過與撿回方式的退場紀錄仍留在現行步驟裡,屬於沒搬乾淨。設計審那支在同類位置只留一句「已移到 `history.md`」。
依據: file: `skills/lumos-design-loop/reference.md:98`

## F4 圖譜筆記技能仍用舊編排,跟計劃「各技能」的寫法對不齊
severity: minor
blocking: 否
引句:「2. 搬舊制:停用的流程與事故經過從現行章節移到各技能的 `history.md`,入口頁與附檔只留規則與一句原因。」
file: `skills/lumos-project-notes/reference.md:1356`
說明:⚠ 交編排者。條款 S1 與本次題目只要求兩支迴圈技能,那兩支已照做。但計劃範圍第 2 點寫的是「各技能」,而 `lumos-project-notes` 這次也改了參考檔,舊制仍留在它的「歷史與停用」章。現在專案裡同時有兩種放法。若第二段會處理,或確定只限迴圈技能,就不成立,只需把範圍第 2 點的字改準。
依據: file: `skills/lumos-design-loop/history.md:1`

## 三問

**1. 分層與依賴方向:一致。**
- 兩支迴圈技能都把 `history.md` 放在技能資料夾裡,跟 `reference.md`、`templates.md` 同層。
- SKILL.md 直接指過去,只隔一層;參考檔開頭也都有一句指路(`skills/lumos-code-loop/reference.md:14`、`skills/lumos-design-loop/reference.md:4`)。
- 兩支的「再深一層」表都有對應列(`skills/lumos-design-loop/SKILL.md:82`、`:84`)。
- 歷史檔不回頭當現行依據,開頭寫明以現行檔為準。
- 落點筆記的小落差見 F2。

**2. 命名與錯誤處理:大致一致。**
- 檔名兩支相同。
- 段名沿用原段名,「歷史與停用」「入口頁舊版全文(去時效前)」照搬。
- 指路測試把 `history.md` 併進既有的檔名清單與正則(`scripts/test_lumos.py:12168`),沒有另寫一套。
- `ht[max(cut, 0):]` 搭配前置檢查,跟原本的切段寫法相近。
- 兩份歷史檔的標題與目錄樣式略有不同,但各自跟自己的 `reference.md` 一致,不列。
- 唯一不齊的是來源檔守門,見 F1。

**3. 第二種做法:迴圈技能這邊沒有引入。**
- 兩支都從 `reference.md` 的歷史段搬成 `history.md`,入口頁舊版全文也一起搬。
- 參考檔沒有留第二份,`t_skill_entry_pages_no_dated_history` 有守。
- 凍結指令收成只在入口頁寫一處,測試與 `scripts/lumos` 的註解同步改了。
- 剩下的不齊是 F3 的一條殘留,以及 F4 的非迴圈技能仍用舊放法。

不對齊共 4 條,其中 major 0 條。

我只讀了 `r1-snapshot-a.patch` 和 repo 現行檔,沒有跑測試,沒有建臨時目錄,也沒有改任何檔。同資料夾另有 `r1-snapshot-b.patch` 與 `r1-snapshot.patch`,不在指派的材料內,沒有看。
