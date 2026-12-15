severity: major

## 發現

### F1 規格閘與 spec-trace 的「回傳碼不變」測試抓不到回傳碼被改壞
severity: major
blocking: yes
引句:「規格閘把摘要算進回傳碼 → 比對那條紅」
依據: repro: 在修後版本的副本上加兩行改壞,跑 `python3.14 scripts/test_lumos.py -k spec_origin`
```
改壞一:_spec_gate_front 裡,_so_gate_line 之後、_spec_gate_pending 之前加  if "## 需求原話" in text: return 1
改壞二:cmd_spec_trace 結尾  return 1 if untagged else 0  改成  return 1 if (untagged or origin) else 0
-k spec_origin  →  282 passed, 0 failed
(只跑 -k spec_origin_gate_rc_unchanged  →  6 passed, 0 failed)
在一份原本通過的計劃(帶〈需求原話〉、依據來源與範圍都齊)上跑:
原版  spec-gate D_計劃 --no-run → rc=0   spec-trace D_計劃 → rc=0
改壞版 spec-gate D_計劃 --no-run → rc=1   spec-trace D_計劃 → rc=1
```
- 被守的是 S12「維持沒有這段摘要時的回傳碼」,也就是這支指令對外的主要承諾「不改任何一道閘的回傳碼」。
- 測試 `t_spec_origin_gate_rc_unchanged` 的夾具在有、沒有原話兩種情況下,規格閘都回 1(缺依據來源就先被擋),spec-trace 也都回 1(S2 沒標)。基準本來就是 1,所以「把某個條件改成回 1」永遠比不出差別。
- 測試註解宣稱的翻紅釘「規格閘把摘要算進回傳碼 → 比對那條紅」,實測不成立。
- 要真的守住,夾具得有一份規格閘與 spec-trace 本來都回 0 的計劃,再比兩邊的回傳碼。
- 歸因:有證據的原有漏查。修前 `1a624c801f3f` 的測試夾具逐行相同,同一個改壞在修前版本上也是 6 passed, 0 failed。

### F2 只查「這次改到的檔」的舊版,這個決定沒有測試守
severity: minor
blocking: no
引句:「改動前的程式只查這次改到的檔,不查整個專案」
依據: repro: 把 `_so_scan` 裡 `_so_scan_old` 的檔案清單從 `ch[1]` 改成起點那一版的全部檔(`git ls-tree -r --name-only <base>`),再跑三支相關測試
```
-k spec_origin_values_listed        → 11 passed, 0 failed
-k spec_origin_symbol_in_old_code   → 3 passed, 0 failed
-k spec_origin_only_changed         → 3 passed, 0 failed
行為差異(舊版有一支沒被改到的 Const.kt 寫了 "E999",新測試斷言 "E999"):
原版  ask=['E999']  from_old=[]
改壞版 ask=[]       from_old=['E999']   (被當成舊程式裡就有,不問人)
```
- 這是計劃〈AI 自己補的決定〉第 2 點,細節出處檢查筆記的 WHY 把它綁在 `t_spec_origin_values_listed`,但那支測試的夾具沒有「舊檔沒被改到卻含同一個值」的情形。
- 它的設計理由「查整個專案幾乎每個數字都找得到巧合」正是這個改壞會帶來的後果。
- 歸因:有證據的原有漏查。修前版本同一個改壞也是 11 與 3 支全綠。

### F3 規格閘摘要的題數漏算「降級」那段,測試照綠;驗證紀錄「逐一改壞都會紅」不成立
severity: minor
blocking: no
引句:「把 111 道檢查逐一拿掉或改壞,對應的測試都會紅」
依據: repro: 把 `_so_gate_line` 的 `n = len(ask)+len(rest)+len(degraded)` 拿掉 degraded,跑 `-k spec_origin`
```
-k spec_origin → 282 passed, 0 failed
夾具:舊版有 "# order",新測試斷言 "# less ice"(固定考題「#」)
原版  [spec-gate] 細節出處: …還沒有人確認的值 1 題
改壞版 [spec-gate] 細節出處: …還沒有人確認的值 0 題   (spec-origin 本身仍列出降級的「#」)
```
- 固定考題「#」正是原型漏掉的那一個,規格閘那一行卻會印「0 題」,看起來像沒事。
- 同一組實驗裡,F1 與這條共有至少三個改壞照綠,驗證紀錄那句因此說過頭。
- 歸因:有證據的原有漏查。修前版本的 `_so_gate_line` 已經這樣算,測試也沒守。

### F4 手冊與計劃講的「會讓風險變高的字」不實
severity: minor
blocking: no
引句:「但原話有付款、刪除、寄送這類字時,計劃可能從風險低變成風險高、要改走設計審」
依據: repro: 一份風險低的計劃(四類已排除、條款綁 t_ok),只換〈需求原話〉那一句,各跑 `spec-gate <計劃> --no-run`
```
付款 / 付費 / 刪除 / 刪除資料庫 / 刪掉訂單 / 寄信給客人 / 通知客人 → 計劃風險: 低
扣款 / 退款 / 金流 / 寄送 / DROP TABLE → 計劃風險: 高
```
- 設計審技能、設計審子手冊與計劃〈不做〉都用「付款」「刪除」當例子,實際上這兩個字不會讓判門變嚴,只有「寄送」會。
- 後果只是照字面預期錯誤,沒有擋錯或放錯,所以是措辭精度。
- 歸因:有證據的原有漏查(文字在修前就是這樣)。

