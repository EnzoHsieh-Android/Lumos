severity: major

這一席的視角是三個月後接手的人。spec 逐節讀完,程式現況對照 `/Users/enzo/harness/lumos-csharp-port/scripts/lumos`(下稱主程式)。共 7 條 finding。

## 逐節結果
- 白話、為什麼、實測、用詞:已讀,無 finding。
- 範圍 1 到 10:各條 finding 見下。
- 不做、回退、依據來源、驗收條款、預期值表:已讀,只有下面列出的缺口。

## Finding 1
severity: major
blocking: 是。照字面實作,SIGTERM 會讓推送前閘靜默放行,實作者會做出壞系統。
- spec 段落:範圍 2「收尾」。
- 問題:spec 說「把 SIGTERM、SIGHUP 換成『丟出例外走同一條 finally』的處理器」,但沒規定例外的型別。
  - 實作者自然會丟一般的 `Exception` 子類。
  - 推送前閘包住判定的 `_codeloop_lint_new_step` 有 `except Exception`。那裡會記一筆 fail-open 帳並把 `lv` 設成 None,等於放行。
  - 結果是閘被 SIGTERM 中斷後,推送前其他道照常跑完,整體判定為放行。
- 驗收缺口:S5 只描述「子程序跑新增告警閘」,對應 `cmd_lint_new`。那條路沒有外層 `except Exception`,抓不到上面這個錯。
- 引句:「收程序的保證是整組強殺,不靠命令自己關常駐程序。」
- 佐證:
  - file: `scripts/lumos:86871`。`_codeloop_lint_new_step` 內的 `try: _lint_new_verdict(...) except Exception as e: _gate_failopen(...)`。
  - file: `scripts/lumos:47351`。現有的 `_lint_run_and_parse` 只在工作樹模式為 `BaseException` 補收程序。
- 建議:spec 要寫明丟 `BaseException` 子類(如 `SystemExit(143)`)。S5 要加一個走 `code-loop check` 路徑的案例。

## Finding 2
severity: major
blocking: 是。字面實作會讓慢建置專案推送時間歇性被擋,而且擋下訊息沒有出口。
- spec 段落:範圍 2「時間」、S4、實務隱患「效能」。
- 問題:預算不足保底秒數記 `budget`(擋),逾時記 `env`(自動放行),兩者在預算邊界上方向相反。
  - 預設總預算 300 秒、保底 30 秒。
  - 改動前那邊建 275 秒時,現在那邊開跑前只剩 25 秒,記 `budget`,硬擋。
  - 建超過約 300 秒則變成 `env`,自動放行。
  - 建 150 秒則剩 150 秒,仍可跑完。
  - 所以只有約 270 到 300 秒這一段會硬擋,建置時間有抖動就會時過時擋。
- 擋下訊息缺出口:
  - `_cl_say_lint_next` 只替新增告警和大檔印放行指令,`budget` 沒有指紋可放行。
  - `budget` 的 `detail` 沒提 `lint_new.budget_sec`。spec 只要求 `env` 逾時那條寫這個指引。
  - 使用者能看到的只有「時間預算剩 25 秒,不足單條保底 30 秒」。
- 引句:「第二邊開跑前剩餘時間不足保底秒數則擋(`budget`)。」
- 佐證:
  - file: `scripts/lumos:47306`。`left < cfg["per_cmd_floor_sec"]` 記 `budget`。
  - file: `scripts/lumos:46410`。預設值 `budget_sec` 300、`per_cmd_floor_sec` 30。
  - file: `scripts/lumos:87846`。`_cl_say_lint_next` 沒有 `budget` 的分支。
- 建議:二選一。
  - 整專案命令的 `budget` 改記 `env`。
  - 或 `budget` 的 `detail` 與擋下訊息也帶 `lint_new.budget_sec` 指引。

## Finding 3
severity: major
blocking: 是。照字面實作,spec 白話欄的目標在常見寫法下仍然達不到。
- spec 段落:範圍 8、S9。
- 問題:`_PITFALL_DIFF_PATTERNS` 該行是 `\bthreading\.|\bLock\s*\(|global\s+\w+`,而且帶 `re.I`。spec 只改第一個分支。
  - 我實測改成 `(?<![.\w])threading\.` 後,`global using System.Threading.Tasks;` 仍然命中,因為被 `global\s+\w+` 吃掉。
  - .NET 6 以後 `GlobalUsings.cs` 很常見。
  - 命中一條風險型樣會讓 `_pitfall_tier` 直接回 `high`,於是這次推送要求代碼審留痕。
  - 這正是白話欄想消除的症狀,S9 的案例只測 `using System.Threading.Tasks;`,測不到。
- 引句:「`System.Threading.Tasks` 不再被當成 Python 的 threading。」
- 佐證:
  - file: `scripts/lumos:43957`。完整樣式與 `re.I`。
  - file: `scripts/lumos:68964`。`if claims: return "high"`。
  - 實測:改後的樣式對 `using System.Threading.Tasks;` 為 False,對 `global using System.Threading.Tasks;` 為 True。
