severity: major

審查範圍：我逐節讀完整份 spec，並用 dotnet 9 在臨時目錄實測，實測目錄已刪。以下內容多數是 spec 沒寫清楚的邊界，不是程式現況的錯。引用的實驗都有跑過。

## Finding 1：只處理「整邊沒有報告」，沒處理「某專案只在改動前那邊缺報告」
severity: major
blocking: 是。照字面實作，推送閘會在邊界輸入下多擋，另一種輸入下又整個放行。

引句:「改動前那一邊沒寫出任何報告時 應 判環境不可用」

- spec 位置：範圍 2 最後一條（沒有任何 `*.sarif` 才記 `env`）、驗收 S2（改動前那邊沒寫報告時判環境不可用）、空樹起點的處理。
- 輸入 A：起點不是空樹，但起點那版沒有 `backend/App.sln`（原本只有 Python，這次才加進 C# 方案）。
  - 起點那邊建置失敗（實測 `MSB1009: Project file does not exist`），沒有任何報告，閘記成 `env` 自動放行。
  - 空樹起點會把告警全算新增，這個情境反而整個放行，兩者不一致。
- 輸入 B：起點版的 `B.csproj` 有編譯錯，`A.csproj` 參照 `B`。
  - 實測 `A` 沒有報告，目錄裡只有 `B__net9.0__-1006441329.sarif`。
  - 改動前那邊「不是空的」，所以不走 `env`。現在版 `A` 的報告有 3 條既有告警，改到的檔的告警全被算成新增，整個推送被擋，只能靠放行脫身。
- 根因：兩邊的報告集合不對稱。spec 只處理整邊為空，不處理某個專案只在一邊缺。
- 建議：以專案為單位比兩邊的報告。
  - 專案檔在改動前那棵樹裡不存在，才算「全新增」。
  - 專案檔在，但沒報告，記成「改動前沒檢查到」，走 `env` 或 `uncovered`，不要算全新增。

## Finding 2：涵蓋核對用專案名前綴比對，同名不同資料夾會誤判為「有涵蓋」
severity: major
blocking: 是。涵蓋核對是這一層要補的「不說乾淨」防線，這個洞讓它在同名專案上失效。

引句:「找到的專案檔名(去副檔名)加 `__` 是現在那一邊某份報告檔名的開頭」

- spec 位置：範圍 3 第一條（「專案檔名去副檔名加 `__` 是某份報告檔名的開頭」）。
- 輸入：`a/Core/Core.csproj` 與 `b/Core/Core.csproj` 同名，且只有 `b/Core` 有出報告。
- 實測：兩個專案各出 `Core__net9.0__1837316690.sarif` 和 `Core__net9.0__1846811247.sarif`，兩者前綴都是 `Core__`。
- 結果：改到 `a/Core/K.cs`，但 `a/Core` 沒報告，核對仍判涵蓋，狀態變成 `clean`。
- 次要缺陷：專案名本身含 `__`（例如 `Foo__Bar`）時，`Foo__` 會誤吃 `Foo__Bar__…`。
- 另外：雜湊值可能是負數（實測 `空 白__net9.0__-1816635757.sarif`），spec 沒說閘打算怎麼從路徑反推雜湊。
- 建議：注入檔多寫一份旁路索引，記專案完整路徑對報告檔名，用路徑對應，不用名稱比對。

## Finding 3：暫存路徑含 `,` 或 `;` 時，shell 引號擋不住 MSBuild，閘會無聲變成放行
severity: major
blocking: 是。spec 把「經 shell 引號」當成安全依據，這個依據不成立，失敗又會落進自動放行。

引句:「新佔位換進去的值是閘自己建的暫存路徑,經 shell 引號」

