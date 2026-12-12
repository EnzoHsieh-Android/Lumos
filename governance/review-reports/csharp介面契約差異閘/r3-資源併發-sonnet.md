severity: major

## 審查範圍與方法

我讀完了 r3-snapshot.md 的設定、範圍 1 到 9、〈重用〉、〈照實講的限制〉、結果表和預期值表。我開檔核對了 scripts/lumos 裡 spec 引用的函式與常數,逐個確認存在(`_ss_spawn_wait`、`_lint_spawn`、`_lint_wait`、`_lint_wt_begin`、`_lint_wt_reap`、`_nodehome_cat_sizes`、`_nodehome_cat_blobs_capped`、`_ls_tree_items`、`_ss_state_*` 等)。

我也在臨時目錄用 oasdiff 1.43.0 實跑了三種壞輸入,工作目錄之外的檔案都沒動:

- YAML 別名炸彈:離開碼 102,0.06 秒,記憶體峰值接近 0。
- 20 萬層巢狀 JSON:離開碼 102(超過最大深度)。
- 40 層、每層兩個 `$ref` 的指數展開:0.06 秒,2 到 3 MB。

另外,用 64 MiB、約 17.6 萬筆的輸出 JSON 實測 `json.loads`,記憶體峰值約 380 MB,以 `_SS_REPORT_MAX` 當上限不構成問題。

## T1
severity: major
blocking: 是。照 spec 字面實作,問版本會永遠失敗,整道閘靜默變成「沒檢查」放行(離開碼 3,掛鉤放行)。

- 範圍:範圍 4〈找工具〉的問版本,以及範圍 1〈暫存資料夾與收尾〉的建立順序。
- 問題 1:spec 要求問版本「用 `_ss_spawn_wait` 開程序」,但沒有說明傳什麼 `cwd`,也沒有說這一步的暫存資料夾是否已建好。
  - `_ss_spawn_wait` 沒給 `cwd` 時,工作目錄預設是 `暫存/src`。
  - spec 的暫存版面只有 `base/`、`rev/`、`cwd/`、`empty.yaml`,沒有 `src/`。
  - `_lint_spawn` 開程序時 `cwd` 不存在,會丟 ENOENT,並被當成「找不到執行檔」回 None。
  - 這時 `_ss_spawn_wait` 回 "nospawn",輸出檔是空的。
  - 版本讀不出,就會丟 `_SsUnchecked("讀不出版本")`。
  - 我用 Python 實測過,Popen 在 cwd 不存在時確實丟 ENOENT。
- 問題 2:`_ss_spawn_wait` 必須有 `tmp` 才能寫 `.out`、`.err`,而 `_lint_spawn` 要先有 `_lint_wt_begin` 才有 SIGTERM 登記。
  - spec 把問版本放在「進共用預算之前」。
  - 它同時規定 `_lint_wt_begin` 與 `mkdtemp` 在「確定要叫工具」之後才做。
  - 兩者的先後沒有交代,實作者得自己猜。
  - 要是猜成問版本在建暫存資料夾之前,就沒有地方放 `.out` 檔。
  - 要是在 `_lint_wt_begin` 之前,版本程序就沒登記,被 SIGTERM 時收不到。
- 缺口:spec 的測試用假工具,而且 S24 只驗正式叫法的參數,沒有測試鎖住問版本那次呼叫的 `cwd`。

引句:「這道閘自己寫一支問版本,用 `_ss_spawn_wait` 開程序、`_ss_read_text` 讀前 4096 位元組、跟它同一個讀法」

file: `scripts/lumos:60739` `_ss_spawn_wait` 的 `cwd or os.path.join(tmp, "src")`
file: `scripts/lumos:48287` `_lint_spawn` 把 ENOENT 吞成 None

應補的是:問版本必須傳 `cwd=暫存/cwd`,並寫明「`_lint_wt_begin` 與 `mkdtemp` 在問版本之前」。同時要加一條測試,真工具或假工具都行,驗證版本問得出來。

## T2
severity: minor
blocking: 否。多數自然寫法(逐支寫入、跑工具、覆蓋)不會出事,但 spec 宣稱的暫存磁碟上限沒有對應的寫法規定。

