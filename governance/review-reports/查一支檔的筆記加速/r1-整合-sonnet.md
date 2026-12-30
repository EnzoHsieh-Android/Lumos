severity: major

### F1 新掛鉤配舊 lumos 時,試探那次會吃掉整個時間預算,結果一篇都推不出來
severity: major
blocking: 是 — 版本錯開時會比現在更差:現在至少推得出第一支,改完一支都推不出
引句:「掛鉤比 lumos 新的時候,舊 lumos 只會回最後一支的舊格式。掛鉤看到輸出不是新格式,就丟掉那次結果,改回一支一支查。」
佐證:`impact --file` 目前是單值參數(`scripts/lumos` 的 `p_impact.add_argument("--file", dest="impact_file", ...)`),重複給時取最後一個,而且照樣整支做完。`scripts/hooks/claude/impact-hook.py` 的多檔總預算 `APPLY_PATCH_BUDGET_SEC = 20.0`,內層上限是 30×0.7=21 秒。計劃自己量到舊版單支 15.8 到 16.3 秒。
情境:新掛鉤配舊 lumos,改 3 支檔。試探那次花約 16 秒算完最後一支後被丟掉,剩不到 5 秒逐支重查,每支都逾時。舊版 lumos 正是慢的那版。預期值表 S6 用瞬間回覆的假 lumos,寫「3 支都推」,抓不到這件事。
建議:先花近零成本認版本(例如另加一個新旗標,舊版 argparse 直接回 rc 2,掛鉤再退回逐支)。S6 補一支「舊 lumos 每次要花掉大半預算」的案例。

### F2 「算完一支送出一行」沒要求清緩衝,考題也抓不到沒清的實作
severity: major
blocking: 是 — 照字面用 `print` 實作,逾時時已算完的結果全部不見
引句:「收到幾行就用幾行:逾時的時候,已經印出來的照推,沒印出來的列為沒查完。」
佐證:我跑了兩支子程序,各印一行後睡住,用 `subprocess.run(capture_output=True, text=True, timeout=3)` 接。沒加 `flush` 的,`TimeoutExpired.stdout` 是 `None`;加了 `flush=True` 的是 `b'{"file":"a"}\n'`,而且即使帶 `text=True` 仍是 bytes。現在的 `_run_impact` 逾時時完全不讀部分輸出。
情境:真 lumos 寫 `print(json.dumps(...))` 不清緩衝。S5 只比內容,S6 用假 lumos,全綠。上線後第二支逾時,第一支也一起丟掉。
建議:做法寫明每行 `flush=True`,掛鉤從例外的 `stdout` 解 bytes 並丟掉最後的半行。S5 或 S6 加一支「真 lumos、第二支故意卡住,逾時後第一行讀得到」的測試。

### F3 一次查多支後,沒查完的檔冷卻標記誰撤,計劃沒寫
severity: major
blocking: 是 — 漏撤時,該檔 20 分鐘內只查事故,筆記推不出來
引句:「現在的掛鉤對冷卻中的檔只查事故,這個旗標逐檔帶」
佐證:`impact-hook.py` 的 `_impact_for_file` 是呼叫 lumos 之前先 `_ttl_mark`,沒注入才用 token `_ttl_unmark`。這兩步都綁在單檔函式裡,改成一個程序查多支就得拆開重寫。`Systems/hook逾時預算` 記的正是「逾時後那個檔被鎖 20 分鐘不注入、沒人知道」。
情境:3 支檔,印出 1 行後逾時。實作者照做法「列出來」,但沒撤另外 2 支的標記。下次改那兩支會走 `--incidents-only`。
建議:做法加一句「沒收到行、`rc` 非 0 或沒注入的檔,逐支撤冷卻標記」,S6 斷言標記已撤。

