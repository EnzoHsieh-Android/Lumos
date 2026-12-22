severity: minor

### A1 另開第二份快取，沒說明為何不從既有那份往上疊
severity: minor
blocking: 否,快取的形狀本身跟既有做法相同，只是兩份各算一次「字面加真實」，可以收斂，不涉及邊界或行為。
引句:「既有那一份只算字面與真實兩種、只給」
既有做法：`scripts/lumos:54319-54327` 的 `_LINT_TREE_PREFIX_CACHE` 與 `_lint_tree_prefixes(root)`。它是模組層的 dict，以字串路徑為鍵，每棵樹只解一次 `os.path.realpath`，內容是字面與真實兩個字首（去掉結尾斜線、長的在前）。這份只給 `_lint_sarif_text` 的訊息去前綴用（`scripts/lumos:54314`）。

這份設計的做法：計劃要的是字面、真實、兩者各自去掉 `/private` 之後的寫法，共二到四個字串。它另開一份快取，字面與真實那兩個又算一次。這不算第二種做法，因為形狀跟既有的一樣。但「另開」會讓兩份各自算一次 `realpath`。日後有人改其中一份的字面與真實邏輯，另一份不會跟著動。

建議：新的一份不要自己重算字面與真實，改成呼叫 `_lint_tree_prefixes(root)`，只在它的結果上多推導「去掉 /private」那一到兩個寫法，再把結果快取。這樣：
- 字面與真實的來源只有一處。
- 訊息去前綴的行為完全不變，符合計劃的要求。
- 快取鍵也跟既有那份一樣是 `str(root)`。實作時要注意：`_lint_sarif_text` 的呼叫端先 `str(strip_root)`，而 `_lint_rel_to_root` 的呼叫端傳進來的可能是 Path，要先轉字串。

### A2 更新筆記時，要改掉講「相對路徑原樣」的既有一行，不能只補一句
severity: minor
blocking: 否,只是筆記內部會不會自己打架，不影響程式與邊界。
引句:「並在講檔名還原的地方補上第三種寫法」
既有做法：`docs/lumos-toolchain-knowledge/Systems/pitfalls-lint-adapter.md` 摘要裡有一行 `KEY:uri 正規化`，寫著「僅 isabs 才 os.path.relpath(repo_root)(相對 uri 直用,避免 ../.. 誤 drop)」。同一篇另有一段「路徑交給適配器的共用正規化」，講真實路徑備援。

這份設計的做法：落點選對了，`Systems/pitfalls-lint-adapter` 就是管這支程式的家，而且那一段已經把檔名還原定位成「補在共用層」。但計劃只寫「補上第三種寫法」。實作後「相對 uri 直用」就不再是全部事實：開頭正好是樹路徑的相對寫法會被還原，樹裡真有那支檔時才照原樣。

建議：計劃明寫「改寫那一行 KEY 與共用正規化那一段」，不要只追加。事故用 PITFALL 一行是對的，必有欄位在實作時補齊即可，`[test:]` 可以直接綁 `t_lint_new_slashless_locations_same_verdict`。

### A3 測試輔助 `_lsl_linter` 整份複製了既有的假工具，只為了改位置寫法
severity: minor
blocking: 否,只是測試輔助重複，不影響行為。
引句:「測試(`t_lint_rel_to_root_`」
注意：這句引句在快照裡不存在，下面改用快照裡真實存在的句子。
引句:「當逐檔檢查的工具把位置寫成少了開頭斜線的絕對路徑」
既有做法：`scripts/test_lumos.py:82167` 的 `_lng_fake_linter(helper_dir, name, markers)`。它看內容才報、`uri` 固定寫收到的路徑 `t`，是逐檔假工具的共用輔助，鄰居 `t_lint_new_*` 與 `_lnc_repo`（`scripts/test_lumos.py:143049`）都用它。整專案那一邊用 `_csg_declare`（`scripts/test_lumos.py:190222`）加 `_lng_repo`，這次 S4 有沿用。

這份設計的做法：新增的 `_lsl_linter`（`scripts/test_lumos.py:141004`）把整段假工具腳本重抄一遍，只改了 `uri` 的算法（收到的路徑以工作目錄開頭就相對、否則拿掉斜線），並寫死標記 `BAD`、規則 R1。S4 的整專案假工具照鄰居慣例寫在測試內，這點沒問題。

建議：給 `_lng_fake_linter` 加一個選填的位置寫法參數，例如 `uri_mode="abs"` 或 `"slashless"`，預設維持現在的行為，讓 `_lsl_linter` 退化成一行呼叫。`_lsl_dirs` 與 `_lsl_std` 是新的需求，保留即可。

### 對齊成立
- 修在 `_lint_rel_to_root` 這一支共用函式，跟筆記裡「路徑交給適配器的共用正規化」的既有做法一致：補在共用層，不在各入口各補一份。逐檔、整專案、涵蓋清單 `_lint_project_covered`（`scripts/lumos:55605`）與 C# 建置解析（`scripts/lumos:82367`）都走這支。
- 這樣改也跟 `_lint_run_and_parse` 的 `path_prefix` 剝除（`scripts/lumos:54494-54498`）相容。逐檔時工具的工作目錄是專案根，還原成「相對專案根」之後，原有的前綴剝除照舊生效，不用動那一段。
- 在函式裡碰檔案系統並不是新做法：既有絕對路徑那條路在字面算不進樹時，已對位置與樹各做一次 `os.path.realpath`（`scripts/lumos:54298-54301`）。新分支只在開頭對上樹路徑時才查一次存在，頻率更低，也沒有跨層問題。函式本來就在 lint 適配層，沒有解析層去問另一層的情形。
- 一般相對路徑不碰檔案系統，由快取保證，這跟既有「每棵樹只解一次」的出發點相同。
- S5 計數量法在專案裡有同類先例：`scripts/test_lumos.py:191218` 把 `realpath` 換成記錄呼叫的版本，`scripts/test_lumos.py:162195` 也有類似寫法。新測試只是把範圍擴到更多函式，沒有可沿用的現成多函式輔助，這樣寫可以接受。
- 測試命名與結構沿用鄰居：`_lng_module`、`_lng_repo`、`_csg_declare`、`check(...)`，預期值取自計劃的預期值表，不拿被測函式算預期。
- 〈不做〉與〈實務隱患〉承認的限制，沒有哪一條是既有機制已經解掉的：
  - 逐檔檢查設定檔相對路徑的限制，另一份計劃已處理。
  - 「檔名含百分號被多解一次碼」屬於另一篇問題單。
  - Windows 不支援在工具鏈的前提裡。
- lands_in 只有 `Systems/pitfalls-lint-adapter` 一篇，選得對。它管檢查工具的 SARIF 解析、檔名還原與差集，責任範圍文字也涵蓋這件事。

總結:最高等級 minor,blocking 共 0 條
