severity: major

### F1 專案自己先有分析器設定檔時,照樣寫起始檔、兩道閘也設成會擋,雲端第一次推送就紅
severity: major
blocking: 是
引句:「return next((bad for bad in (parent_problem(cx.root, cx.root / rel) for rel, _tpl_name in STARTER) if bad), "")」
file: `scripts/new_project.py:148`
依據: repro: 在空的 git 資料夾先放 `.editorconfig`(只有 `root = true` 加縮排設定),再跑 `lumos init --name p --stack csharp --no-hooks`
```
· .editorconfig 已經有了,沒動
⚠ 專案根的設定檔裡沒看到 C# 分析器的:.editorconfig 的 19 條規則(…)。寫在別的專案檔裡就不用理;…
✓ App.slnx … ✓ tests/App.Tests/ApiGuardTests.cs
config.json: "vuln_scan": {"gate": "block"}, "dotnet_checks": {"gate": "block"}
```
1. `_no_starter` 只看程式檔、`src/App`、`tests/App.Tests`、`Directory.Packages.props` 和方案/專案檔,不看專案自己先有的 `.editorconfig`、`Directory.Build.props`、`BannedSymbols.txt`。
2. `_write_analyzers` 遇到這三支已存在就不蓋,起始檔和兩道閘照開。
3. 必中的壞程式因此少中。本機離開碼 3,不擋;雲端步驟帶 `--ci`,離開碼 1。`-k t_probe_miss_is_unchecked` 實跑通過,其中「少一條規則:3」「雲端 1」就是這個行為。本次沒有用真的 .NET 重現雲端那一步。
4. `t_starter_never_half` 的 `mine` 案例自己就是這種狀態:`BannedSymbols.txt` 只有 `DateTime.Now`,照樣要求起始檔寫出。這時「SQL」那一處必定少中。
5. 畫面只說「寫在別的專案檔裡就不用理」,沒說雲端會紅。這和「放一份能直接推送的起始檔」相反。

### F2 守門測試的行為在雲端從沒被驗過,四道檢查全部失效測試照樣綠
severity: major
blocking: 是
引句:「if not _css_real("守門測試的紅與綠"):」
file: `scripts/lumos_tests/test_csharp_starter.py:670`
依據: repro: 在複本裡把 `ApiGuardTests.cs` 四支檢查的查詢各加 `where false`,再跑 `python3.14 scripts/test_lumos.py -k t_guard_tests_catch`
```
✓ 主程式找的測試名、檢查名、那句話跟守門測試寫的一樣
(沒設 LUMOS_CSHARP_STARTER_DOTNET=1:守門測試的紅與綠,這段沒用真的 .NET 驗)
1 passed, 0 failed
```
1. 不靠 .NET 的那一半只比對測試方法名、`Bad("…"` 的名字和那句話,不看判斷條件。
2. `.github/workflows/` 裡搜不到 `LUMOS_CSHARP_STARTER_DOTNET`,只有一篇 2026-12-30 的 Verification 筆記記了手動跑法。
3. 所以之後有人改壞「公開、回應、請求、金額」任何一條,雲端和推送閘都不會紅。新專案拿到的守門測試會永遠通過。
4. `t_starter_first_push_green`、`t_banned_raw_sql`、`t_dotnet_gates_real` 的真實段落也一樣沒在雲端跑。
5. 修法:雲端 CI 加一個有 .NET 10 的工作,帶這個環境變數跑這幾支。

### F3 起始檔寫好後重跑 `--new`,畫面說兩道檢查沒開,實際上開著
severity: minor
blocking: 否
引句:「套件漏洞與守門測試兩道檢查也沒開:{why}」
file: `scripts/new_project.py:154`
依據: repro: 同一個資料夾第一次 `lumos init --stack csharp` 之後,再跑 `lumos init --new --stack csharp --no-hooks`
```
· .lumos/config.json 已經齊了,沒動
· C# 起始檔一支都沒寫,套件漏洞與守門測試兩道檢查也沒開:專案已經有程式檔。…
```
1. 第一次寫下的 `vuln_scan.gate`、`dotnet_checks.gate` 仍是 `block`。
2. 第二次因為有 `Program.cs` 走到這一行,斷言「沒開」,沒有讀現有設定。
3. 使用者照這句話以為不會被擋,推送時卻被擋。

### F4 標準的 .NET `.gitignore` 會被誤報沒忽略建置產物
severity: minor
blocking: 否
引句:「lack = [x for x in ("bin/", "obj/") if x not in cx.read(".gitignore")]」
file: `scripts/new_project.py:158`
依據: repro: 先放內容為 `[Bb]in/`、`[Oo]bj/` 的 `.gitignore`,再跑 `lumos init --name p --stack csharp --no-hooks`
```
· .gitignore 已經有了,沒動
⚠ .gitignore 裡沒有 bin/、obj/,建置產物會被提交進去;自己加這幾行
```
1. `dotnet new gitignore` 產的就是 `[Bb]in/`、`[Oo]bj/` 這種寫法,子字串比對認不出。
2. 反方向:只有註解 `# 不要忽略 bin/` 或 `!bin/` 時會當成已經有,不提醒。

### F5 `reference.md` 這次改寫的那一行仍寫 13 道閘,手冊另一處寫 15 道
severity: minor
blocking: 否
引句:「推送前掛鉤在全套測試之前的 13 道閘跑完後印彙總」
file: `skills/lumos-project-notes/reference.md:121`
依據: file: `skills/lumos-project-notes/commands/06-代碼審與推送.md`
1. 同一行這次加了 `vuln-scan`、`dotnet-checks` 兩道。
2. `06-代碼審與推送.md` 這次新增的那一列已改成「全套測試之前 15 道閘」並逐一列名,兩份互相矛盾。

## 證據包判定
誤報: Ebcfc45369866, E29f3b3239ff3 理由:兩處(`_dn_read`、`_dc_probe`)都用 `with open(...)` 開檔,錯誤路徑和提早回傳都會關檔。

`secret-scan` 標「部分沒檢查」(1 支檔太大或讀不到),我沒有查是哪一支。

## 固定席節點
- **bound-tests-gate、guard-kill(★INVARIANT★)**:我這一包沒改合約判定或 `guard kill` 的離開碼與 JSON 輸出,不影響。
- **lumos-cli-lifecycle**:`cmd_init` 的起始檔寫在 Step 0。重注入區塊的邏輯沒改,界線外的內容不受影響。
- **lumos-cli-read**:沒碰 `search`,不影響。
- **測試假綠形態、測試執行器**:F2 屬同一類問題(沒跑到的段落也算通過)。測試執行器本身沒改。
- **pitfalls-code-loop 與只列名的其他節點**:我這一包沒動它們的行為,不影響。沒有逐篇打開全文。

## 查過沒列的
- `write_files` 改成回傳布林值,`_init_new_project` 和 `_init_project_table` 兩端對得上。
- `ci_text` 的舊呼叫端只傳技術棧,新增的預設參數不影響它。
- `test_new_project.py`、`test_loosened.py`、`test_git_entry_env.py` 的改動沒看到被放寬的守衛;原本的情境改用「已有程式檔」或另開案例保住。
- 上述三支測試檔我沒有整支實跑。

我的臨時目錄已照指定指令刪掉。版本庫工作樹沒有改動,所有改壞實驗都在複本裡做。

最高等級:major
