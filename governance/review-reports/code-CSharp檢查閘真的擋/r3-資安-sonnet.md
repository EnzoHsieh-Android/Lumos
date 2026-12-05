severity: minor

# 資安審查報告 r3(code-CSharp檢查閘真的擋,資安席)

我的結論:這一輪修補沒有可利用的洞。三項待驗修補在實機都成立,只剩三條縱深防禦等級的發現,沒有 major 或 blocker。測試都用本機 .NET 9 在臨時 repo 實跑。同一份宣告、同一組提交,分別用修前版(dde928c)和修後版(7c46de2)的 `scripts/lumos` 跑 `lint-new --diff`。

## 發現

### s1 改動只有 Razor/XAML 這類頁面檔時,整專案命令不跑,閘回「沒檢查」並放行
severity: minor
blocking: 否
引句:「整專案宣告檔讀不了時不知道它管哪些副檔名:這次有任何改動就往下走、記一筆環境類,不回「沒有要掃的檔」」
file: `scripts/lumos:47617`(觸發名單 `_lint_new_project_targets`)
- 歸因:有證據的原有漏查。修前與修後結果相同,不是這次修補造成的。
- 攻擊路徑(平常操作造成的繞過):
  - 誰:使用者本人或照常操作的 AI。
  - 從哪:只編輯 `Views/Index.cshtml`,不動任何 `.cs`。
  - 送什麼:`@(NoSuchThing.Foo())` 這種編不過的頁面。
  - 拿到什麼:觸發名單只看宣告檔的鍵(`cs`),沒有 `.cs` 就不建置。
- 實跑:`Microsoft.NET.Sdk.Web` 專案,base 到 head 只改 `.cshtml`。
  - 修前:`這次沒有檢查,是刻意的…(狀態 no-files)`,rc=0。
  - 修後:同上,rc=0。
  - `dotnet build` 本身確實會報錯。
- 輸出有誠實講「沒有檢查」,但推送照樣放行。
- 技能文件和計劃寫「Razor 頁面的錯誤也算」,實際上要同時改到 `.cs` 才成立。「只改專案檔不跑建置」在已知清單裡,Razor/XAML 單改沒有。
- 建議:文件補一句「只改 .cshtml/.razor 時要在宣告檔再加對應副檔名的鍵」,或把這些副檔名併進觸發名單。

### s2 命令一律在改動前那一版的完整樹上建置,舊提交裡的建置碼會被執行
severity: minor
blocking: 否
引句:「新增告警閘跑整專案命令(Projects/CSharp檢查閘真的擋_計劃 範圍 2、3、4):改動前、現在兩版各整棵取出來各跑一次。」
file: `scripts/lumos:47884`
- 歸因:有證據的功能本身帶來的新面,不是 r3 修補造成的。
- 攻擊路徑:
  - 誰:base 上某位提交者(別人的舊提交)。
  - 從哪:`Directory.Build.targets` 裡放一個 `Exec` 任務。
  - 送什麼:使用者推送「把它刪掉」的修正提交。
  - 拿到什麼:pre-push 時 base 那一版仍被建置,那段碼在使用者機器上執行。
- 重現:base 放一個會寫標記檔的 `Directory.Build.targets`,head 刪掉它,跑 `lint-new --diff base..HEAD`。
  - 結果:狀態 clean,標記檔已寫出,內容是 `base-tree-code-ran-in /private/var/folders/.../lumos-lintproj-…/wt/src/App`。
  - 也就是 head 已經移除的碼,仍在 base 樹裡跑了一次。
- 命令字串來自工作目錄的宣告檔,不是 base 樹裡的宣告檔,這部分沒有問題。
- 單人自用工具,而且建置本來就會執行專案碼,所以只標縱深防禦。真要收緊的話,在文件講明「base 樹也會被建置」。

### s3 擋下以外的兩處輸出沒走新的消毒函式
severity: minor
blocking: 否
引句:「print(f"  提醒:{_c.get('file')}:{_c.get('line')} [{_c.get('rule')}] {_c.get('message', '')}")」
file: `scripts/lumos:88939`(`_cl_say_lint_guard_notes`,warn 模式逐條印)。同樣的未消毒寫法還有 `scripts/lumos:70333`(`pitfalls --diff` 印 `c.get('message','')`,只有檔名有跳脫)。
- 歸因:有證據的原有漏查。修前這幾處本來就沒消毒;r3 把 `_lint_show_item` 說成「共用一份」,實際漏了這兩處。
- 重現:對 `_cl_say_lint_guard_notes` 餵一條 `message="…\x1b…\nforged"`,輸出原樣帶 ESC 與換行。
  - 內容是 `'  提醒:src/a\x1b[2Jb.cs:1 [CS0103] The name …\nnot exist\n提醒:forged line\n'`。
- 沒能用真實的 Roslyn 輸出重現。我塞進檔名的 ESC 在 SARIF 訊息裡被去掉了,所以攻擊鏈只到推論。
- 預設閘模式是 block,走已消毒的路徑;只有專案手動設成 warn 才會經過 88939。
- 建議:這兩處也改走 `_lint_show` / `_lint_show_item`。

## 三個問題的回答

**① 原問題的修復效果有什麼行為證據?**

