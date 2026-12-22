severity: major

我逐 hunk 讀完 diff,在臨時副本上跑過 `t_sd_category`、`t_spec_decisions`、`t_tq_guard_presence`、型錄統計與文件同步測試,都是綠的。依派工詞,下面三條能帶引句的疑慮都已交上。副本已用指定的字面指令刪掉,repo 沒動。

### F1 細節出處檢查與規格閘的舊 WHY 沒作廢,和新行為正面相反
severity: major
blocking: 是
引句:「先問的題就是那位 AI 寫的前五個,工具不排序、不核對反例,測試寫死的值接在後面」
file: `docs/lumos-toolchain-knowledge/Systems/細節出處檢查.md:45`
依據: repro: `grep -n "不排序\|量過的原文\|照它寫的順序" docs/lumos-toolchain-knowledge/Systems/細節出處檢查.md docs/lumos-toolchain-knowledge/Systems/規格閘.md`
```
細節出處檢查.md:6   responsibility: …照它寫的順序再接寫死的值挑最多五題問人…
細節出處檢查.md:45  WHY:先問的題就是那位 AI 寫的前五個,工具不排序、不核對反例…[test:t_spec_decisions_merged]
細節出處檢查.md:46  WHY:請 AI 列決定的那兩句提示是量過的原文,改一個字那份數字就不算數;兩句原文不動…
規格閘.md:539       …2026-12-17 起決定照那位 AI 寫的順序、不排序…
```
1. 這次 diff 把兩句提示整個換掉。`t_spec_decisions_before_material` 與 `t_spec_decisions_after_material` 的雜湊也改成 12-21 的新提示。
2. 挑法也改成「六類各先佔一題」。`t_sd_category_order` 驗的就是工具會重排:輸入 A B C D E F G,先問的是 A B C D G。
3. 同一篇 `細節出處檢查` 在這次新增了「先逐類掃六類…」的 WHY。舊的第 45、46 行沒標 `[status:superseded]`,也沒寫 `[被取代:]`。
4. 結果是同一篇筆記同時寫「工具不排序」和「每類先挑一題」,頭欄 `responsibility` 還是「照它寫的順序」。
5. 三個月後的接手者讀第 46 行,會以為提示是「量過、不准動」,可能把新提示改回舊版。這和已通過的計劃 d1 相反。
6. 這是現況斷言錯了,不是歷史數字過期。這幾行在 diff 裡只出現在上下文,沒被改。
7. 程式註解 `scripts/lumos:21144` 也還寫「照它寫的順序先問前五題」,不在我審的這包,請那位審查員核對。

### F2 六類狀態把已回答的題也算進「有 N 題」,但沒有測試守這一點
severity: minor
blocking: 否
引句:「**一類的狀態**:有 N 題(N 組的第一列標這一類)」
依據: repro: 在副本把 `_sd_view` 的 `"scan": _sd_scan(cur, groups)` 改成 `_sd_scan(cur, [g for g in groups if g["id"] not in said])`,再跑 `python3.14 scripts/test_lumos.py -k t_sd_category`
```
35 passed, 0 failed
```
1. 這樣改後,人答完「權限」那題,六類狀態會從「有 1 題」變成「沒掃」。這是誤導,因為那類明明掃過。
2. `t_sd_category_order` 只在回答之前檢查 `_sdc_scan`。回答之後只檢查 `ask` 的名單,不看 scan。
3. 程式現在是對的,只是沒有測試守它。
4. 要補的案例:回答權限那題之後,scan 仍是「有 1 題」。

### F3 計劃預期值表 S15 那列,和 `t_sd_category_asked` 實際跑的情境對不上
severity: minor
blocking: 否
引句:「| S15 | 動工前清單 7 題、前五題裡權限那題後來有人回答 | 寫完後材料判問過的仍是原本那五題,第 6 題不算問過 | AI 補的決定第 5 點 |」
依據: file: `scripts/test_lumos.py` 的 `t_sd_category_asked`(見 diff 第 1465 行 `權限 if i == 6`):權限在第 6 題,被回答的是第 1 題,預期「第 6 題算問過、第 5 題不算」。
1. 表上寫的是「權限在前五題、後來被回答」,測試跑的是另一個情境。
2. 兩者在表上看起來互相矛盾。
3. 表上那個情境(權限在前五題內被回答)沒有測試。
4. 我手動推算,現在的實作對那個情境給的答案是對的。

### 其他逐項判定
- **測試改壞實驗**:
  - 「每類先佔一題」改成照 AI 順序:`t_sd_category_order` 會紅,不用再跑。
  - tried 上限、未決顯示成等價、tool_mark 存成人標記、presence-only 的 `assertTrue(x != null)` 判成有值以外:各有明確斷言卡住。
  - 實跑 `rows.setdefault` 改成「留最後一筆」:`t_spec_decisions_record_checks` 紅。
  - 改 `_sd_unanswered` 的挑法:S15 的測試會紅。
  - 只有 F2 那一處照綠。
- **效能測試 S12**:1999 句實測只切句 0.008 秒、判讀 0.012 秒,門檻因下限 0.05 秒由下限決定。只抓得到明顯的平方級退化,不算洞。
- **既有測試改預期**:
  - 提示雜湊改新值,內容另有 `t_sd_category_prompt` 守。
  - 回傳值多一欄,是形狀改動。
  - 第 4 層那一列從「反證」改成「未決」,是因為夾具沒附 tried。附了 tried 的「反證」路徑由 `t_choice_layer_equiv_evidence` 的對照案接手。
  - 沒看到順手放寬的斷言。
- **空清單與舊格式**:
  - `{"items":[],"none":[六類]}` 我手動跑過,六類都印「這類沒有」。
  - 舊陣列、12-17 格式的清單檔、剛好 2000 句都有測試。
  - `{"items":[], none 非空}` 這個正向案例沒有測試,但程式行為是對的。
- **第 4 件措辭**:
  - 我掃過 `skills/` 與 `docs/`,沒有留下要 AI「讓測試過」的派工句。
  - `scripts/lumos` 的 69778、107991 行是檢查說明,不是派工詞。
  - `scripts/lumos` 的 19229、94060 行寫「把測試做綠/修綠」,在另一包,不算本包問題。
  - `skills/lumos-project-notes/reference.md:709` 的「把紅燈 stub 填到綠」是填測試骨架,不是修錯,給不出失敗場景,不標。
- **文件字樣對照**:
  - 「未決」「這類沒有」「沒掃」「沒掃齊」「工具標記:…人:…」「工具的標記是…」,以及欄位名 `tried`、`tool_mark`、`category`、`none`,都跟 `scripts/lumos` 實際印的一致。
  - 推送前掛鉤放行轉印的正則含「提醒」,新提醒行過得去。
  - 計劃條款引用的測試名全部存在。
  - 六篇改動的筆記 `lumos lint` 都是 0 問題。
- **固定席筆記**:這次沒附,不需逐條答。
- **鎖檔**:`/Users/enzo/.cache/lumos/dispatch-lens/04639a0c…json.warming` 我查時已不存在,我沒碰它。

總結:最高等級 major。
