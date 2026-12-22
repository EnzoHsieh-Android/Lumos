severity: minor

### A1 相對的樹不快取,跟 `_lint_tree_prefixes` 對相對的樹照樣快取,同模組出現兩種處理
severity: minor
blocking: 否,這樣拆有正確性理由,而且只影響相對的樹這條少見的路;沒有跨模組邊界、也沒有新增第二套機制
引句:「樹給的是相對路徑時不快取、也不拿字首那一份的快取:它的真實路徑跟著當時的工作目錄變,記住了換目錄之後就是錯的。」
- 既有做法:`_lint_tree_prefixes` 在 `scripts/lumos:54329` 不分絕對或相對,一律用傳進來的字串當鍵快取。`_lint_slashless_prefixes` 在 `scripts/lumos:54337` 之後沿用同樣的模組層字典加「同一個程序內有效」註解,快取的結構與註解形狀都跟鄰居一致。
- 不一樣的地方:新函式對相對的樹改走不快取的 `_lint_slashless_forms`。同一個模組裡就有兩種鍵過期的處理。
- 來源:這是修補造成的。上一輪沒有這條分支。
- 判斷:新做法比較對。`_lint_tree_prefixes` 的鍵是相對字串時,它的 `realpath` 結果有同樣的過期問題。目前它只被 `_lint_sarif_text` 用,而 `strip_root` 實際是取出樹的絕對路徑,所以沒爆。
- 建議:在 `_lint_tree_prefixes` 的說明補一句「呼叫端只給絕對路徑」,讓兩處的前提寫在一起。不補也不影響合併。

### A2 不適用時的 else 分支,同一份新測試裡兩種寫法
severity: minor
blocking: 否,這只是測試寫法不一致,不影響閘的行為
引句:「check("S2 工作目錄剛好在樹的上層,相對的樹那一格不適用(測試的工作目錄在 repo 裡、樹在暫存位置,正常不會走到)", False, reltree)」
- 同一份 patch 的 `t_lint_rel_to_root_slashless_abs` 的 else 是 `check(..., sys.platform != "darwin", real)`,也就是非 macOS 時不適用、判通過。
- `t_lint_rel_to_root_keeps_real_relative` 的 else 卻是不適用時直接判紅(`False`)。
- 鄰居的慣例是不適用就略過那一格,或用能在非目標環境通過的條件(例如 `scripts/test_lumos.py:162273` 的前置還原檢查)。
- 兩種寫法都是這次新增的,屬於本來就在、不是修補造成的。
- 建議:S2 那一格改成跟 S1 一致的「不適用就判通過,並說明原因」。這樣工作目錄剛好在暫存資料夾上層時,測試不會誤紅。

### A3 技能文件的指路寫法跟同一格原本的寫法不同
severity: minor
blocking: 否,這只是文件指路寫法不一致
引句:「（原因見圖譜 `Projects/閘認回少了開頭斜線的檔案位置_計劃`）」
- 同一格原有的指路是「見圖譜 linter精選目錄 Swift 段」,寫節點名加段落,沒有路徑前綴也沒有反引號。
- 新加的是帶 `Projects/` 前綴加反引號。
- 這是修補的一部分。上一輪若沒有這句,這是新增。
- 建議:改成「見圖譜 閘認回少了開頭斜線的檔案位置_計劃」,跟同格原有寫法對齊。

## 對齊成立
- 快取形狀:`_LINT_SLASHLESS_PREFIX_CACHE` 的模組層字典、「同一個程序內有效」註解、先判鍵再算的寫法,都跟 `_LINT_TREE_PREFIX_CACHE` 同形。
- 資料來源只有一處:字面與真實路徑直接取 `_lint_tree_prefixes` 的結果,沒有另寫一套 `realpath` 加 `rstrip`。
- 命名與變數:`_lint_slashless_*` 沿用 `_lint_*` 前綴。`_lint_rel_to_root` 裡的 `_pre` 對應既有的 `_real` 寫法。
- 邊界:修補全在 `_lint_rel_to_root` 這個共用的檔名還原函式裡。三個入口(逐檔、整專案、code-loop)都走它,沒有在呼叫端各補一份。
- 測試換工作目錄:用 `try/finally` 還原,跟 `scripts/test_lumos.py:36975` 與 `:37033` 的 `os.chdir` 寫法一致。
- 測試暫存與還原:在 `/private/tmp` 固定位置建資料夾,並在 `finally` 用 `shutil.rmtree` 刪掉,跟 `:54481` 帶 `dir=` 的 `mkdtemp` 一致。換掉模組函式後用 `is orig` 驗已還原,跟 `:162273` 一致。
- 假工具:`_lng_fake_linter` 只加一個預設行為不變的 `uri_mode`,舊呼叫端不受影響。S4 另寫假工具的原因寫在註解裡。
- 文件三處:
  - `Systems/pitfalls-lint-adapter.md` 的 PITFALL 行帶齊 `[出處] [根因] [修法] [test]`,縮排與位置跟同節鄰居一致,`updated` 也更新了。
  - `Systems/linter精選目錄.md` 的 SwiftLint 列是在既有備註格裡接續寫。
  - 新增的 `[[Projects/…_計劃]]` 連結有寫進筆記。

總結:最高等級 minor,blocking 共 0 條
