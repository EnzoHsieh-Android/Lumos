severity: minor

整體判斷:修補沒有引入第二種做法,也沒有跨層直呼。有兩條 minor,都在新增的提醒函式和命名上。

**k1**
severity: minor
blocking: no
file: `scripts/lumos` 修後版 `_codeloop_tier_env_warn`(r2-repair.patch 第 254 行)
引句:「if v and not _DAY_RE.fullmatch(v) and _loop_ts_key(v) is None:」
- 不一致:「環境變數讀不讀得動」現在有兩套判法。真正取值的 `_codeloop_tier_match_since_key` 是「純日期加 `T00:00:00+08:00` 後再交給 `_loop_ts_key`」。新函式另寫了一套「不是純日期,而且 `_loop_ts_key` 回 None」。
- 兩套會分歧:`2026-13-45` 這種值通過 `_DAY_RE`(它用 `\d`,不驗月日)。取值那邊補上時間後讀不動,靜默退回常數。提醒這邊因為「是純日期」而不印。我用 python 驗過:`_DAY_RE` 配得上,`fromisoformat("2026-13-45T00:00:00+08:00")` 丟 ValueError。結果是修補宣稱的「有設但讀不動就提醒」在這一類值上漏了。
- 鄰居的做法:`_scope_cover_since` 用 `date.fromisoformat` 驗成真日期,而且判斷和提醒寫在同一支函式裡,沒有兩處各判一次。
- file: `scripts/lumos:16018-16029`(`_scope_cover_since`)、`scripts/lumos:81742-81748`(`_codeloop_tier_match_since_key`)
- 歸因:有證據的修復回歸。我用 `git show` 看修前版本,沒有 `_codeloop_tier_env_warn`,取值函式修前就在,所以這個重複判定是這次新增的。

**k2**
severity: minor
blocking: no
file: `scripts/lumos` 修後版 `_codeloop_tier_deferred_log` 與 `_codeloop_tier_deferred_event`(r2-repair.patch 第 237 至 247 行)
引句:「def _codeloop_tier_deferred_event(repo_root, head_sha, branch):」
- 不一致:兩支函式名字只差尾碼,做的事不同。`_log` 是立旗標再呼叫 `_event`,`_event` 才寫治理帳。
- 鄰居的做法:專案裡寫治理帳的函式叫 `_codeloop_gov_log`,`_log` 尾碼指的是寫帳。這裡的 `_log` 卻是「立旗標加轉呼叫」,接手的人要猜哪支才真的寫帳。
- 結構本身是對的:`_log` 只管旗標,事件只有 `_event` 一個出口。
- file: `scripts/lumos:81799-81809`、`_codeloop_gov_log`
- 歸因:有證據的修復回歸。`_codeloop_tier_deferred_event` 是這次新增,`_codeloop_tier_deferred_log` 修前就有。

**三問**

1. 分層與依賴方向:沒有跨層直呼。
   - 新函式 `_codeloop_tier_deferred_event` 和 `_codeloop_tier_env_warn` 放在 `_codeloop_tier_deferred_log` 旁邊,同在 `_CODELOOP_TIER_*` 常數群之後(`scripts/lumos:81799-81818`)。
   - `_codeloop_tier_deferred_event` 只呼叫 `_gate_event_or_warn`,這和鄰居一致(`scripts/lumos:2325`)。
   - 呼叫方向:推送檢查的三條路(`scripts/lumos:84308`、`93927`、`93943`)經由 `_codeloop_tier_deferred_log`,記通過經由 `_codeloop_pass_gate`(`scripts/lumos:82229`),都走到同一個出口。
   - 提醒函式由 `cmd_code_loop` 在 `pass` 分支(`scripts/lumos:94522`)和 `check` 分支(`scripts/lumos:94566`)各叫一次。
   - 小處不對稱:「推遲」提醒在記通過那邊印在 `_codeloop_pass_gate` 裡面,「值讀不動」提醒卻放在 `cmd_code_loop` 這一層。結構仍然清楚,不單獨列。

