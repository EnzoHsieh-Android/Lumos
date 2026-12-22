severity: minor

整體判斷:這份計劃幾乎全程順著既有結構走,沒有引入第二套替換、辨認或路徑還原機制。我找到四處對齊上的小出入,都不到 major。

### A1 替換函式多收的「要相對的根」,跟既有的命令執行目錄參數是同一個概念
severity: minor
blocking: 否,只是多了一個冗餘參數,不會產生第二套替換實作,也不影響行為正確
引句:「多收一個選用的參數「要相對的根」;沒給就用命令執行目錄,兩個都沒給時路徑照原樣」
- 既有做法:`_lint_cmd_with_files(cmd, files, cmd_dir=None)` 的 `cmd_dir` 已經是「命令在哪個目錄執行」,逗號串用它把絕對路徑改成相對路徑(`scripts/lumos:54584`、`_lint_placeholder_words` 在 `scripts/lumos:54609`)。上一次加逗號佔位符時,也是把執行目錄傳進同一個參數,沒有另開參數。
- 這份計劃不一樣的地方:閘裡執行目錄正好等於要相對的根,也就是快照的根。把 `wdir` 當 `cmd_dir` 傳進去,相對路徑就算出來了,不需要第二個「根」。測試 `t_lint_files_rel_placeholder` 已經寫死 `rel_dir=` 這個關鍵字,所以照做會讓同一個概念有兩個名字。
- 建議:
  - 刪掉 `rel_dir`,只用 `cmd_dir`。
  - 把新佔位符的詞算進 `_lint_placeholder_words` 回傳的字典(一檔一詞、相對 `cmd_dir`)。如此 `_lint_cmd_with_files` 與 `_lint_wt_argv`(`scripts/lumos:51688`)繼續共用同一個核心。那一支當初就是代碼審 r2 架構對齊席要求收成一份的。
  - 如果保留 `rel_dir`,計劃要寫出它與 `cmd_dir` 何時會不同,否則是多餘的介面。

### A2 「在哪裡跑」的介面決定沒寫明,而既有介面其實做得到
severity: minor
blocking: 否,既有介面不用改就能做到,缺的只是計劃沒寫
引句:「新增告警閘執行帶 {LINT_FILES_REL} 的命令時,執行目錄是那一版快照的根(改動前那版與現在那版各自的根),交給命令的是相對那個根的路徑;」
- 既有做法:`_lint_run_and_parse` 的說明明寫 `repo_root` 同時是「在哪裡跑」與「路徑相對誰」,既有語意不動(`scripts/lumos:54410`)。`_lint_spawn` 的 cwd、`_lint_sarif_claims(data, root)` 的相對化、`_lint_rel_to_root` 的真實路徑備援,都吃這同一個值(`scripts/lumos:54343`)。
- 這份計劃不一樣的地方:它沒說怎麼做,但可以不加任何「在哪跑」參數。`_lint_new_run_one`(`scripts/lumos:55900`)在新佔位符模式下,把 `wdir` 當 `repo_root` 傳進 `_lint_run_and_parse`,`path_prefix` 傳 None。報告裡的位置於是直接相對快照根,也就是專案相對路徑,而且 macOS 的 `/var` 與 `/private/var` 備援自然生效。
- 要小心:現行程式在 `_lint_new_run_one` 算 `prefix = relpath(wdir, repo_root)` 並傳 `path_prefix`。新模式若仍傳它,檔案位置剛好以那個前綴開頭時會被誤剝一次。
- 建議:在〈範圍〉2 補一句介面決定:「新佔位符模式把快照根當 `repo_root` 與 `cmd_dir` 傳入,不給 `path_prefix`;不新增參數、不改 `_lint_run_and_parse` 語意」。再補一條測試,釘住 prefix 不再被剝(例如專案裡真有一個目錄叫 `.lumos/lintbase-…` 開頭的路徑,或直接斷言沒傳 `path_prefix`)。

### A3 入口換真實路徑的位置合乎先例,但計劃沒交代為什麼不放進既有的真實路徑備援
severity: minor
blocking: 否,位置與先例一致,只是理由缺一段
引句:「「指定專案位置」的參數給的路徑先換成真實路徑再用;同一個入口的回合結束檢查與記帳兩條路不動」
- 既有做法:各 `cmd_` 入口自己在開頭把路徑換成真實路徑,例如 `root = Path(repo).resolve() if repo else _vault_repo_root(env)`(`scripts/lumos:1439`、`1902`、`19082`、`24172`、`28430`)。共用的 `_anchor_repo_root`(`scripts/lumos:45754`)不處理符號連結。所以「在入口處理、不改共用找根函式」是順著先例。
- 為什麼檔名還原備援沒接住:`_lint_rel_to_root`(`scripts/lumos:54377` 一帶)的真實路徑備援只在 `os.path.isabs(loc)` 時才算。SwiftLint 在字首對不上時寫成「拿掉開頭斜線」的字串,不是絕對路徑,備援根本沒機會跑。計劃〈依據來源〉有講現象,但沒講這點。
- 補一個範圍上的觀察:新佔位符模式下,工具拿到的是相對路徑,這個症狀本身就不會出現。S7 其實只保護沿用 `{LINT_FILES}` 的宣告。計劃把它綁在這份計劃裡的理由(兩者同源但可獨立)應該寫明,免得被讀成新佔位符的必要部分。
- 建議:
  - 〈範圍〉5 補兩句。一是為什麼備援接不住(非絕對路徑);二是為什麼不在 `_lint_rel_to_root` 猜「去斜線的字串」,因為那是猜工具的行為。
  - 或者把真實路徑化放進 `_lint_new_verdict` 的入口,讓推送前的閘也一併受益。這要看呼叫端是否都傳真實路徑,計劃目前只改命令列入口,可以接受。