- 範圍:範圍 3〈取檔〉末的檔名規定,與限制㉑。
- 問題 1:限制㉑說「每次最多約 70 MB」,這個數字只在每支文件共用同一組 `base/openapi.x`、`rev/openapi.x`、`.out`、`.err` 時才成立。
  - spec 只說檔名一律是 `openapi` 加副檔名,沒說多支文件怎麼辦。
  - 兩支文件副檔名相同時,若先全部寫進 `base/` 再逐支叫工具,第二支會覆蓋第一支,而且是無聲的錯比。
  - `_ss_spawn_wait` 的 `.out`、`.err` 檔名取決於 `name` 參數;若實作者每支文件各取一個名字,檔案會累積。
  - 每個 `.out` 或 `.err` 可到約 65 MiB,因為 RLIMIT_FSIZE 對 stderr 檔也生效,50 支文件最壞約 6 GB。
  - 70 MB 這個數字也沒把 `.err` 算進去。
- 問題 2:`_lint_wt_begin` 之後、`work` 欄指派之前有一小段空窗,期間收到 SIGTERM 會留下暫存資料夾。這跟 `_ss_scan` 的寫法相同,但限制㉑只列了 SIGKILL 與斷電。

引句:「`tempfile.mkdtemp(prefix="lumos-contract-diff-")` 建在系統暫存區,底下 `base/`、`rev/`、空的 `cwd/`、0 位元組的 `empty.yaml`」

應補一句:每支文件「寫兩個輸入檔、跑完就覆蓋」,`.out` 與 `.err` 固定檔名或用完即刪。

## T3
severity: minor
blocking: 否。只影響最壞時間的說法,不影響判定。

- 範圍:範圍 1〈最壞時間〉。
- 問題:spec 說「叫工具之前一個 ref 約 40 次固定 20 秒的 git 查詢」,但沒算進以下幾項,病態最壞的 13 到 15 分鐘因此偏低。
  - `_push_pick_base` 對每個分岔點各跑一次 `merge-base --is-ancestor`,多於一個時還各跑一次 `rev-list --count`。次數跟分岔點個數成正比,沒有上限。
  - 手動模式與推送前模式都要先做 `_lens_full_sha`(被推那一筆與遠端舊值各一次,各 20 秒)。
- 在 criss-cross 合併的版本庫裡,分岔點可以很多。

引句:「病態最壞約 15 分鐘一個 ref,ref 數乘上去。」

file: `scripts/lumos:78537` `_push_pick_base` 逐個分岔點叫 git,各自只帶 `_lens_git_dl` 預設的 20 秒

應改成「約 40 次加每個分岔點最多 2 次」,或明講這是典型值、不是上界。

## T4
severity: minor
blocking: 否。局部複製加逾時的邊角,單人使用下影響小。

- 範圍:限制⑱與範圍 3〈取檔〉第 5、6 步。
- 問題:局部複製時,`git cat-file --batch-check` 與 `--batch` 會自己衍生 `git fetch`。
  - `_nodehome_cat_sizes` 與 `_nodehome_cat_blobs` 用 `subprocess.run(timeout=…)`。
  - 逾時時只殺直接的 git 子程序,不殺程序群組。
  - 衍生出來的 fetch 可能繼續跑完,而且會寫進 `.git/objects`。
- spec 的「逾時後有沒有真的收掉」只講了 oasdiff 的程序群組,沒有講這一條。

file: `scripts/lumos:55374` `_nodehome_cat_sizes` 用 `_sp.run(..., timeout=timeout)`

應補進限制⑱:逾時後局部複製的背景 fetch 不會被收。

## T5
severity: minor
blocking: 否。這是設計取捨,spec 已列出路。

- 範圍:範圍 3〈取檔〉第 5 步。
- 問題:改動後超過 2 MiB 的文件一律判「沒比到」,而沒比到沒有指紋、不能放行。
  - 縮排的 .NET 產出 JSON 超過 2 MiB 並不罕見。
  - 一個專案只要把大文件列進 `specs`,每次動它都會被擋。
  - 唯一出路是整道略過或把 `gate` 設成 `warn`,而 `warn` 要上主線才算數。
  - 這個 2 MiB 沒有設定鍵可以調。
- ⚠ 這是設計取捨,交編排者判斷要不要開一個調高上限的設定鍵。

引句:「任一版超過 `_VAULT_SAFE_FILE_MAX`(2 MiB,既有的「防失控設計值」)→ 沒比到」