2. 命名與錯誤處理:大致一致,有 k2 一處例外。
   - 提醒字串以「提醒:」開頭,印到 stderr,和 `_CODELOOP_TIER_DEFER_SAY` 以及 `LUMOS_FINDING_SEAT_SINCE` 的推遲提醒同一家族(`scripts/lumos:21271`)。
   - 常數 `_CODELOOP_TIER_ENV_BAD_SAY` 的命名和 `_CODELOOP_TIER_DEFER_SAY` 對稱。
   - 事件寫法 `tier-match-since-overridden ... id=<uuid8>` 和 `finding-seat-since-overridden` 同形(`scripts/lumos:21270`)。
   - 與 `_scope_cover_since` 的差別:它的壞值提醒帶 `[lumos]` 前綴,並用 TOLD 集合每個值只講一次。新提醒沒有這兩樣。因為要讓推送前掛鉤轉印,用「提醒:」開頭有理由,這點我不判不一致。

3. 第二種做法:
   - 事件單一出口成立。全檔只有 `scripts/lumos:81808` 一處寫 `tier-match-since-overridden`。`_codeloop_pass_gate` 那段原本行內寫的事件已改叫 `_codeloop_tier_deferred_event`。
   - 但「印提醒字」仍在兩處(`scripts/lumos:82228` 和 `94565`)。修補只宣稱事件單一出口,所以不算違反。
   - 引入的第二套判法就是 k1:判「環境變數讀不讀得動」多了一套。
   - 測試暫改環境變數:`_tm_since` 與 `scripts/test_lumos.py:12185` 的 `_fs_since` 是同一形狀的 context manager,沒有第二套。
   - 決策 d10 的說法對得上程式。`_codeloop_tier_match_applies` 確實拿 `_t.time()` 當壞時間(`scripts/lumos:81755`)。`LUMOS_FINDING_SEAT_SINCE` 那邊壞時間走 badts 往擋的方向判,也就是「照新規則」。
   - d10 的欄位(content、id、context、why_chosen、decided、valid)和 d9 一致。
   - 文件擺放:`_finding_seat_since_key` 的 docstring 加指路,Systems 筆記的段落和驗證紀錄新節,寫法與擺放位置跟同檔其他段落一致。
   - 輕微:d10 的 context 寫了「代碼審第一輪」這類過程紀錄。d9 的 context 也有「設計審抓到」,有先例,不列為 finding。

**修補三問**

1. 上一輪要修的問題,修補後有何可核對的證據?
   - 三條放行路徑的提醒與事件有新增案例:追尾豁免(`t_codeloop_check_bookkeeping_tail_uses_tier_match`)、合併那一側(`t_codeloop_merge_side_uses_tier_match`)、記通過(拆出的 `t_codeloop_tier_match_env_disables_pass`)。
   - 壞值有 `t_codeloop_tier_match_env_disables_all` 內的三種案例(沒設、壞、讀得動)。
   - 這些案例我只對照了程式,沒跑。壞值案例只涵蓋 `""`、`2099-01-01T00:00:00`、`亂字`,所以沒有蓋到 k1 那類假日期。

2. 修補處的鄰居路徑寫法仍一致嗎?
   - 大致一致。事件記法、提醒開頭、測試輔助類都沿用同一套,例外是 k1 的判定重複和 k2 的命名。

3. 每條新發現在修前版本是不是就存在?
   - k1 修前不存在,是修補新增的函式造成。
   - k2 的 `_codeloop_tier_deferred_event` 是修補新增,但 `_codeloop_tier_deferred_log` 修前就在,命名混淆是兩者併存後才出現。
   - 兩條都有 `git show` 修前版本核對。

對照過的既有寫法:`_scope_cover_since`、`_plan_sources_since`、`_kt_sit_spec_since`、`_finding_seat_since_key` 與其提醒、`_loop_ts_key`、`_DAY_RE`、`_gate_event_or_warn`、`_codeloop_gov_log`、`_fs_since` 與 `_tm_since`、決策 d9 的欄位寫法。
