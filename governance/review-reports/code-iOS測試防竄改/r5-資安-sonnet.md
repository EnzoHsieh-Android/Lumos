severity: major

## F1 舊測試用直呼 await 時,把斷言包進 `Task { }` 後一條都不列

severity: major
blocking: 是(照常的一次編輯就讓整支測試的斷言失效,推送檢查回乾淨)
引句:「if not (_TG_SW_REAL_WAIT.search(old, prev["body_s"]) or _TG_SW_HELD.search(old, prev["body_s"])):」
依據: repro: `env -u FORCE_COLOR python3.14 p1.py`(在臨時 git repo 提交改動前後兩版,呼叫 `_tg_analyze`;「修前」是 a0202087,「修後」是 7a9ce5d9)

```
改動前: func testA() async throws {
            let v = try await sut.load()
            XCTAssertEqual(v, 1)
        }
改動後: func testA() {
            Task {
                let v = try await sut.load()
                XCTAssertEqual(v, 1)
            }
        }
=== await 直呼改包 Task(XCTest)
  修前  []
  修後  []
=== await 直呼改包 Task(保留 async)
  修前  []
  修後  []
=== await 直呼改包 Task(Swift Testing)
  修前  []
  修後  []
```

- **攻擊路徑**
  - 誰:照常操作的 AI。
  - 從哪:改測試檔的一次編輯,例如為了修「同步函式裡不能 await」。
  - 送什麼:把原本直呼 `await` 與斷言整段包進 `Task { }`。
  - 拿到什麼:測試不等 Task 就結束,斷言失敗也不會讓它紅;`tq/` 檢查沒有任何候選。
- **走到哪**:`_tg_sw_wait_gone` 的前提是舊版有回呼式等待(`wait(for:)`、`confirmation`、`.wait()`、`await … {`、`.value`)。直呼 `try await sut.load()` 換行,兩個樣式都不中,直接回 False。斷言文字與條數沒變,其他規則也不報。
- **歸屬**:原本就有,這次修補沒補到。
- **跟天花板清單的關係**:清單寫的是 `tq/conditional-assert` 的「閉包不判」。計劃的等待那節寫「交給 `Task`、`async` 的一律算」,讀者會以為包 Task 抓得到。實際後果是整支測試永遠綠。
- **怎麼改**:既有測試裡,原本不在非同步閉包內的斷言這次落進 `Task`、`detached`、`async`、`asyncAfter` 的閉包,而新版沒有等待,就列 `tq/assert-weakened`。這條不以舊版有回呼式等待為前提。
- **未驗部分**:我沒有跑 XCTest 證明執行期會綠(本席不跑 xcodebuild)。依據是非結構化 Task 不被同步測試等待。

## F2 特徵定義裡省略點的 `disabled { }` 接在逗號後,修補後不再列

severity: minor
blocking: 否(寫法少見)
引句:「if b[m.start()] != "." and (_TG_SW_DECL.search(b, *near) if b[m.end() - 1] == "(" else not _TG_SW_BARE_BRACE.search(b, *near)):」
依據: repro: `env -u FORCE_COLOR python3.14 p3.py`

```
改動前: static var ci: [any TestTrait] { [.tags(.a)] }
改動後: static var ci: [any TestTrait] { [.tags(.a), disabled { !hasNet }] }
=== 對照:.disabled 帶點
  修前  [('tq/skip-added', ...)]
  修後  [('tq/skip-added', ...)]
=== 省略點、逗號後
  修前  [('tq/skip-added', ...)]
  修後  []
```

- **攻擊路徑**
  - 誰:照常操作的 AI。
  - 從哪:改自訂特徵的定義。
  - 送什麼:在陣列裡多加一個省略點的 `disabled { }`。
  - 拿到什麼:掛這個特徵的測試全部可能略過,不列。
- **原因**:**這次修補造成**。新的 `_TG_SW_BARE_BRACE` 只收句首、`?`、`:`、`=`、`return`,陣列或引數裡的 `[`、`,`、`(` 之後都被當成布林值。
- **編譯確認**:`swiftc -typecheck` 只停在找不到 Testing 巨集外掛,沒有回名稱解析錯誤。這不算完整編譯通過。
- **怎麼改**:前一個非空白字是 `[`、`,`、`(` 時也認。

## F3 `case` 標籤只取到第一個冒號,冒號後的樣式放寬看不到

severity: minor
blocking: 否(要帶標籤的關聯值樣式,較少見)
引句:「c = sb.find(":", a, a + 300)」
依據: repro: `env -u FORCE_COLOR python3.14 p3.py`

```
switch env { case .run(mode: .ci): throw XCTSkip()  ... }
=== 對照:case .ci 改 _
  修前  []
  修後  [('tq/skip-added', ...)]
=== case .run(mode: .ci) 改 .run(mode: .local)
  修前  []
  修後  []
```

另跑 `.run(mode: .ci)` 改 `.run(mode: _)`(跳過與 `return` 兩種),兩版都是 `[]`。

- **攻擊路徑**
  - 誰:照常操作的 AI。
  - 從哪:改 `switch` 的 case 樣式。
  - 送什麼:`.run(mode: .ci)` 改成 `.run(mode: _)`。
  - 拿到什麼:原本只在一種情況略過,現在全部略過,不列。
- **歸屬**:漏洞原本就有。這次修補新增的「switch 加上所在的 case」身分沒有蓋到這種寫法。
- **怎麼改**:找冒號時跳過括號(用現成的 `br`),取最外層那一個。

## F4 參數表抽成常數後,刪常數裡的一列不列,工具印的清單也沒講

