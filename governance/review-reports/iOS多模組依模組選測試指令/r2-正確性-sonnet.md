severity: minor

找到 3 條,都要湊齊特定條件才會出錯,沒有找到常見輸入下會給錯答案的洞。

**1. 「像不像測試檔」的答案會跟著結帳資料夾的名字變**
平台根就是 repo 根時,「平台根自己的名字」是使用者 clone 或開 worktree 時取的資料夾名,有兩種出錯方式:
- **暫存工作樹裡名字變成 `wt`**:修正關卡在 `_isolated_worktree` 開的樹裡跑 `load_platforms(tree)` 與 `_platform_test_index(tree)`,樹的路徑是 `<mkdtemp>/wt`。照預期值表「平台根是 `/…/AppTests`,`B.swift` 有 `testB`」那一列,主工作目錄找得到 `testB`,修正關卡的「測試存在」卻找不到而擋下。
- **worktree 名字以 Tests 結尾時,整條規則失效**:例如 `git worktree add ../myapp-AddTests`,裡面每支 `.swift` 都算測試檔。正式碼的 `testConnection` 回到索引,跟套件測試撞名,變成一半表內一半表外、判證不出;同一份程式碼在主目錄卻是綠的。
- 另外,單平台寫法的根可能是相對路徑 `.`,`basename(".")` 拿到的不是資料夾名。spec 沒要求先轉成絕對路徑。
- 上述是讀程式推出來的,新規則還沒實作,沒有實跑。

severity: minor
blocking: 否 — 要平台根等於 repo 根,加上特定資料夾名與特定檔案才出錯,結果是誤擋或判證不出,不是假綠。
引句:「路徑:從平台根自己的名字起算,有一段資料夾名、或檔名(去副檔名)以 `Test`、`Tests` 結尾。平台根更上層叫什麼不影響。」
file: `scripts/lumos:34450`、`scripts/lumos:29497`

**2. 真測試被安靜丟掉、而套件裡有同名測試時,結果是假綠,〈相容〉沒寫到這種**
輸入:
- `E2E/LoginFlow.swift` 是 `final class LoginFlow: BaseScreenCase { func testLogin() {…} }`。它繼承同模組的基底類別,本身不 import XCTest,路徑與檔名也不以 Test(s) 結尾。
- `Packages/Auth/Tests/AuthTests/` 另有一支 `testLogin`,表列了 `Packages/Auth`。
- 合約綁 `testLogin`,本意是守 E2E 那一支。

走到哪裡:新規則讓 E2E 那支不進索引,`_module_cmd_items` 只看到表內那一份,於是只跑套件指令。套件那支綠就判綠,E2E 那支從沒跑過,也沒有任何提示。改之前兩支都在索引裡,會一半表內一半表外而判證不出。

spec 說誤排除時改名就會收,但這個情境下使用者不會知道它被排除了。

severity: minor
blocking: 否 — 我在 21 個專案上照規則重跑,被排除的正好 38 支,看函式名沒有真測試;這個情境是構造出來的。建議在〈相容〉補寫同名時會安靜只剩一邊。
引句:「真測試被誤排除時,把檔名或資料夾取成 `Tests` 結尾就會收。」

**3. 「從行首比」沒說能不能有縮排或檔頭 BOM**
輸入:非測試路徑的 `Sources/Money/Money.swift`,內容是:
```
#if canImport(Testing)
    import Testing
    @Test func rounds() {}
#endif
```
照字面用 `^` 比對會比不到(swift-format 預設會縮排條件編譯區塊),整支檔被丟掉。若別的套件有同名 `rounds`,就走到第 2 條的假綠;沒有同名則綁定被判「不是真的測試」。檔頭有 BOM 而第一行就是 import 時一樣比不到,因為 `read_text(encoding="utf-8")` 會保留 BOM。

我在四份語料裡沒找到縮排的 import,也沒找到 BOM 後面直接接 import 的檔。建議條款寫明行首允許空白與 BOM,預期值表加一列。

severity: minor
blocking: 否 — 語料裡零案例,一句話就能補。
引句:「內容有一行 import XCTest 或 Testing:從行首比,前面可以有屬性(`@preconcurrency`)與存取修飾詞(`public`)」

**查過、沒有問題的部分**
- **38 支的宣稱**:照規則對四份語料重跑,結果一致。
- **其他呼叫端**:`_raw_test_titles`、`_py_declared_methods`、`_anchor_migration_hint` 走不到 Swift。
  - 殺傷力的模組分組用原專案根載入平台資料,不受第 1 條影響。
  - 殘留索引與涵蓋報告跟著同一份篩選走。
- **快取鍵與替身**:`_gradle_build_dirs_fs` 不給檔名時維持兩格鍵,`_gradle_has_build` 簽名不變,跟既有做法不衝突。
- **既有測試**:用 `_fs_discover` 造 Swift 假檔的幾支,除 spec 點名的那支外,看到的都放在 `AppTests/`。我沒有實跑測試。
- **固定席筆記**:`Systems/lumos-cli-lifecycle` 的合約是 re-inject 保留 sentinel 之外的內容。本設計只改骨架提示的常數與註解,不影響。`gradle模組認法` 與 `test-profile-multiplatform` 沒有合約行。

**實務隱患**
- **併發**:無。沒有新的共用狀態。
- **效能**:無。每支 `.swift` 多一次行首正則,跳過下載資料夾反而少走。
- **資源**:無。沒有新的程序或暫存檔。
- **回滾**:無新問題。spec 寫的退版後要拿掉表,成立。
- **相容**:見第 1、2 條。

本席的暫存目錄已刪除,repo 沒有改動。

最嚴重等級:minor;blocking 0 條。
