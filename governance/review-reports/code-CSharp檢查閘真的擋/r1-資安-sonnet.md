severity: minor

資安審查完成(唯讀)。這份 patch 沒有 major 以上的洞。我找到兩條 minor。

先講兩個作者自報的宣稱:
- **(a)** 宣告檔有任何格式問題就整支不跑。這條我認為成立,而且保守。`_lint_project_load` 回 `({}, 錯誤)`,`_lint_new_tools` 把它記成一筆 env 加自動放行並留帳,不是靜默跳過。
- **(b)** 連帶編譯錯誤涵蓋所有沒掃的檔。成立,但有 s1 描述的觸發缺口。

## s1 只改測試路徑底下的 .cs 時整專案命令不觸發,閘回 no-files rc0

severity: minor
blocking: 否
引句:「這次要跑的整專案命令:要掃的檔或刪掉的檔裡有那個副檔名才跑;有要跑的就不走下面兩個「沒有檔」早退」
file: `scripts/lumos:47570`(patch 第 1839 到 1843 行附近,`_lint_new_tools` 裡的 `proj_run`)

- **攻擊路徑**
  - 誰:使用者本人或照常操作的 AI。
  - 從哪:`git push`,範圍內只改了 `tests/` 或 `test/` 底下的 `.cs`。
  - 送什麼:一個讓測試專案編不過的提交,例如測試呼叫了已改名的方法,或改了簽章。
  - 拿到什麼:`code_pairs` 用 `_stack_changed_ok` 過濾,觸發條件只看 `code_pairs` 和 `deleted`,所以 `proj_run` 為空,閘走 `no-files` 回 rc0。程式碼自己的註解與慣例文件都寫了「連帶編譯錯誤(測試路徑也留)」,實際上這條路徑建置根本沒跑。
- 我用 `_stack_changed_ok` 實測:`tests/Lib.Tests/BarTests.cs` 回 False,`test/Y.cs` 回 False,`Lib/Foo.cs` 回 True,`Foo.Tests/X.cs` 回 True。
- 只刪測試檔會觸發(走 `deleted`),只改不會,兩者不一致。
- 計劃〈不做〉只列了「只改專案檔、沒改 .cs」,沒列「只改測試路徑的 .cs」。這是已知刻意之外的缺口。
- 這是正確性邊緣的守衛繞過,不是可利用的洞,所以只標 minor。
- 這條沒有實跑重現,只靠讀碼加上面那次實測。

## s2 新增的輸出行把檔名與規則代號原樣印出,沒有消毒

severity: minor
blocking: 否(推論,攻擊路徑偏弱)
引句:「print(f"  - 沒被檢查:{_u.get('file')}——{_u.get('why')}", file=sys.stderr)」
file: `scripts/lumos:88795`(`_cl_say_lint_block_project`)。同類還有 `_lint_new_cli_extra` 的 `沒檢查:{u.get('file')}` 與 `suppressed_new` 那一行的 `[{c.get('rule')}]`。

- **攻擊路徑**
  - 誰:能讓分支內容被這台機器的 AI 推送或審查的人,例如別人的分支或 PR。
  - 從哪:git 路徑(檔名可含換行或控制字元)與 SARIF 的 `ruleId`(由建置輸出決定)。
  - 送什麼:檔名或規則代號裡夾帶換行加偽造的「接下來:請執行…」指令。
  - 拿到什麼:這些文字直接進推送前掛鉤的 stderr,給 AI 讀。
- 新程式碼的 `detail` 尾段有走 `_kill_esc`,第 0 層「沒看的檔」那一行也有走 `_kill_esc(f[0])`。這幾行沒走,不一致。
- 既有的 `_lint_new_cli_items` 與 `_cl_say_lint_block` 本來就原樣印 `file`,所以不是新開的面。
- 依 repo 的威脅模型(單人、外來文字回顯放行),我降到 minor,建議順手補 `_kill_esc` 就好。

## 已看,無(逐類)