- spec 位置：範圍 2 第四條（「兩個值都經 shell 引號」）、實務隱患的「安全」條。
- 實測：`-p:LumosSarifDir='…/s;d'` 直接 `MSB1006: Property is not valid`，沒有任何建置。
- 實測：逗號用 `%2C` 跳脫後能進 MSBuild，但 csc 的 `ErrorLog` 值本身是 `path,version=2.1`，建置仍然失敗，沒有報告。
- 觸發條件：`TMPDIR` 或 `{LINT_DOTNET_TARGETS}` 注入檔路徑含這兩個字元。兩個值都由 `tempfile.mkdtemp` 在 `TMPDIR` 底下產生，`TMPDIR` 是使用者環境可設的。
- 結果：沒有任何 `*.sarif`，被歸成 `env` 自動放行。
- 另一個坑：已有 `_lint_csv_quoted_alone` 防止 `"{LINT_FILES_CSV}"` 雙重引號。spec 的 `_lintcheck_validate` 沒有對 `{LINT_SARIF_DIR}` 和 `{LINT_DOTNET_TARGETS}` 做同樣檢查。
- file: `scripts/lumos:46422-46430`（`_lint_csv_quoted_alone` 的位置，可對照）。
- 建議：建暫存資料夾後檢查路徑字元，含 `, ;` 時改用受控的暫存根，或直接記成明確的 `env` 理由，不要靜默。`_lintcheck_validate` 補一條相同的「單獨包引號」檢查。

## Finding 4：回退一節說「舊版推送前閘不跑它」，漏了舊版的風險掃描會跑
severity: minor
blocking: 否。只影響還原後的行為與文件精度，不影響本層實作。

引句:「推送前閘不跑它,回到這一層之前的狀態」

- spec 位置：〈回退〉、〈實務隱患〉的「相容」條。
- 佐證：file: `scripts/lumos:69599`。`pitfalls --diff` 不帶 `--no-lint` 時，對沒有檔案佔位的宣告命令照樣 `_lint_run_and_parse(...)`。
  - file: `scripts/lumos:46474` 的 `_lint_cmd_with_files` 註解寫明「指令沒有佔位符是合法的」，原樣回傳。
  - 舊版 `_lint_run_and_parse` 只擋「還帶檔案佔位」的命令，所以舊版會在工作目錄跑整個 `dotnet build`。
- 結果：工作目錄多出 `bin/`、`obj/`，還有 spec 自己在範圍 1 指出的字面 `{LINT_SARIF_DIR}` 資料夾。
- 建議：把還原後的行為寫成「風險掃描會跑」，或在回退步驟加一道清理。

## Finding 5：命令列的 `CustomAfterMicrosoftCommonTargets` 會悄悄蓋掉專案自己設的那個
severity: minor
blocking: 否。spec 沒承諾保留專案自己的設定，但「不改專案檔」容易被讀成「建置和平常一樣」。

引句:「命令列帶檔案路徑),不改消費專案的專案檔」

- spec 位置：PRIOR-ART 與〈依據來源〉。
- 實測：`Directory.Build.props` 設了自己的 `CustomAfterMicrosoftCommonTargets` 且會印 `OWN-TARGETS-RAN`。
  - 平常建置印出 1 次。
  - 帶 `-p:CustomAfterMicrosoftCommonTargets=<注入檔>` 建置，印出 0 次。
- 後果：專案自己的 after-targets（例如產生程式碼的步驟）沒被匯入，閘跑的建置和真建置不同。
- 建議：spec 要聲明這個限制，或讓注入檔串接原值。

## Finding 6：「要掃的檔」口徑沒對上大檔剔除與改名對應的實際資料流
severity: minor
blocking: 否。多半是實作時的選擇題，但選錯會讓大檔指紋退成弱比對。

引句:「改動前那一邊照舊路徑對回現在路徑(改名的檔)」

- spec 位置：範圍 2 第六條（只留要掃的檔、改名對回現在路徑）、〈用詞〉的「要掃的檔」。
- 佐證：file: `scripts/lumos:46984-47001`。`_lint_new_oversize` 只從 `head_files` 與 `base_files` 拿掉大檔，`cmd_targets` 不動。
  - 若新函式用 `want_files` 當過濾範圍，大檔的告警會被收進來。
  - 這些大檔在 `base_text` 與 `head_text` 裡沒有快照內容，指紋退成 `~msg~` 弱比對，行為和 spec「指紋用快照算」矛盾。
  - 涵蓋核對的「要掃、現在存在的 `.cs`」也會把已剔除的大檔算成涵蓋。
