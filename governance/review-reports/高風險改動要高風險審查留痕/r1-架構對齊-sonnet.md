severity: major

## 1. 分層與依賴方向:不對齊(一處)

多數對齊:
- 新判定 `_codeloop_record_tier_ok` 放在 `_codeloop_guard_verdict`(`scripts/lumos:92086`)第 4、5 步認紀錄的地方。這些地方原本就呼叫 `_codeloop_record_valid`(`:92291`)、`_codeloop_review_block`(`:92305`、`:92308`)和 `_codeloop_merge_side_pass`(`:92495`)。位置和鄰居一致。
- `_codeloop_pass_verify`(`:80524`)已經用 `_loop_anchor_tier(rows)`(`:41630`;`_codeloop_pass_shape` 在 `:80443` 也用),所以拿它算定錨分級對齊。
- 回傳值多帶定錨分級,在 `_codeloop_pass_verify` 到 `_codeloop_pass_gate`(`:80610`)這條線內,沒有跨層。
- 紀錄寫入端:`_codeloop_gov_log`(`:80335`)已經有 `loop=` 參數,再加一個欄位是同一種延伸。

不對齊:設計要推送閘去看 `docs/.canary-log.jsonl` 在不在(finding 1)。

## 2. 命名與錯誤處理:大致對齊,有兩處小偏差

- 新常數 `_CODELOOP_TIER_MATCH_SINCE` 加 `LUMOS_CODELOOP_TIER_MATCH_SINCE` 的命名,和 `LUMOS_FINDING_SEAT_SINCE`(`:21218`)、`LUMOS_HIGH_RISK_EVIDENCE_SINCE`(`:15236`、`:15368`)同形。
- 測試總檔預設到 9999 年也對齊 `scripts/test_lumos.py:159-163` 的 `setdefault` 慣例。
- 擋下走 `_codeloop_review_block`(`:92492`),`reason_kind="review"`,env 跳過照舊在那裡生效。這是既有路徑。
- 生效日模板選錯(finding 2)。
- 記通過端的拒絕出口沒講清楚(finding 4)。
- 紀錄的 `ts` 讀不動時往擋的方向判,和 `_gated_seats_for` 的 fail 方向(`:41962-41964`)一致。

## 3. 第二種做法:一處

- 推送閘新增一條「看審查帳檔在不在」的路,鄰居裡只有記通過端有(finding 1)。
- 兩種輸入形狀的判定函式是輕度分歧(finding 3)。
- 生效日比法本身沒有新增:用 `_loop_ts_key`,和資安席、發現記席位那兩條同一種。
- 紀錄欄位沿用既有紀錄形狀(本機紀錄檔的欄位加治理帳事件頂層欄位),沒有另開一種紀錄。

## 4. 落點:對齊

- `Systems/pitfalls-code-loop` 已經有 374 行、約 114KB,管 `scripts/lumos`。
- 它的慣例是每個相鄰計劃各加一節帶日期的小節,例如 `## 代碼審記通過前先跑新增告警與表態兩道(2026-11-06,…)`(`:359`)和 `## 代碼審記通過前的選擇點預判(2026-11-21,…)`(`:368`)。
- 這份計劃是同一族(記通過加推送閘的留痕判定),寫進既有那篇對齊,另開一篇反而偏離。
- 該篇很大。如果編排者在意,可以另評要不要拆,但那是整篇本身的議題,不是這份設計造成的不一致。
- 附帶一提:附加參考說那篇「沒寫負責範圍」,這是既有狀態,不歸這份設計。

---

