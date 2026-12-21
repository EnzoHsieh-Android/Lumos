severity: major

## 1. 分層與依賴方向:大致對齊,有兩處例外

- **對齊的部分**
  - W5 放在筆記內容閘,接在 `_note_shape_eval` 逐篇呼叫鏈上,跟 W4、wording 同一排:`scripts/lumos:65169`(`_ns_tag_hints_collect`)、`scripts/lumos:65170`(`_ns_wording_collect`)。
  - `when-changed` 接在 `_PROBE_KEYS`(`scripts/lumos:74835`)、`_probe_value_err`(`scripts/lumos:75013`)、`_DriftProbeTree`(`scripts/lumos:75414`)這條路上,方向跟 `symbol`、`gone` 一樣。
  - 補指紋走 `_DRIFT_FIX_KINDS`、`_DRIFT_FIX_SELF_JUDGED` 等五張表(`scripts/lumos:74252`、`scripts/lumos:74256`、`scripts/lumos:77041`、`scripts/lumos:77101`、`scripts/lumos:77626`),照 `count` 的形狀。
  - 記憶清掃的新函式放在 `scripts/hooks/claude/memory-sweep.py`,由 `main` 呼叫(`scripts/hooks/claude/memory-sweep.py:900` 起),跟 `sweep`、`cross_check` 同層。
  - 動作字表在兩邊各抄一份、用守衛測試比對。這跟該檔既有做法一樣:`scripts/hooks/claude/memory-sweep.py:58`、`scripts/hooks/claude/memory-sweep.py:969` 都寫了「逐字複本、有守衛盯著」。
- **不對齊**
  - 跟第 3 問的 Python 切法是同一件事,不重複計數。

## 2. 命名與錯誤處理:大致對齊,有三處不一致

- **對齊的部分**
  - hinted 帳沿用 `_gate_event_or_warn(root, "note-shape", "hinted", ..., check="tag-hints", rules=[...])`(`scripts/lumos:64350`),W5 當規則名,對得上。
  - 骨架行不唸,同 `scripts/lumos:64310`。
  - 記憶清掃用 `_Clock`(`scripts/hooks/claude/memory-sweep.py:546`)、`_clean`(`scripts/hooks/claude/memory-sweep.py:279`)、`Tally.changed`(`scripts/hooks/claude/memory-sweep.py:613`),也是照鄰居。
- **不對齊 A:W5 的例外隔離另成一套(見第 3 問,major)**
- **不對齊 B:指紋的切法**
  - 鄰居的做法:`_drift_cond_split`(`scripts/lumos:75353`)是判定、預讀、候選篩選、點名、值驗證與正規化共用的唯一切法。
  - 它的 docstring 寫得很清楚:原本各處各自 rsplit,連三輪對不上。
  - 計劃讓 `_drift_cond_split` 照 symbol 切,再「呼叫端用新的小函式從名稱那段最後一個 `@` 切出指紋」,等於把第二次切分留給各呼叫端。
  - 建議把 `@` 這一刀也收進 `_drift_cond_split` 的共用路徑。
severity: minor
  - blocking: 否
  - 引句:「呼叫端再用新的小函式從名稱那段最後一個 `@` 切出指紋」
- **不對齊 C:`lesson_scope` 的時鐘與出錯記帳**
  - 鄰居的做法:`shadow_copies` 和 `pointer_problems` 都由 `cross_check` 建一個 `_Clock` 再傳進去(`scripts/hooks/claude/memory-sweep.py:560`、`scripts/hooks/claude/memory-sweep.py:578`、`scripts/hooks/claude/memory-sweep.py:800` 起)。
  - 鄰居出錯時 `tally.lines.append("! …跳過")` 並 `tally.broken += 1`(`scripts/hooks/claude/memory-sweep.py:808` 附近)。
  - 計劃的 `lesson_scope(files, deadline)` 自己建 `_Clock`,出錯只「印一句」,沒寫要不要記 `broken`。
  - 不記 `broken` 的話,安靜模式在這段出錯時不會出聲;計劃自己〈做法〉3 已經點出這個坑,卻只為 `lesson` 計數補了一個。
  - 建議明寫出錯走 `tally.lines` 加 `tally.broken`。
severity: minor
  - blocking: 否
  - 引句:「出錯只印一句「教訓適用範圍這段跳過」,不影響其他段」

## 3. 第二種做法:有兩處引入第二套

