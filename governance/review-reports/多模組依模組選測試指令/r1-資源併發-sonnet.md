severity: minor

沒有附加段以外的疑慮需另報;固定席節點逐條判斷放在最後。

## F1 「一個平台只建一次」的成本宣稱與函式簽名不相容
severity: minor
blocking: 否 只是多付幾次走檔的時間,判定結果不會錯。

- spec 位置:〈實務隱患〉成本、〈做法〉共用查法第 2 點。
- 引句:「一次執行一個平台只建一次;沒有表的平台不付這個成本。」
- 問題:索引快取是 `_module_cmd_targets` 的參數,誰呼叫誰自己建。spec 範圍 3 寫明 `_run_bound_tests` 簽名不動,所以它內部那份快取交不出來。
  - 一次合約測試閘推送,`_run_bound_tests` 建一次。
  - 外面過濾探針的 `_test_cmds` 要再建一次。
  - 低風險推送的 `_bound_tests_split_by_filterable` 再一次。
  - 規格閘的 `_spec_gate_runnable` 與修正關卡的 `cmd_loop_fix_check` 各自再來。
  - 這些入口沒有共用快取的設計,實際是每個入口各一次,不是每個平台一次。
- 單次成本:走檔本身要讀每一支副檔名符合的檔,不只是測試檔,並逐檔剝註解再跑方法正規式。
  - 幾千支檔是秒級,不致命。
  - 但 `CODE_SKIP_DIRS` 沒有 `.gradle`、`.kotlin`、`out`,這幾個資料夾裡的 `.kt`、`.java` 也會被讀。
  - 認模組本身不貴:每個名字只對少數測試檔往上逐層 `exists`。
- 修法方向:spec 要寫明快取由誰持有,或改承認「每個入口一次」。
- 佐證:
  - file: `scripts/lumos:34399` `_platform_name_files` 每次呼叫都是完整 `_walk_test_files`。
  - file: `scripts/lumos:7413` `_walk_test_files` 逐檔 `read_text`。
  - file: `scripts/lumos:6601` `CODE_SKIP_DIRS` 的內容。
  - file: `scripts/lumos:88097` 與 `scripts/lumos:88140` `_bound_tests_check` 先呼叫 `_run_bound_tests`,後面再自己 `load_platforms` 做探針。
  - file: `scripts/lumos:16489` 現有的 `_redbase_find_one` 也是各入口自己持有 idx,沒有跨入口共用。

## F2 過濾探針的次數與耗時 spec 沒交代
severity: minor
blocking: 否 探針失敗路徑已有既有處理,且結果會快取,只是首推變慢。

- spec 位置:範圍 4、〈做法〉外面四處的過濾探針。
- 引句:「探針自己的快取鍵含指令原文,每條各自快取」
- 問題:表有三十列時,第一次推送最多 30 次序列的真實 Gradle 呼叫。探針迴圈是 `for _root,_cmd in sorted(_pairs)` 依序跑,每次逾時上限 600 秒。
  - 最壞情況約 5 小時。
  - 正常情況是冷啟動 Gradle 的 30 到 60 秒乘以條數。
  - spec 沒有講預期成本,也沒講逾時時的行為。
- 逾時的既有行為:判成「可信」,並寫進 14 天快取。
  - 對一條沒有過濾能力的模組指令,冷編譯逾時會讓它被當成可信 14 天。
  - 這是現況行為,但表一多,被這條路徑放行的指令數跟著變多。
- 修法方向:spec 補一句首推成本,並說明逾時放行的取捨。
- 佐證:
  - file: `scripts/lumos:88143-88157` 探針迴圈。
  - file: `scripts/lumos:87441` `_bound_tests_filter_probe` 預設 `timeout=600`。
  - file: `scripts/lumos:87492-87493` 逾時回 True、說「不因此判它不可信」,並照常寫快取。

## F3 多條指令的逾時與同時跑的行為沒寫
severity: minor
blocking: 否 逾時各自生效、判定取最差,不會錯判;同時跑預設關閉,Gradle 鎖問題不比現況糟。

