severity: minor

審查範圍:先讀完 r3-delta.patch,再讀完 364 行全文。我另外對照了主線 `scripts/lumos`、選擇點那批(`/Users/enzo/harness/lumos-csharp-l2b`,分支 csharp-l2b-design)的 `scripts/lumos` 與 `scripts/test_lumos.py`、`scripts/hooks/pre-push`,以及 w17 的 `.trx` 樣本。我沒有跑任何程式。

1. 範圍 2 與〈回退〉的「要改、要還原」清單漏了選擇點那批綁在同一行 WHY 上的測試,以及兩篇歷史筆記
severity: minor
blocking: 否 — 實作者會在跑全套或推送前閘時看到紅燈才發現,不會做出壞系統,但計劃沒列、〈回退〉第 4 與第 5 項也不會還原它。
引句:「合約測試閘從此也帶 `run_env`、讀結果檔」
file: `/Users/enzo/harness/lumos-csharp-l2b/scripts/test_lumos.py:167249`(同檔 167022 到 167027 是它的說明)。選擇點那批的 `t_cs_choice_run_env` 對 `_run_bound_tests` 跑 `csharp-xunit` 斷言「子程序環境沒有這五個變數」且 `seen == [None]`。本篇上線後 `_kill_run` 會收到 `extra_env`,這條斷言必紅。
- 範圍 2 只改 `Systems/guard-kill` 那行 WHY 的文字,而那行 WHY 綁的測試正是 `t_cs_choice_run_env`。計劃沒寫要改這條斷言和它的 docstring,也沒提改 `test_lumos.py` 要先簽(anchor approve)。
- 〈回退〉第 4 項只列 S1、S2、S4 到 S8、S10 綁的測試,沒有還原這條斷言。
- 〈回退〉第 5 項號稱還原範圍 2 的改動,卻漏了 `Verification/2026-09-09_接入靜默失效七項落地` 與 `Projects/消費專案接入靜默失效_計劃` 各一處,以及 `CHANGELOG.md` 條目。回退後這兩篇仍寫著「已改讀結果檔」。

2. C# 的靜態判紅(懸空、偽證據、名字不合法)沒有原因碼,`cs_items` 與 `reasons` 旁路字典對它們沒定義
severity: minor
blocking: 否 — 實作者要自己決定這幾種算不算明細、記什麼原因,選擇點上的判斷不影響閘的擋與不擋,但會污染 RETIRE-IF 抽樣。
引句:「判紅的是 `failed`(判定表第 2 列,結果檔記綁的那支沒通過)、`timeout`(逾時)、`exit-code`(結束碼非 0),紅的三個名字照實作定」
file: `scripts/lumos:78700`。非 real 的項目(`dangling`、`fake`、`bad-name`)在 `plan` 階段就產生 `("red", …)`。
file: `scripts/lumos:78759`。`results` 迴圈對它們走 `len(how)==2` 那支並 `continue`,在計劃寫「對 C# 證不出與判紅的那幾條填原因碼」的 C# 判定分支之前就結束。
- 一個 C# 合約綁了不存在的方法名,加上另一條 `failed`,會記一筆 `red-blocked`。這一筆的 `cs_items` 該不該含那條懸空的、`reason` 填什麼,計劃沒寫。
- 若實作者把它填成 `failed`,RETIRE-IF 抽樣要「重跑那一支」,那一支根本不存在。
- S5 的預期值表也沒有這一列。

3. `hints` 在 `cmd_bound_tests` 的紅燈分支印不印沒定,而這正是舊尾巴造成假紅的情境
severity: minor
blocking: 否 — 實作者可以只在綠燈與沒設指令分支印,S8 仍然過,但提醒會在最需要它的時候看不到。
引句:「三個呼叫端照它們現在各自的印法出去」
file: `scripts/lumos:79208`。`cmd_bound_tests` 的 `red` 分支全部印到 stderr,最後直接 `return`,沒有任何 stdout 的「提醒:」行。`unfilterable` 分支同樣先印 stderr。
- 舊設定帶 `TreatNoTestsAsError=true` 的多專案方案,出的是 rc=1 的 `red`,而提醒存在的理由就是這一格。
- 計劃只說「`hints` 印到標準輸出」,沒寫 `red`、`unfilterable` 兩個狀態各印在哪。S8 的預期值也沒指定該夾具落在哪個狀態。
- `hints` 在哪些狀態的回傳字典裡有值,也只寫了「回傳字典多一個 `hints`」。

4. 推送前規格閘判逃逸那處的函式名寫錯
severity: minor
blocking: 否 — 實作者用 grep `_ENV_MISSING_WHYS` 會找到正確位置,但三處引用都指向不做這件事的函式。
引句:「`_spec_gate_judge_items` 另有一個呼叫端是推送前規格閘 `_spec_gate_push_check`,它拿原因判要不要記逃逸」
file: `scripts/lumos:17833`。`_spec_gate_push_one` 才是呼叫 `_spec_gate_judge_items` 的地方。
file: `scripts/lumos:17840`。`real = real or why not in _ENV_MISSING_WHYS` 也在 `_spec_gate_push_one` 裡。
file: `scripts/lumos:17943`。`_spec_gate_push_check` 只經 `_spec_gate_push_scan` 呼叫它,自己不判。
- 〈推送前規格閘判逃逸〉整段、讀者清單和 S10 的描述都該改指 `_spec_gate_push_one`。
- `no-reader` 兩句整句常數要加進的是這一處的 `why not in _ENV_MISSING_WHYS` 判斷,計劃的結構本身可行。

