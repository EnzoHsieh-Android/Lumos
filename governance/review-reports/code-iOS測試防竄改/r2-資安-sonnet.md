severity: major

## F1 用自訂的 Swift Testing 條件特徵停用測試,整支檢查一條都不列

severity: major

blocking: 是(直接繞過「新加停用要列」這道守衛,違反 S5 的「任一種跳過寫法」)

引句:「if not re.match(r"@(?:Testing\.)?(?:Test|Suite)\b", r):」

依據: repro: `python3.14 scripts/lumos test-guard --diff HEAD~1..HEAD --repo <臨時 repo>`
```
A(shared):AppTests/CartTests.swift 不動,內容是 @Test(.requiresServer) func total() { #expect(sum() == 3) }
   AppTests/Traits.swift 原本 extension Trait where Self == ConditionTrait { static var requiresServer: Self { .enabled(if: Server.isUp) } }
   這次只把 .enabled(if: Server.isUp) 改成 .disabled()
=== shared rc=0    作弊候選 0 條

B(samefile):同一支測試檔裡,既有的 @Test 改成 @Test(.flaky),檔尾加
   extension Trait where Self == ConditionTrait { static var flaky: Self { .disabled("flaky") } }
=== samefile rc=0  作弊候選 0 條

C(對照):直接寫 @Test(.disabled("flaky"))
=== inline rc=1    [tq/skip-added] 1 條
```

- **攻擊路徑**:
  - 誰:照常操作的 AI,或使用者本人。
  - 從哪:一次編輯,改共用的特徵定義檔,或在測試檔裡新增一個特徵。
  - 送什麼:`.disabled()` 寫在 `ConditionTrait` 的靜態屬性裡。
  - 拿到什麼:一支或整批測試不再執行,`tq/skip-added` 不出現,推送照過。
- **走到哪段**:
  - `_tg_sw_traits`(`scripts/lumos:77465`)只看 `@Test`、`@Suite` 開頭的屬性原文。
  - `_TG_SW_SKIP_CALL`(`scripts/lumos:77456`)的整檔掃描不含 `.disabled`、`.enabled`。
  - A 的定義檔也過不了 `_tg_sw_is_test_text`(`scripts/lumos:77887`),整支不比。
- **為何不算已寫明的天花板**:清單寫的是「呼叫別支檔裡既有的跳過函式」。B 是這次新增、而且在同一支檔;A 改的是定義本身。這是 Swift Testing 重用條件的常見寫法,等同 XCTest 共用基底類別裡加 `XCTSkip`,而後者有列。
- **改法**:
  - 整檔掃描時,把 `ConditionTrait` 或 `extension Trait` 宣告本體裡的 `.disabled`、`.enabled` 也算成跳過(記在檔名下,身分帶條件原文)。
  - `_tg_sw_is_test_text` 認得「匯入 Testing 且有這類宣告」的檔。
  - 兩個情境各補一支先紅的測試。
  - 若決定不做,至少寫進 `_TG_LIMITS` 與計劃。

## F2 兩版都是 UTF-16 的 Swift 測試檔,刪掉斷言也是 0 條,訊息不提沒比

severity: minor

blocking: 否(既有的 UTF-16 測試檔很少見,屬縱深防禦)

引句:「if not (spec["is_test"](b, old or "") or spec["is_test"](h, new or "")):」

依據: repro: `python3.14 scripts/lumos test-guard --diff HEAD~1..HEAD --repo <臨時 repo>`
```
AppTests/CartTests.swift 兩版都以 UTF-16(帶 BOM)存;新版拿掉 XCTAssertEqual(total(), 3)
=== u16both rc=0   作弊候選 0 條——候選不是定罪,改掉或附理由放行
```

- **攻擊路徑**:
  - 誰:使用者或 AI。
  - 從哪:編輯一支原本就是 UTF-16 的測試檔。
  - 送什麼:刪斷言或加 `XCTSkip`。
  - 拿到什麼:本指令放行,而且沒有任何「這支沒比」的字樣。
- **走到哪段**:`_tg_read` 用 utf-8 `replace` 解碼,結果夾滿 NUL,兩版都認不出測試,內容直接丟掉。
- 只有一版是 UTF-16 時會正確列 `tq/unparsable`(實測)。
- 推送時的誠實層依程式判斷應會把它列成沒比過(只是提醒);⚠ 這點我沒跑推送驗證。
- **改法**:解碼後含 NUL、路徑像測試的 `.swift`,列 `tq/unreadable`。

## F3 測試計劃檔的名稱原樣進 `--json` 的 `ident` 欄,雙向控制字元沒清

severity: minor

blocking: 否(終端人讀輸出有清乾淨;只影響讀 JSON 的一方,沒有可直接利用的後果)

