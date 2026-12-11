severity: minor

整體判斷是結構對得上。這輪修補沒有引入第二種做法,也沒有跨層直呼。只有一處文件跟程式對不上,是白話敘述的小誤差。

## finding

**m1**
severity: minor
blocking: no
file:line: 驗證紀錄 `docs/lumos-toolchain-knowledge/Verification/2026-12-11_高風險改動要高風險審查留痕實作驗證.md`,新增的「代碼審第二輪之後補的」第二條(r3-repair.patch 第 156 行)
引句:「推送檢查那支另加一個不存在的日期實跑」
不一致處:文件說「另加」,程式實際是把 `t_codeloop_tier_match_env_disables_all` 迴圈裡的 `"亂字"` 換成 `"2099-02-30"`(r3-repair.patch 第 332、333 行)。那支的子程序測試少了「亂字」這個值,不是多一個值。亂字改由 `t_codeloop_tier_env_key_values` 在函式層蓋住。其餘數字都對得上:壞值 7 種、讀得動 3 種、沒設 2 種,跟測試的值表一致。
對照:file: `scripts/test_lumos.py:138823`(新測試的值表)
歸因:有證據的修復回歸。「另加」是這輪新寫的敘述。我用 `git show ee437a29:scripts/test_lumos.py` 看修後版本,值表確實是替換。

## 三問

**1. 分層與依賴方向**
- 新函式 `_codeloop_tier_env_key` 放在 `scripts/lumos:81742`,緊貼它服務的 `_codeloop_tier_match_since_key`(81753)和 `_codeloop_tier_env_warn`(81820)。這一整段在同一個 `_CODELOOP_TIER_*` 常數區裡,沒有拆到別處。
- 它只呼叫 `os.environ`、`_DAY_RE`、`_loop_ts_key`,都是鄰居 `_finding_seat_since_key`(`scripts/lumos:21227`)用的同一批。被呼叫的只有同區兩支,沒有跨層直呼。
- 立旗標函式 `_codeloop_tier_deferred_mark`(81807)的呼叫端是 84316、93935、93951。三處都是原本的呼叫點,只換名字。

**2. 命名與錯誤處理**
- 改名後的 `_codeloop_tier_deferred_mark` 避開了跟 `_codeloop_gov_log`(81914)同形的 `_log` 尾碼。它搭配的 `_codeloop_tier_deferred_event` 與 `_gate_event_or_warn`(2325)一致,事件只在 `_event` 那一處寫。
- 二元組回傳 `(鍵或 None, 有設但讀不動)` 跟同區的 `_codeloop_tier_match_applies` 和 `_codeloop_record_tier_ok` 同形,都是回元組。
- 提醒走 `print(..., file=sys.stderr)`,通道跟鄰居一樣。唯一的差別是鄰居 `_plan_sources_since`(15605)、`_kt_sit_spec_since`(83751)、`_scope_cover_since`(16014)用 `*_TOLD` 集合讓同一個值只講一次,這支每次呼叫都印。這是 r1 就有的寫法,不是這輪造成的。推送檢查與記通過各叫一次,所以不會重複。我不把它當 finding。
- 鄰居 `_finding_seat_since_key` 讀環境變數與判讀都在同一支裡,沒有回元組。這支多回一個旗標,是因為取值與提醒分成兩支,屬於有意的拆法。

**3. 第二種做法**
- 「環境變數只在一處讀」是真的。在修後版本的 `scripts/lumos` 搜 `LUMOS_CODELOOP_TIER_MATCH_SINCE"`,讀取只有 81746 一處。其餘出現這個名字的地方都是提醒字串。測試端的讀寫(`setdefault` 在 164 行、`_tm_since` 類)是暫改環境變數用的,不是第二個判讀點。
- 舊名 `_codeloop_tier_deferred_log` 在程式、測試、`docs/**/*.md` 都沒有殘留,我也看了本機 `~/.claude/skills/lumos-*`。
- 新測試沿用既有寫法:`_load_lumos_inproc()`(`scripts/test_lumos.py:277`,同檔有 1313 處用)、暫改環境變數用 `_tm_since`(138626)、攔 stderr 用 `import contextlib as _cl`、`import io as _io` 搭 `_cl.redirect_stderr`。同檔已有多處同寫法(例 `scripts/test_lumos.py:32316`、`49575`、`58516`)。
- 測試說明第一行標了 `[S7]` 和「應抓到」,跟同檔慣例一致。
- 計劃 S7 一行掛三支 `[test:]`,同一行本來就掛兩支,寫法一致。

## 文件
- 計劃 S7 與〈回退〉新加「日曆上沒有的日期退回常數,並印一行值讀不動的提醒」,跟程式相符:`_codeloop_tier_env_key` 對 `2099-02-30` 回 `(None, True)`。
- 系統筆記該段的措辭與擺放跟同節其他條目一致。
- 驗證紀錄新增的「代碼審第二輪之後補的」小節,格式跟前一節「代碼審第一輪之後補的」一致。除 m1 之外沒有其他不符。

## 修補三問
① 可核對的證據:新測試 `t_codeloop_tier_env_key_values` 逐值同時問取值和提醒,涵蓋日曆上沒有的日期、全形數字、不帶時區的時間、空白、沒設。原本日曆上沒有的日期取值退回常數、提醒不響,現在兩邊都問 `_codeloop_tier_env_key`。程式碼層面看,判讀只剩一個來源。我沒有跑測試。

② 鄰居路徑:三個呼叫端只換名字,其餘寫法跟修前一致。

③ 新發現的歸因:m1 只存在於修後版本。

對照過的既有寫法:`_finding_seat_since_key`(21227)、`_plan_sources_since`(15605)、`_scope_cover_since`(16014)、`_kt_sit_spec_since`(83751)、`_gate_event_or_warn`(2325)、`_codeloop_gov_log`(81914)、`_codeloop_guard_verdict.last_*` 旗標(93763、94572)、`_tm_since`、`_load_lumos_inproc`。