### F5 設計審排乾步驟會對逐字原話報模糊措辭,手冊沒講要豁免
severity: minor
blocking: no
引句:「掃出的類別歸編排者排乾,派工詞明寫「此掃描可及類別,席位不得報」」
依據: repro: `lumos prose-lint docs/x-knowledge/Projects/V_計劃.md`,計劃的〈需求原話〉寫「大概每頁五十筆左右,適當地加個符號,盡量快一點,視情況而定,必要時 TBD」
```
提醒:掃到 4 處模糊措辭(V_計劃.md),不擋任何事(rc 仍是 0)
  第 11 行 「盡量」 / 「大概」 / 「視情況」 / 「必要時」(都在〈需求原話〉那一行)
```
- 設計審流程要求編排者把掃到的措辭排乾,而〈需求原話〉要求逐字貼人說過的話。
- 照做的人要嘛改寫原話,讓原話不再是原話,要嘛不知道該不該放行。
- 兩份手冊都沒有講「〈需求原話〉不算進排乾」。⚠ 沒實跑完整設計審迴圈,只確認 prose-lint 會掃到原話。
- 歸因:未判定。

### F6 指令索引為了塞進字數上限,順手刪掉一句探針驗出來的守規矩句子
severity: minor
blocking: no
引句:「改 code 前跑 `lumos impact --file <檔>`;不解釋可以,不查不行。」
依據: file: `skills/lumos-project-notes/commands/INDEX.md:3`(修後版本的〈三、三條不變的規矩〉第 1 條已不含這句;主線 `087cd5bac` 有)
- 這句出自 `Verification/2026-08-22_指令索引與情境探針.md`:「直接改,不用解釋」是探針第一輪沒過的破口,補了這句才 12/12。
- 這次為了把新增的一列塞進 4500 字上限(主線與修後都剛好 4499),同時刪掉這句,還縮了規格閘列、舊句檢查列的說明。計劃與筆記只提「要先縮別的句子」,沒講砍的是哪些。
- SKILL.md 與 reference.md 仍有同一句,所以不是整個消失。
- 歸因:有證據的原有漏查。修前 `1a624c801f3f` 的 INDEX 已經沒有這句,不是這輪修補造成的。

## 三問

①原本的問題修好了嗎:
- 這一席不看程式本體,只看測試、手冊與筆記。
- 手冊第 05 子手冊的範例(兩個節加三列舉證)原樣貼進臨時 repo 跑過:S1 人說的、S3 原本就這樣、S2 條款自己沒另寫一列所以是 AI 補的,跟手冊文字一致。
- 另跑了 `--answer v-… --quote="…" --as-is`:寫進 Q2、題數歸零、spec-trace 與規格閘照印出處,與手冊相符。

②修補處的相鄰路徑還成立嗎:
- 修補新增的 `t_spec_origin_screen_details`、`outer_limits`、`more_asserts` 等逐支看過。
- 夾具都是自編例子,沒有今天日期或跨午夜的依賴。S8 的 20 秒測試在負載約 8 下實測 2.4 到 6.1 秒,離內部 15 秒上限有餘裕。
- 唯一的缺口是 F1 與 F3:規格閘與 spec-trace 的回傳碼比對本來就是空的。
- 規格閘、spec-trace、spec-origin 在計劃有、沒有兩節兩種情況下輸出與回傳碼都跑過,沒找到會改到回傳碼的現行路徑。
- 規格閘與 spec-trace 的執行沒有寫任何帳(`.governance-log.jsonl` 筆數前後不變)。

③新發現的同一個案例,修前與修後各是什麼結果:
- F1、F2、F3、F6 在 `1a624c801f3f` 與 `84c90b850817` 的結果相同,都是原有漏查。
- F4 的文字在兩版都一樣。
- F5 是跨兩份手冊的相互作用,未判定歸因。

## 固定席

- `lumos-cli-read.md`(search 排除 superseded 的合約):這份改動沒碰 search,不受影響。
- `guard-kill.md`:不受影響。
- `pitfalls-code-loop.md`:不受影響。
- `bound-tests-gate.md`:不受影響。
- `lumos-cli-lifecycle.md`(re-inject 保留 sentinel 之外的內容):不受影響。
- `測試假綠形態.md`(還原翻紅釘要配前置斷言證明現場成立):會被 F1 點到。S12 測試的翻紅釘註解沒有前置斷言證明基準回傳碼不是 1,正是這篇講的假綠形態。
- `design-loop.md`:設計審技能與子手冊新加的段落本身不改處置閘,不受影響,但 F5 的豁免問題落在這條流程上。
- `loop-convergence-recording.md`:不受影響。

整份最高等級:major