- 佐證：file: `scripts/lumos:46795-46810`。`_lint_new_extract` 把改動前的檔寫成 `dest/<現在路徑>`，快照路徑反推不出舊路徑。`_lint_new_run_cmds` 的簽名也沒帶 `pairs`，spec 說的「照舊路徑對回現在路徑」沒說資料怎麼傳進來。
- 建議：明寫過濾範圍是 `head_files` 的鍵，並說明 `pairs` 怎麼傳入新函式。

## Finding 7：「往上找最近含 `*.csproj` 的資料夾」沒定義幾個邊界
severity: minor
blocking: 否。只影響 `uncovered` 的誤報與漏報，不影響擋不擋。

引句:「從它的資料夾往上找最近一個含 `*.csproj` 的資料夾(用現在那一版的檔案清單)」

- spec 位置：範圍 3 第一條。
- 輸入 a：同一個資料夾有兩支專案檔，spec 寫「找到的專案檔名」是單數，沒說取哪一支。
- 輸入 b：`.cs` 在版本庫根，專案檔也在根。spec 沒說往上找是否含根（`""`）。
- 輸入 c：`Shared/X.cs` 靠別的專案 `<Compile Include="..\Shared\*.cs">` 編進來，往上找不到專案檔，每次都記進 `uncovered`。spec 沒給消音辦法。
- 輸入 d：`.cs` 被專案 `<Compile Remove>` 排除，核對卻因為有專案檔判成涵蓋。

## Finding 8：「現在那一版的檔案清單」沒指明要用 NUL 分隔、不轉義的列法
severity: minor
blocking: 否。實作者選對現成函式就沒事，選錯會產生難發現的「永遠沒檢查到」。

引句:「改動前那棵樹的規則設定檔換成現在版(現在版有的寫進去、現在版沒有的刪掉)」

- spec 位置：範圍 3 第一條、範圍 2 第三條（規則設定檔的換入與刪除）。
- 佐證：file: `scripts/lumos:12488` 用 `ls-tree -r --name-only` 加 `splitlines()`，沒有 `-z`，中文和空白會被 git 加引號與八進位轉義。
- 對照：file: `scripts/lumos:49315`（`_ls_tree_items`）與 `scripts/lumos:46677` 的 `_lint_new_changed_files` 都用 `-z`。
- 輸入：`Services/訂單/Orders.csproj` 與 `Services/訂單/A.cs`。轉義後找不到專案檔，`A.cs` 永遠被記成「沒檢查到」。
- 建議：spec 指名用 `_ls_tree_items` 或 `_nodehome_list`。

## Finding 9：C# 測試資料夾的「有家」判法只認頂層，和測試路徑樣式的「任意深度」不一致
severity: minor
blocking: 否。

引句:「頂層有別的資料夾名以 `<X>.` 開頭且有同種檔」

- spec 位置：範圍 6 第二條（`_nodehome_in_stack_test_dir` 只改頂層資料夾名）、S6。
- 實測（呼叫現有函式，是程式現況，不是 spec 實作後的結果）：
  - `src/Foo.Tests/Helpers/Fx.cs`：`_nodehome_is_test` 為 False。
  - `Foo.Tests/Fx.cs`：為 True。
- 對照：spec 新增的 `_PITFALL_DIFF_TEST_PAT` 說「資料夾底下」，任意深度都會認。
- 結果：.NET 常見的 `src/Foo.Tests/` 版面，在風險分級被當測試，在「每支檔要有家」仍被當一般程式檔。
- 建議：spec 要不要放行，明講。

## Finding 10：整專案命令的報告體積估算沒到最壞情況，也沒說逐份過濾
severity: minor
blocking: 否。

引句:「整份讀進記憶體解析,不套上限(理由見範圍 2 最後一條)」

