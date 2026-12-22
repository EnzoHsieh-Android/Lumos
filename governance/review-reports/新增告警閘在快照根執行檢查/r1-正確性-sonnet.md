severity: major

### F1 範圍 5 只修命令列入口,代碼審通過前那一道(`code-loop check/pass --repo`)走同一支判定,照樣被誤擋
severity: major
blocking: 是,計劃字面實作後,另一個會擋推送的入口(代碼審判定)仍會把沒有新增告警的提交誤擋,而且訊息帶快照資料夾前綴
引句:「只改這個入口,不改其他指令共用的找專案根函式。」
問題:誤擋的成因在共用的判定函式 `_lint_new_verdict`,不在 `cmd_lint_new`。`cmd_code_loop` 在 `scripts/lumos:105573` 起也是 `repo_root = Path(repo)`,沒換成真實路徑。它的 `_codeloop_lint_new_step`(`scripts/lumos:104781`)直接把這個字面路徑交給同一支判定。證據包的 `_evidence_lint_source`(`scripts/lumos:89946`)也一樣。計劃把修法綁在 `cmd_lint_new` 範圍分支,所以這幾個入口都不會被修到。
驗證:我在自己的暫存資料夾建了一個專案和一個指向它的捷徑。假工具照 SwiftLint 的寫法回報位置(收到的路徑不以工作目錄開頭時,只拿掉開頭斜線),宣告用舊的 `{LINT_FILES}`,提交沒有新增告警。
- 直接呼叫判定:`_lint_new_verdict(Path(real), range)` 回 `clean []`,`_lint_new_verdict(Path(link), range)` 回 `blocked ['private/tmp/.../link/.lumos/lintbase-bfdu2d3a/head/app.py']`。
- 命令列:`lumos code-loop check --diff <base>..HEAD --repo <link> --json` 回 `blocked True`、`reason_kind lint_new`、「1 條新增告警」。同一條命令給真實路徑是 `blocked False`。
- 預期值表 S7 和測試 `t_lint_new_repo_symlink_same_verdict` 只涵蓋 `lint-new --repo`。照計劃字面實作後這個測試會綠,但代碼審入口仍是壞的。
- 實際推送時 pre-push 沒帶 `--repo`,用的是 cwd 的真實路徑。所以誤擋出現在手動帶 `--repo` 的代碼審、證據包等入口,不是每次推送都會碰到。
建議:把換成真實路徑這一步放進 `_lint_new_verdict` 的範圍分支。也就是 `if worktree: return ...` 之後、建快照之前,對 `repo_root` 做 realpath。工作樹分支在更早的一行就返回了,計劃擔心的「回合結束下游拿專案根原寫法比前綴」不會被連累。測試補一條 `code-loop check --repo <捷徑>` 的對照。

