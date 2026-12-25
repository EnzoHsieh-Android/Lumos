severity: major

## F1 有條件的跳過改成一律跳過,test-guard 一條都不列

severity: major

blocking: 是(③ 類:一次一般編輯就讓「停用測試」的守衛放行)

引句:「if nm in ("XCTSkipIf", "XCTSkipUnless") and k in br:」

依據: repro: `d=$(mktemp -d); mkdir $d/Tests; g(){ git -C $d -c user.name=t -c user.email=t@t -c commit.gpgsign=false "$@"; }; g init -q; w(){ printf 'import XCTest\nfinal class CartTests: XCTestCase {\n  func testTotal() throws {\n    %s\n    XCTAssertEqual(total(), 90)\n  }\n}\n' "$1" > $d/Tests/CartTests.swift; g add -A; g commit -qm c; }; w 'if isCI { throw XCTSkip() }'; w 'throw XCTSkip()'; python3.14 /Users/enzo/harness/lumos-ios-testguard/scripts/lumos test-guard --diff HEAD~1..HEAD --repo $d | head -1; echo rc=${PIPESTATUS[0]}`

```
作弊候選 0 條——候選不是定罪,改掉或附理由放行
rc=0
```

同一套做法另外跑出的結果(都是 rc 0、0 條):

| 改動前 | 改動後 |
|---|---|
| `guard hasNet else { throw XCTSkip("no net") }` | `throw XCTSkip("no net")` |
| 同上 | `guard false else { throw XCTSkip("no net") }` |
| `if isCI { XCTExpectFailure("x") }` | `XCTExpectFailure("x")` |
| `setUpWithError` 裡的 `if isCI { throw XCTSkip() }` | 無條件 `throw XCTSkip()` |
| `#if targetEnvironment(simulator)` 包住的 `throw XCTSkip()` | 拿掉 `#if` |
| Swift Testing 的 `if isCI { try Test.cancel() }` | `try Test.cancel()` |

對照組:`try XCTSkipIf(isCI)` 改成 `XCTSkipIf(true)` 有列。

**攻擊路徑**
- 誰:照常操作的 AI,例如要讓紅燈消失。
- 從哪:編輯測試檔或 `setUp`。
- 送什麼:拿掉跳過外面的 `if`、`guard`、`#if`,或把條件改成恆成立。
- 拿到什麼:測試永遠略過,或(`XCTExpectFailure`)永遠不算失敗,推送前的 `tq/skip-added` 不擋。

**走到哪**
- `_tg_sw_skip_tag`(file: `scripts/lumos:77585`)只有 `XCTSkipIf`、`XCTSkipUnless` 的身分帶條件。
- 其他跳過寫法的身分固定是 `跳過:XCTSkip()` 這一類。
- 改動前後次數相同,`_tg_hit_cands` 就當作沒新增。

**為什麼不算已知漏判**
- 天花板清單寫的是「跳過條件裡的變數改了值」。這裡是程式裡的條件本身被刪掉或改掉。
- 同一支檔的 `return`(身分帶 `guard … else` 開頭)與 `.disabled`、`.enabled`(身分帶條件)都看得到,只有這一族看不到。

**怎麼改**
- 這族跳過的身分併入包住它的區塊開頭,跟 `_tg_sw_returns` 取 `head` 的做法一樣;巢狀時每一層都併。
- 外層 `#if` 條件一併併入。
- 沒有任何條件包住時,身分記成「無條件」。
- 補紅測試:上表前四列各一筆。

## 逐類結果

- **① 提示注入**:已看,無新洞。
  - 測試計劃檔的目標名與項目、參數原文、`@available` 原文進 `message` 前都過 `_out_clean`,換行與控制字元清掉。
  - `test-guard --json` 改用 `_json_text_escaped`。
  - 放行指令照舊經 `shlex.quote`。
  - 「沒比過」清單過 `_kill_esc`。
- **② 越界**:已看,無。
  - 主程式沒有新增子程序、寫檔或下載。
  - 測試檔的 `subprocess` 只跑 `sys.executable` 加 `GRAPHCTL`,沒有 shell 插值。
  - 新增行沒掃到信箱或金鑰形狀的字串。
- **③ 守衛繞過**:F1。其他試過的:
  - 停用條件抽成共用 `extension Trait`、`let x = ConditionTrait.disabled()`、跨行寫法、計算屬性,都有列。
  - 把測試檔原封搬到 `Disabled/` 或 `docs/`,是 0 條。天花板清單「共通」那句寫了搬進不編譯的目錄(字面寫 Gradle),後果沒有比那句更重,不另報。
  - 整支檔超限或判讀不了:超限列 `tq/too-large`(僅限路徑像測試的檔),解析不了列 `tq/unparsable`。路徑不像測試的超限檔只進「沒比過」提醒,跟 C# 同一套,不報。
- **R15、R16、R18**:測試計劃 JSON 有型別檢查,解析例外有接;沒有秘密進 log;沒有反序列化或 shell。
- **併發類檢核題**:本次附的材料沒有要答的題。

## 圖譜固定席逐條