- spec 位置：〈實務隱患〉的「資源：報告大小」、範圍 2 最後一條。
- 實測：只有 2 條結果的專案，2.1 版報告就有約 340 KB，因為帶了整份規則表。
- 佐證：file: `scripts/lumos:46318-46323` 的註解寫著「60 萬條約 2GB」。spec 的「上百個專案數十 MB、數百 MB 記憶體」沒有給出推導。
- 建議：`_lint_sarif_claims` 在每份報告讀完就套「要掃的檔」過濾，不累積整個方案的告警清單。

## Finding 11：只改專案檔或規則設定檔的推送，閘直接 `no-files`
severity: minor
blocking: 否。範圍外也可以，但 spec 要明講。

引句:「專案檔與 `Directory.Build.props` 不換成現在版」

- spec 位置：範圍 2、驗收 S2、〈不做〉。
- 輸入：只有 `Directory.Build.props` 加 `<NoWarn>CS0168</NoWarn>`，或只有 `.editorconfig` 把規則升級成 warning，沒有 `.cs` 改動。
- 佐證：file: `scripts/lumos:47262-47267`。`pairs` 為空時回 `no-files`，整個建置不跑。
- 提醒：S2 那條規則設定檔案例都剛好帶一支 `.cs`。
- 建議：在〈不做〉補上這一條，並附 REVISIT 條件。

## Finding 12：已抑制不算，會讓「在新告警上方加 `#pragma warning disable`」直接放行，〈不做〉沒有回頭條件
severity: minor
blocking: 否。spec 已知並指向第 3、4 層，只缺回頭條件。

引句:「屬總路線第 3 層(測試防竄改)與第 4 層(規則包)」

- spec 位置：範圍 5、〈不做〉第六條、〈實務隱患〉最後兩條（「方向是少報」）。
- 輸入：新告警 CS0168 上方加 `#pragma warning disable CS0168`。
- 結果：現行行為（抑制的結果照算）會判為新增並擋下；改版後 0 條，閘放行。
- 問題：這是對所有讀報告處同時生效的行為改變。〈不做〉只寫「屬第 3、4 層」，沒有機器式的 `REVISIT:`，違反專案「承認風險要附回頭看條件」的規定。

## 實務隱患逐類

- 併發：兩個會談各有自己的暫存資料夾與工作樹，互不相干。
  - 殘骸清掃 `_isolated_worktree_sweep` 以前綴加「超過一天」收殘骸，掃的是全系統暫存區、不分版本庫。這個範圍不碰跑中的建置，無隱患。
- 效能：見 Finding 10。
- 資源釋放：`-nodeReuse:false -p:UseSharedCompilation=false` 有實測依據。無隱患。
- 回滾：見 Finding 4。
- 守衛面：Finding 1、2、3 是邊界輸入下多擋（改動前缺報告）、漏擋（同名假涵蓋）、整個放行（暫存路徑含 `, ;`）。Finding 11、12 是放行面的缺口。

## 其他

- 各節檢查：frontmatter、白話、為什麼、實測、用詞、〈不做〉、〈依據來源〉、〈預期值表〉、〈回退〉已讀。
- 引用檢查：`lands_in`、`related` 與內文連結目標都存在。
- 圖譜節點判斷：四個計劃連結節點（`linter精選目錄`、`pitfalls-code-loop`、`pitfalls-lint-adapter`、`lint-declaration-health`）本層只是補文字，未改既有合約，對它們宣稱的行為不影響。
- 範圍 1、`_lint_run_and_parse`：回傳「沒跑」的做法與 file: `scripts/lumos:46282` 現有「還帶檔案佔位就不跑」守衛同形，無 finding。
- 路徑邊界：中文、空白、`%`、`#` 的檔名，Roslyn 2.1 報告 URI 全部百分比編碼，現有 `unquote` 與 realpath 退回可還原，無 finding。
- 路徑邊界：報告資料夾含空白時 `ErrorLog` 正常，無 finding。
- 符號連結：實測 Roslyn 報的是真實路徑（`/private/tmp/…`），現有 realpath 退回能處理，無 finding。

最嚴重 severity 是 major，blocking 共 3 條（Finding 1、2、3）。