- 建議:S9 加 `global using` 案例,並限制 `global\s+\w+` 只在非 C# 檔生效,或排除 `global using`。

## Finding 4
severity: major
blocking: 是。字面實作可能破壞既有測試,也容易漏掉某個輸出路徑。
- spec 段落:範圍 3「輸出」、範圍 4、範圍 7 第二條。
- 問題:spec 說 `--json` 多 `uncovered` 與 `suppressed_new` 兩欄,但沒指出 JSON 是由哪個函式組的。
  - `cmd_lint_new` 的 diff 模式,`--json` 走的是 `_lint_new_wt_json(lv, rc)`,輸出是寫死的白名單欄位。只加 `_lint_new_out` 的鍵不會出現在 JSON。
  - 這個函式與 `--worktree`、收工鉤子共用。
  - 測試 `t_stop_lint_hook` 的前置檢查要求「假 lumos 回的 JSON 鍵」與真輸出鍵集合完全相等。直接加鍵會讓它變紅,spec 沒有要求同步改假輸出。
- 文字輸出同樣只列了「要印」,沒指出要改的三處:
  - 擋下與 warn 走 `_lint_new_cli_items`。
  - rc3 走 `_lint_new_cli_unchecked`,該函式現在不印 `uncovered`。
  - 單獨由 `uncovered` 造成的 not-checked 只會印 `reason` 一句,看不到檔名清單。
- 引句:「`--json` 多 `uncovered` 與 `suppressed_new` 兩欄」
- 佐證:
  - file: `scripts/lumos:45587`。`_lint_new_wt_json` 的欄位白名單。
  - file: `scripts/lumos:44773`。`cmd_lint_new` 結尾 `print(json.dumps(_lint_new_wt_json(lv, rc)...))`。
  - file: `scripts/test_lumos.py:140282`。鍵相等前置檢查。
  - file: `scripts/test_lumos.py:140121`。`_slh_lint_json` 假輸出。
  - file: `scripts/lumos:44853`。`_lint_new_cli_unchecked`。
- 建議:spec 要點名 `_lint_new_wt_json`、`_lint_new_cli_items`、`_lint_new_cli_unchecked`、`_lint_new_block_bits`、`_cl_say_lint_block` 的改法,並把假輸出的同步列入實作步驟。

## Finding 5
severity: minor
blocking: 否。文件同步清單漏列,但實作者跑守衛測試會發現。
- spec 段落:範圍 6、範圍 10。
- 問題:新增頂層指令 `lumos dotnet-sarif`,但文件同步清單沒列指令手冊。
  - `t_command_index_complete` 要求 `skills/lumos-project-notes/commands/*.md` 提到每個頂層子指令。
  - 同類橋接指令(`dart-sarif` 等)記在 `skills/lumos-project-notes/commands/07-安裝維運.md:11` 那一列。
  - `skills/lumos-project-notes/reference.md:119` 有頂層指令總數與清單。
  - 圖譜 `Systems/pitfalls-code-loop` 已記過同類坑:新頂層指令漏列索引,功能分支只跑文件子集看不到,PR 的 CI 全套才紅。
- 另漏列:
  - 主程式的 `HELP_WHEN["dotnet-sarif"]`。
  - `lint-check` 與 `lint-new` 的 help 字串。`lint-new --json` 的 help 還寫著「status、全部新增告警、批次雜湊」,新增兩欄後會過期。
  - `lumos-code-loop/SKILL.md:30`。它寫「rc3 是沒檢查到——先裝好工具」,而 `uncovered` 也是 rc3,但原因不是工具沒裝。
  - `docs/指令參考.md` 與 `lumos-code-loop/reference.md:602` 的新增告警段。
- 引句:「指令速查的 `lint-check` 那列、代碼審與推送手冊提到新增告警閘的那段補整專案宣告檔、`uncovered`、`suppressed_new`。」
- 佐證:
  - file: `scripts/test_lumos.py`。`t_command_index_complete` 的「每個頂層子指令」檢查。
  - file: `scripts/lumos:88618`。`HELP_WHEN` 的 `dart-sarif` 先例。
  - file: `scripts/lumos:89743`。`lint-new` 的 description 與退出碼說明。
- 建議:S11 的 grep 清單與文件同步清單補上上述幾處。

## Finding 6
severity: minor
blocking: 否。不影響閘的判定,但 REVISIT 條件無法兌現。
- spec 段落:RETIRE-IF、三條 REVISIT、回退。
- 問題:RETIRE-IF 與 REVISIT 要靠治理帳量測,但有些事件本來就不會進帳。
  - RETIRE-IF 要求同期 `lumos lint-new` 手跑也是環境不可用,但 `lint-new` 檢查本身不寫帳。
  - 第二條 REVISIT 要看 `suppressed_new` 提醒出現幾次,第三條要看沒檢查到的漏查。這兩者都只是 stdout 行,spec 沒有新增任何 `events`。
  - `not-checked` 狀態在 `_codeloop_lint_new_step` 既不 autopass 也不 blocked,不會寫帳。
  - spec 的回退節又寫「治理帳的格式這一層沒改」。