### F4 照做法改完,現有測試會紅,計劃一支都沒點名
severity: major
blocking: 是 — 實作者只能邊做邊改舊考題,其中一支守的是既有條款 [S7]
引句:「反查只叫前一段,`refcheck` 照舊兩段都跑。抽取規則仍是同一支,不另寫」
佐證:
- `scripts/lumos_tests/test_019_impact_hook.py` 的 `t_impact_reverse_lookup_scans_notes_once` 攔 `m._refcheck_scan`,斷言次數是 3 和 6。反查改叫前一段後次數是 0,加上先看檔名,次數口徑也變了。
- `scripts/lumos_tests/test_046_impact_home.py` 的 `t_nodehome_foreign_ref_uses_impact_extraction` 用語法樹斷言 `_refcheck_scan` 直接呼叫 `_node_code_ref_tokens`。把抽取段搬成新函式,這條就紅。
- `scripts/lumos_tests/test_037_impact_hook.py` 的 `t_codex_s1_impact_apply_patch` 假 lumos 回舊格式,斷言叫 2 次和 5 次。新掛鉤會先試一次再逐支查,變成 3 次和 6 次。
情境:實作完跑 `-k impact` 與 `-k nodehome`,上面這些翻紅。
建議:做法列出這三支要怎麼改、各自改完仍要守住什麼。另外 `impact-hook.py` 在 `ANCHOR_FILES` 裡,第二個合併請求要人簽 `anchor approve`,計劃要寫這個停點。

### F5 新舊比對的「舊函式」會共用改過的抽取段,抽壞了照樣全綠
severity: major
blocking: 是 — 抽取段拆壞會同時改到 `refcheck`(設計審引用閘),三條相關條款都抓不到
引句:「含存在、不存在、行號超過、計劃新增、被忽略五種引用的筆記」
佐證:預期值表 S1、S2 的對照是「舊函式的複本」,複本裡呼叫的是現行的 `_refcheck_scan`,它一起被改。`_refcheck_scan` 有兩個特殊分支:釘版本引用走 `pins`,claim 的 token 是 `路徑@提交`,所以反查不命中;另外傳 `cmdline=True`,認 `路徑 參數` 這種寫法。S7 的五種沒有釘版本也沒有指令寫法,S2 的七種沒有指令寫法。
情境:抽取段忘了傳 `cmdline=True`,或把 pins 併進一般引用、或漏出 claims。S1、S2 兩邊一起錯而相等,S7 沒有這種輸入,全過。`refcheck` 從此漏驗釘版本引用。
建議:對照組要凍一份修改前的抽取加核對整段(或凍住預期輸出的字面值)。S7 與 S2 各補釘版本、指令帶參數兩種。

### F6 量逾時率照寫法取不到資料,量到了也分不出新舊
severity: major
blocking: 是 — S8 是唯一驗「變快」的條款,沒改任何程式碼也能過
引句:「從事件帳與本 repo 的合併紀錄取最近 20 個審查範圍,關掉快取,三個同時跑」
佐證:
- 事件帳(`scripts/hooks/claude/_hookevent.py` 的 `record`)只存 `ts, hook, kind, repo, fp, note`。`dispatch-lens-hook.py` 逾時的 `note` 是固定句,成功的沒有 `note`。本工作區 `governance/runtime/hook-events.jsonl` 的 13 筆派工紀錄全是 `ok`、沒有 note。裡面沒有任何審查範圍。
- S8 判準是「新 ≤ 舊」。舊的若是 0 次,新版做什麼都過;原樣不改是相等,也過。
- S1 到 S7 全是結果相同與次數結構,沒有一條量耗時。
- 「舊」的那份 lumos 從哪裡取、怎麼跑,沒寫。
- 量測只涵蓋 diff 範圍。設計審那條(`cmd_dispatch_lens_spec`)是每支檔開一個 `impact --file` 子程序、30 秒總預算,不在量測內,也沒改用一次查多支。
建議:範圍只從合併紀錄取,寫明舊版用 `git show <基底>:scripts/lumos`。判準改成同時比中位與最慢耗時(例如中位至少快一半),舊版 0 逾時時不得只憑次數判過。

