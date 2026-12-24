severity: major

## F1 回頭重讀的 v2 指紋:主線只新增一支測試分檔,舊紀錄就失效
severity: major
blocking: 是
依據: repro: 臨時 git repo 直接呼叫 `_note_reread_scan` 與 `_note_reread_fp_info`,修前、修後各跑一次

```
情境:H 的 about_code 列 scripts/test_lumos.py 與 src/a.py;已有 origin/main。
分支改入口、src/a.py、H.md → 算指紋。
主線只新增 scripts/lumos_tests/test_002_new.py → 分支併主線 → 以新主線為起點再算。

before 主線加分檔前 ('v2', 'bce174aea8f23187', None)
before 併主線後     ('v2', 'bce174aea8f23187', None)
after  主線加分檔前 ('v2', '65d9816081b40628', None)
after  併主線後     ('v2', 'cea0b6b5e9a6492e', None)
```
引句:「out |= {p for s in ("tside", "bside") for p in scan[s].all_paths if p.startswith(_SUITE_PARTS_REL + "/")}」

`_note_reread_about`(file: `scripts/lumos:79010`)把樹裡所有分檔名都併進 about。v2 指紋對沒改的鍵也寫一行「分檔名+未改」(file: `scripts/lumos:78985`),所以分檔清單本身進了雜湊。主線新增、刪掉或改名任何一支分檔,分支自己什麼都沒改,指紋也會變。

這違反 `Projects/回頭重讀指紋不因主線前進失效_計劃` 要守的行為:已做完的重讀紀錄不再算數,要重做。凡是 about_code 列了測試入口的筆記都受影響。

附帶情形(讀碼推得,沒有實跑):起點樹有、頂端樹沒有、又不在分支改動清單裡的分檔,會走「樹裡找不到」退回 v1。

`t_suite_part_homes_follow_entry` 的臨時 repo 沒有遠端,只走到 v1,所以抓不到。修法方向:只併入這條分支實際改過的分檔,不要把沒改的分檔名寫進指紋,並補一支有遠端主線的案例。

歸因:有證據的修復回歸。上面同一支腳本修前(939efa148 的 `scripts/lumos`)穩定,修後(e16a76a67)改變。

## F2 殘留索引的「改到守的檔就升高風險」沒套分檔對應
severity: minor
blocking: 否
依據: repro: 臨時 repo 放一筆 about_code 只列入口的殘留索引,對兩個提交各呼叫 `_residual_tier_hits`

```
scripts/test_lumos.py               files=['scripts/test_lumos.py']  索引讀取 ok
scripts/lumos_tests/test_001_a.py   files=None                       索引讀取 ok
```
引句:「查誰管這支檔一律走 _suite_home_keys,分檔連入口一起查」

`_residual_tier_hits` 仍拿改到的路徑跟索引的 about_code 與 test_files 逐字比(file: `scripts/lumos:89493`)。筆記只寫入口時,改分檔不會因為 about_code 升級;只剩重建索引後的 test_files 能命中放著綁定測試的那幾支分檔。`r1-fix.json` 的路徑清單沒有這一處。

本 repo 目前沒有 `governance/residual-index.json`,所以現在不會出事。`Systems/guard-kill` 的 about_code 列了測試入口,日後在它上面登記殘留就會踩到。

歸因:有證據的原有漏查。比對那一行這次沒有改,修後實跑仍漏;修前版本沒有另跑。

## 三問

**① 原問題的修復有什麼行為證據**
- `-k t_suite_part_homes_follow_entry`:7 passed。
- `-k t_impact_reverse_lookup`:9 passed(含只掃一次那支)。
- `-k t_rank_score_many_query_words`:2 passed。
- 真實圖譜上問一支不存在的分檔路徑 `scripts/lumos_tests/test_001_nope.py`,修前到修後:反查 0→138 筆、確認過的家 0→5 篇、全部的家 0→6 篇。
- 以上沒有做逐處改壞的翻紅驗證。
- `_impact_mark_about` 那一處(只在 `LUMOS_IMPACT_HOME=0` 走)讀測試碼沒看到案例呼叫它。

**② 正常、錯誤與相鄰路徑**
- 一般檔:修前、修後的 `_impact_reverse_lookup`、`_impact_confirmed_homes`、`_impact_home_pool` 在真實圖譜逐字相同。比過 `scripts/lumos`、`scripts/suite_split.py`、pre-push、README、install.sh、測試入口、ci.yml、絕對路徑、空字串、`.`、大寫路徑、分檔資料夾本身。
- 沒正規化的寫法不再逐字相同:`./scripts/lumos`、`scripts/../scripts/lumos` 的反查 45→318 筆,反斜線寫法 0→318 筆。這是往多查的方向,跟其他查詢一致,我不列為發現。
- 其餘四支(`_note_reread_scan`、`_drift_m1_homes`、`_guard_touched_hits`、`_note_reread_about`)沒做一般檔的修前修後實跑比對。讀碼看,非分檔路徑的鍵只有自己。
- 小改動判定的落點檢查沒套對應。分檔被 `_is_code_file` 當測試檔排除,不受影響。
- 相鄰路徑有問題的是 F1、F2。

**③ 新發現在修前、修後的結果**
見各條的歸因。

**未驗範圍**
- 搬移內容是否一字未改、142 份簽章。
- 速度數字 49 秒→14 秒。
- 全套測試。
- pitfalls 檢核題的作者表態沒有附到我這裡,未判定。
- 證據包:lint 與 pitfalls 沒有可判的發現;秘密掃描標「沒檢查」。

## 固定席

- **lumos-cli-read**(search 排除 superseded):不影響。修補沒有碰 search 的濾網;計分只把清單查詢改成集合查詢,命中結果相同。
- **測試分檔工具**:不影響。`suite_split.py` 不在修補差異裡。
- **bound-tests-gate**(綁定測試逐支真跑):修補讓改分檔時重新查得到固定席,方向符合合約。紅、懸空、跑不出證據就擋的判法沒有改。
- **pitfalls-code-loop**:F2 落在它管的分級升級。其餘分級邏輯沒有改。
- **guard-kill**(回傳碼優先序、`--json` 單行):不影響。修補沒有碰 guard kill;它的殘留升級見 F2。
- **lumos-cli-lifecycle**(re-inject 只改標記之間):不影響。沒有碰注入碼。
- **loop-convergence-recording**:不影響。沒有碰記帳路徑。
- **測試假綠形態**(還原翻紅釘要配前置斷言):新測試先斷言入口查得到,再比分檔,前置成立。缺口是 v2 指紋那條路沒被走到(F1)。
- **其餘只列名的節點**:沒有逐篇開讀。從修補差異看,改動限於「由檔查筆記」、反查快取與計分。其中只有回頭重讀指紋不因主線前進失效那份計劃受 F1 影響。

臨時目錄已刪。最高等級見第一行。