### Finding 1
severity: major
blocking: 是
引句:「通過紀錄沒帶迴圈編號:只看審查帳這支檔(`docs/.canary-log.jsonl`)在不在」
file: `scripts/lumos:92086-92310`。`_codeloop_guard_verdict` 第 4、5 步目前完全不碰審查帳,在這個函式範圍(`:92086-92310`)用 grep 找不到 `canary-log` 或 `lexists`。`scripts/lumos:80526`:這種「帳在不在」的判法只存在記通過端的 `_codeloop_pass_verify`。`scripts/lumos:80527` 的註解寫明,沒有帳時 nodes 不寫、「非空才代表驗過」,也就是這個區分原本就由紀錄自己的 nodes 欄承載。
說明:設計第 5 點自己否決「推送閘讀審查帳」,理由是 CI 讀不到、本機和 CI 會判得不一樣。第 2 點「無迴圈編號」那一條卻讓推送閘依賴審查帳檔存不存在。這既是推送閘去碰它原本不碰的東西,也讓「本機有帳會擋、CI 沒帳放行」重現。這算跨層直呼,也算在記通過端的檔案存在判斷之外多開了一條推送端的判斷路徑。

### Finding 2
severity: minor
blocking: 否
引句:「寫法照處置閘資安席那條既有的生效日(`_SECURITY_SEAT_SINCE`:帶時區、用 `_loop_ts_key` 比),不跟別的生效日共用」
file: `scripts/lumos:16947`。`_SECURITY_SEAT_SINCE` 只是常數,沒有環境變數覆寫,也沒有測試總開關。`scripts/lumos:21218-21226` 的 `_FINDING_SEAT_SINCE` 加 `_finding_seat_since_key()` 才是「帶時區常數、環境變數可給純日期或帶時區、`_loop_ts_key` 比、測試總開關預設 9999」的完整既有寫法,對應 `scripts/test_lumos.py:163`。
說明:結構對,但選的模板不是設計要的那一種。實作請照 `_finding_seat_since_key` 的形狀(純日期補 `T00:00:00+08:00`、讀不動退回常數),不要另寫第三種環境變數解析。計劃的〈依據來源〉和 PRIOR-ART 也該改引這支。

### Finding 3
severity: minor
blocking: 否
引句:「它要吃兩種形狀:本機紀錄(含從治理帳還原的)與合併那一側拿到的原始治理帳事件」
file: `scripts/lumos:80247`。`_codeloop_mark_from_event` 是治理帳事件轉成本機紀錄形狀的正規化出口。`scripts/lumos:82653-82659` 的 `_codeloop_merge_side_pass` 拿到原始事件後用 `ev['kind']`、`ev['head_sha']`(事件形狀)而不是紀錄形狀。
說明:鄰居本來就有兩種形狀並存,設計沿用,所以不判 major。可是新判定要自己認「紀錄的 loop 欄位」和「事件的 nodes 第一項」兩條讀法,等於把正規化責任放進判定裡。更一致的做法是合併那一側先過 `_codeloop_mark_from_event`(設計也已經要它多帶 loop 與 anchor_tier),判定函式只吃一種形狀。

### Finding 4
severity: minor
blocking: 否
引句:「分級是 high 而 `--loop` 指的迴圈定錨不是 high,就拒絕記通過,印同一段指令」
file: `scripts/lumos:80397-80416`、`:80621`、`:80453`。記通過端既有的拒絕出口是 `_codeloop_refusal(code, why, care, *steps)` 回的三段式訊息,由 `_codeloop_pass_gate` 統一以 `pass-refused:{code}` 記治理帳(`:80617-80624`)。light-ratchet 那條(`:80450-80456`)已經印過一條 `lumos loop next … --tier standard` 的開迴圈指令。`_codeloop_pass_mech`(`:80545-80570`)自己擋下則走 `code-loop-pass blocked`(帶 `extra.blocks`)。測試 `scripts/test_lumos.py:158704-158709` 把 `_codeloop_pass_mech` 換成回 bool 的 lambda。
說明:設計寫了「拒絕並印指令」,但沒說走 `_codeloop_refusal` 加 `pass-refused:<code>` 這條,還是走 mech 那條 `code-loop-pass blocked`。設計又要把 mech 的回傳從 bool 改成帶分級,會動到既有測試的模擬形狀。結構沒錯,請在設計裡明講走 `_codeloop_refusal`(新代碼如 `tier-mismatch`)、由 gate 落帳,並把分級用 `_codeloop_guard_verdict.last_*` 這類既有帶值方式或明確的回傳簽名帶出。

---

不對齊共 4 條,其中 major 1 條

⚠ 判不準:無。
