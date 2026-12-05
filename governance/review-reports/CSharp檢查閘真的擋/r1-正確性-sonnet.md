severity: major

整份 spec 逐節讀完。引用的路徑、函式與節點都存在:`_isolated_worktree`、`_lint_new_run_cmds`、`_lintcheck_validate` 等都對得上,三篇落點節點、`skills/csharp-idioms/SKILL.md`、`commands/06-代碼審與推送.md` 也都在。S7 說「改動前三者都是 0 筆」,我 grep 過,屬實。下面是我找到的洞。

## Finding 1:`note` 級結果照算告警,預設 .NET 9 SDK 下新寫的程式碼就會被擋
severity: major
- blocking: 是。照字面實作,多數推送會因為 `dotnet build` 從來不印的建議而被擋,實作者會做出一道多擋的閘。
- spec 段落:〈不做〉的 `note` 那條(`note` 級照舊算告警,要不要分級留到有實際誤擋再裁)、範圍 2。
- 引句:「`note` 級(提示)照舊算告警:要不要分級留到有實際誤擋再裁。」
- 我實驗過:建一個預設設定的 net9.0 專案,用 spec 的注入檔建置。報告裡除了 `CS0168`(warning),還有 `CA1050` 和 `CA1822`,level 都是 `note`。一般建置輸出不會印這些。
- 失敗場景:開發者新增一個沒用到 `this` 的公開實例方法,或新增一個沒有 namespace 的 class。報告多一條 `CA1822` 或 `CA1050`,指紋對不上改動前,於是被判新增並擋下。開發者跑 `dotnet build` 看不到任何告警,只能去放行。
- spec 把這個誤擋留到 2027-01-15 再看,等於預設就上線一個已知會誤擋的行為。
- S8 只用 `int unusedProbe;` 這種單一 CS0168 驗收,抓不到這類誤擋。
- 佐證 file: `scripts/lumos:46320`。現行解析不看 `level`,所有結果一律進 claims。

## Finding 2:改動前那一邊只有部分專案有報告時,現在版專案的既有告警會被全算成新增
severity: major
- blocking: 是。會誤擋,也違反〈實務隱患〉「開跑後的失敗都是 env,不會變成擋下」的保證。
- spec 段落:範圍 2 末條。只有「資料夾裡沒有任何 `*.sarif`」才判 env;涵蓋核對(範圍 3)只看現在那一邊。
- 實驗:Lib 有編譯錯誤(CS0103),App 參照 Lib。注入檔建置後只有 `Lib__net9.0__<hash>.sarif`,App 完全沒有報告,因為上游失敗,下游不會被編。
- 失敗場景 A:改動前那版有個專案建不起來(例如正在修一個壞掉的 main)。現在版修好了,同時改了下游專案 App 的 `P.cs`。App 在改動前沒有報告,基準是 0 條,所以 `P.cs` 裡原本就有的告警全部變新增,被擋。
- 失敗場景 B,更常見,而且是 spec 自己造成的:範圍 2 把改動前那棵樹的規則設定檔換成現在版。一個「把某規則升成 `severity = error` 並順手修掉違規」的提交,在改動前那邊(套現在版規則)會因這些既有違規而編譯失敗,下游專案沒報告。現在版全部修好、能建,下游被改到的檔裡所有既有告警都變新增。
- 缺的設計:要逐專案比對兩邊的報告集合。現在版有報告、改動前沒有、而且該專案在改動前那版本來就存在的,不能把基準當 0 條。這種情況應判 env,或判 `not-checked`。

## Finding 3:新增的「X.ABTests」類資料夾認法沒有版面守衛,會把正式程式碼靜默排除
severity: major
- blocking: 是。會漏掉告警,而且正是 2026-09-12 代碼審擋下的那種反例。
- spec 段落:範圍 6 第一條與 S6。
- 引句:「`.cs` 檔位在名字是「<任意>.<任意字母>Test 或 Tests」的資料夾底下」
- spec 只排除沒有點的 `ABTests/`。但 `_PITFALL_DIFF_TEST_PAT` 是純路徑樣式,沒有「旁邊要有 `<X>/` 或同名程式資料夾」那種對照守衛。`Marketing.ABTests/`、`Acme.LoadTests/` 這種 .NET 慣用的帶點命名只要是正式功能模組,就會被認成測試檔。
- 失敗場景:`Shop.ABTests/Experiment.cs` 是正式的 A/B 測試功能,改它時,新增告警閘會把它當測試略過,告警漏掉。
- 這個樣式有超過 8 個消費端,spec 只談 lint-new 和 `_is_code_file` 兩處。
- 佐證 file: `scripts/lumos:44013`(樣式本體)。
- 佐證 file: `scripts/lumos:6739`(不可逆掃描略過測試)。
- 佐證 file: `scripts/lumos:43315`(影響種子剔除測試)。
- 佐證 file: `scripts/lumos:43729`。
- 佐證 file: `scripts/lumos:68195`(架構對齊略過)。
- 佐證 file: `scripts/lumos:69529`(棧別提問略過)。
- 佐證 file: `scripts/lumos:72418`。
- 這些消費端的行為也跟著變,但 spec 〈實務隱患〉只寫了「進新增告警閘變成略過」。

