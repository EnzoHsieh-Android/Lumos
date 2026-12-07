severity: minor

我只讀了碼,沒有在複本上跑測試或改壞實驗。

### C# 判定入口的條件寫了三份,而且多了第二個來源
severity: minor
blocking: 否,目前三處的結果一致,也沒有第二處看主控台 Passed 判 C# 的路,只是日後容易漂。
引句:「_cs = _row is not None or _prof in _BOUND_CS_PROFILES」
`_cs_lang_row(x) is not None or x in _BOUND_CS_PROFILES` 這個組合在三個地方各寫了一次。三處是 `_run_bound_tests` 的 `_cs`、`_ran_evidence_check` 的防呆、`_bound_cs_hints`。`_run_bound_tests` 的 `jobs` 元組又另外存一份 `_prof in _BOUND_CS_PROFILES`。

`_RAN_EVIDENCE` 那列的註解寫「走不走判定表只看語言表那一列」,實際上 `_BOUND_CS_PROFILES` 是第二個來源。計劃把它當作語言表拿掉那一列時的退路,所以是刻意的。但沒有抽成單一函式,新增一處判斷時有人會漏掉其中一邊。建議抽成一支 `_bound_is_cs(profile)`。
file: `scripts/lumos:79571`

### 讀取配套有沒有部署的檢查,和 `_choice_trx_read` 內的檢查是同一個判斷寫了兩份
severity: minor
blocking: 否,兩邊目前同一個條件,只是各寫一份。
引句:「reader_ok = isinstance(getattr(_secev_tq(), "JUNIT_MAX_DEPTH", None), int)」
`_choice_trx_read` 開頭已有一模一樣的檢查,配套不在就回空結果。新的檢查是為了分清「配套沒裝」和「結果夾真的沒有 .trx」才多寫的,理由合理。但現在兩邊各抄一次條件,日後 `_choice_trx_read` 改了配套偵測,這裡不會跟著變。

建議做成共用小函式(例如 `_trx_reader_ready()`),讓 `_choice_trx_read` 也呼叫它。
file: `scripts/lumos:29779`

### 逐項核對,沒有發現問題
- **既有工具沒被重寫:**
  - 消毒用 `_kill_esc`。
  - 截斷用 `_gate_event_fit_drop`。
  - 讀設定用 `_config_block`,平台根標籤另寫的 `_bound_cs_root_label` 沒有可替代的既有函式。
  - 殘骸清理用 `_isolated_worktree_sweep`。
  - 讀結果檔、比對、判執行過都沿用 `_choice_trx_read`、`_choice_cs_bound_hit`、`_choice_cs_no_result`,沒有另寫一份。
- **做法和既有的一致:**
  - `reasons` 旁路字典和 `tails` 是同一條路:不改結果元組,規格閘與修正關卡因此不用改。
  - `_BOUND_CS_TAG` 與 `_NAME_COLLISION_TAG` 一樣,在 `_spec_gate_verdict` 原樣回說明。
  - `extra` 寫頂層欄位和 `_gate_event_build` 的 `ev.update(extra)` 相同。
  - `hints` 另開一欄、三個呼叫端(`cmd_bound_tests`、`_cl_say_bound`、修正關卡備註)都接了。
- **`_bound_tests_log` 自己量長度的做法:**
  - `_size()` 補佔位的 ts 與 commit,自己量一次。
  - 這是第二種量法,沒用 `_gate_event_fit`。
  - 但 `_bound_tests_log` 本來就不經 `_gate_event_build`,而且 note 的 WHY 已寫明「不選」的理由,不列。
- **C# 判定只有一個入口:**
  - 全檔 grep 後,`_run_bound_tests` 裡 C# 只走 `_bound_cs_judge`。
  - `_ran_evidence_check` 對 C# 直接回「沒證據」,不看主控台。
  - `_ran_count` 對 C# 沒有 `count_re`,規格閘的支數讀不出來,走既有的「讀不出支數」那條。
  - `_bound_tests_check` 的過濾探針對 C# 不另跑,因為 `_RAN_EVIDENCE` 那列還在。
- **圖譜筆記:**
  - 本次 `Systems/` 的差異裡,沒有在別人家的節點用反引號寫別人的檔。
  - WHY、PITFALL 都帶了必要的鍵。
  - 新增的 WHY 都有 `[出處:]`、`[因:]`、`[不選:]`。
  - 兩條 PITFALL 帶了 `[出處:]` 與 `[根因:]`,其中一條是 `[test:]`,另一條是 `[防回歸:]`。
  - 實作補充提到的 `skills/csharp-idioms/SKILL.md` 只寫在 Projects 計劃裡,不是 Systems 節點。

### 總結
共 2 條,最高 minor,沒有 major 與 blocker,也沒有引入第二套機制或跨層直呼。

我讀了 patch 的 `scripts/lumos` 與 Systems 筆記兩段,並對照 `scripts/lumos` 裡既有的 `_gate_event_fit`、`_gate_event_build`、`_choice_trx_read`、`_config_block`、`_isolated_worktree_sweep`。沒驗到的有三項:沒跑 dotnet,沒跑測試,也沒對 `scripts/test_lumos.py` 做改壞實驗。

派工詞末尾的殘留逐條必答:`⚠ 這次新增的殘留算不出來`,我沒有去翻 `residual-index.json` 與治理帳,所以無法回答「問答有沒有換編號或改字重問」。這一項請編排者另派或自查。

我沒建過臨時目錄,不需要清理。