- 引句:「REVISIT:2027-01-15 看 `suppressed_new` 的提醒實際出現幾次、有沒有被拿來繞過新告警;有就升成擋下加放行,或交給總路線第 3 層的作弊比對。」
- 佐證:
  - file: `scripts/lumos:86878`。治理帳只寫 `lv["events"]` 與 autopass。
  - file: `scripts/lumos:47121`。計數的 `_LINT_NEW_COUNTED_KINDS` 不含這些種類。
- 建議:加 `events`(如 `suppressed-new`、`uncovered` 兩種,各計次),或把這兩條 REVISIT 的量測方式改成 git log grep 並寫明。

## Finding 7
severity: minor
blocking: 否。
- spec 段落:範圍 1 最後兩條與範圍 2 的第一條,對照範圍 2 開頭。
- 問題:
  - (a) 範圍 2 開頭說「回合結束檢查那條路不讀整專案宣告檔」,但範圍 1 要改 `_lint_new_declared`,而 `_lint_new_wt_verdict` 也呼叫它。
    - 只有整專案宣告檔的專案,收工鉤子的狀態會從 `no-config` 變成 `no-files`,理由字句也變。
    - spec 沒有說明這個差異。
  - (b) `_lint_project_load` 的錯誤有三種:JSON 壞掉、形狀不對、`_lint_load_and_validate` 的併讀。
    - `lint-check` 遇到壞掉的整專案宣告檔,退出碼與訊息 spec 都沒定。
    - 圖譜 `Systems/lint-declaration-health` 的 FLOW 行寫的是非 JSON 回 rc2,spec 沒說這條新檔案是否適用。
    - 閘裡「讀不了就環境不可用」會讓 `lint.json` 裡其他語言的檢查也一併自動放行。依賴宣告既有同樣行為,但這裡新增了一個可觸發的路徑。
- 引句:「整專案宣告檔讀不了 → 照依賴宣告讀不了的既有處理(環境不可用)。」
- 佐證:
  - file: `scripts/lumos:45501`。`_lint_new_wt_verdict` 呼叫 `_lint_new_declared`。
  - file: `scripts/lumos:44636`。`_lint_load_and_validate` 目前只讀 `lint.json`。
  - file: `scripts/lumos:47253`。`dep_err` 一出現就整道閘自動放行。
- 建議:spec 明寫(a)的新狀態,並規定(b)在 `lint-check` 的退出碼與 `--json` 形狀。

## 牽連節點逐條判
- `Systems/linter精選目錄`:不影響。範圍 10 只改它的 C# 那一列與「沒東西可編」段,不碰別處的合約。
- `Systems/pitfalls-lint-adapter`:不影響。
  - 它的合約「一條都沒跑時判沒有被檢查、不改擋不擋」,與 `uncovered` 的 not-checked 一致。
  - 新增的整專案命令不碰 `{LINT_FILES}` 與 `{LINT_SARIF_OUT}` 的既有替換路徑。
  - 範圍 4 讓共用入口預設丟掉已抑制結果,是行為變動。Roslyn 以外的 SARIF 基本沒有 `suppressions`,風險低。
- `Systems/pitfalls-code-loop`:有風險,見 Finding 1、4、5。
  - 它記錄的 `lint-new` 狀態分類(擋 rc1、刻意不查 rc0、沒檢查到 rc3、不寫帳)不被破壞。
  - 但它同一份筆記記過「新頂層指令漏列索引」的坑,spec 的文件清單沒避開。
- `Systems/lint-declaration-health`:不影響合約,但有未定的邊界,見 Finding 7(b)。
  - 它的決策「提醒不進問題清單、不改退出碼」與範圍 7 的 N2 一致。
  - 範圍 1 新增的 `{LINT_SARIF_DIR}` 格式問題有明確出口,沒有牴觸它「不選:記成沒出口的紅」。

## 實務隱患,命中的風險類
- 併發:兩個會談同時推,各自建樹,互不相干。無新隱患。
- 資源釋放:見 Finding 1。收尾與例外路徑會把程序群組收掉,但被 SIGTERM 中斷後閘放行這一點不安全。
- 守衛面(新舊版工具混用、舊宣告、舊帳):
  - 沒有整專案宣告檔的專案,只有三處行為會變:已抑制不算、`threading` 型樣、四處文字。spec 這段屬實。
  - 但 `threading` 型樣的修法不完整,見 Finding 3。
  - 舊版工具忽略整專案宣告檔,spec 已說明。
- 回滾:spec 的回退節描述一致。沒有新增帳格式或放行檔格式,舊帳新舊互讀無礙。

最嚴重 severity 為 major,blocking 共 4 條(Finding 1、2、3、4)。