- **① 提示注入**
  - 報告、涵蓋清單、命令輸出的最後一行:`_lint_project_tail` 與 `detail` 都消毒並截 200 字,通過。
  - SARIF 的 message 沿用既有路徑,截 120 字。
  - `.covered` 內容只拿來比對路徑,不讀寫檔、不回顯。
- **② 越界與執行**
  - `{LINT_SARIF_DIR}` 與 `{LUMOS}` 都先過 `shlex.quote`。驗證擋了單獨包引號的寫法。
  - 暫存路徑在 `wt.scratch` 底下,無外來成分。
  - 兩版的整棵取出各自在 `git worktree add --detach` 的隔離樹裡跑,命令字串只讀工作目錄的宣告檔,**沒有**從改動前那一版讀宣告或設定來執行。所以「改動前版本的宣告被執行」這個新面不成立。
  - `dotnet-sarif` 用 argv 清單不走 shell,`--project` 由 argparse 擋掉以 `-` 開頭的值,`--` 之後的參數來自專案自己的宣告(同 lint.json 信任層級)。
  - 注入檔固定內容,專案名經正則消毒,路徑含逗號、分號、百分號時拒跑。
  - 改動前那一版的建置(MSBuild、NuGet.config、分析器)會執行該版本的建置邏輯,繼承使用者環境。這跟跑被推送那版的測試或建置同一信任層級,屬推論,不報。
  - 新增內容沒有密鑰、信箱、外部網址以外的敏感資料。
- **③ 靜默繞過**
  - 整專案命令跑不出結果的情況(逾時、沒報告、報告壞掉、dotnet 沒裝、建不出樹)全是 env 自動放行,會記帳並印「提醒:」開頭的行,不是靜默。
  - Ctrl-C 與終止訊號走 `KeyboardInterrupt`,繞過外層 `except Exception`,不會變成放行。
  - 第二個訊號以 130 離開。
  - 解析例外在 `_lint_project_run_one` 被接成 env,結果等價,沒有「出例外放行」的新路徑。
  - 唯一靜默的是 s1。
  - 其餘已知刻意的行為(只改專案檔不建置、新增的沒掃檔不比)與計劃一致,不重報。
- **作者「52 道逐道改壞剩 1 道判等價」的宣稱**:`_lint_project_keep` 裡 `file=now` 換成 `file=rel`,我同意判等價。改名對照表只收會掃的檔,這段只處理沒掃的檔,`old2now.get(rel, rel)` 對沒掃的檔恆等於 `rel`。沒找到反例。

## 看過的檔(patch 內全部 21 支)

- `ARCHITECTURE.md`
- `docs/command-reference.md`
- `docs/指令參考.md`
- 圖譜筆記:
  - `Projects/CSharp後端平移總路線_計劃.md`
  - `Projects/CSharp檢查閘真的擋_計劃.md`
  - `Systems/guard-kill.md`
  - `Systems/lint-declaration-health.md`
  - `Systems/linter精選目錄.md`
  - `Systems/pitfalls-code-loop.md`
  - `Systems/pitfalls-lint-adapter.md`
  - `Verification/2026-12-05_CSharp檢查閘實機驗收.md`
- `scripts/lumos`(全部 hunk)
- `scripts/test_lumos.py`(全部 hunk)
- `skills/csharp-idioms/SKILL.md`
- `skills/lumos-code-loop/SKILL.md`
- `skills/lumos-project-notes/commands/04-自檢與健康.md`
- `skills/lumos-project-notes/commands/06-代碼審與推送.md`
- `skills/lumos-project-notes/commands/07-安裝維運.md`
- `skills/lumos-project-notes/commands/INDEX.md`
- `skills/lumos-project-notes/reference.md`

筆記與文件類(約第 471 到 763 行,以及第 3523 到 3749 行)我只用 grep 掃過可執行指令、密鑰、信箱、絕對路徑與外部網址,沒逐行讀,沒有發現。

臨時目錄:我沒有建立 `/tmp/lumos-seat-work/code-CSharp檢查閘真的擋/資安-sonnet/`,所以沒有需要刪的東西。
