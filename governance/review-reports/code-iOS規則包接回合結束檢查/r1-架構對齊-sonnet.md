severity: major

**第一問:分層與依賴方向 — 對齊**

- 主程式的新函式放在 Kotlin、SwiftLint 那組沒接提醒的同一段,由健檢 F 段呼叫。
- `_swift_pack_unwired` 沿用共用的 `_lint_stack_unwired`,只多一個 `wired` 參數,沒有另抄判斷。
- 範本抽出 `_lint_toolchain_base` 與 `_lint_pack_cmd`,Kotlin 和 Swift 共用,沒有跨層直呼。
- 規則包沿用三級目錄、三份 sgconfig,自檢走共用的 `check.py --alert-pack`。
- 對照:`scripts/lumos:44969`(`_lint_stack_unwired`)、`configs/ast-grep/csharp/sgconfig.yml:1`。

**第二問:命名與錯誤處理 — 對齊**

- `_SWIFT_PACK_*` 常數和 `_swift_pack_unwired/_template/_advice`,跟 `_SWIFT_LINT_*`、`_kt_lint_*` 同一套命名。
- 提醒一樣用空清單的 `warn`,不計問題數;壞 JSON 一樣交給另一則訊息講。
- 規則代號 `SGS-`、id 前綴 `sw-`、型錄表六欄,跟 C# 相同。
- 對照:`scripts/lumos:4606`、`skills/csharp-idioms/checks-catalog.md` 的〈告警型錄〉。

**第三問:第二種做法 — 不對齊(只在測試碼,主程式與規則包沒有)**

- 對照:`configs/ast-grep/kotlin-android/check.py:2420`、`scripts/test_lumos.py:158668`。
- 兩條見下。

## F1 測試自己解析規則檔的 ignores,繞過既有的規則讀取函式

severity: major

blocking: 是

依據: file: `configs/ast-grep/kotlin-android/check.py:2420`

引句:「ln = [x for x in (pack / lvl / f"{rid}.yml").read_text(encoding="utf-8").splitlines() if x.startswith("ignores:")]」

說明:
- `alert_load_rules` 回傳的每條規則已經帶 `ignores`。`_load_rule_dirs` 的說明寫明「規則檔的寫法規矩只有一份」(`check.py:95-101`)。
- C# 的對應測試就是用 `r.get("ignores", [])`(`scripts/test_lumos.py:159212` 起的 `t_csharp_rulepack_rules_have_ignores`)。
- `t_swift_rulepack_ignores_filename_only` 改用逐行找字首再 `json.loads`,是第二套讀法。它只吃單行、雙引號的寫法;規則檔改成既有讀法支援的多行清單或單引號時,這支測試會紅或直接丟例外。
- 影響只限測試。照本席判準屬於「繞過既有共用函式另寫一份」,所以列 major。

建議:改成 `_ktpack().alert_load_rules(pack)`,逐條比 `r["ignores"]`,順便確認四個 id 都有讀到。

## F2 Swift 測試另寫了掃形狀與跑自檢的輔助,跟 C# 那組平行

severity: minor

blocking: 否

依據: file: `scripts/test_lumos.py:158668`

引句:「def _swpack_hits(m, sg, lines, rule, cfg="sgconfig.yml"):」

說明:
- `_swpack_hits` 的做法跟 `_cspack_lines`(`scripts/test_lumos.py:158683`)幾乎一樣:開暫存目錄、寫檔、`alert_scan`、清掉。
- `t_swift_rulepack_samples` 裡的巢狀 `cli()` 跟 `_cspack_cli`(`:158668`)組的是同一串 `--alert-pack` 參數。
- ⚠ 交編排者判:既有兩支把 C# 的路徑與前綴寫死,Swift 無法直接呼叫,所以不算「有共用函式卻繞過」。但這是同一段邏輯的第二份。

建議:把包路徑、型錄、前綴提成參數,讓 C# 和 Swift 共用;或明確接受每包各寫一組。

不對齊共 2 條,其中 major 1 條
