severity: minor

資源與時間這一席讀完整份 spec,並把規則包補丁套到臨時複本上實跑。結論是三條都是 minor,沒有 blocker 或 major。命中的風險類是「效能」與「守衛面:逾時或輸出過大時,沒檢查的被當成檢查過」。

實測環境是 ast-grep 0.51.2 和 dotnet 9,15 條規則(1 條接閘、14 條停放)。

- **掃描成本跟規則數幾乎無關。** 3000 個檔(每檔 20 個端點)用停放級設定掃,耗時 1.65 秒。1 MB、30000 個端點的單檔掃 14 條規則 1.28 秒,接閘級那 1 條只要 0.44 秒。
- **共用自檢成本小。** 帶完整參數跑,15 條規則共 0.38 秒,通過。
- **正規式沒有病態輸入。** 規則裡的正規式都是 ast-grep 內建的線性引擎,3000 層巢狀括號的檔也只花 0.95 秒。
- **該不該被掃到:已讀,無 finding。** 接閘設定只載 `rules/`,補丁後那裡只有 1 條規則,載入的停放級規則不會被掃到。spec 已自述「消費專案宣告停放設定就會被掃到」這一風險,我核對屬實。
- **清單型輸出沒有上限,但已有別層擋著。** 每個命中會輸出一筆,約 900 位元組。1 MB 檔的 30000 筆是 27.7 MB 的 SARIF(工具輸出的報告格式)。這在 minor 3 處理。

"""
severity: minor
blocking: 否。不改,實作者不會做出壞系統,只是使用者讀不到「建置慢到逾時就整道沒檢查」這件事。
範圍 1「分析器配方與接的時候要知道的事」沒寫整專案命令的耗時,也沒寫逾時的判法。
- 新增告警閘的整專案命令在改動前、現在兩版各取出一棵乾淨工作樹,各建置一次。
- 實測 2000 支 `.cs`、約 6 萬行、`AnalysisModeSecurity=All`、冷建置:牆鐘 18.5 秒、CPU 103 秒(10 核機器)。換成 2 核機器,每邊約 55 秒、兩邊約 110 秒以上,再加還原套件的時間。這個規模是我造的合成專案,不是真實專案。
- 預設總預算 `budget_sec` 是 300 秒,單條保底 `per_cmd_floor_sec` 是 30 秒。
- 建置自己逾時算「環境類」,自動放行並記帳,不擋。預算在開跑前就不足才算 budget,會擋。
- 所以大專案建置跑超時,分析器防線整道靜默關掉。spec 只寫了離線還原失敗,沒寫逾時,也沒提醒要調 `lint_new.budget_sec`。
- 引句:「離線還原失敗時整專案命令的行為照既有設計」
- file: `scripts/lumos:48755`(`_lint_project_run_one` 的 `timed_out` 分支記 env)
- file: `scripts/lumos:48701`(`_lint_project_fail` 的 docstring:「env=自動放行、budget=擋」)
- file: `scripts/lumos:47658`(`_LINT_NEW_DEFAULTS` 的 `budget_sec` 300、`per_cmd_floor_sec` 30)
"""

"""
severity: minor
blocking: 否。不改,現在 14 條全停放,不會有人遇到;但升級條件缺一道,到升級時才會暴露。
附錄 G 的升級四道條件和範圍 2 的升級線,都只看命中數與誤報率,沒有任何一道量大檔耗時。
- 規則 SGC-17(`cs-auth-useauthorization-without-prior-useauthentication`)用 `not: follows: stopBy: end`。每個命中要往前掃遍同層所有前面的語句。
- 實測單檔裡的 `UseAuthorization();` 語句數 n:n=1000 約 0.09 秒,n=2000 約 0.32 秒,n=4000 約 1.25 秒,呈 n 的平方成長。
- n=30000(一個 6 萬行檔、隔行一句)時,ast-grep 逾 100 秒仍未結束,我用 20 秒逾時的另一次實跑也超時。同檔把這條規則拿掉後,其餘 14 條合計 1.28 秒。
- 真實專案幾乎不會有幾千句 `UseAuthorization()`。但這條規則晉升接閘級後,會進回合結束鉤子,鉤子的內層預算約 19 秒,超時記 timeout 並自動放行。
- 建議在升級條件補一道:「用 3 萬行檔實測,單條規則掃描不超過數秒」。
- 引句:「樣本外判到 10 處以上、誤報一成以下才升」
- file: `configs/ast-grep/csharp/rules-unwired/cs-auth-useauthorization-without-prior-useauthentication.yml`(補丁後的複本)
- file: `scripts/lumos:45991`(`_LINT_NEW_WORKTREE_FLOOR_SEC` 的註解寫鉤子預算約 19 秒)
"""

"""
severity: minor
blocking: 否。不改,不會做出壞系統;只是「宣告了停放級,輸出爆量時整條命令被放行」這個後果,沒寫進「停放級也可能被接上閘」那一條。
〈實務隱患〉只寫「宣告停放設定後被擋 3 條」,沒寫輸出過大的另一個結局。
- 工作樹模式讀工具輸出的 SARIF 有 64MB 上限,超過就當「這條命令跑不出可解析結果」。同一條命令裡的所有規則,包括接閘級的 `cs-empty-catch`,都會被一起放行。
- 實測:一支 4.95 MB、4 萬行、每行 3 個命中的單檔(未超過 5000000 位元組與 6 萬行的大檔上限),停放級設定輸出 107 MB 的 SARIF,ast-grep 常駐記憶體 1.9 GB,用時 2.55 秒。
- SGC-11(`cs-auth-minimal-endpoint-without-authorization`)是清單型,一個端點就一筆。1 MB、3 萬個端點的檔輸出 27.7 MB、記憶體 0.44 GB,離 64MB 還有一倍多。
- 要撞上上限需要的密度不像真實碼。這條的價值是補上「宣告停放級的專案若碰到大檔,結果是整條放行而不是擋」,讓上一條隱患的後果寫完整。
- 引句:「停放級也可能被接上閘」
- file: `scripts/lumos:47680`(`_LINT_SARIF_MAX_BYTES` 64MB)
- file: `scripts/lumos:47620`(超過上限當這條跑不出結果)
"""

計劃牽連節點的判讀:
- **`Systems/bound-tests-gate`**:不影響。本計劃不碰 `anchor-baseline.json`,也不改綁定測試的執行邏輯。
- **`Systems/guard-kill`**:不影響。本計劃不碰 guard kill 的結束碼與 JSON 輸出。
- **`Systems/slim-install-安裝器`、`Systems/slim-uninstall-一行卸載`**:不影響。本計劃不碰 CLAUDE.md 注入與卸載。
- **`Systems/design-loop`**:不影響。本計劃是 `.md` 計劃,與處置閘第五步要求的形狀相符。

最嚴重 severity 是 minor,blocking 共 0 條。

臨時目錄 `/tmp/lumos-seat-work/CSharp資安靜態檢查/資源-sonnet` 已照字面指令刪除。

附註:派工詞給的檔名寫成簡體「资源」,實際檔名是「資源」,我依實際檔名讀到。