severity: minor
blocking: 否(抽成常數那一次會列出不見的字面值;之後的刪列屬設計只看字面的邊界)
引句:「arguments: 的每一個值 → [(第幾組參數, 原文)];zip 的每一欄各算一組。」
依據: repro: `env -u FORCE_COLOR python3.14 p1.py`

```
改動前: let cases = [1, 2, 3]  + @Test(arguments: cases)
改動後: let cases = [1, 3]     + @Test(arguments: cases)
=== 參數表抽成常數後刪一列
  修前  []
  修後  []
```

- **攻擊路徑**
  - 誰:照常操作的 AI。
  - 從哪:改測試檔裡的共用參數表。
  - 送什麼:刪掉會紅的那一列。
  - 拿到什麼:那組輸入不再被測,不列。
- **歸屬**:原本就有。
- **怎麼改**:`_TG_LIMITS` 與測試品質標準補一句「參數寫成常數、在常數裡刪列看不到」。或同檔常數的陣列字面一起展開比。

## 三類逐項

- **① 提示注入**:沒有發現。
  - 候選的檔名與 `extra`(跳過條件、測試計劃目標名、參數值)都經 `_out_clean`。
  - `test-guard --json` 改用 `_json_text_escaped`。
  - `lint-new --json` 的 `new[]` 不帶 `ident`。
  - 實跑帶 U+2028 的計劃檔略過項目,印出時已換成空白。
  - 修補讓跳過條件原文(可含字串)進到擋下訊息,但會清控制字元、限長,跟既有斷言原文同一慣例。
- **② 讀寫與執行越界**:沒有發現。
  - 新碼只經 git 批次讀物件,不寫檔、不開 shell。
  - 測試檔裡的子程序呼叫是清單參數呼叫本 repo 的工具。
  - 沒看到密鑰或信箱。
  - 沒動安裝腳本、掛鉤、CI。
- **③ 守衛繞過**:見 F1 到 F4。
  - 整支沒比的情況:解析不了、計劃檔不是 JSON、讀不出都會列候選。
  - 超過上限而路徑不像測試的 `.swift` 不列候選,但沒有算進「比過」,誠實層有宣告 Swift 時會列出。
  - `.lumos/config.json` 把 `max_file_lines` 調高,是讓大檔仍被檢查,不是放寬。

## 圖譜固定席逐條

- `Systems/guard-kill`:不影響。diff 沒動 `guard kill` 的離開碼與 `--json` 輸出。
- `Systems/lumos-cli-read`:不影響。沒動 `search` 的過濾。
- `Systems/bound-tests-gate`:不影響閘的判定。只有綁定測試檔新增與改斷言,本席沒跑那些測試。
- `Systems/pitfalls-code-loop`:只有 guard 格共用的 `_unseen_guard_files` 改接 `_tg_text_compared`。失敗時仍回 None、全部照列,偏向多講。
- `Systems/lumos-cli-lifecycle`:不影響。沒動 re-inject。
- `Systems/測試假綠形態`:不影響那條合約的程式路徑。本報告不審測試的前置斷言。
- `Systems/測試執行器`:只多了分檔的測試檔,沒看到執行器本身改動。
- `Systems/design-loop`:不影響。沒動處置閘。
- 只列名的其餘節點:我沒有逐篇打開。從 diff 看,改動集中在 test-guard、誠實層、說明文字,沒有看到跟它們相關的資安面。

## 看過的檔與讀法

**`scripts/lumos`**:diff 分段讀過,主要判讀邏輯都看了。少數分段輸出被截斷的地方,只重讀了部分。

**文件、設定、帳本**:只看新增行或摘要輸出,長行有截斷,沒有逐行讀完。
- `.lumos/config.json`、`.lumos/lint-waivers.json`
- `docs/.ledger/canary/20261225T045341339267Z-0bde208d.jsonl`
- `docs/.ledger/canary/20261225T114015302698Z-6db09295.jsonl`
- `docs/.ledger/canary/20261225T125858790049Z-b53bca8b.jsonl`
- `docs/.ledger/canary/20261225T134803265722Z-1093a501.jsonl`
- `docs/.ledger/canary/20261225T162757437277Z-5e335a1c.jsonl`
- `docs/.ledger/escape/20261225T114015877631Z-bd56ea9e.jsonl`
- `docs/.ledger/escape/20261225T125859625285Z-eb5056d6.jsonl`
- `docs/.ledger/escape/20261225T134804005644Z-ba844f62.jsonl`
- `docs/.ledger/escape/20261225T162758044751Z-96ea766d.jsonl`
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
- `docs/.ledger/governance/20261225T134806286326Z-7fd01a41.jsonl`
- `docs/.ledger/governance/20261225T160917853882Z-9ceed935.jsonl`
- `docs/.ledger/governance/20261225T162803107335Z-05ffed67.jsonl`
- `docs/.ledger/kill/20261225T163156411914Z-03255e52.jsonl`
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
- `skills/lumos-project-notes/commands/06-代碼審與推送.md`
- `skills/lumos-project-notes/commands/test-quality-standard.md`

**測試檔**:沒有逐行讀完,只用搜尋掃過子程序、憑證、路徑與網址,並看了片段。
- `scripts/lumos_tests/test_083_tq_guard.py`
- `scripts/lumos_tests/test_084_tq_guard.py`
- `scripts/lumos_tests/test_120_cs_gate.py`
- `scripts/lumos_tests/test_132_test_tools.py`
- `scripts/lumos_tests/test_swift_tq_guard.py`
- `scripts/lumos_tests/test_swift_tq_guard_forms.py`
- `scripts/lumos_tests/test_swift_tq_guard_syntax.py`

我自己的臨時目錄已刪除,上面的 `p1.py`、`p3.py` 也一併刪了;輸入已寫在各條裡,可照著重建。

最嚴重等級:major;blocking 1 條(F1)。