### A4 〈範圍〉3 說冒煙與風險掃描「換成相對專案根」,但這兩處本來就送相對路徑;S5 的對照測試前提與程式讀來不符
severity: minor
blocking: 否,不影響設計方向,是計劃對既有行為的描述與測試前提不精確
引句:「{LINT_FILES_REL} 在這些地方換成相對專案根的路徑,執行目錄照舊是專案根。」
- 既有做法:冒煙 `_lintcheck_smoke_cmd` 的檔來自 `git ls-files`,本來就是相對專案根的路徑(`scripts/lumos:51075`、`51091`)。風險掃描 `scripts/lumos:81999` 也是 `_lint_cmd_with_files(cmd, sorted(cmd_files))`,沒給執行目錄。只有規則索引核對(`scripts/lumos:53976`)送的是絕對路徑,並且已經給了 `repo_root` 當執行目錄。
- 這份計劃不一樣的地方:對冒煙來說,新佔位符與 `{LINT_FILES}` 換出來是同樣的字串。測試 `t_lint_files_rel_placeholder` 裡「對照:同一支工具用舊佔位符拿到絕對路徑 → 冒煙不過」,照程式讀來,舊佔位符在冒煙拿到的是相對路徑,`strict.py` 會通過,這條對照斷言多半會失敗或是在驗錯的東西。我沒有實跑,因為實作還沒有。
- 建議:
  - 〈範圍〉3 改成實話:冒煙與風險掃描本來就送相對路徑,新佔位符與舊佔位符等價;只有規則索引核對會真的換。
  - 對照斷言改用規則索引核對那一條入口(它送絕對路徑),或直接拿掉冒煙那段對照。

### A5 「設定檔只搬固定清單」的限制,既有機制可以機械判一部分
severity: minor
blocking: 否,計劃用文字提醒也能運作,只是可以更貼近既有做法
引句:「文件要寫明清單,並寫「換用新佔位符之後跑一次冒煙與一次比對,確認告警數量沒有莫名變動」。」
- 既有做法:
  - 快照帶哪些設定檔的單一來源是 `_LINT_CONFIG_GLOBS` 與 `_LINT_CONFIG_MAX_BYTES`(`scripts/lumos:54941`)。
  - 健檢對 detekt 宣告用 `_DETEKT_ADVICE_ORDER` 與 `_DETEKT_ADVICE_TEXT` 這類「看命令字面、給一則建議」的代號機制(`scripts/lumos:50590` 一帶)。
- 這份計劃不一樣的地方:它把「工具讀清單外設定檔(flake8、pylint、golangci-lint、rubocop)」的風險全推給文件文字,清單在文件裡再抄一份,日後會跟 `_LINT_CONFIG_GLOBS` 漂移。計劃自己也說這種情況「沒有任何提醒」。
- 建議:
  - 文件不要重抄清單,指向 `_LINT_CONFIG_GLOBS`。
  - 若要機械化,可比照 detekt 的建議代號,在健檢加一則:宣告帶新佔位符、而專案根有清單外已知設定檔(`.flake8`、`.pylintrc`、`.rubocop.yml` 等)時給一句提醒。若本計劃不做,把它列進〈不做〉並附回頭看的條件,不要只留在〈實務隱患〉。

## 對齊成立
- 加第三種佔位符的形狀:辨認走 `_lint_gate_covers` 多一個 `kind`、替換走 `_lint_cmd_with_files`、詞走 `_lint_placeholder_words`。這跟上一次加逗號佔位符完全同形,而且沒有另開第二處替換。
- 守衛測試 `t_lint_files_substitution_has_one_implementation`:准碰佔位符的函式名單不變,測試只多認一個常數名與字面,守得住。
- 格式驗證的「混用」檢查:放在 `_lintcheck_validate` 逐命令迴圈裡,跟 `_lint_csv_quoted_alone` 同一層、同樣記成 `{stack, issue}`。用 `_lint_gate_covers(kind=…)` 問,可以不碰佔位符字面,不必進白名單。
- 整專案宣告含新佔位符:既有的 `_lintproject_cmd_issues` 用 `_lint_gate_covers(cmd)` 預設 any(`scripts/lumos:54723`),認得新佔位符後自動涵蓋,不另加檢查是對的。
- 回合結束的檢查不接:`_LINT_WT_PLACEHOLDERS` 白名單照舊(`scripts/lumos:51338`),`t_lint_wt_rejects_files_rel` 是正確的保持不變條款。
- 入口換真實路徑:放在命令列入口自己處理、不動 `_anchor_repo_root`,跟其他 `cmd_` 入口開頭的 `Path(repo).resolve()` 做法一致(`scripts/lumos:1439`、`19082`、`24172`)。
- 新測試的輔助函式:`_lng_rel_linter` 與 `_lng_fake_linter` 的 SARIF 寫法相近,但多了記錄工作目錄、讀 `setup.cfg` 排除、三種位置寫法,是既有那支沒有的能力,不算重寫。`_lng_rel_fixture` 以 `_lng_repo` 為底,跟 `_lnc_repo` 同一個起點。S7 用 `_lnc_repo` 與 `_lnc_run`,沿用鄰居。
- 落點:`lands_in` 兩篇(`Systems/pitfalls-lint-adapter`、`Systems/lint-declaration-health`)對應快照設計與佔位符說明,選得對。

總結:最高等級 minor,blocking 共 0 條