5. `cs_items` 的 50 條上限沒照帳本現有的單行 4096 位元組政策,也沒用現成的 `_gate_event_fit`
severity: minor
blocking: 否 — 只多寫了帳,不影響判定,但違反帳的成長政策,也是自創了一套截斷機制。
引句:「最多 50 條(照結果順序取前 50),超過時另帶 `cs_items_total` 記總條數」
file: `scripts/lumos:1936`。`_gate_event_fit` 把整行超過 4096 位元組的事件按清單從尾端丟,並記 `<鍵>_truncated`,說明寫著 4096 是「讓帳長得慢的政策值」。
file: `scripts/lumos:2985`。`ledger-growth` 檢查有 `_LEDGER_MB_CAP` 與成長倍數。
- 每條 `{"method","root","reason"}` 加上 JSON 開銷約 100 位元組。50 條約 5KB 以上,單行就超過 4096。
- `_bound_tests_log` 走 `_append_governance_log`,不套用 `_gate_event_fit`。同一次推送可能因為「低風險升高風險重跑」與預掛鉤那條 advisory 路徑寫多行。
- 計劃沒說明為何不沿用 `_gate_event_fit` 與 `_truncated` 命名。S5 那列「60 條得 50 條」的預期值也與 4096 政策衝突。

逐讀者核對結果(行為變不變、有沒有條款與測試守):
- `_bound_tests_check`:變(C# 列改走判定表)。條款 S1、S5、S10 有守。過濾冒煙靠 `_RAN_EVIDENCE` 那一列在不在,`scripts/lumos:79111`,保留。
- `cmd_bound_tests`:變(說明依原因碼分、`hints`、通用那句有條件)。S8、S10 有守,但見第 3 條。
- `_codeloop_guard_verdict`:只經 `_bound_tests_check`,印的部分在 `_cl_say_bound`。pre-push 的 `_cl_ok_forward_re` 確實在 `scripts/hooks/pre-push:36`,「提醒」兩字有轉印。
- 修正關卡:第 5 項截 200 字的現況為真(`scripts/lumos:24851`),修法放前面的設計合理。第 4 項經 `_spec_gate_judge_items`。
- `_spec_gate_judge_items` 與 `_spec_gate_verdict`:C# 的 `n` 恆為 `None`,所以新標記分支在「撞名」那一支旁邊能用。
- `_spec_gate_push_one` 的逃逸判斷:見第 4 條。
- `guard kill`:確實走 `_kill_run`、不讀 `_RAN_EVIDENCE`,〈不做〉的描述屬實。
- `_ran_count`:只讀 `count_re`,C# 那列沒有,加 `read_results` 不影響。
- 治理帳:`bound-tests` 事件不在本機帳的 `_GOV_LOCAL_PAIRS`,屬實進版控帳。事件的 `commit` 是 `git rev-parse --short HEAD`(`scripts/lumos:2001`)。修正關卡事件寫在隔離工作樹的帳而被刪,也屬實。
- 圖譜標準文件與 KEY:除第 1 條外,`Systems/bound-tests-gate` 五行 KEY、`測試假綠形態`、`_SKELETON_RUN_CMD` 註解的清單我逐行對過,位置都在。
- `_SKELETON_RUN_CMD` 與 `fix_hint`:現況只有 `scripts/lumos:38757` 與 `:78394` 兩處帶尾巴,skills、README、configs 沒有。「`fix_hint` 拿掉教人加尾巴那句」沒說換成什麼,但 C# 列不會再走到那個讀取點,不致讓實作者做錯。

落地順序與兄弟計劃的一致性:選擇點那批、`CSharp測試屬性共用清單`、本篇與 `CSharp測試比對` 的順序,和共用清單〈落地順序〉第 116 行互相一致。`_classify_test_refs` 在選擇點那批確實多了 `profile_of`(`/Users/enzo/harness/lumos-csharp-l2b/scripts/lumos:78761`)。`_isolated_worktree_sweep` 的行為與計劃描述一致(只刪超過 `_ISOLATED_WT_STALE_SEC`、沒有保留標記、`wt` 不存在就直接 `rmtree`)。

圖譜鏡頭(固定席與計劃連結的節點):
- `Systems/bound-tests-gate` 的 ★INVARIANT★ 不影響。「證不出跑過」一律 blocked 的語意不變;`no-reader` 與「語言表沒有 C# 那一列」仍落在 unfilterable 擋下;沒設指令、沒綁、無固定席等不擋路徑計劃沒碰。
- `Systems/guard-kill` 的兩條 ★INVARIANT★(rc 優先序、`--json` 純度)不影響,本篇不改 `guard kill` 程式,只改一行 WHY 文字(見第 1 條)。
- `Systems/測試假綠形態` 的 ★INVARIANT★(還原翻紅釘須配前置斷言)不影響,本篇只改反向型四的敘述。

風險類逐類:
- 金流、對外送出、不可逆:計劃的排除理由成立。結果夾只在本機暫存區;跑測試那步照舊;`rmtree` 只刪自己 `mkdtemp` 的夾。
- 守衛面(推送前的閘,會擋):`dotnet test` 帶新環境變數與不再帶尾巴,對舊設定、容器、MTP 專案會多擋,計劃〈實務隱患〉都逐條列了出口。
- 帳本成長:見第 5 條。
- 資安(讀不受信的 `.trx`):DTD 拒收、深度與筆數上限都在借來的 `_choice_trx_read`,本篇不改。符號連結的 `.trx` 只會變成解析失敗當作沒有。單人工具威脅模型內,我判無新增風險。
- 併發、資源、逾時:計劃已逐條處理。`seen[key]` 改五個值與 `_bt_run_workers` 的 `_one(k)[1]` 相容(`scripts/lumos:78753`)。

子一範圍:無(未發現與 `TEST_METHOD_RE`、`_cs_test_attr_pattern()` 已定案形狀相關的問題)。

總結:最嚴重 severity 為 minor,blocking 共 0 條。
