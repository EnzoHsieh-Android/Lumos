severity: minor

我只讀程式與筆記,沒跑任何測試或實驗,也沒碰鎖檔。結論是這份改動整體對齊既有做法:沒有新增第二種做法,也沒有跨越模組邊界。下面六條都是小出入。

### A1 整專案那支測試另寫了一支假工具,沒有給既有的假工具加參數
severity: minor
blocking: 否,假工具能用,只是同類假工具多了一支,維護時要改兩處
引句:「fake = helper / "whole.py"」
既有做法:
- 整專案模式已有一支可控的假工具 `_CSG_FAKE`(`scripts/test_lumos.py:190137`),位置用 `file://` 加絕對路徑(`scripts/test_lumos.py:190206`)。
- 這次逐檔那邊的做法是對的:給 `_lng_fake_linter` 加 `uri_mode` 參數(`scripts/test_lumos.py:82167`)。
這份改動的出入:
- 整專案那邊(S4)卻在測試裡內嵌一支整棵走訪、自己吐 SARIF 的 `whole.py`,沒有沿用 `_CSG_FAKE`,也沒有沿用 `_csg_case` 配合 `_csg_cmd` 的組法。
- 兩支假工具的處理方式不一致。
建議:給 `_CSG_FAKE` 的控制檔加一個位置寫法的選項,S4 改走 `_csg_case`。若 `_CSG_FAKE` 照專案建置的形狀造、不掃檔內容而不好沿用,至少在 S4 的註解寫明為什麼另寫。

### A2 新測試直接用 `os`,測試總檔自己規定頂層沒有匯入 os
severity: minor
blocking: 否,目前能跑(`os` 由檔尾 `scripts/test_lumos.py:204121` 的匯入補上),但脆弱,而且跟同一批新測試自己的寫法不一致
引句:「os.symlink(str(real), str(link))」
既有做法:
- `scripts/test_lumos.py:190135` 的註解寫「測試總檔頂層沒有匯入 os」,所以該段改名成 `_csg_os`。
- 其他測試在函式裡寫 `import os as _os`。
- 這份改動的 S1、S2、S5 也是這樣做。
這份改動的出入:S3 的 `t_lint_new_slashless_locations_same_verdict` 有兩處直接寫 `os.symlink`,沒有函式內匯入。
建議:S3 開頭補 `import os as _os`,把這兩處改成 `_os.symlink`。

### A3 換掉模組函式的測試沒做「已還原」的前置檢查,S2 的相對樹那格也沒有 else
severity: minor
blocking: 否,try/finally 已經還原,只是少了鄰居有的那道釘
引句:「m.os.path.exists = lambda q, *a, **k: False if str(q) == std3 else orig_exists(q, *a, **k)」
既有做法:`scripts/test_lumos.py:162216-162239` 換掉 `m.os.path.realpath` 的做法,是用 try/finally 還原,最後再補一格 `check("前置:realpath 已還原", …)`。
這份改動的出入:
- S2(換 `exists`)和 S5(一次包住 15 支 os 函式的計數版)都沒有這格還原檢查。S5 包的是整個 `os` 與 `os.path`,漏還原的後果比鄰居大。
- S2 的 `if reltree.startswith("..")` 沒有 else,不成立時整格靜默略過。同一支測試 S1 的標準化那格就有 else 印出「不適用」。
建議:S2、S5 結尾各補一格「已還原」檢查,S2 的相對樹那格補 else 的說明。

### A4 測試輔助 `_lsl_std` 把被測的 /private 規則原樣寫了一次
severity: minor
blocking: 否,它是在模擬 SwiftLint 與 Apple 的規則,不是在算預期值,只是同一條規則現在有三份副本
引句:「return path[len("/private"):] if path.startswith("/private/") and _os.path.exists(path[len("/private"):]) else path」
既有做法:
- 專案的〈實作測試品質〉要求測試不能只是把實作重寫一次。
- 這份改動裡,預期值是從 `_lsl_std` 算出來的,而 `_lsl_std` 和 `_lint_slashless_prefixes` 裡的判斷(`scripts/lumos` 新增段)逐字相同。
- S4 的假工具內嵌了第三份。
這份改動的出入:兩邊的規則若同時寫錯,S1 與 S4 的標準化那幾格會一起綠。
建議:這幾格的預期值改成寫死的字面字串(S1 標準化那格另用 `/private/tmp`、`/tmp` 這類固定樣本)。`_lsl_std` 留給造情境用,別拿來當預期值。