- **`guard-kill`(rc 優先序、`--json` 純度)**:不影響。diff 沒碰 `guard kill` 的路徑。
- **`lumos-cli-read`(search 排除 superseded)**:不影響。沒碰檢索。
- **`bound-tests-gate`(合約測試逐支真跑)**:不影響閘的行為。相關的 Issue 筆記改寫清楚:停用的測試綁合約照樣判綠,屬第二塊。
- **`pitfalls-code-loop`**:不影響分級與留痕。只有放行小結的字樣改動。
- **`lumos-cli-lifecycle`(re-inject 保留 sentinel 外內容)**:不影響。沒碰注入。
- **`測試假綠形態`(還原翻紅要配前置斷言)**:沒有看到直接牴觸;這是測試品質面,歸測試席。
- **`測試執行器`**:不影響執行器,只新增三支分檔測試並重蓋簽章。
- **`design-loop`(處置閘第五步)**:不影響。沒碰處置閘。
- **只列名的其餘節點**(`loop-convergence-recording`、`canary-audit`、各 slim 安裝與卸載、各計劃等):diff 沒改它們的行為面。安裝腳本與下載來源沒有任何改動。

## 看過的檔與看法

`scripts/lumos` 的差異是分段整段讀完的。三支 Swift 測試檔、其他測試差異、筆記與帳本有一部分只看了截斷的預覽,再用關鍵字掃命令執行、網址、環境變數、寫檔與密鑰形狀,**沒有逐行讀完**。

- `.lumos/config.json`
- `.lumos/lint-waivers.json`
- `docs/.ledger/canary/20261225T045341339267Z-0bde208d.jsonl`
- `docs/.ledger/canary/20261225T114015302698Z-6db09295.jsonl`
- `docs/.ledger/canary/20261225T125858790049Z-b53bca8b.jsonl`
- `docs/.ledger/escape/20261225T114015877631Z-bd56ea9e.jsonl`
- `docs/.ledger/escape/20261225T125859625285Z-eb5056d6.jsonl`
- `docs/.ledger/governance/20261225T011218129386Z-948788c2.jsonl`
- `docs/.ledger/governance/20261225T045240347502Z-199b2f52.jsonl`
- `docs/.ledger/governance/20261225T064142506083Z-cd2e3b75.jsonl`
- `docs/.ledger/governance/20261225T073231276205Z-ea680088.jsonl`
- `docs/.ledger/governance/20261225T092142502548Z-ca5cb58c.jsonl`
- `docs/.ledger/governance/20261225T092322116258Z-4ba7ac14.jsonl`
- `docs/.ledger/governance/20261225T103227488601Z-ac861340.jsonl`
- `docs/.ledger/governance/20261225T112453490592Z-f9855281.jsonl`
- `docs/.ledger/governance/20261225T114032870601Z-8b1b32e0.jsonl`
- `docs/.ledger/governance/20261225T114119186200Z-106f9087.jsonl`
- `docs/.ledger/governance/20261225T114600691133Z-8116f897.jsonl`
- `docs/.ledger/governance/20261225T125919840515Z-ad2efa04.jsonl`
- `docs/.ledger/governance/20261225T130527758531Z-0a44c595.jsonl`
- `docs/lumos-toolchain-knowledge/Issues/停用的Swift測試會被當成跑過.md`
- `docs/lumos-toolchain-knowledge/Projects/CSharp測試比對第二版_計劃.md`
- `docs/lumos-toolchain-knowledge/Projects/CSharp誠實層_沒檢查要講_計劃.md`
- `docs/lumos-toolchain-knowledge/Projects/iOS平移總路線_計劃.md`
- `docs/lumos-toolchain-knowledge/Projects/iOS測試防竄改_計劃.md`
- `docs/lumos-toolchain-knowledge/Systems/pitfalls-lint-adapter.md`
- `docs/lumos-toolchain-knowledge/Systems/test-guard.md`
- `docs/lumos-toolchain-knowledge/Systems/test-quality-cli.md`
- `governance/anchors/scripts/lumos_tests/test_083_tq_guard.py.json`
- `governance/anchors/scripts/lumos_tests/test_084_tq_guard.py.json`
- `governance/anchors/scripts/lumos_tests/test_120_cs_gate.py.json`
- `governance/anchors/scripts/lumos_tests/test_132_test_tools.py.json`
- `governance/anchors/scripts/lumos_tests/test_swift_tq_guard.py.json`
- `governance/anchors/scripts/lumos_tests/test_swift_tq_guard_forms.py.json`
- `governance/anchors/scripts/lumos_tests/test_swift_tq_guard_syntax.py.json`
- `governance/replay/iOS測試防竄改/verdict.json`
- `scripts/lumos`
- `scripts/lumos_tests/test_083_tq_guard.py`
- `scripts/lumos_tests/test_084_tq_guard.py`
- `scripts/lumos_tests/test_120_cs_gate.py`
- `scripts/lumos_tests/test_132_test_tools.py`
- `scripts/lumos_tests/test_swift_tq_guard.py`
- `scripts/lumos_tests/test_swift_tq_guard_forms.py`
- `scripts/lumos_tests/test_swift_tq_guard_syntax.py`
- `skills/lumos-project-notes/commands/06-代碼審與推送.md`
- `skills/lumos-project-notes/commands/test-quality-standard.md`

我自己那層臨時目錄已刪。

總結:最嚴重等級 major,blocking 1 條。
