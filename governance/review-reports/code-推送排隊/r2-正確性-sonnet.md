severity: minor
claude-sonnet-5-6 (Sonnet 5.6)

三條 minor,沒有 blocker 或 major。

### F1 關鍵字超過上限時,檔名(含主程式的 lumos)最先被砍掉
severity: minor
blocking: 否
引句:「kept = joined[:_KEYS_MAX_CHARS + 1].split(",")[:-1]」
file: `scripts/lumos:88116`
依據: repro: 把 `_affected_keys_for` 跑在本 repo 的「空樹..HEAD」範圍
```
提醒:這次改動抽出 14211 個關鍵字,太多了;推送前挑測試只拿前 2497 個
14211 2497  "lumos" in full=True  "lumos" in kept=False
trunc {'own': 3, 'source': 0, 'mention': 860}
full  {'own': 1878, 'source': 0, 'mention': 0}
```
1. `_affected_test_keys` 先放全部函式名,最後才放檔名和資料夾名(`scripts/lumos:88148` 起的迴圈)。從最前面截,被砍的正是檔名。
2. `"lumos"` 不在清單裡,`Path(GRAPHCTL).name in keys` 不成立,讀原文的守衛整類不挑(S14)。
3. `test_lumos.py` 的測試名排在後面,也一起掉了。「改到的測試」從 1878 支變成 3 支。
4. 只有超大範圍(例如退回整個歷史)才會碰到,雲端會跑全套。上面兩種情況的 `source` 都是 0(不截時是時間上限被 `own` 吃光),所以定 minor。
5. 提醒訊息沒有講檔名也被丟了。

歸因:有證據的修復回歸。修前不截,`"lumos"` 在清單裡;修後不在。

### F2 新的「讀原文」正規式多認了讀別的檔的測試,類別超過 900 秒,原本會選到的守衛被略過
severity: minor
blocking: 否
引句:「names = _re.findall(r"(\w+) = [^\n]*" + _KEYS_SOURCE_PATH + r"[ \t]*(?:#[^\n]*)?\n", src)」
file: `scripts/test_lumos.py:67`
依據: repro: 對全部測試用 keys=["lumos"] 與真的耗時表,分別套修前、修後的判法
```
old: source=70  class_total_secs=807
new: source=98  class_total_secs=1230
skipped source-class(new): t_doctor_summary_admits_soft_reminders 91s、
  t_nodehome_diff_route_counts_content_per_commit 90s(修前判法也認得它)、
  t_prepush_feature_branch_failclosed 104s、t_slim_gate_search_equivalence_counterfactual 97s
合成輸入:p = d / "bin" / "lumos"; p.read_text()                          → True
合成輸入:p = root/"scripts"/"lumos"; ...; p = d/"a.md"; p.read_text()    → True
```
1. `/ "lumos"` 不分是哪個資料夾下的 lumos。例如 `t_slim_gate_search_equivalence_counterfactual` 讀的是暫存目錄裡生成的瘦身版(`dist_cli = root / "lumos"`,`scripts/test_lumos.py:51931`)。
2. 變數名收一次就整支測試有效,同名變數改指別的檔也照算。
3. 函式說明寫「讀別的檔的不算」,這兩種輸入都不符。
4. 修前整類 807 秒,全部放得進 900 秒;修後放不下 4 支。其中 `t_nodehome_diff_route_counts_content_per_commit` 修前判法認得、以 keys=["lumos"] 會選中,修後沒選中。
5. 略過支數會印出來,雲端跑全套,所以定 minor。

歸因:有證據的修復回歸(G8 的修法帶出來的)。

### F3 新的標頭規則把類別方法、函式之間的改動算到前面那個不相干的函式上
severity: minor
blocking: 否
引句:「"-c", r"diff.default.xfuncname=^((async[[:space:]]+)?def[[:space:]].*)$",」
file: `scripts/lumos:88134`
依據: repro: `mod.py` 依序是頂層 `def helper_alpha`、`class Box:`、方法 `get`;只改 `get` 的回傳值。`scripts/test_autonomous_loop.py` 內容是 `uses helper_alpha`
```
git 預設標頭:@@ -9 +9 @@ class Box:
修後標頭:    @@ -9 +9 @@ def helper_alpha():
59e8442ed ['mod'] autoloop_full= False
bfb776f33 ['helper_alpha', 'mod'] autoloop_full= True
```
1. 規則只認頂格的 `def`,`class` 行和頂格常數不再能擋住往上找。
2. 這會多出一個沒改到的函式名。它佔挑測試的名額,也讓「自主迴圈要不要整支跑」的結果跟修前不同,跟待驗案例的「自主迴圈那半的判斷不變」不完全相符。
3. 實測看到的方向是多跑檢查。反向情況(原本一個關鍵字都沒有、變成有)要檔名短於 3 字或全中文,我沒有重現。

歸因:有證據的修復回歸。

### 證據包
- 誤報: Edf8ad4a0d61b, E4c3684131213, Eb3394a31c5fa 理由:指的是握鎖小程序寫狀態檔、把輸出導到空裝置、每 0.5 秒看掛鉤還在不在,都是刻意的,程序結束就回收。
- 誤報: Efd5da2dd1c6e 理由:這次改動沒有事件迴圈。

### 圖譜鏡頭
- `Issues/code-loop守衛main-direct盲區`:掛鉤只改了一句提示文字,不影響。
- `Systems/bound-tests-gate`:合約測試閘的邏輯沒動。挑測試的範圍有上面三條偏差,但不碰那條合約。
- `Systems/pitfalls-code-loop`:分級沒動,只有 `affected_keys` 的內容會受 F1、F3 影響。
- `Systems/lumos-cli-read`、`Systems/guard-kill`、`Systems/lumos-cli-lifecycle`:搜尋過濾、guard kill 的回傳碼與 JSON、re-inject 都沒被碰到。
- `Systems/測試執行器`:改了挑測試的判法,影響就是 F2。
- `Systems/loop-convergence-recording`:記帳與收斂邏輯沒動。

### 三問
1. **原問題有沒有行為證據:** 我跑了五支,全過:
   - `t_keys_select_source_guards` 11 項
   - `t_affected_keys_capped` 7 項
   - `t_push_queue_reports_none_without_flock` 1 項
   - `t_push_queue_limit_and_unavailable` 16 項(含具名管道)
   - `t_prepush_queue_before_gates` 7 項

   G3(消費專案略過)沒有實地驗,未判定。G6 的內嵌腳本案例我沒有單獨跑,未判定。
2. **正常、錯誤與相鄰路徑:**
   - 改用 `_regular_own_fd` 後,開不了鎖檔仍回原因並照常跑。
   - 沒拿到鎖時寫狀態檔:掛鉤正常離開或收到 TERM 時,會先殺小程序再刪暫存目錄。被 SIGKILL 時目錄還在。讀碼沒看到可出錯的時序。
   - 「每道閘都在排隊之後」那支測試的假主程式會實際試鎖,沒排過會記成 `none`,斷言不是恆真。
   - 相鄰的偏差是 F1 到 F3。
3. **修前修後:** 三條都是修後才出現,各自的對照見上。

另外,工作樹裡的 `docs/.governance-log.jsonl` 與 `docs/.kill-log.jsonl` 各多了一行未提交。內容是 21:58 的 fix-check 與 kill 紀錄,看起來是派工方背景那次檢查寫的,我沒有動它。我的實驗目錄已刪。
