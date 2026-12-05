severity: major

先說鎖:`/Users/enzo/.cache/lumos/dispatch-lens/91f5805463d4f0ad404a1141bec60c67f1a37be6993081827b31d67249d30323.json.warming` 在我檢查時不存在,所以沒有鎖可處理,我也沒刪任何鎖。派工詞尾端沒有附固定席節點,圖譜鏡頭沒有節點可逐條答。我臨時目錄裡的實驗已用字面指令刪除,刪前 `lsof` 沒有程序佔用。

白話:整專案命令只讀得到「有檔案位置」的錯誤。真的編譯器對「找不到原始檔」「沒有 Main」這類錯誤不給位置,閘就把它當成沒有。我用本機的 .NET 9 真跑,兩種都能讓一個編不過的提交被判乾淨。

## b1 沒有檔案位置的編譯錯誤被靜默丟掉,編不過的提交判成乾淨

severity: major
blocking: 是
引句:「except (KeyError, IndexError):」
file: `/Users/enzo/harness/lumos-csharp-port/scripts/lumos:46483`(此行為 diff 新增處,原檔行號請以 `_lint_sarif_claims` 內的 `except (KeyError, IndexError)` 為準)

走法:
- 編譯器對 CS2001(原始檔找不到)、CS5001(沒有 Main)這類錯誤,SARIF 結果裡沒有 `locations` 這個鍵。
- 走到 `_lint_sarif_claims` 的 `r["locations"][0]`,丟出 KeyError。
- 這個例外被上面那行 `except` 直接 `continue`,整條 error 被吞掉。
- 報告還是有產出、`n_sarif>0`,所以也不會記成環境類。
- 結果是 `new=[]`、`uncovered=[]`,判成 `clean`、rc0。

這跟「連帶編譯錯誤照擋」的自報宣稱相反。

重現 A(CS2001),在臨時 repo 實跑:
1. csproj 設 `EnableDefaultCompileItems=false`,並列出 `<Compile Include="Program.cs"/>` 與 `<Compile Include="Util.cs"/>`。
2. 宣告 `.lumos/lint-project.json`:`{"cs":["{LUMOS} dotnet-sarif --project App/App.csproj --out-dir {LINT_SARIF_DIR}"]}`。
3. 提交 `git rm App/Util.cs`(刪除會觸發整專案命令)。
4. `lumos lint-new --diff <base>..HEAD` 輸出:`✓ … 沒有新增的告警(狀態 clean)`,rc0。
5. 同一棵樹直接跑 `lumos dotnet-sarif`,dotnet 印 `error CS2001: Source file '…/Util.cs' could not be found`、`1 Error(s)`。

重現 B(CS5001):
- 把 `Program.cs` 的 `static void Main(){}` 改成 `class P { }`,`lint-new` 一樣回 clean。
- 該 SARIF 結果只有 `{ruleId:CS5001, level:error, message}`,沒有 `locations`。

對照組:把 `Program.cs` 改成 `int x = "s";`,閘正確擋下 CS0029。所以測試環境本身是對的,漏的是無位置的 error。

為什麼測試抓不到:`_CSG_FAKE` 假建置工具每條結果都帶 `locations`,沒有任何 `t_cs_gate_*` 用無位置的 error 做案例。把 `except` 改成別的寫法,11 支測試也照綠。

建議:整專案路徑下,`level=="error"` 而無法取得位置的結果,至少要記成「沒檢查到」或環境類;不要 `continue`。同時補一支無 `locations` 的 error 案例。

## b2 作者自報「`file=now` 換成 `file=rel` 是等價改壞」,我認為不等價(未能重現)

severity: minor
blocking: 否
引句:「elif c.get("level") == "error" and not c.get("suppressed") and _lint_file_ext(rel) == job["ext"]:」
file: `/Users/enzo/harness/lumos-csharp-port/scripts/lumos:47177`(同上,以 `_lint_project_keep` 為準)

作者說改名對照表只收會掃的檔。但 `pairs`(= `code_pairs` + `dep_pairs`)裡,被 `_lint_new_oversize` 從 `head_files` 拿掉且已登記放行的大檔,仍是 `pairs` 的成員,而 `job["scan"]` 不含它。

具體路徑:
- 一支超過上限、已放行的 `.cs` 大檔被改名,而且改動前就帶一條既有 error。
- 改動前那邊的 error 因為不在 `scan`,走到 cross 分支。
- 現在是 `file=now` 才會對回新路徑;換成 `file=rel`,改動前那邊記舊路徑、現在那邊記新路徑,指紋對不上,既有錯誤被當成新增而誤擋。

我沒有實跑這個組合(大檔、已放行、改名、既有 error),所以標 minor。不過可以確定它不是「結構上不可能」,測試沒有覆蓋。

## b3 `lint-check` 對副檔名鍵寫成 `.cs`、`CS` 判「宣告健康」,實際整道閘不會觸發

severity: minor
blocking: 否
引句:「tag = "project:" + str(stack)」
file: `/Users/enzo/harness/lumos-csharp-port/scripts/lumos:46810`(以 `_lintproject_validate` 為準)

實跑:
- 把宣告改成 `{".cs": [...]}`,`lumos lint-check` 印 `✓ lint-check: .lumos/lint-project.json 宣告健康`。
- 同一份宣告下 `lint-new` 改動 .cs,只回 `no-files … 沒有對應的檢查工具宣告`,命令從未執行。
- 原因:`_lint_new_cmd_targets` 只認小寫、不帶點的鍵,`_lintproject_validate` 沒驗鍵的形狀。
- `.lumos/lint.json` 一直有同樣行為,但這支新驗證器是新寫的,正是補這個洞的地方。
- 閘的文字有講實話,沒有假綠。

## 其他逐項結論

- manifest 四條「檔案 handle 有沒有 with/確定 close?」,對應行 46827、47660、47708、70533,全部誤報,都是 `with open(...)`。
- 邊界輸入我實跑了三種:
  - 檔名含 `Ünï 100%.cs` 與 `Hash#.cs`:路徑、百分號、中文、`#` 都解對,正確擋下 CS0168。
  - `#pragma warning disable` 的 CS0168:正確進 `suppressed_new`,只提醒不擋。
  - SARIF 2.1 的 BOM:以 `utf-8-sig` 讀取沒問題。
- `Back\slash.cs` 這類檔名被 MSBuild 當成路徑分隔,產生 CS2001,跟 b1 同族;是自找的情況,不另報。
- 併發型樣新正則:我用 8 個輸入跑過,`System.Threading.Tasks`、`global using` 不再命中,Python 的 `threading.`、`global using_count` 照命中,符合計劃條款 S9。C# 的 `lock (` 仍會命中是計劃寫明「`Lock(` 不動」,不報。
- 資源與釋放:`_isolated_worktree` 例外路徑與 `_lint_project_side` 的 `with` 都有收;我沒有找到洩漏。
