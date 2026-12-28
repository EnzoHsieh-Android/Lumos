severity: major

跟改動前的主程式比過:有一個會讓整份報告當掉的輸入,一個讓規格閘少報題數的輸入,另有幾處舊計劃的輸出不再逐字相同。重現用的是臨時 git repo,裡面只有 `docs/x-knowledge/Projects/P_計劃.md`;我的臨時目錄已刪。

## F1 兩列只差空白(或兩條條款句子相同)時,`spec-origin` 直接 KeyError 當掉,規格閘整行問人摘要消失
severity: major
blocking: 是
依據: repro: `LUMOS_EXPECTED_SOURCE_SINCE=2026-12-01 python3.14 scripts/lumos spec-origin P_計劃`(另跑一次 `spec-gate P_計劃`);計劃 created 2026-12-16,S1 底下兩列 `| S1 | 第 1 頁 | 列出 400 元 | AI 定:沒選「80 筆」,一頁看得完 |` 與 `| S1 | 第1頁 | …同上 |`
```
File "scripts/lumos", line 23475, in _es_queue
    left = [r for r in src["rows"] if r["kind"] in ("ai", "ask") and not (r["said"] and r["said"]["q"])]
KeyError: 'said'
--- spec-gate:
[spec-gate] 細節出處: 算不出來(KeyError: 'said');來源欄這次沒讀成;不影響規格閘的結論
```
引句:「_es_fill(rr, rel, out)」
引句:「四格一模一樣的兩列當成同一筆」

- **原因:** `_es_view` 用原始四格當去重鍵,題號 `t-` 卻用去掉空白後的內容算(`scripts/lumos:23330` 一帶)。兩列鍵不同、題號相同,`now = {r["id"]: r …}`(`scripts/lumos:23352`)只留後一列,前一列就沒有 `said`。
- **另一種觸發:** S1、S2 兩條條款句子相同,各有一列一樣的 `待問:` 列。題號不含條款編號,我實跑過,一樣當掉。
- **影響:** 這份計劃的所有題目都出不來,改動前照常出題。`_sd_points`(choice-points)也呼叫 `_so_report`,推斷同樣受影響,這一條沒實跑。
- **最小修法:** 去重鍵與題號用同一組內容(題號含條款編號、鍵同樣先去空白);`said` 逐列掛,不要經過以題號為鍵的 dict。

## F2 AI 定的列裡的值從規格閘的題數消失,只有這種值時印「還沒有人確認的值 0 題」
severity: major
blocking: 是
依據: repro: 同 F1 的計劃只留第一列,新舊兩支主程式各跑 `spec-gate P_計劃`
```
OLD: …預期值表裡還沒有人確認的值 1 題(動工前先問:lumos spec-origin 'P_計劃';只提示不擋;…
NEW: …[spec-gate] 細節出處: 條款 1 條,誰定的看來源欄那一段;還沒有人確認的值 0 題(動工前先問:…
     [spec-gate] 來源欄(只記、不擋): AI 定 1
```
引句:「occs, whole = [], {no for r in (rep["src"] or {"rows": ()})["rows"] if r["kind"] in ("ai", "ask") for no in r["lines"]}」

- **原因:** `_so_occs` 跳過 AI 定與待問列的值,本意是「整列成題取代逐值成題」。但 `_so_gate_line`(`scripts/lumos:23835`)的 n 只加 `ask`、`rest`、`degraded`,沒把 `t-` 列題加回去。
- **結果:** 閘上明寫 0 題,看閘的人或 AI 會以為沒有要問的。實際上 `spec-origin` 裡有一題。「來源欄」那行只報類別數,沒說要問。這違反「不讓任何一題變成不用問」。
- **最小修法:** n 加上 `rep["queue"]`(或 `decisions`)裡帶 `src` 的未答題數。

## F3 舊計劃(沒有舊兩節)的輸出不是逐字相同
severity: major
blocking: 是
依據: repro: created 2026-12-01 的計劃,〈需求原話〉只有一行 `> 每頁 50 筆`(忘了寫標頭),新舊各跑 `spec-origin P_計劃`
```
OLD: 需求原話:0 筆算數(## 需求原話 裡沒有照格式寫的原話:把人說過的話逐字放進去)
NEW: 需求原話:0 筆算數
```
引句:「bad = bool(rep["bad_quotes"])」
引句:「_SO_REPLACED_HOW if "取代" in q["who"] else」
引句:「跟現在一樣,一個字都不變」

破壞 S4。共四處,前三處我實跑比過:
1. **提示消失(`scripts/lumos:21763`):** 改動前只有 `Q` 開頭的壞筆才算 `bad`,現在 `?`(引用行沒標頭)也算,教人怎麼補的那句就不見了。新計劃同樣少這句。修法:只看 `id` 以 Q 開頭的。
2. **「誰」那格含「取代」:** `- [Q1] 主人(取代前一版) 2026-12-01` 改動前是「1 筆算數」,現在是「0 筆算數」加一行 ✗。方向是多問,但舊計劃被改了判定。修法:只在舊式尾巴寫錯位置時擋(例如要求出現「被 Q<n> 取代」)。
3. **`spec-trace`(`scripts/lumos:23851`):** 〈需求原話〉標題包在 HTML 註解裡的舊計劃,改動前每條印「→ 出處:AI 補的」,現在整段不印。原因是新加的 `if not rep["has"] and not _es_shows(rep["src"])`。
4. **`--asked` 選項那行的字(只讀碼,沒實跑):** 舊計劃有 `--asked` 登記時,「只在人同意過的 AI 提案找到」改成了「只在人選過的選項找到」。要嘛舊計劃照舊字,要嘛在 S4 寫明這個例外。

## 其他查過、沒發現問題的
- **③ 原話分流:**
  - 被取代(含取代目標寫壞的)、讀不懂、交給 AI、`t-` 回答,都不進 `_so_human_source`,裡面的數字不會算成「人說過」。
  - 舊寫法 `同意 P1` 的提案不再讀,只會多問。
- **④ `--json`:**
  - `claims` 與 `rows` 原有的鍵都還在;新增 `old_sections`、`source`。
  - `state` 多了 `table` 與 `old` 兩個值,repo 內讀它的地方(`_so_provisional`、`_so_trace_tail`、`_sd_basis_label`)都接得住。
- **② 其他路徑:** 一般舊計劃的條款行、表格列行、暫定理由跟改動前一致。

## 固定席節點
- **lumos-cli-read:** 搜尋的 superseded 濾網沒動,不影響。
- **guard-kill:** 回傳碼優先序與 `--json` 純度沒動,不影響。
- **design-loop:** 處置閘第五步沒動,不影響。
- **bound-tests-gate:** 綁定測試的跑法沒動,不影響。
- **lumos-cli-lifecycle:** re-inject 沒動,不影響。
- **測試假綠形態:** 那條規則管修 bug 的翻紅釘,這一包沒碰它的兩支綁定測試。F1 目前看起來沒有測試守到。
- **pitfalls-code-loop、測試執行器:** 不在這個鏡頭改到的路徑上。
- **只列名的節點:** 沒逐篇讀。
- **新增殘留:** 鏡頭沒算出清單。我查了這個範圍新增的三支 `docs/.ledger/governance` 帳檔,沒有 `residual` 字樣,差異裡也沒有 `governance/residual-index.json`,所以沒有要逐條答的。

我沒有跑測試套件。總結:最嚴重等級 major,blocking 共 3 條(F1、F2、F3)。
