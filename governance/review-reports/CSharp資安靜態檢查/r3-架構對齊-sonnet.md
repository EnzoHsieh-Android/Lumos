severity: minor

整體判斷:這份設計沒有引入第二種做法,也沒有跨層直呼。有 4 條 minor,都屬於結構正確、但跟鄰居寫法有出入的地方。其中 2 條我判不準,標 ⚠ 交編排者。

## 1. 分層與依賴方向:對齊
- 新函式 `loaded_rule_ids` 和 `_alert_loaded_problems` 都放在共用自檢 `check.py`,由 `alert_sample_problems` 呼叫。這和既有的 `_alert_bad_good_present`、`_alert_good_problems`、`_alert_level_problems` 同一層、同一個呼叫方向。
  - 對照:file: `configs/ast-grep/kotlin-android/check.py:2534`(`alert_sample_problems` 只組合 `_alert_*`)
  - 對照:file: `configs/ast-grep/kotlin-android/check.py:2518`(`_alert_level_problems`)
- 讀檔改動落在 `_alert_read`(file: `configs/ast-grep/kotlin-android/check.py:2539`)與 `_load_rule_dirs`(file: `configs/ast-grep/kotlin-android/check.py:74`),沒有往 `scripts/lumos` 或 csharp 目錄放自檢程式。沒有跨層直呼。
- 「不加命令列參數」和「不在 `configs/ast-grep/csharp/` 放程式」都和既有的 `--alert-pack` 做法一致。

## 2. 命名與錯誤處理:大致對齊,有 1 條 minor
- 對齊的部分:
  - 問題的形狀是 (誰, 問題),「誰」用設定檔檔名,和 file: `configs/ast-grep/kotlin-android/check.py:2518` 的 `(cfg, 載到不屬於…)` 同型。
  - 「讀不到X(類別名:原因)」的措辭有先例,見 file: `configs/ast-grep/kotlin-android/check.py:940` 與 file: `configs/ast-grep/kotlin-android/check.py:1888`。
  - 「找不到 ast-grep」維持結束碼 2,見 file: `configs/ast-grep/kotlin-android/check.py:2628`。
  - 「問不到」報成問題、結束碼 1,和 file: `configs/ast-grep/kotlin-android/check.py:2193` 的「讀不到載入條數」同型。
- 不對齊:`_load_rule_dirs` 要加選填參數 `errors`,同一個函式變成「傳了就收集問題、不傳就丟例外」兩種行為。這支函式現在的 docstring(file: `configs/ast-grep/kotlin-android/check.py:74`)寫「規則檔的寫法規矩只有一份」。同一支檔裡 Kotlin 整套與 `--choice-pack` 讀不了仍是 traceback,告警包卻是一行問題。計劃有明講這是刻意範圍,也有 RETIRE-IF,但鄰居之間確實不一致。
severity: minor
  - blocking: 否
  - 引句:「沒傳時照舊讓例外往上丟」

## 3. 第二種做法

先看「問掃描工具實際載入哪些規則」這條。主線已經有兩種探法:
- `loaded_count`:用 `--inspect summary` 只數條數,見 file: `configs/ast-grep/kotlin-android/check.py:2132`。
- `_alert_level_problems`:掃壞例,查有沒有載到別級的規則。

新增的 `loaded_rule_ids` 用 `--inspect entity` 讀完整清單,算第三種探法。它的子程序呼叫與逾時樣板和 `loaded_count` 幾乎相同,掃描目標卻不同:`loaded_count` 掃 `samples/good`,新函式掃設定檔本身。
- 計劃有交代理由:逐種補找檔連兩輪被打穿,所以換成問工具。RETIRE-IF 也寫了「退回只比條數(同檔 `loaded_count` 的做法)」。
- 所以結構上不算引入第二套體系,但「額外那個方向」跟 `_alert_level_problems` 有重疊,日後要不要合併沒有說。這條我判不準。
  - ⚠ 交編排者
severity: minor
  - blocking: 否
  - 引句:「新函式 `loaded_rule_ids(sg, 設定檔)` 跑 `ast-grep scan --config <設定檔> --inspect entity <設定檔自己>`」

再看資安總表併進 C# 型錄這個放法。
- 和 Kotlin 一致的部分:資安總表不另開檔。Kotlin 的「誰抓」是主型錄的「現成規則」欄(file: `skills/kotlin-idioms/checks-catalog.md:178`,「資安包:…」),不另開檔、也不獨立成表。
- C# 的結果:同一個代號在型錄裡有兩張表,〈告警型錄〉(file: `skills/csharp-idioms/checks-catalog.md:150`,地基已合併)加上新的〈資安涵蓋〉。計劃另外靠新測試 S15 去對這兩處。
  - 這跟 Kotlin「一處一列」不同。
  - 〈沒檢查的〉小節也沒有 Kotlin 同形的小節可對照。Kotlin 的〈叫不出的壞寫法〉(file: `skills/kotlin-idioms/checks-catalog.md:1519`)是另一個用途。
  - 兩處分歧的根源是 C# 主表本來就沒有「現成規則」欄,計劃有講並附 RETIRE-IF。「Kotlin 沒有獨立的資安總表」這句理由只對了一半。
  - 這條我判不準,既有做法本身就分歧。
  - ⚠ 交編排者
severity: minor
  - blocking: 否
  - 引句:「同一個代號在同一支檔出現兩處(〈告警型錄〉一列、〈資安涵蓋〉一列)」

最後看範本檔。
- 檔名 `skills/csharp-idioms/test-templates.md` 與節標題 `## T<n>` 都比照 Kotlin(file: `skills/kotlin-idioms/test-templates.md:137`、file: `skills/kotlin-idioms/test-templates.md:922`),一致。
- 不一致的地方:Kotlin 用共用自檢的 `template_problems` 核對「範本 T<n>」指得到(file: `configs/ast-grep/kotlin-android/check.py:2011`)。C# 改由 `scripts/test_lumos.py` 裡的新測試 S24 去守,只借 `template_sections`。
  - 理由(要接上得加命令列參數與型錄欄位)合理,也有寫明。
  - 結果是同一件事「範本指路」有兩種守法。
severity: minor
  - blocking: 否
  - 引句:「所以由測試守兩件事(S24)」

## 4. 落點:合理,無不對齊
- `lands_in` 五篇都已存在:`Systems/csharp規則包`、`Systems/kotlin規則包`、`Systems/安全證據閘`、`Systems/linter精選目錄`、`Systems/回合結束寫法檢查`。
- `test-templates.md` 加進 `csharp規則包` 的 `about_code`,比照 Kotlin 的規則包管 `skills/kotlin-idioms/test-templates.md`。
- 〈資安涵蓋〉併進型錄,所以不用多列一支檔。
- 手冊 `10-資安護欄.md` 目前沒有任何一篇管,計劃要加進 `安全證據閘` 的 `about_code`。這有先例:`每輪修補差異派工` 就列了同資料夾的 `06-代碼審與推送.md`。
- 共用自檢的兩行 PITFALL 與 WHY 落在 `kotlin規則包`,因為 `check.py` 是它管的檔,位置正確。

不對齊共 4 條,其中 major 0 條
