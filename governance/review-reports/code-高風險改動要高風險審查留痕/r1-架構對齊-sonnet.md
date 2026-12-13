severity: major

我只改了 j1 的引句。原來寫成「時間讀不了」,審材裡是「時間讀不動」,所以對不上。新引句我用 `grep -F` 逐字比對過,在 `r1-snapshot.patch` 裡找得到。j2 的引句也確認過,在審材裡出現 2 次,內容不變。

## 問 1:分層與依賴方向

大致對齊,沒有跨層直呼。

- 新的判定函式 `_codeloop_tier_reason`、`_codeloop_record_tier_ok`、`_codeloop_tier_match_applies` 放在 `_codeloop_mark_from_event` 旁邊,同一個 code-loop 區塊。
  - 它們只往下呼叫 `_loop_ts_key`、`_rf_qloop`、`_out_clean`、`_gate_event_or_warn` 這些既有函式。
  - 沒有新的分層。
- 同版、追尾豁免、合併那一側三條路共用 `_codeloop_record_tier_ok`。
  - 合併側新加的 `tier=None` 參數一路傳到 `_codeloop_merge_side_lookup` 和 `_codeloop_merge_side_record`。
  - 表態那一關不傳,行為不變。
  - 這跟既有的 `_codeloop_merge_side_lookup` 兩關共用的設計一致。
- 記通過那一側,`_codeloop_pass_mech` 把算好的 tier 往外帶,交給 `_codeloop_pass_verify`,沒有另算一次。
  - 回傳型別從 bool 改成 tuple、`_codeloop_pass_verify` 從 3 元組改成 4 元組。
  - 我查過呼叫端:`_codeloop_pass_gate` 與 `scripts/test_lumos.py:159268`、`159273` 都改了,沒有漏的。
- 副作用旗標 `_codeloop_guard_verdict.last_tier_deferred` 跟旁邊的 `last_bound`、`last_dispositions` 等同一種寫法。
  - file: `scripts/lumos:93735-93741`

## 問 2:命名與錯誤處理

大致對齊,有一處第二種做法放第 3 問。

- 擋下出口用 `_codeloop_refusal("high-needs-loop"|"tier-mismatch", why, care, *steps)`,跟 `no-loop`、`bad-loop`、`verdict-failed` 等同一個三段式。
  - file: `scripts/lumos:81929`、`81961-82074`
- 外來字串過 `_rf_qloop(_out_clean(...))` 或 `_esc_clean`,同鄰居。
- 生效日常數與環境變數覆寫:
  - `_CODELOOP_TIER_MATCH_SINCE`、`_codeloop_tier_match_since_key` 逐行同構於 `_FINDING_SEAT_SINCE`、`_finding_seat_since_key`。
  - file: `scripts/lumos:21224-21233`
- 推遲生效日不靜默的事件:
  - 事件名 `tier-match-since-overridden` 加 `id=uuid` 尾巴,同 `finding-seat-since-overridden`。
  - file: `scripts/lumos:21269`
- 治理帳新欄位 `anchor_tier` 沒值就省略,沿用 `_codeloop_write`、`_codeloop_gov_log` 既有的 `loop=None` 做法。

### j1 時間讀不動時的處理,是第二套比法
- 新碼的 `_codeloop_tier_match_applies` 遇到時間讀不動(空、缺、不是字串、沒帶時區),改拿判定當下的時間去比(`k = _t.time()`)。
- 專案現有的生效日比法,是讀不動一律照新規則。
- 作者在程式註解與系統筆記都自承這是偏離先例,理由是「開關一設所有地方一起停」的回退要求。
- 但這樣專案裡同類生效日有了兩套讀不動語意,接手的人要猜哪套。
- 理由本身有說服力,所以標 ⚠ 交編排者定:要不要承認並明文記成新慣例,或把回退要求改用別的方式達成。
- 判定依據是 major 錨:第二種做法。

引句:「時間讀不動(空、缺、不是字串、沒帶時區)拿判定當下的時間比:現在已過生效日就往擋的方向判」

- 佐證:file: `scripts/lumos:21254-21262`(`_finding_seat_required_block` 先例)
- 佐證:file: `scripts/lumos:22723`(`_loop_ts_key` 讀不動回 None)

severity: major
blocking: yes

### j2 推遲提醒事件的程式碼出現兩份
- `_codeloop_pass_gate` 內聯了一份 `_gate_event_or_warn(... "tier-match-since-overridden ...")`。
- `_codeloop_tier_deferred_log` 裡又有一份同樣的事件字串。
- 這是結構對、寫法重複。鄰居是 `finding-seat-since-overridden` 只在一處發。
- 差別只在後者多設旗標,可以抽出共用的發事件那一行。

引句:「f"tier-match-since-overridden branch={_esc_clean(str(branch), 80)} sha={str(head_sha)[:8]} id={uuid.uuid4().hex[:8]}",」

- 佐證:file: `scripts/lumos:81796-81801`、`82212-82215`

severity: minor
blocking: no

## 問 3:第二種做法

除了 j1,其餘都沒有新工具或新慣例。

- 測試造假專案:`_tm_high` 直接呼叫 `_make_high_tier_repo`,`_tm_marker` 用 `_mp_git`,`_tm_check` 走 subprocess。
  - file: `scripts/test_lumos.py:29209`、`29304`
- 環境變數暫改的輔助:`_tm_since` 是 class,跟 `_fs_since`(`scripts/test_lumos.py:12184`)、`_ksp_since`(`141701`)同形。
  - `_hre_since` 等是函式形,但鄰居本來就兩種都有,不判不一致。
- 測試總檔開頭加了一行 `setdefault("LUMOS_CODELOOP_TIER_MATCH_SINCE", "9999-12-31")`,跟其他 `*_SINCE` 同一排。
  - file: `scripts/test_lumos.py:163`
- 合併側的私有鍵 `_tier_deferred`、`_tier_supplement` 加在事件 dict 上,跟既有的 `_source` 私有鍵同一手法。

## 文件

對齊。

- `skills/lumos-code-loop/SKILL.md`、`skills/lumos-code-loop/reference.md`、`skills/lumos-project-notes/commands/06-代碼審與推送.md`、`skills/lumos-project-notes/reference.md` 都是在原有那一行或那一格裡加括號補句。
  - 位置與寫法同該檔其他條目,沒另開新段。
- `Systems/pitfalls-code-loop.md` 新增 `d9` 決策、WHY 行與一節說明,放在同檔既有段落之後,四欄格式同前。
- `Systems/reversibility-governance-ledger.md` 是在既有 WHY 行補一句,同樣是補寫、不另開段。

不對齊共 2 條,其中 major 1 條。

- j1 標 ⚠:作者有說理由,但仍是第二套比法,請編排者裁。
