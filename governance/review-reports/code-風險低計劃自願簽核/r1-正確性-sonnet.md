severity: minor

我跑了 diff 提到的測試,沒找到會讓行為出錯的洞。在 `-k sgfix_*` 與 `-k signoff_expected` 下共 27 支(含新增 5 支),全綠,沒留下 `gctl-run-*` 暫存。我另在臨時副本(已刪)各做了兩次人工改壞。兩處的測試仍全綠,下面 F1、F2 是這個測試缺口。

### F1 規格閘「自願簽」那一行的計劃比對,拿掉後測試照綠
severity: minor
blocking: 否
引句:「mine = [e for e in evs if e.get("kind") == "expected-signed" and isinstance(e.get("plan"), str) and nfc(e["plan"]) == nfc(rel)]」
file: `scripts/lumos:16832`(提交 81c83abc 版)

1. 改壞方式:把 `mine` 裡的 `nfc(e["plan"]) == nfc(rel)` 拿掉。
2. 下一步 `_expected_sign_hits(mine, rel, sha)` 仍會按計劃再濾一次。所以「這份有沒有簽過」的判斷靠 `mine` 非空才成立,這個改壞只影響「沒簽不印」。
3. 改壞後,帳裡只要有任何一份別的計劃的 expected-signed,從沒簽過的風險低計劃 B 也會印「表改過、跟簽的那一版不同」。
4. 我在副本改壞後跑 `-k sgfix_spec_gate_voluntary`,結果 8 passed、0 failed。
5. `t_sgfix_spec_gate_voluntary_sign_line` 的「沒簽不印」只在帳裡完全沒有簽核時驗過,從沒放過「別份計劃有簽」的帳。
6. 受影響的是 `規格閘.md` 與函式說明寫的「沒簽不印」。不影響 rc 與留痕,所以我判 minor。

### F2 `_expected_sign_hits` 的 NFC 比對沒有任何測試守著
severity: minor
blocking: 否
引句:「nfc(e["plan"]) == nfc(prel) and e["table_sha"] == sha]」
file: `scripts/lumos:17988`(提交 81c83abc 版)

1. 改壞方式:在副本把 `nfc(e["plan"]) == nfc(prel)` 改成 `e["plan"] == prel`。
2. 跑 `-k expected`,結果 132 passed、0 failed。
3. 這支 helper 現在同時給推送前和規格閘那一行用,說明也寫了「plan(NFC 比)」。沒有一支測試放進 NFD 或 NFC 不同寫法的計劃路徑。
4. NFC 比對在這次 diff 前就沒有測試,不是這次引入的。這次新增的第二個使用者(自願簽那一行)也沒補。
5. 我走不出一個實際會 NFD/NFC 不一致的輸入(簽核與規格閘的路徑都來自 `env.find`),所以只標 minor。

### F3 議題 `規格閘判不到演算法密集的計劃` 用 `status: resolved` 收掉了沒修的問題
severity: minor
blocking: 否
引句:「使用者 2026-12-05 裁定不做(原話:「第二,不花這個成本」)」
file: `docs/lumos-toolchain-knowledge/Issues/規格閘判不到演算法密集的計劃.md`

reference.md 第 371 行的議題狀態列舉裡有 `wontfix`。這份議題實際是「不做」,卻標成 `resolved`,之後讀圖譜的人會以為問題已修好。這是措辭精度問題,不會讓推送被擋。

### manifest 逐條判定

- `test_lumos.py:163826`(RUF059 `p2`)、`:163903`(RUF059 `d2`、`p2`)、`:163944`(RUF059 `p`):都是測試裡解包出來沒用到的變數,誤報。沒用到的 `_hre_repo` 回傳值不影響斷言。
- `test_lumos.py:163946`(DTZ005 `datetime.now()` 沒帶 tz):誤報。`ts` 只是寫進假治理帳的字串,`cmd_gov` 的過濾是用日期字串比,不比時區。

### 其他逐項走過的結果

- **自願簽與必簽分流(`_expected_requirement` 回 None 的三種情況)**:三種都走 `_expected_voluntary_table`,行為一致。
  - 生效日前和人裁寫回這兩種沒有專屬測試,只有門判低有測。
  - 但分流是「回 None 就自願」,一個判斷點,沒看到會分歧的路徑。
- **`voluntary` 在寫入、讀帳、統計三處**:`_gate_event` 的 extra 有寫,`_GOV_FIELD_TYPES` 有 `(bool,)`,`_gov_row` 用 `is True`,統計用 `is not True`/`is True` 分流。
  - 舊事件沒有這欄,記成 False,算必簽。
  - 非布林的 voluntary 整行被型別表跳過,測試 S20 ③ 有驗。
  - 舊版 lumos 讀新事件時,型別表不認識的欄位會被忽略,不會壞。
- **規格閘那一行的出口順序**:印在 `_spec_gate_print_door` 之後、`_spec_gate_print_rejections`、待決問題、依據來源、`--no-run` 提早返回之前,每個出口前都會印。`judged["door"]` 在這個位置已經有值。
- **rc 與留痕不變**:函式沒有回傳值、也不寫帳,而且 `evs` 讀的是 `_gov_vc_gate_events`,保證只有 dict。帳壞或帳不存在時安靜不印,不影響 rc。
- **同一計劃多筆簽核**:`_expected_sign_hits` 是「任一筆相符」,S13 ④ 驗了簽 A、簽 B、改回 A。
- **寫一半**:自願簽的寫入走原本的 `_gate_event`,沒改。自願簽簽不成的路徑回 2 且不寫事件。
- **規格閘讀整本帳的成本**:這次風險低的計劃也會讀整本治理帳。實測帳 23MB、12.7 萬行,比對 84 筆 signoff 約 0.05 秒,可接受。
- **新舊互讀**:自願簽事件能被推送前的 `_expected_sign_hits` 認(S14 驗過)。
  - 後果是:AI 或人簽的自願簽,之後計劃升成風險高、表沒改,就算必簽已簽。這是設計(d14),不算洞。

### 圖譜鏡頭固定席答覆

- `lumos-cli-read.md` 的 ★INVARIANT★(search 預設排除 superseded、不排除 stale):這次沒碰 search 路徑,不影響。
- `design-loop.md` 的 ★INVARIANT★(處置閘第五步,計劃條款 `[綁定測試:有]`):diff 只改了高風險計劃 S6 的條款內容。
  - S6 仍綁 `t_signoff_expected_refuse`,新子斷言也加在同一支測試裡,不影響。
- `bound-tests-gate.md` 的 ★INVARIANT★(綁定測試逐支真跑):S6 沿用同一支測試,新增 S11–S14、S20 都有綁測試名,不影響。
- `測試假綠形態.md` 的 ★INVARIANT★(還原翻紅釘要配前置斷言):S11 與 S13 都有「★前置★」斷言證明現場成立,S14 也有。F1、F2 就是前置斷言放不進的缺口,所以只標 minor。
- `guard-kill.md`:沒碰 `guard kill`,不影響。
- `pitfalls-code-loop.md`、`loop-convergence-recording.md`、`reversibility-governance-ledger.md`(★RISK★):
  - 治理帳加 `voluntary` 欄位,讀端只認 `(bool,)`,不改既有事件的欄位。
  - pitfalls 與審查帳那兩篇沒碰。
- 超出上限、只列名的節點:沒逐篇讀。

### 臨時目錄
我建的臨時目錄只有 `/tmp/lumos-seat-work/code-風險低計劃自願簽核/r1/正確性-sonnet`,已用字面指令刪除。沒有留下 `gctl-run-*`,審材 repo 沒改。

最高嚴重度:minor
