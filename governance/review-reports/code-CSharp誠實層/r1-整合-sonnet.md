severity: major

我的 tmp 目錄沒建任何東西,所以沒有要刪的暫存。我的測試跑留下兩份 `gctl-run-*` 現場在 `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/`。其中一份 `gctl-run-omnkvtqd` 我已刪;另一份分不出是哪個,按「不用萬用字元」的規則留著,交給編排者處理。

## Findings

1. `t_honest_test_guard_names_unseen_cs` 在這份 diff 上本機實跑就是紅的
severity: major
blocking: 是(綁在 S2 的測試紅,推送前閘與 CI 會擋)
`_TG_LIMITS` 第一條新加了「…講沒比過」。`test-guard` 文字輸出每次都會印這張清單。測試裡「換成含 .cs 後不再唸」那條斷言 `"沒比過" not in out1`,所以永遠不成立。
重現:`python3.14 scripts/test_lumos.py -k t_honest_test_guard_names_unseen_cs` 回 `✗ S2 _TG_SRC_EXTS 換成含 .cs → 不再出現沒看提醒行`、`9 passed, 1 failed`。`-k honest` 整體是 72 passed, 1 failed,就是這一條。
這是斷言寫錯,不是功能錯:要判的是提醒行不見,不是整份輸出不含「沒比過」。
引句:「check("S2 _TG_SRC_EXTS 換成含 .cs → 不再出現沒看提醒行", "作弊比對只看" not in out1 and "沒比過" not in out1, out1[-400:])」
file: `scripts/test_lumos.py:160472`

2. `_TG_LIMITS` 被 `test-quality-standard.md` 逐字釘住,這份 diff 只改了一邊
severity: major
blocking: 是(`t_tq_guard_cli_contract` 會紅,而且手冊對得上的說法也變假)
`t_tq_guard_cli_contract` 的最後一條斷言,取標準檔「抓不到」那段,拿掉反引號後必須等於 `";".join(_TG_LIMITS)`。diff 改了 `_TG_LIMITS` 第一條,卻沒動 `skills/lumos-project-notes/commands/test-quality-standard.md` 第 39 行。計劃〈範圍〉6 與〈回退〉也沒列這份檔。
重現:用 python 載入 `scripts/lumos`,對 `test-quality-standard.md` 第 39 行取同一段,比對結果 `seg == ";".join(m._TG_LIMITS)` 印 `False`。
我沒把 `-k t_tq_guard_cli_contract` 跑到底(逾時,輸出是空的),所以這一條的「紅」是從上面的比對推出來的,不是看到測試真的紅。
引句:「_TG_LIMITS = ("只認 Kotlin 與 Java 的 @Test 這類註記標的測試(Kotest 字串式、Spek、JUnit 3 不認);測試平台宣告的其他語言(例如 .cs)的檔會在提醒裡講沒比過",」
file: `scripts/test_lumos.py:125783`(逐字比對的斷言在 125783 附近,函式是 `t_tq_guard_cli_contract`)
file: `skills/lumos-project-notes/commands/test-quality-standard.md:39`

3. `Systems/pitfalls-lint-adapter.md` 還寫舊的收尾行字面
severity: minor
blocking: 否(措辭精度,不會讓人做錯事)
該篇寫「收尾行直接寫『★這次改動沒有被檢查★』」,現在 not-checked 那行開頭是「提醒:新增告警閘:」。diff 沒碰它。它只是句子還對得上子字串,三個月後有人用「行首」去 grep 會落空。
引句:「print(f"  {_pre}新增告警閘:{_head}({'、'.join(_bits)})")」
file: `docs/lumos-toolchain-knowledge/Systems/pitfalls-lint-adapter.md:55`

## 各鏡頭逐條判定

1. 呼叫端與讀者:全 repo 對 `作弊比對看過`、`這次改動沒有被檢查`、`沒能完整檢查`、`新增告警閘:` 做 grep,沒有程式、掛鉤、`.github/`、`skills/` 在比對舊字面,只剩上面第 3 條的筆記字句。`test-guard --json` 的 `limitations` 與 `unseen` 沒有程式讀者(grep 無)。唯一讀 `_TG_LIMITS` 的是第 2 條的標準檔比對。
2. 筆記與手冊:四篇 Systems 筆記與計劃 `lumos lint` 都是 0 問題。兩份手冊的新句子與程式行為一致(提醒在型錄與 ast-grep 之前印、rc 不變、`unseen` 的欄位形狀 `{files:[{path,kind}],error}` 對得上)。缺口是第 2 條漏掉的 `test-quality-standard.md`。`anchor verify` 顯示 15 個檔案與基準一致。`refcheck` 在 06 手冊報 missing 4 筆,我沒追是不是舊帳;`SKILL.md` 全 ok。
3. 消費專案:新舊掛鉤與新舊主檔混搭都沒問題。舊掛鉤的放行過濾字面和新變數 `_cl_ok_forward_re` 一字不差,「提醒:」開頭的新行新舊掛鉤都轉印。變數定義在 path-clean 之後、所有分支之前,在 `set -u` 下每條路徑都有值。我沒跑 `-k prepush` 的全部測試(逾時),掛鉤本身沒測到其他片段切取的問題。
4. 測試與綁定:`spec-trace` 顯示 S1–S5 都綁到存在的測試,S6 是人工,懸空 0。S1、S3、S4、S5 的綁定測試實跑全綠。S2 的綁定測試是紅的(第 1 條)。S3 對〈預期值表〉的純改名、被刪二進位、例外不寫帳、逾時 0 個 git 呼叫都有對應斷言。
5. 圖譜鏡頭:
   - `bound-tests-gate` 的 ★INVARIANT★ 不受影響:合約測試閘的判定與 rc 沒動,只是掛鉤多了一個變數。
   - `pitfalls-code-loop` 的判定函式只加了一個放行時才跑的收尾掛勾,`blocked` 為真時不叫、不寫帳、不改 rc,`reason_kind` 路徑不變。
   - 其餘 `guard-kill`、`design-loop`、`lumos-cli-lifecycle`、`lumos-cli-read`、`測試假綠形態` 沒碰到。
   - `Issues/code-loop守衛main-direct盲區` 牽連的 `pre-push`:改動只在轉印樣式的具名化,沒有影響 main-direct 的判定。

最高 severity:major,blocking 2 條(第 1、2 條)。
