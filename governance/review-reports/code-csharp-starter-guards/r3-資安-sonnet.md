severity: minor

第三輪複看,資安席。上一輪的重大問題已修好。沒有找到能導致執行任意碼、資料外流、密鑰外露或提示注入的洞。有一條守衛範圍的小問題。

### F1 放行鑰匙只算到最近的 `.lumos` 資料夾,兩個子專案各有 `.lumos` 時鑰匙會相同,放行一邊另一邊跟著放掉
severity: minor
blocking: 否
引句:「var root = Up(home, d => Path.Exists(Path.Combine(d.FullName, ".git")) || Directory.Exists(Path.Combine(d.FullName, ".lumos"))) ?? home;」
file: `configs/new-project/csharp/starter/tests/App.Tests/ApiGuardTests.cs:167`
file: `scripts/lumos:34264`
依據: repro: 用 `python3.14 -I -` 照 `Where()` 與 `Waived()` 的走法模擬版面:根有 `.git` 與 `.lumos/lint-waivers.json`,`a/`、`b/` 各有 `.lumos/` 與 `tests/App.Tests/App.Tests.csproj`。這是照 C# 程式改寫的模擬,沒有跑 `dotnet`。
```
a Here= tests/App.Tests | 放行檔在 .
b Here= tests/App.Tests | 放行檔在 .
```
歸因:有證據的修復回歸(僅限「兩邊網站專案名不同」這一型)。
- 修前版用 `git show eef287709:configs/new-project/csharp/starter/tests/App.Tests/ApiGuardTests.cs` 查,第 81 行的鑰匙是「網站組件名 + 方法與路徑」,`a/` 的 Shop 與 `b/` 的 Billing 分得開。
- 修後版用上面的模擬查,鑰匙前綴只剩 `tests/App.Tests`,兩邊相同。
- 「兩邊網站同名」那一型修前就會撞,這種版面下等於沒修到。

失敗情境:
1. 誰:使用者本人或照常操作的 AI。
2. 從哪:單一版本庫裡兩個 C# 子專案,子資料夾各有 `.lumos/`。工具的多平台寫法就會讓平台根放 `.lumos/guard-templates/`。
3. 送什麼:照 `a` 的擋下訊息貼 `lumos lint-waive "api:公開:tests/App.Tests GET /list" …`。
4. 拿到什麼:放行檔寫在版本庫根,`b` 往上找讀到的是同一份,鑰匙也相同。`b` 的同名端點沒標誰能呼叫,守門測試照綠。閘只會列出那把放行的名字,看不出它蓋到兩處。

修法方向:算根時只認 `.git`,找不到 `.git` 才退回 `.lumos`。`t_guard_tests_catch` 新增的 `other/` 案例沒放 `other/.lumos`,所以抓不到這一型。

## 三問

**① 上一輪的重大問題修好了嗎?** 修好了。
- `ci_text` 改成選了 C# 就一律帶那兩步,所以第一次初始化就寫進雲端檔,不再靠第二次執行去蓋既有檔。
- 閘沒開時,`_dn_main` 在還原與建置之前就回 0。
- 我在自己的複本跑了 `-k t_newproj_ci_has_vuln_and_probe`(14 passed)與 `-k t_starter_never_half`(51 passed)。後者包含「補齊之後雲端也接上了」。

**② 有沒有弄壞別的行為、有沒有夾帶無關改動?**
- 除 F1 外沒看到弄壞,也沒看到無關改動。
- 第 8 項的兩支既有測試只多帶 `tools=("ast-grep",)`,斷言沒動,不是放鬆。
- `t_starter_never_half` 的斷言由「沒有雲端兩步」改成「有」,跟條款 S7、S14 的改寫一致。

**③ 新檔跟同類檔做法一不一樣?** 這批沒有新檔。

## 資安三類
- **提示注入:已看,無。** 資料夾名現在會進放行鑰匙,再進擋下訊息與照抄指令。指令走 `_lint_waive_part` 加 `shlex.quote`,訊息走 `_out_clean`。新增的提示文字只引工具自己的範本。
- **讀寫與執行越界:已看,無。**
  - 雲端兩步跑的是版本庫裡的 `scripts/lumos`,跟 `tail.yml` 既有做法相同。`$FROM` 有加引號。
  - `_write_ci` 對雲端檔與 `scripts/lumos` 只做字串比對,不執行也不印內容。
  - 沒有新的下載來源、密鑰或信箱。
- **非刻意一步繞過:** 只有 F1。起點是空字串時仍回 2(擋),新增的只是說明文字。

## 證據與固定席
- 誤報: Efe500e101d7f, E002b8c24e55e 理由:兩處開檔都在 `with open` 裡,會自動關閉,而且屬資源類,不在本席範圍。
- 秘密掃描標「部分沒檢查」(1 支大檔沒看)。我看過審材的全部新增行,沒看到憑證。
- 固定席筆記:
  - bound-tests-gate、guard-kill、lumos-cli-read、pitfalls-code-loop、code-loop 守衛事故:這批沒改掛鉤與對應邏輯,不影響。
  - lumos-cli-lifecycle:沒動標記區塊的重注入,既有檔仍不蓋。
  - 測試假綠形態、測試執行器:只看了上述兩支測試。
  - 專案檢查總表:`_ci_state` 改用 `_DN_STEPS`,名稱與指令跟原本寫死的一致。
  - 其餘超出上限只列名的節點沒有逐篇讀。

## 沒驗的
- 沒跑 `dotnet`,`ApiGuardTests.cs` 的行為只靠讀碼與模擬。F1 若要實證,請編排者在 `t_guard_tests_catch` 的版面加 `.lumos/` 與 `other/.lumos/` 兩個資料夾,看兩邊印出的鑰匙是否相同。
- 沒跑 `t_guard_tests_catch` 的真 .NET 段,也沒跑兩支改了隔離環境的測試。

臨時目錄 `/tmp/lumos-seat-work/code-csharp-starter-guards/r3-資安`(含複本)留給編排者刪。版本庫工作樹我沒有改。

最高等級:minor
