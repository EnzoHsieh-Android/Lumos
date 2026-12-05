severity: major

## s1 路徑對應到非 `.cs` 檔的編譯錯誤不進整專案比對
severity: major
blocking: 是
引句:「elif c.get("level") == "error" and _lint_file_ext(rel) == job["ext"]:」
file: `/Users/enzo/harness/lumos-csharp-port/scripts/lumos:47666`(patch 內是 `_lint_project_keep`)

攻擊路徑(第③類,非刻意繞過):
- 誰:使用者本人或照常操作的 AI。
- 從哪:在 Razor Pages 或 Blazor 專案裡,只改一支 `.cs`,例如改 `H.F()` 的簽章,而 `.cshtml` 或 `.razor` 還在呼叫舊簽章。
- 送什麼:`git push` 或 `lumos lint-new --diff`。
- 拿到什麼:建置已經編不過,新增告警閘卻回 clean、rc0,沒有任何提醒。

原因:
- Roslyn 的 SARIF 報告用 `#line` 對應後的路徑,Razor 產生的程式碼因此報在 `Pages/Index.cshtml`。
- `_lint_project_keep` 只留「error 級、不在要掃的檔、副檔名等於宣告副檔名(`cs`)」的連帶錯誤。副檔名是 `cshtml`、`razor` 的錯誤兩邊都被丟掉。
- 涵蓋清單只列 `Compile` 項目,所以這些檔也不會被判成 uncovered。
- 結果是最危險的情況:改到的檔有編譯錯誤,閘既不擋也不提醒。

重現(.NET 9 實機,Razor Pages 專案):
1. 建立專案:`Microsoft.NET.Sdk.Web`、`ImplicitUsings` 開啟、`Helper.cs`、`Pages/Index.cshtml`(內容 `@H.F()`)、`.lumos/lint-project.json` 為 `{"cs":["{LUMOS} dotnet-sarif --project App.csproj --out-dir {LINT_SARIF_DIR}"]}`。
2. 第二個提交把 `H.F()` 改成 `H.F(int a)`。
3. 直接 `dotnet build` 輸出 `Pages/Index.cshtml(2,7): error CS7036 ...`。
4. 執行 `python3.14 scripts/lumos lint-new --diff HEAD~1..HEAD`,輸出「✓ ... 沒有新增的告警(狀態 clean)」,rc0。

證據(claim、input、expected、case_source、before、after、comparison、attribution):
- claim:改動讓非 `.cs` 檔編不過,閘應該擋。
- input:上面的 Razor Pages 專案。
- expected:blocked,rc1。
- case_source:我自己建的臨時 repo,沒有用倉庫裡的 `t_cs_gate_*` 案例。
- before(修前 `a550acc` 的 scripts/lumos):clean,rc0,同一條判斷 `_lint_file_ext(rel) == job["ext"]` 早就存在。
- after(`dde928c`):clean,rc0。
- comparison(對照組):
  - `#line` 模擬專案裡,錯誤報在 `Program.cs`(不掃的 `.cs`),後版輸出「擋下…CS7036」,rc1。
  - 同一個專案改成 `#line 1 "Views/Index.razor"` 後,後版 rc0。
- attribution:有證據的原有漏查,不是這次修補造成的。連帶錯誤只認同副檔名的判斷,修前版就有。

---

## s2 擋下輸出裡的檔名、規則、訊息沒消毒就印
severity: minor
blocking: 否
引句:「print(f"  - {c.get('file')}:{c.get('line')} [{c.get('rule')}] {str(c.get('message', ''))[:_LINT_MSG_SHOW]}", file=stream)」
file: `/Users/enzo/harness/lumos-csharp-port/scripts/lumos:44898` 附近的 `_lint_new_cli_items`;`_cl_say_lint_block` 的 `_c.get('message')` 同樣沒消毒

攻擊路徑:
- 誰:分支或依賴的作者。
- 從哪:`.cs` 裡的 `#error <自由文字>`,或檔名、分析器訊息。
- 送什麼:含 ESC、U+202E 或偽指令的文字。
- 拿到什麼:文字原樣進擋下訊息,給讀輸出的 AI 看。這次新增的 `uncovered` 和 `suppressed_new` 幾行已經走 `_lint_show`,真正會擋人的 `new` 清單反而沒有。