## T6
severity: minor
blocking: 否。文件精度問題,不影響判定。

- 範圍:範圍 4〈印法〉。
- 問題:spec 說「沒比到的文件全列(最多 50 支,設定上限)」,但要比的文件還有「別版的清單」,可以多到遠端舊值那一版加主線候選各 50 支,總數可超過 50。
  - 清單要列幾支與「最多 50」的說法不一致。
  - `_nodehome_cat_sizes` 與 oasdiff 逐支叫用的數量,也因此不只 50。這些都有預算與 20 秒上限擋住,所以只是精度問題。

引句:「沒比到的文件全列(最多 50 支,設定上限)」

## 實務隱患逐類

- **時間**
  - 叫工具之前,每次 git 查詢各帶上限且不吃共用預算;叫工具那段整次推送共用 `budget_sec`。
  - 預算用完之後的 ref 與文件判「沒比到」並擋,不會被當成乾淨(S43)。
  - 單支撞 20 秒時只記那一支,不記 `timed_out`。
  - 已知缺口只有 T3。
- **記憶體**
  - 文件總量上限 64 MiB,峰值約兩倍。
  - 輸出最多讀 64 MiB,實測峰值約 380 MB。
  - 工具記憶體上限 2 GB,每 0.2 秒輪詢一次。
  - 我用惡意輸入(別名炸彈、深層巢狀、指數展開)實測,oasdiff 都快速失敗,不會讓記憶體失控。
- **磁碟**:見 T2。
- **子程序**
  - oasdiff 逾時走 `_lint_wait`,SIGKILL 殺整個程序群組,之後 `proc.wait()`。
  - 例外與 Ctrl-C 一樣會殺。
  - 局部複製的 fetch 孤兒見 T4。
- **狀態檔**
  - 掛鉤的 `$_PP_TMP` 由 mktemp 建立,EXIT trap 刪除。
  - 與秘密掃描的 `secret-scan-state.json` 分開,不互踩。
  - 壞檔或寫不進去時 `_ss_state_load` 回 None,結果是多等,方向安全(限制㉑已寫)。
- **暫存資料夾**
  - 正常結束、例外、`KeyboardInterrupt` 由 finally 與 `_lint_wt_end` 收。
  - SIGTERM 與 SIGHUP 由 `_lint_wt_on_term` 收。
  - SIGKILL 與斷電留下,已記在限制㉑。
  - SIGTERM 空窗見 T2。
- **一次推送多個 ref**:沒碰文件的 ref 不吃預算,只付兩次 ls-tree 與啟動成本。spec 已寫明並量過。
- **重用函式與 spec 描述**
  - `_ss_spawn_wait` 的簽名、`_ss_tool_rc` 對四種沒結果的處理,與 spec 描述一致。
  - 工具絕對路徑能通過 `_lint_wt_resolve_tool` 的檢查。
  - `_lint_spawn` 的 `env_edit` 逐名拿掉、不認前綴,也與 spec 一致。
  - `_lint_wt_fsize_cap` 的寫檔上限與 spec 所述一致。

## 固定席節點

- **bound-tests-gate 的 INVARIANT**(`code-loop check` 對綁定測試逐支真跑):不影響。新閘跑在 pre-push 掛鉤,是另一條路,不碰 `code-loop check` 的 `blocked` 判定。該節點的文字改動(八道閘改九道等)屬文件。
- **secret-scan**:行為不影響,但新增耦合。contract-diff 會依賴 `_ss_spawn_wait`、`_ss_state_*` 的簽名,而秘密掃描的測試不守新閘。簽名一改,新閘會壞而不自知。spec 的 REVISIT 與「讀過本體」只是一次性確認,不是持續守衛。
- **room-guard、test-guard**:不影響。spec 只借用 `_lens_git` 的淺層問法,不改這兩道閘。
- **reversibility-governance-ledger**:不影響。只多登記兩個本機帳配對,並有 `t_gov_split_pairs_drift` 照字面守著。
- **pitfalls-lint-adapter**:不影響既有行為。`_lint_waivers_split` 的四份順序不變,第五份加在最後。我用 grep 核對過 `scripts/lumos` 與 `scripts/test_lumos.py` 裡的呼叫點,都在 spec 範圍 5 的清單內。
- **csharp規則包、每輪修補差異派工**:只補文件,不影響。

最高等級:major;blocking 共 1 條
