severity: minor

審查範圍:`r1-pkgA-lumos.patch` 全部 hunk,對照真程式碼 `/Users/enzo/harness/lumos-csharp-port/scripts/lumos`(HEAD a550acc)。
- 鎖檔 `…32d30323.json.warming` 不存在,沒有東西要處理。
- 我另外在臨時目錄做了實跑:
  - 真的 .NET 9 dotnet 建置。
  - 用假命令跑 `lint-new --diff`,測逾時、SIGTERM。
  - 造一份 136MB 的合成 SARIF 量記憶體。
- 實驗目錄已用指定的那一行字面指令刪掉。

## 資源與生命週期的整體結論

正常、逾時、第一個中斷訊號這三條路,都收得乾淨:
- 逾時(預算 40 秒、命令睡 413 秒):約 40.8 秒返回,rc3,`sleep` 程序已死,`git worktree list` 只剩主樹,`/tmp` 沒有 `lumos-lintproj-*`,`.lumos` 沒有殘留。
- 第一個 SIGTERM:程序群組被收掉,工作樹與暫存資料夾都不在,`.lumos/lintbase-*` 也清掉。
- 真的 `dotnet-sarif`,Console 專案和 Web SDK 加 `.cshtml` 專案:跑完 `ps` 都沒有留下 dotnet 或 Razor 常駐程序。`-nodeReuse:false` 與 `-p:UseSharedCompilation=false` 有效。
- 路徑含逗號、分號、百分號的檢查:程式碼讀過,沒有實跑。
- 第二個訊號(間隔超過兩秒)的強制結束:沒有自己實跑,只讀了測試 `t_cs_gate_project_interrupt_cleanup`(含 130 離開碼與建樹被打斷的情境)。這條路徑對應的測試會抓到錯,沒有讓測試照綠的改壞。

## r1 改動前那邊跑完之後,現在那邊拿剩下的時間跑,明知會逾時還是照跑

severity: minor
blocking: 否
引句:「max(1, int(budget_end - time.monotonic())))」
file: `/Users/enzo/harness/lumos-csharp-port/scripts/lumos:47691`(`_lint_project_run_one`;保底檢查在 `_lint_project_budget_ok`,約 47649)

- 問題:`_kill_run` 回傳的耗時被丟掉(`_elapsed`)。現在那一邊開跑前只比單條保底 `per_cmd_floor_sec`,沒有拿改動前的實際耗時當參考。
- 走法(實跑):
  - 設定 `budget_sec=20`、`per_cmd_floor_sec=5`,命令是 `sleep 12 && echo {LINT_SARIF_DIR}`。
  - 改動前跑 12 秒。現在那邊剩約 8 秒,大於等於 5,所以開跑,約 7 秒後逾時。
  - 結果:`整專案命令:現在那一版開跑後逾時`,狀態 env-unavailable,rc3。
- 預設值同理:`budget_sec=300`、`floor=30`,單邊建置約 200 秒時,現在那邊剩約 95 秒,仍會開跑並白等到逾時。
- 後果:每次推送白等幾分鐘,結果是自動放行並記帳,等於沒檢查。
- 為什麼歸在這條:檔案命令的保底檢查有同樣寫法,但整專案命令兩版各跑一次,這個缺口才明顯。`_lint_project_budget_ok` 的說明也寫「不用必然逾時的值去跑」。
- 建議:現在那邊剩餘時間小於改動前實際耗時時,直接記成 budget(擋,附調大 `budget_sec` 的指引)。這和「第一邊跑完後剩餘不足保底」的現有測試是同一類處理。
- 目前 `t_cs_gate_project_budget_and_failures` 沒有「剩餘大於保底、小於改動前耗時」這一格。

## r2 每份報告整份載入記憶體再過濾,解析時間不算進預算,也沒有大小上限

severity: minor
blocking: 否
引句:「claims = _lint_sarif_claims(json.load(fh), tree, skip_levels=_LINT_PROJECT_SKIP_LEVELS, split_suppressed=True)」
file: `/Users/enzo/harness/lumos-csharp-port/scripts/lumos:47709`(同函式;`_lint_project_keep` 在解析完才過濾)

