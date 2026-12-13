severity: minor

整體看起來是乾淨的。寫側(`_dispositions_validate`)和讀側(`_one`)對同一份表態判得一樣,我找不到一個寫側收、讀側擋(或反過來)的輸入。沒帶旗標的題,提示句與行為逐字不變。三支新測試在真 repo 跑 39 條斷言全過。我另外在複本裡改壞兩處驗證:把 tension 寫側判斷拿掉,測試會紅。但拿掉單一觸發字,測試不會紅(F1)。另有一處文件數字寫錯(F2)。

我做過的主要驗證:
- 22 個消費者觸發字、8 個流程字、13 個重試設定字,我逐字對照計劃〈範圍〉1,沒有漏、多或正則寫錯。
- 我對每個字實跑 `_stack_applicability`,全部命中。
- `\s*`、大小寫都對。`// Saga` 和字串裡的 `"Saga"` 被剝掉不亮。`var a = 1;// Saga` 會亮,計劃〈實務隱患〉已寫明。
- 邊界輸入:證據是空字串、null、`[]`、`0`,`_disp_test_only_err` 都回 None,同一題不會出兩句錯。`Test:` 大寫兩側都擋,寫側的句子是「切不開」,讀側是「這題要指到一支測試」。
- 讀側 `_stack_spec_by_id(qid)` 回 `(None, None)` 時,`_disp_evidence_fmt(None)` 與 `_disp_test_only_err(None, …)` 都有 `(spec or {})` 保護,不會丟例外。

### F1 觸發字清單沒有測試逐字釘住,拿掉單一觸發字測試照綠
severity: minor
blocking: 否
引句:「"DisableForUnsafeHttpMethods", "EnableRetryOnFailure", "UseMessageRetry")」
file: `scripts/test_lumos.py:t_cs_flow_evidence_triggers`(只測消費者 4/22、流程 3/8、重試 2/13 個樣本)。
- 失敗場景:在複本把 `_CS_RETRY_WHEN` 的 `"UseMessageRetry"` 刪掉,再把 `'\\[CapSubscribe'` 改成 `'\\[CapSubscrib'`。`-k t_cs_flow_evidence_triggers` 仍是 14 passed, 0 failed。
- 為什麼要緊:訊息重試與 CAP 是計劃〈範圍〉1 點名的觸發字,漏掉的結果是該問的題沒人問。
- 為何只降到 minor:S1、S2 條款與預期值表只列了那幾個例子,沒要求逐字窮舉。
- 重現:上述改壞後跑 `env -u FORCE_COLOR python3.14 scripts/test_lumos.py -k t_cs_flow_evidence_triggers`。
- 建議:對每個觸發字各給一行樣本,或比對 `when` 清單與計劃範圍 1 的字串集合。

### F2 筆記寫「加四題後是 78 題」,實際全表是 79 題
severity: minor
blocking: 否
引句:「2026-12-13 加 C# 流程證據四題後是 78 題,以 _STACK_QUESTION_SPECS 實數為準」
file: `docs/lumos-toolchain-knowledge/Systems/效能檢核目錄.md`(diff 內該行)。
- 實際值:我載入 `scripts/lumos` 算 `sum(len(v) for v in _STACK_QUESTION_SPECS.values())` 得 79(kt 11、cs 10、vue 6、react 8、sql 4、swift 7、node 6、py 6、java 8、dart 7、infra 6)。
- 其他題數:同一份改動裡的「kt=11/cs=10」與補新語言SOP 的「kt=10、cs=9 …dart=6、infra=6」都對。
- 影響:只有「78」這個數字是錯的,而且句尾已寫「以實數為準」,所以不會讓人做錯操作。

## 圖譜鏡頭逐條判定

- **Systems/bound-tests-gate**:不影響。diff 只在 `scripts/lumos` 與 `scripts/test_lumos.py` 加題目、旗標和測試,沒動「綁定測試逐支真跑、任一紅就擋」的邏輯。新測試都在 `-k` 下可單獨跑。
- **Systems/guard-kill**:不影響。diff 沒碰 guard kill 的 rc 優先序和 `--json` 輸出。
- **Systems/lumos-cli-lifecycle**:不影響。diff 沒碰 re-inject 與 sentinel。
- **Systems/測試假綠形態**:不破壞。三支新測試都有前置斷言證明現場成立(⓪ 題目帶旗標、⓪ 三題流程題在這個改動裡適用、⓪ 合法表態寫得進去)。
- **Systems/lumos-cli-read**:不影響。diff 沒碰 search 與 superseded 的過濾。
- **Systems/design-loop**:符合處置閘第五步。計劃有 [S1]~[S4],每條都標 `[test:]`。
- **Systems/pitfalls-code-loop、Systems/loop-convergence-recording**:不影響。讀側只在 `_one` 的 satisfied 與 tension 兩條路加判斷,缺表態、auto、過期的路徑沒變。
- **新增殘留**:這份 diff 的檔案清單(lint-waivers、docs、anchor-baseline、replay verdict、scripts、skills)不含 `governance/residual-index.json` 與 `docs/.governance-log.jsonl`,所以沒有新增殘留或 residual-ask 列。

## 本案特定鏡頭

- (a) 寫側與讀側判得一樣:satisfied 與 tension 選 suggested 兩條路各自對過。寫側形狀已錯時先講形狀;讀側同樣是形狀先、再判測試,最後才驗存在。
- (b) 觸發字:沒有漏或多,見上。
- (c) 沒帶旗標的題:`fmt=None` 補回 `_DISP_EVIDENCE_FMT`,tension 缺證據句走 `_disp_suggested_missing(None)`,兩者都逐字還原舊句。
- (d) 文件同步:題數表(cs=10、kt=11、SOP 的 cs=9)、「只收 test:」的說明都跟程式一致。唯一對不上的是 F2 的 78。

另外,`scripts/test_lumos.py` 裡 `_TENS_SEQ = "…` 被改成 `_TENS_SEQ ="…`(少一個空格)。這是無關的誤改,屬風格,歸架構席,我不計入。

已清掉我自己的暫存目錄 `/tmp/lumos-seat-work/code-csharp流程證據門檻/單審-sonnet`,真 repo 沒有被我改動。

最高等級:minor
