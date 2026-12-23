severity: minor

審材是凍結快照 `r1-snapshot.md`,程式碼對照 `/Users/enzo/harness/lumos-toolchain-small-gaps/scripts/lumos`(唯讀,沒有實跑測試,也沒建臨時目錄)。

## 一、分層與依賴方向:對齊

- **範圍 1**:現在是四個呼叫端先換好檔名,再交給執行入口(`scripts/lumos:54478`、`:54988`、`:59121`、`:88278`)。設計改成交宣告的命令加檔清單,由 `_lint_run_and_parse`(`:57599`)去呼叫 `_lint_cmd_with_files`(`:57773`)。四個呼叫端一起改,不會留下兩套。判佔位符與換檔名仍只走 `:57740` 和 `:57773`,符合 `scripts/test_lumos.py:20753` 的單一實作守衛。
- **範圍 3**:`_skip_env_note` 只吃 `_gate_event_or_warn`(`:2338`)的回傳值,沒有另開寫帳的路。
- **範圍 4**:沿用 `_retro_gov_events`(`:29894`)與 `_cap_retro_fix_cmd`(`:30362`),呼叫方向不變。
- **⚠ 交編排者,不計入不對齊**:換檔名搬進執行入口後,設計沒寫 `cmd_dir` 怎麼傳。現況是規則索引(`:54987`)和新增告警閘(`:59121`)傳 `repo_root`,冒煙(`:52074`)和風險分級(`:88278`)不傳。照抄宣告命令而漏傳,規則索引的逗號佔位符會從相對路徑變回絕對路徑。

## 二、命名與錯誤處理:一條不對齊(F1)

- 先寫帳、看回傳值、再說話,跟既有寫法一致(`:29765-29771`、`:30640-30643`)。
- 範圍 4 的「原因,再給 gov-bad 做法」也跟既有一致(`:30472`、`:30527`)。
- 「讀不動照偏嚴給下一步」保留原樣(`:30649-30652`)。

**F1:冒煙那支改了回傳的東西,名字沒跟著改**

`_lintcheck_smoke_cmd`(`:52051`)現在回傳可直接執行的命令。改完回傳的是要驗的檔清單,函式名裡的 `_cmd` 會讓接手的人以為拿到命令。同一群函式是照回傳內容命名的,例如 `_lint_cmd_with_files` 回命令、`_lint_placeholder_words` 回詞。建議改名。

引句:「冒煙的 `_lintcheck_smoke_cmd` 改成只回要驗哪幾支檔,保住兩種結果的差別」

severity: minor
blocking: 否

## 三、有沒有第二種做法:對齊

- **範圍 3**:既有的 `_ss_say_skip_env`(`:70566`)和 `_cd_say_skip_env`(`:71220`)是各閘自己「印加記」的包裝。全檔沒找到把寫帳三種結果換成一句話的共用函式,所以 `_skip_env_note` 不算重造。
- **`_ss_record`、`_cd_record` 改成回傳**:跟 `_gate_event_or_warn` 的三態約定一致。
- **Android 端到端驗收**:把寫帳結果放進同一份驗收結果,沿用 `_e2e_gate_out` 的 `**kw`(`:62661`)和 `last_e2e` 這條既有通道(`:112632`)。
- **範圍 2**:先用 `in` 篩只是內圈多一道條件,沒有引入新的比對機制。

## 四、落點合不合理:一條不對齊(F2)

- **範圍 1 → `pitfalls-lint-adapter`**:在它的負責範圍內(檔案命令執行與 SARIF 解析)。
- **範圍 3 → `reversibility-governance-ledger`**:共用的寫帳語意放治理帳那篇合理。
- **範圍 4 → `loop-retro` 與 `loop-convergence-recording`**:`cap-decision` 歸前者;後者第 66 行放著要結掉的回頭條件。
- **範圍 5**:只改測試,不需要落點。

**F2:`loop list` 的家沒列進 `lands_in`**

範圍 2 改的是 `loop list` 走的 `_loop_close_stamps`。`loop list` 與關門訊號認法的現況寫在 `Systems/lumos-cli-read` 第 62 行的 `KEY:[2026-09-07 loop list]`。列出的四篇裡沒有一篇在講它(grep `_loop_close_stamps` 與 `loop list`,只有 `lumos-cli-read` 有相關段落)。要寫「先篩再比字界」的脈絡,應該寫進既有那篇,不用另開。

引句:「範圍 2:`_loop_close_stamps` 的內圈先用 `in` 篩。字界比對要求整個編號出現,所以篩掉的一定不會中。」

severity: minor
blocking: 否

## 附加節點逐條:會不會破壞合約

- **`Issues/detekt逗號佔位符代碼審放行的小問題`**:不會。範圍 1 修的就是它第 1 條,其餘條目列在〈不做〉並保留回頭條件。
- **`Issues/列迴圈指令因正則快取爆掉變慢`**:不會。範圍 2 照它的根因修,列出結果不變。
- **`Issues/回頭重讀指紋第六輪放行的小缺口`**:不會。範圍 3 正是它要求的「寫帳成功後才說已記」。
- **`Issues/拆包審的席把行數填成整份`**:不影響,列在第二批。
- **`Systems/room-guard`**:沒看到合約行。跳過照樣放行、照樣記版控帳(第 39 行),只改訊息與先後順序。
- **`Issues/審查收斂規則第七輪放行的小缺口`**:不影響,列在第二批。
- **`Systems/slim-gen-生成器`**:不影響,沒有碰生成器。
- **`Issues/選擇點變異加速第四段代碼審接受風險的待補`**:不影響,列在〈不做〉。
- **`Systems/loop-convergence-recording`**:沒搜到 ★INVARIANT★ 類合約行。範圍 4 只多印原因與做法,帳格式不變,離開碼照舊。

**不對齊共 2 條,其中 major 0 條。**
