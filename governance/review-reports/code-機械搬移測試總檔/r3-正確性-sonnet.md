severity: major

## F1 改到測試分檔並把說明寫進入口的家,提交與推送的「每支檔有家」會擋下
severity: major
blocking: 是
依據: repro: `python3.14 scripts/lumos home check --staged --repo <夾具>`,以及同一夾具提交後的 `home check --diff HEAD~1..HEAD`(版本 98084454f)
```
夾具:Systems/A 的 about_code=src/a.py;Systems/T 的 about_code=scripts/test_lumos.py。
同一次改動:改 src/a.py、改一支測試檔、在 Systems/T 正文加一句。

== 改入口 (scripts/test_lumos.py)              staged rc 0 / range rc 0
== 改分檔 (scripts/lumos_tests/test_001_a.py)  staged rc 1 / range rc 1
擋下:這次提交有 1 條「每支檔有家」的新違規。
■ 這次寫了說明的節點,不是任何一支改動檔的家(1 篇):
  Systems/T(這次改的檔:src/a.py)
```
引句:「拿改到的檔去比筆記的地方,分檔都連入口一起比(_suite_home_keys)」

「寫回落點」這條路沒有認分檔。測試檔能當寫回落點的證據,靠的是「這次改到的測試檔」跟「那篇 about_code 列的檔」取交集,兩邊都只比原字面路徑:

- file: `scripts/lumos:66566`(`_nodehome_staged_route_tests`,提交前):分檔不在任何 about_code 裡,進不了候選。
- file: `scripts/lumos:66603`(`_nodehome_group_route_tests`,推送前):`group["paths"] & info["own"]` 對分檔是空的。
- file: `scripts/lumos:66815` 與 `scripts/lumos:66831`:交集為空就記 `route` 擋下。

實際會踩到的情境:修 `scripts/lumos`、在分檔補或改測試、把教訓寫進 `Systems/測試假綠形態` 或 `Systems/測試執行器`。這兩篇的 about_code 只列 `scripts/test_lumos.py`,拆檔前照規矩放行,拆檔後提交與推送都被擋。擋下訊息教的救法是把分檔加進 about_code,等於要逐支登記分檔。

圖譜 `Systems/bound-tests-gate` 那條 PITFALL 說分檔「都連入口一起比」,例外只列了選擇點與小改動判定,漏了這一處。

歸因:有證據的原有漏查(拆檔帶進來的缺口,不是這輪修補造成)。同一夾具在修前 e16a76a67 與修後 98084454f 都是「改入口 rc 0、改分檔 rc 1」。

## 三問

**① 原問題修好了沒:有行為證據。** 做法是修後測試配修前主程式(e16a76a67),再換回修後主程式跑同一支。

| 測試 | 修前 | 修後 | 對應 |
|---|---|---|---|
| `t_reread_fp_suite_parts_only_own_changes` | 2 過 4 紅:主線刪一支、改一支分檔、換範圍起點時指紋都變了 | 6 過 | 重讀指紋 |
| `t_suite_part_other_lookups_follow_entry` | 0 過 4 紅 | 4 過 | 殘留索引、事故觸發、加分、挑測試關鍵字 |

- 「主線多一支」那條在修前沒有紅在我印出的失敗清單裡,只有刪、改、換起點三種(另一條紅的是哪條由輸出的 4 條斷言計數可知,清單被我截掉前段,這一項未判定)。修後該條是綠的。
- 這裡的主線前進情境有把分支 rebase 到新主線(`_rfp_main_advance`)。
- 合併主線(不是 rebase)、分支改名分檔、分兩次推送這幾種先後,我沒另外實跑。

**② 正常、錯誤與相鄰路徑。**

- 算指紋、查大小、批次 diff、批次讀四處都走 `_note_reread_fp_walk_keys(…, base["raw"])`,取鍵一致(讀程式確認)。
- 保留案例在修後全過:`t_suite_part_homes_follow_entry` 7 過,`t_impact_reverse_lookup_scans_notes_once` 3 過。
- 快取 `_code_refs`:`_impact_reverse_lookup` 只有兩個呼叫端(`scripts/lumos:49730` 的離線建邊、`scripts/lumos:93326` 的 impact),同一個 Env 期間都沒有寫筆記,讀不到舊答案。這是讀程式判的。
- 把別的檔誤當分檔:前綴是 `scripts/lumos_tests/`,相近名 `lumos_tests_old` 有測試守住。
- 相鄰路徑裡不成立的就是 F1。

**③ 新發現的同一案例修前修後:** 見 F1,兩版結果相同。

## 搬移內容比對(自寫比對器,沒讀 `suite_split.py`)
比 98084454f 的總檔與 e149d02f6 的入口加 142 個分檔:

- 舊檔 8,423 個最外層單位,扣掉留在入口的 103 個後剩 8,320 個,與分檔依檔名順序串起來逐一相同。
- 非空行 217,611 行照順序相同,入口沒有新增行。
- `t_` 開頭的定義兩邊各 5,270,`--list` 兩版都是 5,270。
- 142 個檔頭同一種形狀。
- 入口與分檔之間沒有同名的最外層綁定。

## 沒驗的範圍
- 沒跑整套測試。
- 派工詞說作者的 pitfalls 表態會附在尾端,我這份沒收到,表態對錯未判定。
- 證據包沒有任何條目,沒有誤報要標。
- 回頭條件:圖譜裡沒有 `when-symbol`、`when-test`、`when-gone`、`when-changed` 指到測試總檔或分檔的條目(用 grep 查)。

## 固定席
- **bound-tests-gate**:合約「綁定的合約測試紅就擋」不受這次修補影響,只動了挑測試關鍵字與指紋取鍵。它的 PITFALL 敘述比實作滿,見 F1。
- **測試分檔工具**:搬移結果照原順序、內容不變,上一節獨立驗過。
- **pitfalls-code-loop**:殘留升高風險改為分檔連入口比,修前紅、修後綠。
- **lumos-cli-read**:search 的排除規則沒被這次改動碰到。
- **guard-kill**:rc 與 JSON 輸出路徑沒改。殺傷力配方裡沒看到以測試總檔為目標的。
- **lumos-cli-lifecycle**:re-inject 沒被碰到。
- **loop-convergence-recording**:改動不經記帳路徑。
- **測試假綠形態**:新增的兩支測試有前置斷言,修前確實會紅。這篇本身是 F1 會擋到的寫回落點之一。
- **只列名的其餘節點**(測試執行器、design-loop、各計劃等):沒有逐篇讀。其中測試執行器受 F1 影響,其餘未判定。

## 清理
- 我的臨時目錄 `/tmp/lumos-seat-work/code-機械搬移測試總檔/正確性-sonnet` 已刪。
- 第一次跑修前紅燈測試時沒有改 TMPDIR,測試保留了一份現場:`/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-_6yvp_ze`。它是我這席產生的,但在指定可刪範圍之外,我沒刪,請編排者處理。
- 工作目錄 `git status` 仍是開始時那 6 筆未追蹤項目。

最高等級:major