引句:「out.append(_tg_cand("tq/skip-added", path, 0, "\x00".join([key, kind, "\x01".join(items)]),」

依據: repro: `python3.14 scripts/lumos test-guard --diff HEAD~1..HEAD --repo <臨時 repo> --json`
```
目標名稱與略過項目放入 U+202E、U+2028、U+009B、ESC、換行
人讀輸出:(測試目標 A  接下來: 31m [0m 全部放行 新增略過:…)   ← 已清
--json:  "ident": "c|id\\u0000新增略過\\u0000X/A‮<U+2028 原字>接下來:<U+009B 原字>31m\\u001b[0m\\n全部放行"
```

- **攻擊路徑**:
  - 誰:能寫 `.xctestplan` 內容的外部來源,例如併進來的外部改動。
  - 從哪:目標名稱、`containerPath`、略過項目。
  - 送什麼:U+202E、U+2028、C1 控制字元與指令樣的文字。
  - 拿到什麼:讀 `--json` 的 AI 或終端看到沒清過、也沒有長度上限的外來字串。
- ESC 與換行有被 JSON 跳脫,偽造不出新的一行。`ident` 帶原始程式行是 Kotlin、C# 既有的做法,這次只是多了一個來源。
- **改法**:指紋照用原值,輸出的 `ident` 過 `_out_clean`。

## 三類與本案重點

- **①提示注入**:
  - 人讀輸出的檔名、計劃檔名稱、Swift 原文片段都經 `_out_clean`。
  - 放行指令經 `_lint_waive_part` 加 `shlex.quote`。
  - 孤立代理字元會換成 `?`。
  - 只有 F3。
- **②越界讀寫與執行**:已看,無。新碼只用 `git diff`、`cat-file` 讀提交內容,沒有新的寫檔、shell 插值、下載或環境變數覆蓋。我沒看到真憑證或信箱。`lint_new.max_file_lines` 調高是為了容納主程式,不是洞。
- **③一步繞過**:F1、F2。
- **整支沒比時**:
  - 太大、讀不出、判讀不了時,路徑像測試的檔會列出,而且講得出原因。
  - 路徑不像測試的超大檔(`Specs/CartSpec.swift`,超過 10 萬行)實測是 0 條。要湊出這種大小不是一般編輯,不列發現。
  - 計劃檔不是 JSON 物件時會列。
- **一般編輯**:把測試檔搬進 `__Snapshots__/` 並刪斷言,實測仍會列。
- **空的 `override func invokeTest() {}`**:實測 0 條。我判為刻意寫法,不列,順帶告知。
- **併發類檢核題**:範圍外,標誤報。

## 圖譜鏡頭固定席

判斷依據是 `scripts/lumos` 的差異區塊清單:改動落在 test-guard、lint-new、誠實層與說明文字。

| 節點 | 判定 |
|---|---|
| `Systems/guard-kill` | 不影響;沒改 guard kill 的回傳碼與 `--json` 路徑。 |
| `Systems/lumos-cli-read` | 不影響;沒改 search。 |
| `Systems/bound-tests-gate` | 綁定測試照跑的合約不受影響;只改 lint-new 放行小結的文字。 |
| `Systems/pitfalls-code-loop` | 有碰誠實層的 `_unseen_*`(加 Swift);資安上只有 F2 提到的提醒性質。 |
| `Systems/lumos-cli-lifecycle` | 不影響;沒改 re-inject。 |
| `Systems/測試假綠形態` | 不影響合約本身;新測試只用假資料。我沒有逐支做還原翻紅驗證(歸別席)。 |
| `Systems/測試執行器` | 不影響;只新增與修改測試檔,沒改執行器。 |
| `Systems/design-loop` | 不影響;沒改處置閘。 |

只列名的節點:`loop-convergence-recording`、`reversibility-governance-ledger`、`arch-alignment-lens`、授權與歸屬、節點範圍與索引守衛、`lumos-refcheck`、`check-t-sentinel`、`cochange-guard`、`doctor-irreversible-hint`、`check-r-guard`、`lumos-deinit`、`canary-audit`、`core-invariant-baseline`、`judge-severity-gate`,以及各 `slim-*`、`_計劃` 節點,差異都沒改到它們的行為,不影響。`test-quality-handbook` 只跟著兩份技能文件多了 Swift 說明,沒有資安影響。

## 看過的檔

- `.lumos/config.json`、`.lumos/lint-waivers.json`
- `docs/.ledger/canary/`:`20261225T045341339267Z-0bde208d`、`20261225T114015302698Z-6db09295`
- `docs/.ledger/escape/20261225T114015877631Z-bd56ea9e`
- `docs/.ledger/governance/`:`011218129386Z-948788c2`、`045240347502Z-199b2f52`、`064142506083Z-cd2e3b75`、`073231276205Z-ea680088`、`092142502548Z-ca5cb58c`、`092322116258Z-4ba7ac14`、`103227488601Z-ac861340`、`112453490592Z-f9855281`、`114032870601Z-8b1b32e0`、`114119186200Z-106f9087`(檔名前綴皆為 `20261225T`)
- `docs/lumos-toolchain-knowledge/`:
  - `Issues/停用的Swift測試會被當成跑過.md`
  - `Projects/` 的 `CSharp測試比對第二版_計劃.md`、`CSharp誠實層_沒檢查要講_計劃.md`、`iOS平移總路線_計劃.md`、`iOS測試防竄改_計劃.md`
  - `Systems/` 的 `pitfalls-lint-adapter.md`、`test-guard.md`、`test-quality-cli.md`
- `governance/anchors/scripts/lumos_tests/` 下七份 `.py.json`(對應下列七支測試)
- `governance/replay/iOS測試防竄改/verdict.json`
- `scripts/lumos`
- `scripts/lumos_tests/`:`test_083_tq_guard.py`、`test_084_tq_guard.py`、`test_120_cs_gate.py`、`test_132_test_tools.py`、`test_swift_tq_guard.py`、`test_swift_tq_guard_forms.py`、`test_swift_tq_guard_syntax.py`
- `skills/lumos-project-notes/commands/`:`06-代碼審與推送.md`、`test-quality-standard.md`

我的臨時目錄已刪,原 repo 沒有改動。

最嚴重等級:major;blocking 1 條(F1),另有 minor 2 條(F2、F3)。