### F7 落點寫錯家:反查、排序、多檔查詢都不歸這兩篇管
severity: minor
blocking: 否
引句:「1. 反查跳過不可能命中的筆記,也不核對路徑;結果不變。[[Systems/改檔前推播]]」
佐證:`Systems/改檔前推播` 的 responsibility 明寫「不負責排序與查詢本身」,about_code 只有 `impact-hook.py`。`Systems/派工鏡頭` 明寫不負責 impact 的排序與必推規則,那是 `retrieval-ranking`。
情境:照 `lands_in` 寫回,反查與排序快取的現況落進兩篇聲明不管它的筆記,下一個查 `impact` 的人找不到。
建議:`lands_in` 加 `Systems/retrieval-ranking`,範圍 1、2 與 `--file` 多次給指到那篇。

### F8 事件帳的成功次數包含根本沒要附筆記的派工
severity: minor
blocking: 否
引句:「事件帳合計:派工附筆記成功 650 次、逾時 106 次,約 14%。」
佐證:`dispatch-lens-hook.py` 在派工詞沒有 `LUMOS-IMPACT`/`LUMOS-SPEC` 時直接 `return 0`,不呼叫 `mark`,事件記成 `ok`。
情境:REVISIT 用「逾時比例高於 5%」決定要不要做磁碟索引,分母被一般派工灌大,真實逾時率超標也看起來達標。
建議:REVISIT 改用有標記的派工當分母,或註明現在這個比例是下限。

### F9 一支失敗讓整體離開碼非 0,掛鉤照現有寫法會整批丟掉
severity: minor
blocking: 否
引句:「某一支查失敗只影響那一行的 `rc`,其他照查;整體離開碼是第一個非 0 的。」
佐證:`_run_impact` 遇到 `returncode != 0` 直接記失敗、回 `None`。S6 的案例只有卡住和舊格式,沒有「其中一支 `rc` 非 0」。
情境:沿用 `_run_impact` 改多檔時,3 支裡 1 支失敗,另外 2 支的結果也不推。
建議:做法寫明掛鉤先逐行解析、不看整體離開碼。S6 加一個單支失敗的案例。

### 四類檢查
- **併發**:多個掛鉤程序各自獨立、只讀筆記;要處理的是冷卻標記(F3)。
- **效能**:加速方向成立,風險在版本錯開時的雙重查詢(F1)與沒有耗時判準(F6)。
- **資源釋放**:逾時時 `subprocess.run` 會收掉子程序,多十幾 MB 記憶體隨程序結束釋放。
- **回退**:沒有資料格式,還原提交加重裝掛鉤即可;只回退掛鉤或只回退 lumos 的組合中,舊掛鉤配新 lumos 走單檔舊格式,沒有問題。

### 風險類
- **靜默漏推**:有,見 F1、F2、F3。
- **引用閘被削弱**:有,見 F5。
- **版本錯開**:有,見 F1。
- **金流、不可逆、對外送出**:沒碰。
- **注入與信任邊界**:沒新增來源;新格式的行仍要走現有的框與消毒函式。

### 附帶筆記逐條判
- **`Systems/改檔前推播`**:沒跑成要出聲這條,計劃有寫按工作區判;冷卻與零注入不開窗這條,F3 有破壞風險。
- **改檔前推播的決策列與 kt 新內容**:逐檔帶原本的內容就守得住,不受影響。
- **改檔前推播的同 repo 工作樹判斷**:按工作區分組沿用它,不破壞「不跟去陌生 repo」。
- **`Systems/派工鏡頭`**:渲染、快取、45 秒預算不改,不破壞。
- **`Systems/hook逾時預算`**:內層須小於外層這條沒被放寬;逾時分支裡清冷卻記號那件事受 F3 影響。
- **掛鉤裡的逐字複本守衛**(可信 lumos、逾時預算、注入框、PATH 清洗):計劃沒要動這幾段,不破壞。

我沒有跑任何既有測試。F4 的翻紅是讀測試斷言判出來的。實驗目錄已清掉。

blocking 共 6 條。
