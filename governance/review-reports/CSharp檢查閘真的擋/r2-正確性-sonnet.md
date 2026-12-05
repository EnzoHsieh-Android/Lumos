severity: major

我找到 1 個會讓判定出錯的輸入(major),另外 2 條措辭或接線精度(minor)。對照的程式是 `/Users/enzo/harness/lumos-csharp-port/scripts/lumos`。

## Finding 1:改到的檔把「沒改的檔」弄壞了,閘仍判乾淨
severity: major
blocking: 是(照字面實作,整專案編譯明明已經看到編譯錯誤與新告警,閘卻丟掉,「C# 告警真的進閘」的目標落空)

- spec 位置:範圍 2「讀報告」,與範圍 3 的涵蓋核對。
- 引句:「每份解析完立刻只留要掃的檔的告警、丟掉其餘再讀下一份」
- 失敗場景:
  1. 只改 `Lib/Foo.cs`,把某個 public 方法的簽章改掉。
  2. 沒改的 `Lib/Bar.cs` 呼叫它,因此多出 CS1501 編譯錯誤,或多出 CS0618、CS8602 這類告警。
  3. 要掃的檔只有 `Lib/Foo.cs`,所以 `Bar.cs` 的錯誤與告警在解析時被丟掉。
  4. `Foo.cs` 自己沒有新告警,結果判 clean,推送放行。
  5. 就算下游專案因此完全沒有報告,只要下游沒有被改到的檔,`uncovered` 也是空的,狀態仍是 clean。
- 為什麼會漏:「要掃的檔」來自 `head_files`,而它只由改動清單產生。
  - file: `scripts/lumos:46795`:`_lint_new_extract` 只逐檔取出 `pairs` 裡的檔。
  - file: `scripts/lumos:47225`:`_lint_new_tools` 的 `head_files` 就是這份取出結果。
- 問題:spec 只實測了「共用專案沒用到變數的告警」這種落在改動檔內的情況,沒處理「改動檔造成別檔壞掉」。整專案編譯本來就能看到這類跨檔連動,檔案命令做不到,這正是 C# 要走整專案路線的理由。
- 建議:至少把 `level: error` 的結果不受「要掃的檔」過濾,或讓兩邊的 error 數不同時一律記 `not-checked` 或擋下。

## Finding 2:`_lint_new_declared` 變寬後,回合結束檢查會對「只有整專案宣告」的專案回誤導文字
severity: minor
blocking: 否(不影響擋或不擋,rc 仍是 0,只影響訊息精度)

- spec 位置:範圍 1 最後一條,與範圍 2 的「回合結束檢查那條路不讀整專案宣告檔」。
- 引句:「`_lint_new_declared` 把整專案宣告檔也算進「有沒有宣告檢查工具」。」
- 佐證:file: `scripts/lumos:45501`:`_lint_new_wt_verdict` 也呼叫 `_lint_new_declared`。
  - 現況:只有整專案宣告檔時,`_lint_new_declared` 回 False,走 `no-config`,輸出會附 `_LINT_NEW_CLI_NO_CONFIG` 的說明。
  - 照 spec 改寬後:它回 True,往下 `lint_cfg` 是空的,走 `scripts/lumos:45523` 回 `no-files`,理由寫「這回合改的副檔名沒有對應的檢查工具宣告」。這句對一個明明有宣告 C# 的專案是錯的。
  - `no-files` 在 `_LINT_NEW_CLI_RC` 裡是 0,效果同樣是不檢查,所以只是文字誤導。

## Finding 3:已抑制告警的分流點沒指定,兩條呼叫路徑的行為可能不一致
severity: minor
blocking: 否(實作者只要在 `_lint_new_diff_claims` 內分流就一致,但 spec 沒講)

- spec 位置:範圍 4。
- 引句:「已抑制的不進新增告警的比對」
- 佐證:
  - file: `scripts/lumos:45566` 與 `scripts/lumos:47291`:兩處呼叫 `_lint_new_diff_claims`,回傳都是二元組 `(new, weak)`。
  - file: `scripts/test_lumos.py:74784`:既有測試也依賴這個二元組形狀。
  - 回合結束檢查(`_lint_new_wt_verdict`)與推送前閘共用 `_lint_new_run_one`,所以兩邊都會拿到 `keep_suppressed=True` 的結果。
- 問題:spec 沒寫回傳形狀怎麼變,也沒寫分流放在哪裡。
  - 若分流只寫在 `_lint_new_tools`,回合結束檢查會把已抑制的告警算成新增,與「已抑制不算告警」矛盾。
  - 若改了回傳形狀,既有測試要一起改。

## 逐節與風險類
- 白話、為什麼、實測、用詞、不做、依據來源、驗收條款、回退:已讀,無 finding。
- 我實際查證存在的函式與常數:`_lint_deps_load`、`_lintcheck_validate`、`_lint_csv_quoted_alone`、`_LINT_WT_DELIBERATE`、`cmd_dart_sarif`、`_kill_esc`、`_lint_new_cli_unchecked`、`_cl_say_lint_ok`、`_unseen_lint_seen`、`_lint_gate_covers`、`_LINT_SARIF_MAX_BYTES`。
- spec 自己標為新增的函式(`_lint_project_load`、`_lint_sarif_claims`、`_lintproject_validate`、`_lint_shape_advisories`),現在程式裡確實不存在。
- `StableStringHash`:官方文件寫 MSBuild 16.9.0 起可用,「SDK 太舊會評估失敗」這條我查完不成立,不列。
- `threading` 型樣(範圍 8):`scripts/lumos:43957` 的型樣帶 `re.I`。前面不是點也不是識別字元的寫法能擋掉 `System.Threading.Tasks`,Python 的 `threading.Thread` 照中,已讀,無 finding。
- 守衛面:多擋方面,`Foo.Tests/` 不會被 `_PITFALL_DIFF_TEST_PAT`(`scripts/lumos:44013`)排除,與 spec「不做」所述一致,不是新問題。漏擋方面是 Finding 1。
- 併發、效能、資源釋放、回滾路徑:已讀,無 finding。
  - 併發:暫存資料夾與工作樹各自獨立。
  - 效能與資源釋放:工作樹以 `_isolated_worktree`(`scripts/lumos:29003`)包住、收尾走 finally 與整組強殺。
  - 回滾:spec 的回退節與各項設計一致。

最嚴重 severity 是 major,blocking 共 1 條(Finding 1)。

我沒有建立任何臨時目錄,所以沒有需要刪的東西。