### F2 清單外設定檔的緩解辦法(冒煙加比對)驗不到它要防的失敗,而且「讀不到、用預設規則」這句對往上找設定的工具不準
severity: major
blocking: 是,計劃把清單外專案的靜默漏擋或多擋只交給文件和冒煙,但冒煙跑的目錄不是快照根,字面照做偵測不到;靜默失敗正是這份計劃要消除的那一類
引句:「工具讀清單外的設定檔(例如 flake8、pylint、golangci-lint、rubocop 自己的設定檔)時,舊佔位符在專案根執行讀得到、新佔位符在快照的根讀不到」
問題:
1. 計劃叫使用者「換用新佔位符之後跑一次冒煙」確認設定有讀到。但〈範圍〉3 / S5 規定冒煙在專案根、用相對專案根的路徑換 `{LINT_FILES_REL}`(`_lintcheck_smoke_cmd`,`scripts/lumos:51068` 起)。冒煙讀得到專案根的所有設定檔,完全看不出快照根缺什麼。使用者照文件做,結果永遠是「正常」,而告警可能變多或變少。
2. 〈實務隱患〉說清單外的設定檔「讀不到、用預設規則」。快照放在 `<專案>/.lumos/lintbase-x/head`,專案根在它的祖先目錄。flake8 只讀 cwd,確實讀不到。rubocop、golangci-lint 這類往上找設定的工具(依它們的文件推論,我沒有裝這些工具,沒有實跑)會在祖先找到專案根的設定檔。那時排除樣式又相對專案根解析,而被檢查的檔在 `.lumos/lintbase-x/head/` 底下,就回到計劃要消除的舊問題(該排除的沒排除、`.lumos` 被排除)。同一份計劃對這類工具會產生兩種不同的靜默行為,文件只寫了一種。
3. 「清單外的專案不能用、靠文件說明」站不站得住:作為範圍切割可以接受。但現在沒有任何機制擋或提醒清單外的專案用新佔位符。`_LINT_CONFIG_GLOBS`(`scripts/lumos:54939`)只有一行 tuple,加幾個常見檔名(`.flake8`、`tox.ini`、`.pylintrc`、`.rubocop.yml`、`.golangci.*`)成本很低,但〈不做〉第 2 條把「帶哪些設定檔」排除在外。
驗證:讀 `_lint_copy_configs` / `_lint_support_dirs` / `_LINT_CONFIG_GLOBS`、`_lintcheck_smoke_cmd`,確認快照只複製清單內的檔名、冒煙在專案根跑。
建議:二選一。
- 把設定檔清單做成可由專案宣告補充(或把常見清單外檔名補進清單),並在〈不做〉裡解除對應的限制。
- 在執行 `{LINT_FILES_REL}` 命令前,偵測專案根有已知設定檔名但快照沒複製到,就記一筆「沒檢查到」提醒(env 類,不是乾淨)。
文件上的措辭也要把「往上找設定的工具會找到祖先那份」寫進去。冒煙要改成在快照根跑,否則不能寫成緩解。

### F3 用 `{LINT_FILES_REL}` 時檔名以 `-` 開頭會被工具當成旗標,報告位置的 `./` 前綴不會被正規化
severity: minor
blocking: 否,只影響少見的檔名,而且失敗方式是工具報錯或位置鍵不一致,不是安靜放行
引句:「報告裡的檔案位置不論工具寫成相對路徑或絕對路徑,都還原成專案相對路徑」
問題:
1. 舊的兩種佔位符交給工具的路徑一定是絕對路徑或帶 `.lumos/lintbase-…` 前綴,不可能以 `-` 開頭。相對路徑佔位符拿掉了這層保護。`shlex.quote("-x.py")` 不加引號,工具會把它當選項,同時也是檔名注入旗標的入口(單人自用的威脅模型下只是小問題)。
2. `_lint_rel_to_root` 的相對路徑分支(`scripts/lumos:54287` 起)原樣回傳。工具若寫成 `./src/a.py`,檔名鍵就不是 `src/a.py`。兩邊快照同樣寫法時差集還是對得上,但跟放行指紋、改名對照用的鍵會不一致。「都還原成專案相對路徑」這句對 `./` 開頭不成立。
建議:`-` 開頭的相對路徑換成時加 `./` 並在還原時 `normpath`;或在 S1 補一條這個邊界,並讓 `_lint_rel_to_root` 對相對路徑也 `normpath`。

### F4 一條命令混用 `{LINT_FILES_REL}` 與另一種佔位符時,只有 lint.json 的靜態檢查擋得到,執行階段沒有守
severity: minor
blocking: 否,宣告多半先過 `lint-check`,真混用的機率低
引句:「同一條命令同時寫 {LINT_FILES_REL} 與另外兩種檔案佔位符的任一種,記成格式問題(一條命令只能有一個執行目錄),這是新增的一條檢查。」
問題:`_lintcheck_validate` 只驗 `.lumos/lint.json`。`.lumos/lint-deps.json` 走 `_lint_deps_load`(`scripts/lumos:54655`),沒有任何佔位符驗證;規則索引的 `cmd` 也只用 `_lint_gate_covers` 判有沒有。混用的命令到了 `_lint_new_run_one`,逗號串仍相對專案根(`.lumos/lintbase-…/head/x`)、cwd 卻是快照根,檔會指到不存在的路徑。`_lint_run_and_parse` 的註解已說明「找不到檔」會被當成真發現,所以會誤擋。計劃自己的〈依據來源〉也實測過這個現象。
建議:在 `_lint_new_run_one` 或 `_lint_gate_covers` 一處補執行階段的防呆(混用就當成沒跑、記 env 類),不要只靠靜態檢查;測試補一條 lint-deps 混用的案例。