驗證:
- 把 `#error` 文字寫進 `Helper.cs`,檔案內容含 ESC 和 U+202E。
- 實跑 `lint-new` 的輸出裡,`\x1b[31m` 和 `\u202e` 都原樣印出。
- `#error` 文字確實會被 Roslyn 放進 SARIF 的 message,所以這條路是通的。
- 屬性:這是原有行為,檔案命令路徑一樣。我沒有把整專案命令的 SARIF 送進 `_lint_new_cli_items` 做修前修後對照,所以修補前後差別未判定。依本專案「外來文字回顯放行」的威脅模型,這條最多是 minor。

---

## 已看、無洞
- **`{LINT_SARIF_DIR}` 與 `{LUMOS}` 換進 shell**:兩者都先過 `shlex.quote`,命令包成 `( cmd ) </dev/null`。
- **執行位置**:宣告讀的是工作目錄那一份,不是改動前那版樹裡的,沒有新開「執行別人舊提交的宣告」的面。
- **`dotnet-sarif`**:`--project` 和 `--` 之後的參數以 argv 傳入,不經 shell。`--out-dir` 含逗號、分號、百分號時回 2,不跑。
- **MSBuild 注入檔**:固定內容,寫在每條命令的暫存報告資料夾裡,專案名先消毒。
- **涵蓋清單與報告路徑**:只拿來比對,不用來讀寫檔。
- **Ctrl-C**:`_lint_new_verdict_or_exit` 以 130 離開,`except Exception` 接不到 SystemExit。`scripts/hooks/pre-push` 的 `pp_stop_if_signaled` 對 128 以上會停掉整支掛鉤。
- **密鑰與信箱**:patch 新增行 grep 不到。
- **同一個一步繞過向量(只標記,不另列 finding)**:
  - 離線還原失敗、建置逾時、報告解析不了,都記成環境類並自動放行,但會印提醒並留帳。
  - 這和檔案命令一致,而且預設預算是 300 秒,不算靜默。

## 三問
1. **原問題的修復效果**:專案層級錯誤、中斷收尾、`_lint_show` 等修補我沒有逐條對照修前修後行為。這輪只驗證了 s1,結論為「原有漏查」。其餘未判定。
2. **正常、錯誤與相鄰路徑**:
   - `.cs` 對 `.cs` 的連帶錯誤路徑仍成立:`#line` 模擬專案裡,錯誤報在不掃的 `Program.cs` 時,後版輸出「擋下…CS7036」,rc1。
   - `#line` 對應到非 `.cs` 檔、真 Razor 專案兩種情況,後版都漏(見 s1)。
3. **同一案例修前後**:s1 修前 clean、修後 clean,結果相同,所以不是回歸。

## 未驗範圍
- `_lint_sarif_locless` 的訊息正規化。
- `t_cs_gate_*` 十二支測試的內容與逐道改壞的宣稱。
- Blazor `.razor`(只驗了 Razor Pages 的 `.cshtml` 與 `#line` 模擬)。
- 文件、筆記、skills 只用 grep 掃過,沒有逐行讀。

## 看過的檔
- `ARCHITECTURE.md`
- `docs/.escape-log.jsonl`
- `docs/.kill-log.jsonl`
- `docs/command-reference.md`
- `docs/指令參考.md`
- `docs/lumos-toolchain-knowledge/Projects/CSharp後端平移總路線_計劃.md`
- `docs/lumos-toolchain-knowledge/Projects/CSharp檢查閘真的擋_計劃.md`
- `docs/lumos-toolchain-knowledge/Systems/guard-kill.md`
- `docs/lumos-toolchain-knowledge/Systems/lint-declaration-health.md`
- `docs/lumos-toolchain-knowledge/Systems/linter精選目錄.md`
- `docs/lumos-toolchain-knowledge/Systems/pitfalls-code-loop.md`
- `docs/lumos-toolchain-knowledge/Systems/pitfalls-lint-adapter.md`
- `docs/lumos-toolchain-knowledge/Verification/2026-12-05_CSharp檢查閘實機驗收.md`
- `scripts/lumos`:逐行讀完
- `scripts/test_lumos.py`
- `skills/csharp-idioms/SKILL.md`
- `skills/lumos-code-loop/SKILL.md`
- `skills/lumos-project-notes/commands/04-自檢與健康.md`
- `skills/lumos-project-notes/commands/06-代碼審與推送.md`
- `skills/lumos-project-notes/commands/07-安裝維運.md`
- `skills/lumos-project-notes/commands/INDEX.md`
- `skills/lumos-project-notes/reference.md`

除 `scripts/lumos` 外,這些檔只做了新增行的 grep 與抽樣,沒有逐行讀。

臨時目錄已用 `rm -rf /tmp/lumos-seat-work/code-CSharp檢查閘真的擋/資安-sonnet` 刪除。
