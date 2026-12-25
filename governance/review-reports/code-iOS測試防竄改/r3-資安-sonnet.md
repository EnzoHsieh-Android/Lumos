severity: major

## F1 自訂特徵定義裡不寫開頭的點(`disabled()`、`enabled(if:)`),改停用條件完全不列

severity: major

blocking: 是(照常的一次編輯就繞過守衛)

引句:「_TG_SW_OFF_TRAIT = re.compile(r"\.\s*(disabled|enabled)\s*[({]")」

依據: repro: python3.14 -B -c 'import importlib.machinery as m;L=m.SourceFileLoader("lm","/Users/enzo/harness/lumos-ios-testguard/scripts/lumos").load_module();[print(repr(b),L._tg_sw_trait_defs(p["blank"],p["keep"],p["bmap"])) for b in ("enabled(if: flag)","disabled()","enabled(if: false)",".disabled()") for p in [L._tg_sw_parse("import Testing\nextension Trait where Self == ConditionTrait {\n    static var needsServer: Self { "+b+" }\n}\n")]]'
```
'enabled(if: flag)' []
'disabled()' []
'enabled(if: false)' []
'.disabled()' [('跳過:.disabled()', 97)]
```

- **誰**:使用者本人,或照常改碼的 AI。
- **從哪**:改共用特徵定義檔,例如 `ShopTests/Traits.swift`。
- **送什麼**:在 `extension Trait where Self == ConditionTrait` 的靜態成員裡,把 `enabled(if: flag)` 改成 `disabled()` 或 `enabled(if: false)`。靜態成員裡呼叫同型別的靜態方法本來就不用寫點。
- **拿到什麼**:每支掛 `.needsServer` 的測試都被停掉,推送前比對沒有任何 `tq/skip-added`。
- **實測**:
  - 這個寫法通過 `swiftc -typecheck`(含 Testing 模組,rc=0)。
  - 臨時 repo 跑 `lumos test-guard --diff`:兩種改法都是「作弊候選 0 條」、rc 0;同一處寫成 `Self.disabled()` 會列 1 條。
- **跟工具自述不符**:抓不到清單寫「掛上既有的自訂條件特徵(.flaky)看不到,改它的定義才列」,計劃寫「看它的定義:改定義就能停掉一整批」。這個寫法改了定義也不列,清單沒講。
- **修法**:只在 `_tg_sw_trait_defs` 認出的定義範圍內,讓開頭的點變成可省,並排除宣告行(`func enabled(`)。`@Test(...)` 屬性那條路照舊要點。補一條先紅的案例。

## F2 定義跨多行(大括號放下一行、三元分行)時,範圍在第一行就截斷,改條件不列

severity: minor

blocking: 否(要特定排版才會發生,屬縱深防禦)

引句:「變數與函式只看同一行);沒有大括號就到行尾,= 結尾的多看一行。」

依據: repro: python3.14 -B -c 'import importlib.machinery as m;L=m.SourceFileLoader("lm","/Users/enzo/harness/lumos-ios-testguard/scripts/lumos").load_module();[print(repr(s),L._tg_sw_trait_defs(p["blank"],p["keep"],p["bmap"])) for s in ("func allman() -> ConditionTrait\n{\n    .enabled(if: false)\n}\n","let onCI: ConditionTrait = isCI\n    ? .enabled(if: false)\n    : .enabled(if: true)\n") for p in [L._tg_sw_parse("import Testing\n"+s)]]'
```
'func allman() -> ConditionTrait\n{\n    .enabled(if: false)\n}\n' []
'let onCI: ConditionTrait = isCI\n    ? .enabled(if: false)\n    : .enabled(if: true)\n' []
```

- **誰、從哪**:使用者或 AI,改這類排版的特徵定義。
- **送什麼**:把條件改成 `false`。
- **拿到什麼**:掛它的測試停跑,推送沒列。臨時 repo 實跑兩種都是 0 條、rc 0。
- **修法**:下一個非空行以 `{`、`?`、`:`、`.` 開頭時,把範圍延伸過去。或至少在抓不到清單寫明只看同一行。

## 三類逐項

- **① 提示注入**:沒有發現。
  - 實測測試計劃檔的目標名與略過項目塞換行、ESC、U+202E、假的「接下來」「擋下:」:人讀輸出裡換行與控制字元都被清成空白,偽造不出新段落。
  - `--json` 走 `_json_text_escaped`。
  - 剩下的只是一行內的自然語言,限在 300 字的括號裡,不列。
- **② 讀寫與執行越界**:已看,無。
  - 內容一律從 git 物件讀,不跟捷徑、不照外來路徑寫檔。
  - 沒有新的 shell 插值、下載、密鑰或信箱。
  - 測試檔只在自建臨時 repo 操作。
- **③ 非刻意就能繞過的守衛**:F1、F2。另外看過下列幾項,沒有發現:
  - UTF-16 帶 BOM、CRLF 加 UTF-8 BOM(拿掉斷言照列)。
  - `@Suite(.disabled())`、不帶型別標註的 `ConditionTrait.enabled(...)`。
  - 改副檔名、搬進 `__Snapshots__`。
  - 整支因上限沒比:像測試的路徑列 `tq/too-large`;其他路徑不列候選,但沒看清單仍會列出,與 C# 既有做法一致。
- **R15/R16/R18**:測試計劃檔的 JSON 有驗形狀,沒有 pickle 或 `shell=True`,沒有秘密進輸出。
- **併發類檢核題**:範圍外,標誤報。

順帶一提(不是資安,不列發現):測試 `S5 函式回傳` 用的 `some ConditionTrait` 編不過(`ConditionTrait` 是 struct,swiftc 報錯),守的是不存在的寫法。

## 圖譜鏡頭固定席(取自 lens3.txt)

- **guard-kill**:不影響。這次沒動 kill 的回傳碼或 `--json` 路徑,test_083/084 只改字串斷言與函式名。
- **lumos-cli-read**:不影響。search 的過濾沒動。
- **bound-tests-gate**:不影響。合約測試的逐支執行沒動。
- **pitfalls-code-loop**:不影響分級與留痕邏輯。
- **lumos-cli-lifecycle**:不影響。re-inject 沒動。
- **測試假綠形態**:不影響那條合約。F1、F2 是判法漏寫法,不是還原釘的問題。
- **測試執行器**:不影響。執行器沒動。
- **design-loop**:不影響。處置閘沒動。`.lumos/config.json` 只把行數上限調到 200000。
- **只列名的其餘節點**(超出上限):這份 diff 沒改它們守的行為。
- **新增殘留**:鏡頭說時間不夠算不出來。我翻了材料,裡面沒有 `governance/residual-index.json`、`docs/.governance-log.jsonl`,也沒有 residual-ask 列,所以判沒有新增殘留。

## 看過的檔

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

臨時目錄 `/tmp/lumos-seat-work/code-iOS測試防竄改/資安-sonnet` 已照指定指令刪掉,沒改任何 repo 的檔。沒刪任何鎖檔。

總結:最高等級 major,blocking 1 條(F1);另有 minor 1 條(F2)。