### F5 〈回退〉只處理還原這個提交,沒處理「同一份宣告被不同版本的 lumos 讀到」
severity: minor
blocking: 否,計劃已知道舊版會當成沒有佔位符,只是只寫了還原情境
引句:「還原後工具不認得 {LINT_FILES_REL}:宣告裡用了它的命令會被當成「沒有檔案佔位符」。」
問題:lumos 每台機器各裝一次,宣告檔在版控裡共用。同事或另一台機器若還是舊版,同一份宣告會被當成「沒有檔案佔位符」:只記錄、不擋。舊版的靜態檢查不報,只有冒煙會失敗,所以那台機器等於沒在檢查。我用 `_lint_new_run_cmds`(`scripts/lumos:55871`)確認:不認得的命令走 `report_only`。
建議:文件寫一個最低版本的提示;或讓宣告檔能帶最低版本,舊版讀到就報提醒。

### 資料狀態五問
- 新舊版本互讀:舊版讀新宣告會靜默只記錄(F5);新版讀舊宣告不變(S4 守)。
- 寫到一半:快照靠 `finally` 刪;新佔位符沒改這一段,沒有新增的半寫入狀態。
- 衍生資料:放行指紋用的檔名鍵是專案相對路徑,新舊佔位符一致;F3 的 `./` 可能讓鍵不一致。
- 時間:預算、單條保底、`timeout` 都沿用,不變。
- 不可逆:沒有。

### 兩個範圍決定
- ① 回合結束不接新佔位符:站得住。我讀了 `_lint_wt_allow`,`{`、`}` 在 `_LINT_WT_BAD_CHARS` 裡,而 `_LINT_WT_PLACEHOLDERS` 只有兩個字面。這個模式只自動跑工具鏈內建的 ast-grep 規則包,不會讀專案自己的 `{LINT_FILES_REL}` 命令,沒有行為退步。
- ② 快照只帶固定清單:作為切割可以接受,但現在沒有機械提醒(見 F2)。

### 驗過成立
- `_lint_rel_to_root` 的絕對路徑分支在字面路徑算不進根時,兩邊換真實路徑再算一次(`scripts/lumos:54287`)。工具寫真實絕對路徑、快照根是字面路徑時能還原成專案相對路徑。
- 改動前沒有的新增檔:`_lint_new_extract` 對 `base_path=None` 跳過,改動前那版快照沒有該檔,`targets` 空時不開程序,跟舊行為一致。
- 改名的檔:改動前那版解到「現在路徑」,所以相對路徑兩邊相同。
- 刪掉的檔不進掃描,沒影響。
- 時間預算(`timeout=max(1, 剩餘)`)、參數太長(E2BIG 記 `too-long`)、工具跑不出報告(`ok=False` 記 `env`)這三條失敗路徑都在 `_lint_run_and_parse` / `_lint_spawn`,與佔位符種類無關,新佔位符下成立。
- 冒煙、規則索引、風險分級都用相對專案根的檔(`git ls-files`、`.lumos/rules/samples/…`)或傳 `repo_root`,S5 的語意成立。
- 整專案宣告的命令含新佔位符:`_lintproject_cmd_issues`(`scripts/lumos:54723`)用 `_lint_gate_covers(cmd)`,共用函式認得新佔位符後自然涵蓋,不需另加檢查。
- 測試 `t_lint_wt_rejects_files_rel`、`t_lint_new_old_placeholders_run_at_repo_root`、`t_lint_files_substitution_has_one_implementation` 目前都綠,符合「維持既有行為」。`t_lint_new_repo_symlink_same_verdict` 目前 1 過 3 紅,符合「新行為先紅」。
- 測試 S2 / S3 的斷言(cwd 是快照根、參數是相對路徑、被排除資料夾不在新增告警裡)能分辨「cwd 沒換」「仍給絕對路徑」「設定檔沒複製」三種錯誤實作。

總結:最高等級 major,blocking 共 2 條