## Finding 4:涵蓋核對只比專案名稱開頭,判斷太粗
severity: minor
- blocking: 否。結果只會讓狀態在乾淨與沒檢查到之間偏,不會多擋。
- spec 段落:範圍 3。
- 失敗場景 1:共用原始碼檔(`Shared/X.cs` 被多個 csproj 以 `<Compile Include>` 連結進去)上層沒有 csproj,但實際有被編譯。核對會把它報成 `uncovered`,所以每次推送都出 rc3 的假「沒檢查到」。
- 失敗場景 2:兩個不同路徑、同名的專案(`src/Foo/Foo.csproj` 與 `samples/Foo/Foo.csproj`)。只有其中一個有報告,另一個的改動檔也被判有涵蓋。報告檔名有帶路徑雜湊,但核對只比名稱前綴,沒用到雜湊。
- 失敗場景 3:資料夾裡有兩個 csproj 時,「找到的專案檔名」取哪一個,spec 沒定。
- 失敗場景 4:專案名稱含 `__`,例如 `A` 與 `A__B`,前綴 `A__` 會誤中 `A__B` 的報告。

## Finding 5:`_lint_new_run_project` 需要的輸入,spec 沒說從哪裡來
severity: minor
- blocking: 否。實作者補簽名就能做,但沒寫會各做各的。
- spec 段落:範圍 2 第一、二條。
- 現況:`_lint_new_run_cmds(repo_root, cmd_targets, sides, cfg, out, budget_end)` 沒有 `base_ref`、`head_ref`、改名對照 `pairs`、現在版規則設定檔清單。
- spec 要在這支函式裡先判整專案命令,就得改簽名,並且處理另一個呼叫端。
- 另一個呼叫端是工作樹模式。佐證 file: `scripts/lumos:45564`。那邊只傳白名單命令,沒有 ref。
- spec 沒有講這些值怎麼傳,也沒講工作樹模式的呼叫端如何不受影響。

## Finding 6:N2 的「命令是 `dotnet build`」判法沒定義
severity: minor
- blocking: 否。只影響提醒的精度。
- spec 段落:範圍 4。
- `cd src && dotnet build`、`sh -c "dotnet build …"`、帶環境變數前綴、`dotnet.exe`,算不算 N2,spec 沒說。
- 既有 detekt 提醒用分段切詞的做法。佐證 file: `scripts/lumos:44590`。
- 沒定義的話,實作者很可能只做字串前綴比對,漏掉最常見的包裝寫法。

## 風險類逐類

- **守衛面(命中):** 多擋見 Finding 1、2,漏擋見 Finding 3。另有一個已知繞道:`dotnet build` 在大型方案逾時或建不起來都會 env 自動放行,spec 已用 RETIRE-IF 和 REVISIT 處理,我不重複列。
- **併發:** 無。兩個會談各自的暫存資料夾與工作樹互不相干,spec 也已說明,我找不到共用狀態。
- **效能:** 兩次整棵取出加兩次完整建置。spec 已說明預算與逾時落到 env;我這邊沒有新發現。
- **資源釋放:** 無。`_isolated_worktree` 收尾與殘骸清掃已涵蓋,而且 `-nodeReuse:false` 與 `UseSharedCompilation=false` 是對的。
- **回滾:** 無。還原提交後,舊版會把整專案命令報成格式問題,spec 已寫明。

## 計劃牽連節點

- **`Systems/linter精選目錄`:** 不影響。這份設計只是把 C# 那一列改成現況。
- **`Systems/pitfalls-code-loop`:** 不影響。它掛 0 條合約,新路徑只是新增,舊宣告的行為不變。
- **`Systems/pitfalls-lint-adapter`:** 不影響。兩個新佔位和「已抑制不算」都是新增行為。
- **`Systems/lint-declaration-health`:** 不影響。它掛 0 條合約,`_lintcheck_validate` 放寬成二選一是 spec 自己明寫的變更。

## 總結
最嚴重的是 major,共 3 條 blocking(Finding 1、2、3);minor 3 條,非 blocking。