- 輸入:一個專案產生 30 萬條 CS8618 這類警告的 SARIF(舊專案開 nullable 很常見)。
- 走法:`json.load` 載入整份,再轉成全部 claims 的清單,之後 `_lint_project_keep` 才丟掉沒掃的檔。
- 實測:
  - 136MB 的 SARIF 解析峰值約 1.0GB,耗時 9.7 秒。
  - 這個時間在 `_kill_run` 之外,不受 `budget_end` 管。
  - 每份報告各自解析,峰值是最大那一份,不是全部相加。
- 另外同一個命令的輸出會整份讀進記憶體再截尾:`dotnet build` 實測把每條警告印兩次,即輸出量約為警告數的兩倍。
- 失敗方式:`MemoryError` 屬於 `Exception`,會被 `except Exception` 接成「這份報告解析不了」(記環境類),可以自動放行。但在記憶體吃緊的機器上先被系統殺掉的風險仍在。
- 為什麼只算 minor:門檻要單一專案在十萬條警告以上,而且失敗方式是放行並留帳,不是壞資料。

## r3 第一個中斷訊號收得乾淨,但沒有人接 KeyboardInterrupt,使用者看到整段 Python traceback

severity: minor
blocking: 否
引句:「第一個 SIGTERM、SIGHUP、Ctrl-C 轉成 KeyboardInterrupt(不是 Exception,」
file: `/Users/enzo/harness/lumos-csharp-port/scripts/lumos:44823`(`cmd_lint_new` 呼叫 `_lint_new_verdict`,沒有 except KeyboardInterrupt)

- 走法(實跑):`lint-new --diff` 在整專案命令跑到一半收到 SIGTERM。
  - 先印「收到中斷:正在收掉…」。
  - 接著 stderr 吐 49 行 Python traceback,程序以 SIGINT 離開(`returncode -2`)。
  - 清理本身確實完成,離開碼也非零,所以「中斷不會變成放行」這個宣稱成立。
- 問題:推送前掛鉤路徑 `_codeloop_lint_new_step` 只接 `Exception`,同樣會把 traceback 帶進 `git push` 的輸出。
- 測試只驗 rc 非零,沒驗輸出乾淨。純體驗問題,所以是 minor。

## pitfalls manifest

四條 `open(` 都判誤報。四處(`_lint_project_read`、`_lint_project_covered`、`_lint_project_run_one`、`cmd_dotnet_sarif`)全是 `with open(...)`,離開區塊必關。

## 作者的兩項自報

- (a) 宣告檔有任何格式問題就整支不跑:
  - 程式碼讀過,一個一般專案 `.lumos/lint-project.json` 壞掉後,連只改 Python 的推送也每次記一筆 env 自動放行。
  - 這是「寬到全紀錄」不是「擋」,雜訊但不傷資料,不構成 finding。
- (b) 連帶編譯錯誤涵蓋所有沒掃的檔(含改到但不掃的測試檔):程式碼與設計一致,沒找到反例。
- 自報的 1 道等價改壞(`file=now` 換成 `file=rel`),我只做了靜態推演,沒有實際改壞去跑。推演結果:改名對照只收進 `pairs` 的檔,而 `scan` 又限於 `head_files`,正常輸入下兩者等價。找不到實際翻紅的輸入,支持「等價」判斷。

## 圖譜鏡頭

派工詞沒有附固定席節點。我自己跑了 `lumos impact --diff`、`lumos contracts Systems/guard-kill`、`lumos contracts Systems/lumos-cli-lifecycle`。

- `Systems/guard-kill` 的兩條 ★INVARIANT★:
  - 這份 diff 動到 `_isolated_worktree` 的例外路徑,guard kill 也走這支。
  - 新增的 `_isolated_worktree_git_quiet` 用 `capture_output=True`,不會污染 stdout。
  - rc 優先序與 `--json` 純度都不受影響。
- `Systems/lumos-cli-lifecycle` 的 re-inject 合約:diff 沒有碰,不影響。
- 其餘固定席節點(`pitfalls-code-loop` 等):沒逐篇細讀,只就上述兩份合約判「不影響」。