- spec 位置:範圍 3、〈合約測試閘〉。
- 引句:「同名測試落在多個模組時每條指令都跑、合成一個判定」
- 問題一:逾時沒講清楚。
  - 現況每條指令各自的上限由 `jobs[key]` 帶 `per_test`(預設 180 秒)。同名測試多條指令就是各自一個上限,沒有共用。
  - spec 另寫「耗時相加」。同時跑開啟時,各指令其實是並行的,相加的數字會高於實際牆鐘時間。
  - 說明文字與治理帳的 `secs` 因此失真。
- 問題二:同時跑的邊界沒講。
  - `bound_tests.parallel` 預設是 1。開了之後,同名測試的多條指令會同時對同一個平台根跑 Gradle。
  - 不同模組指令在同一專案根同時跑,會互搶 `.gradle` 目錄的鎖。現況不同測試各一條指令也已經有同樣的風險,所以不是變糟,但 spec 沒承認。
  - 同一組指令(去重鍵 `(root, cmd)` 相同)只會跑一次,沒有互相清掉結果檔的新路徑。
- 修法方向:spec 補一句「耗時取最大還是相加」與「同時跑沿用現況風險」。
- 佐證:
  - file: `scripts/lumos:87721-87730` `jobs` 以 `(root, cmd)` 去重並各帶 timeout。
  - file: `scripts/lumos:87750-87770` 同時跑只在 `workers>1 and len(jobs)>1` 時走 `_bt_run_workers`。
  - file: `scripts/lumos:87970` `_bound_tests_parallel` 預設不並行。

## 殺傷力驗證(問 3、5)查證結論,不列發現
- 隔離樹收得掉:`cmd_guard_kill` 對每組 `with _isolated_worktree(...)`,它的 `finally` 與建樹失敗路徑都會 `remove --force`、刪暫存資料夾、`prune`,Ctrl-C 也走這條。組是依序跑,同時存在的樹數仍是 1,spec 的說法屬實。
  - file: `scripts/lumos:30891-30948` `_isolated_worktree`。
  - file: `scripts/lumos:31759` `cmd_guard_kill` 迴圈。
- 沒有整體時限:`cmd_guard_kill` 非選擇點路徑沒有 `--max-seconds` 或 deadline,那個機制只在選擇點呼叫(`deadline` 參數)用。
  - 組數多只會跑得久,不會有排在後面的組永遠輪不到或被記成別的結果,spec 說「不設組數上限」是一致的。
  - 殺傷力帳本逐條追加,中斷後前面的列保留。
  - 三十組的成本約三十次冷編譯,spec 已承認,不是缺漏。
- 快取一致性:殺傷力驗證只在 HEAD 的隔離樹裡改檔,工作目錄索引不會在執行中被改。分組用工作目錄、執行用 HEAD 的不一致,spec 〈實務隱患〉已寫並有未提交變更的提醒。

## 固定席節點逐條判
- `Systems/bound-tests-gate` 的 INVARIANT(紅、懸空、證不出都擋):不影響。
  - spec 把同名測試取最差(紅 > 證不出 > 沒指令 > 綠),過濾探針沿用現況的「整批改判成證不出」。
  - 紅、懸空、證不出各自仍會擋。
  - 「沒指令不擋但記帳」的路徑也沒變。
- `Systems/guard-kill` 的 INVARIANT 一(rc 優先序):不影響。同名多模組的配方記成 `error`,落在 rc2 那一側,沒有新增能放行的路徑。
- `Systems/guard-kill` 的 INVARIANT 二(`--json` 成功跑完時 stdout 恰一行 JSON):不影響。多的 `module` 欄在結果列裡,診斷仍走 stderr。
- `Systems/lumos-cli-lifecycle` 的 INVARIANT(re-inject 不動 sentinel 外的內容):不影響。spec 沒碰注入與 CLAUDE.md 寫入。
- `Systems/test-profile-multiplatform`、`Systems/gradle模組認法`:沒有附加合約行可對照。spec 抽出 `_gradle_build_dirs_fs` 並要求 `_gradle_module_candidate` 行為不變,有條款 S2 守住。

最嚴重等級:minor,blocking 共 0 條。