### A5 「每棵樹只算一次」的原則,對最常見的少斜線位置沒有貫徹
severity: minor
blocking: 否,計劃自己量過一萬條約 0.03 秒並接受,這裡只是跟鄰居的原則有小出入
引句:「if not os.path.lexists(os.path.join(str(root), loc)):」
既有做法:`_lint_tree_prefixes`(`scripts/lumos:54329`)的 docstring 寫「每條結果都要用…每棵樹只解一次(十一萬條結果…十秒)」。
這份改動的出入:
- 新快取確實只算一次,字面與真實兩種寫法也直接拿它的結果,「來源只有一處」成立。
- 但在 SwiftLint 整份報告的位置都少了斜線的情況下,每條結果都會再 `lexists` 一次,沒有快取。
- S5 只量「一般相對路徑」那一種,量不到這個最常見的情況。
建議:任選一個,在計劃〈不做〉或 docstring 補一句「少斜線的結果逐條查一次檔案」,或者 S5 另加一格把一千條都是少斜線位置的情況量出來。

### A6 三處文件補的那句,跟計劃寫的範圍和既有形狀有小出入
severity: minor
blocking: 否,都是文件措辭
引句:「設定檔裡有相對專案根的路徑時改用整專案宣告」
既有做法:
- 計劃〈範圍〉第 5 條規定三處各補一句,並帶「位置寫法的毛病見這份計劃」。
- 計劃〈回退〉說「主線現在沒有任何範本或文件教人用整專案宣告接 SwiftLint」。
這份改動的出入:
- `skills/swift-idioms/SKILL.md` 那一列只補了前半句,沒有指回計劃。同一列前面都是用「見圖譜 linter精選目錄 Swift 段」這種指路,此處可以照這個形狀補。
- `Systems/linter精選目錄.md` 的 SwiftLint 那一列,舊句「uri 曾輸出絕對路徑」原樣留著,後面接的新句卻說實際是少了斜線,同一格兩句不一致。`iOS與Node後端補棧_計劃` 那邊則是直接改寫,處理方式不同。
- 這兩處新文字現在已經教人用 `lint-project.json` 接 SwiftLint,跟計劃〈回退〉那句已經對不上。〈回退〉那句與 REVISIT 是寫在計劃筆記裡,不在這份 patch 內,但文件與計劃的描述要一起改。
建議:swift-idioms 補一個指路詞;linter 目錄那一列把舊句改成「曾被回報為絕對路徑,實測 0.65.1 是少了開頭斜線」;計劃〈回退〉那一句改成「只有這幾處文件教這個接法,還原時一起還原」。

## 對齊成立
- 新函式 `_lint_slashless_prefixes` 與新快取 `_LINT_SLASHLESS_PREFIX_CACHE` 的命名、位置(緊接 `_lint_tree_prefixes` 之後)、一行註解的寫法(「…同一個程序內有效」)都與 `scripts/lumos:54326-54337` 的 `_LINT_TREE_PREFIX_CACHE` 一致。
- 字面與真實兩種樹路徑直接取 `_lint_tree_prefixes` 的結果,只多推出「拿掉 /private」與「拿掉開頭斜線」兩種寫法,沒有另寫一份字面與真實的來源。
- 檔名還原函式裡查檔案系統:同一支函式本來就在絕對路徑那條路上用 `os.path.realpath`,多一個 `lexists` 沒有跨越既有邊界。改動只在 `_lint_rel_to_root` 一處,其他呼叫端(涵蓋清單、C# 報告、冒煙)沿用同一支。
- 兩段式還原的接法沒有衝突:先由這支函式還原成相對專案根的路徑,再由 `_lint_run_and_parse` 的 `path_prefix` 剝掉快照那一層(`scripts/lumos:54522`)。
- 逐檔假工具:給既有的 `_lng_fake_linter` 加預設值為 `"asis"` 的 `uri_mode`,舊呼叫點行為不變,沒有另寫一支。
- 新測試的結構與沿用:S3 沿用 `_lnc_repo`、`_lnc_run`;S4 沿用 `_lng_repo`、`_csg_declare`;模組取得走 `_lng_module`。換函式的量法(`m.os.path.X = …` 加 try/finally)與 `scripts/test_lumos.py:162216` 同一形狀。
- 新加的 PITFALL 行必有欄位齊全:出處、根因、`[test:]` 都在,另附修法。前綴與格式符合 CLAUDE.md 的表。
- 摘要 KEY 行與正文段落都已改寫、沒有只追加,與新程式的行為一致(例外那一句與「樹裡真的有那支檔就照原樣」)。
- `pitfalls-lint-adapter.md` 的 `about_code` 已含 `scripts/lumos`,`updated` 已更新,改到的程式檔說明有寫進管它的筆記。
- 計劃筆記的形狀:`PRIOR-ART:`、`RETIRE-IF:` 各自獨立一行,有〈依據來源〉表,REVISIT 用 `REVISIT:[when-file:…][by:…]` 的寫法,`lands_in` 有列。

總結:最高等級 minor,blocking 共 0 條