| 主張 | 輸入 | 預期 | case_source | before | after | 比較 | 歸因 |
|---|---|---|---|---|---|---|---|
| 舊路徑觸發修復 | 只把 `Util.cs` 改名成 `Util.txt`,`Program.cs` 引用它 | 要擋下 | 臨時 repo,`git mv` | `no-files`,rc=0(靜默放行) | blocked,新增 `Program.cs:1 CS0103`,rc=1 | 修復成立 | 有證據的修復效果 |
| 連帶錯誤統一規則:不分檔 | 刪掉 `Util.cs`,`Program.cs` 引用它 | 擋下 | 臨時 repo | blocked,rc=1 | blocked,rc=1 | 沒有退化 | 修前就成立 |
| 沒位置的 error 改動前就有 | `Program.cs` 只有 class 沒有 Main(CS5001),另改 `Util.cs` | 不算新增 | 臨時 repo | clean | clean | 不誤報 | 保持不變 |
| 起點空樹(程式碼讀過,未實機驗) | | 全算新增 | 原始碼 `_lint_project_cross` | — | — | 未判定 | 留作證據不足 |

- 空樹那一列只讀了程式碼,沒有實機驗,這部分留未判定。

**② 修補處的正常、錯誤與相鄰路徑是否仍成立?**
- 保持行為(preserve),修前與修後都是 clean:
  - 改動前就存在的錯誤(`Bad.cs` 的 CS0029)在無關改動後仍判 clean。
  - 該檔改名成 `Bad2.cs` 後也仍是 clean。
  - 測試路徑下(`src/App/tests/`,不掃)改動前就有的錯誤,純改名或改名加小修也都是 clean。
- 相鄰路徑差異:
  - 測試路徑下的檔改名,但改動大到被 git 當成「刪除加新增」(小檔改類別名):修前是 clean,修後是 blocked。這是 git 改名偵測的限制,計劃已寫「寧可多擋」,所以不算缺陷。
  - 在不掃的測試檔上多一條完全相同的 error:修前與修後都擋(次數比對,不是有無比對)。
- 檔案命令路徑(不帶 locless)的訊息解析:
  - 我拿 12 種 SARIF 訊息形狀對修前與修後各跑一次 `_lint_sarif_claims`:
    - 9 種結果相同(中文、純字串、`None`、`text` 缺失、list、超長 300 字截 120 等)。
    - 另外 3 種(`text` 是 `None` 或整數、v1 的 list)修前會丟 `TypeError`/`AttributeError`,修後轉成字串收下。
  - 這只放寬了壞形狀的處理:原本讀不了的報告現在讀得了,不會變成漏判。
- 消毒:
  - 中文路徑、空白路徑、全形標點、「」都不被改動。
  - ESC 與 U+202E 被換成可見的 `\uXXXX`。
  - 只有 emoji 的 U+FE0F 被一併跳脫,屬外觀問題。

**③ 新發現的同一案例,修前與修後各是什麼?**
- s1:修前、修後都是 `no-files`,rc=0。
- s2:修前、修後都會執行 base 樹的建置碼。
- s3:修前、修後都未消毒。

另外確認的幾件事:
- 邊界、取消與環境類:
  - 壞掉的 `.csproj` XML 加一次 `.cs` 改動,修前與修後都是 env-unavailable、rc=3,有明講「沒檢查到,不算乾淨」。
  - 在建置途中送 SIGINT:rc=130,沒有殘留 `sleep` 程序。
- 機密與命令拼接:
  - 快照 patch 沒有新寫進去的密鑰或信箱。
  - 測試檔新增的案例沒有拿外部輸入拼命令。
  - `dotnet-sarif` 的參數是 argv 清單、不經 shell;`--project` 與 `--` 之後的參數只來自專案自己的宣告檔,同既有信任層級。
  - 宣告檔讀工作目錄的那一份,不讀 base 樹裡的那份。

## 看過的檔
- `/Users/enzo/harness/lumos-csharp-port/scripts/lumos`:讀整專案路徑與消毒相關函式,並用實機與函式呼叫驗證。
- `/Users/enzo/harness/lumos-csharp-port/scripts/test_lumos.py`:讀 r3 修補差異裡的測試部分。
- `…/review-reports/code-CSharp檢查閘真的擋/r3-snapshot.patch`:確認 21 支改動檔清單。
- `…/r3-repair-review.patch`:讀 `scripts/lumos` 與 `scripts/test_lumos.py` 部分。
- `…/r3-repair-binding.json`:確認歸因界線。
- `/Users/enzo/harness/lumos-csharp-port/skills/csharp-idioms/SKILL.md`:只用 grep 看 Razor 與連帶錯誤那幾行。
- `…/Projects/CSharp檢查閘真的擋_計劃.md`:只用 grep 看 S15 與 Razor 相關列。
- `…/Systems/pitfalls-lint-adapter.md`:只用 grep 看。
- `…/Systems/linter精選目錄.md`:只用 grep 看。
- 其餘 snapshot 裡的文件、筆記與技能檔(`ARCHITECTURE.md`、`docs/command-reference.md`、`docs/指令參考.md`、`CSharp後端平移總路線_計劃.md`、`guard-kill.md`、`lint-declaration-health.md`、`pitfalls-code-loop.md`、`2026-12-05_CSharp檢查閘實機驗收.md`、`skills/lumos-code-loop/SKILL.md`、`skills/lumos-project-notes/commands/04-自檢與健康.md`、`06-代碼審與推送.md`、`07-安裝維運.md`、`INDEX.md`、`reference.md`)只確認它們在改動清單裡。我只對其中四篇做過關鍵字抽查,沒有逐篇讀完,所以這幾份的文件類疑慮是未驗範圍。

臨時目錄 `/tmp/lumos-seat-work/code-CSharp檢查閘真的擋/資安-sonnet` 已刪。