- **A:Python 符號本體改用縮排掃描,不用 ast**
  - 專案本來就有兩個 ast 做法:
    - `_drift_py_names`(`scripts/lumos:75204`)的 docstring 說,原本逐行正則,三引號字串裡的 `def` 被當成定義,所以「改用 ast」。
    - `_lens_py_defs`(`scripts/lumos:88190`)用 ast 的 `lineno`、`end_lineno` 和 `decorator_list` 取 def/class 的起訖行,含裝飾器。
  - 計劃要另寫一套縮排掃描,而且自己承認它「會被三引號字串裡頂格的文字騙」(〈實務隱患〉)。這正是 `_drift_py_names` 當初放棄的做法。
  - 計劃用「ast 解析 11 萬行主程式 7.5 秒」當理由。但 `_DriftProbeTree` 對被綁的檔本來就用 ast 解析並快取(`scripts/lumos:75571-75573`),計劃也說只切被綁的幾支檔。
  - 最壞情況是綁 `scripts/lumos` 本身,而這個情況既有的 `symbol` 條件也會碰到。
  - ast 版要自己補的只有模組層變數指定(`_drift_py_names` 已經收這個)和縮排正規化。
severity: major
  - blocking: 是
  - 引句:「Python:用縮排掃描,不用語法樹(2026-12-21 實測語法樹解析 11 萬行的主程式 7.5 秒,推送前要跑兩版)」
- **B:W5 另包一層例外,不另開容器與開關**
  - 筆記內容閘的 WHY 已經裁過這件事:「筆記前綴提醒…自己的開關、容器、例外隔離與 hinted 帳…[因:跟否定現況句提醒共用容器的話,一邊出錯會拖垮另一邊,關一個也會關到另一個]」,綁了 `[test:t_note_tags_hints_isolated]`。
  - 鄰居的做法:wording 提醒用自己的 box(`scripts/lumos:64656` 起的 `_ns_wording_collect`)。
  - 計劃把 W5 放進 W4 的容器、共用 `tag_hints` 開關,再為了不讓 W4 被清掉,另加一個 `tags["w5_error"]` 和第二層 try。
  - 這同時有三個問題:
    - 例外隔離變成兩種寫法。
    - 開關共用,關 W5 會連 W4 一起關,跟 WHY 的「關一個也會關到另一個」相反。
    - 容器的失敗語意(`error` 清空全部、`w5_error` 只丟 W5)在同一個結構裡不一致。
  - 建議照 wording 的先例給 W5 自己的 box 與 `_ns_*_collected`、`_ns_*_emit`,或把 `_ns_lesson_hints` 放在 W4 同一個 try 底下一起降級。
  - 若維持共用,要先更新那條 WHY 並說明為什麼推翻它。
severity: major
  - blocking: 是
  - 引句:「★W5 自己包一層例外★:既有那支函式的例外處理會清空整個容器(W4 的提醒會跟著消失)」
- **對齊的部分**
  - Kotlin、Java、C# 沒有現成的一般函式切法可共用:`_rg_methods`(`scripts/lumos:66332`)要註記、`_tg_functions`(`scripts/lumos:69077`)和 `_so_cs_functions`(`scripts/lumos:19914`)只認測試方法。
  - 計劃重用 `_strip_c_comments`、`_rg_bracket_map`,平衡檢查也沿用 `_tg_functions`、`_so_cs_functions` 的 `all(count(o)==count(c))` 寫法。
  - 這部分新增的是宣告辨認,不是另一套括號或註解處理,算對齊。
  - 字表另寫一份給 W5,沒有現成的動作字表可共用。

## 4. 落點合不合理:大致合理,有一處要補

- **三篇都對**
  - W5 與動作字表寫進 `Systems/筆記內容閘`:已有「筆記前綴提醒」那條 WHY 和 `tag_hints`,責任範圍包含提醒類,不必另開。
  - `lesson_scope` 寫進 `Systems/記憶過期清掃`:管 `memory-sweep.py` 一支檔,已有 KEY,是唯一的家。
  - `when-changed`、四種語言切法、補指紋寫進 `Systems/存量漂移守衛`:它的 `responsibility` 已涵蓋 drift check/scan/fix,本案都在這支檔裡,不必另開。
  - 四種語言切法如果量大,可以另開子節點。但它只被 drift 用,先放存量漂移守衛即可。
- **不對齊(⚠ 交編排者)**
  - 計劃〈範圍〉4、9 要改紀律範本、`commands/03-寫回圖譜.md`、技能說明。`lands_in` 沒列這些檔的家。
  - 另外 grep 顯示放 `commands/` 的節點不只一篇(例如 `Systems/lumos-cli-read`、`Systems/slim-readme`),我沒逐篇確認管範本的是哪一篇。
  - 計劃已標 `[noclause:只改文件措辭]`,所以只是 `lands_in` 完整度問題,不涉及設計。
severity: minor
  - blocking: 否
  - 引句:「紀律範本〈寫筆記時〉那張表的 PITFALL 列常用選填加 `[applies:]`」

不對齊共 5 條,其中 major 2 條。

- Python 縮排掃描與既有 ast 做法並存(major)。
- W5 另包例外隔離,推翻既有 WHY(major)。

審查材料:`/Users/enzo/orca/workspaces/lumos-toolchain/prawn-memscope/governance/review-reports/教訓適用範圍與符號改動回頭/r1-snapshot.md`。

我沒有建立任何實驗檔或暫存目錄,所以沒有東西需要刪。
