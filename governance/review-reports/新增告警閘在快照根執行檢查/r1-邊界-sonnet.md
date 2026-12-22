severity: major

我沒有改動計劃,也沒有碰那兩個唯讀目錄。因為 `{LINT_FILES_REL}` 還沒實作,我手動模擬它:在暫存資料夾自造 git repo,照 `_lint_new_support` 的樣子擺快照。擺法是只放改動檔,加上祖先目錄的設定檔和相依資料夾的連結。再用一支包裝腳本(`/private/tmp/lumos-seat-work/新增告警閘在快照根執行檢查/邊界/snaprun.py`)cd 到快照根、把參數改成相對路徑,最後經過真的 `lint-new` 閘跑 SwiftLint 0.65.1 與 ruff。eslint 本機沒有,沒試。detekt 有,但這題沒用到,也沒試。

### F1 設定檔用相對路徑指到別的檔時,SwiftLint 在快照根會安靜換一套規則,閘判乾淨
severity: major
blocking: 是,字面實作會讓依賴 `parent_config` 或 `child_config` 的專案被誤放行,而且計劃宣稱這種情況會落到「沒檢查到」,實際不會。
引句:「新佔位符的風險是「工具在快照的根跑不起來」:那會落到既有的「沒檢查到」(推送前放行並記帳、印提醒),不是安靜當成乾淨。」

計劃假設「設定檔裡的相對路徑照原意生效」,而且工具失敗都是響亮的。SwiftLint 在這一題上兩點都不成立。快照只複製固定清單裡的設定檔本體,`.swiftlint.yml` 用相對路徑指到的檔(`cfg/base.yml`)不會進快照。

重現(`e1` 專案):
- `.swiftlint.yml` 寫 `parent_config: cfg/base.yml`,`cfg/base.yml` 開了 `force_unwrapping`。第二個提交新增 `let other = name!`。
- 舊佔位符(在專案根執行)經過真的 `lint-new`,輸出「擋下……force_unwrapping」。這是因為 SwiftLint 把 `parent_config` 相對工作目錄解析,而舊佔位符的工作目錄是專案根。
- 模擬新佔位符(cd 到快照根),輸出「✓ 沒有新增的告警(狀態 clean)」。工具只在 stderr 印一行 `A local configuration at file:///.../head/cfg/base.yml was not found. Ignoring this part of the configuration.`,仍然產出合法 SARIF,結束碼 0。閘看不到 stderr,所以兩邊都跑成「成功」。
- `child_config` 同型。直接跑時自訂規則 `nofoo` 命中 3 條,在快照根跑命中 0 條,沒有報錯。
- 對照 ruff:`extend = "cfg/ruffbase.toml"` 在快照根會 `ruff failed … No such file or directory` 並且不產報告,正確落到「沒檢查到」。所以這是 SwiftLint 專屬的靜默降級,而 SwiftLint 正是這份計劃要服務的第一個工具。

這是新佔位符比舊佔位符更差的退步:舊佔位符下這個專案是對的。計劃〈實務隱患〉只列了「清單外的設定檔」和「命令裡的其他路徑參數」,沒有涵蓋「清單內設定檔自己引用的相對路徑」。

建議:
- 在〈實務隱患〉與文件裡明寫:設定檔含 `parent_config`、`child_config`、`extend`、`extends`、相對 `--config` 或自訂規則資料夾引用的專案,不能用新佔位符。
- 或讓閘機械偵測。快照複製設定檔時,若內容出現 `parent_config` 或 `child_config`,就拒用新佔位符,或把被指到的檔一併複製。
- 把「落到沒檢查到」改寫成只對會報錯的工具成立,並加一條測試:假工具對缺檔只警告不報錯時,閘的判定是什麼。

### F2 檔名以連字號開頭時,新佔位符會讓整條命令被當成旗標而整次沒檢查到
severity: major
blocking: 是,同一次改動只要有一支 `-x.py` 或 `-d/a.py`,整條命令對這次改動的所有檔都不檢查,而舊佔位符(絕對路徑)沒有這個問題。
引句:「新佔位符下,檔名含空白與中文的那一支檔名正確。」

〈實測〉與預期值表只驗了空白與中文,沒有驗開頭連字號。相對路徑下,`shlex.quote` 不會替 `-x.py` 加引號,因為連字號算安全字元。

重現:
- 直接跑 `ruff check -x.py`,輸出 `error: unexpected argument '-x' found`。`-d/a.py` 同樣被當旗標。
- `swiftlint lint -x.swift` 輸出 `Error: Unknown option '-x.swift'`。
- 絕對路徑 `$PWD/-x.py` 兩個工具都正常。
- 經過真的 `lint-new`(`g1` 專案):一個提交改了 `src/a.py`、`-x.py`、`src/b c 中.py`,模擬新佔位符的結果是「沒檢查到:1 條命令跑不出可解析的結果(狀態 env-unavailable)」,結束碼 3。另外兩支正常的檔也一起沒被檢查。移除 `-x.py` 之後,同樣的命令能正確抓到新增告警,連 `src/q$"w'.py` 這種含引號與金錢符號的檔名也正確。
- 加 `./` 前綴可以解:`ruff check ./-x.py ./-d/a.py` 與 `swiftlint lint ./-x.swift ./-d/a.swift` 都正常。SARIF 相對位置若帶 `./`,要確認 `_lint_rel_to_root` 與還原邏輯會正規化。

建議:
- `{LINT_FILES_REL}` 的替換,對以 `-` 開頭的相對路徑一律補 `./`,再各自 `shlex.quote`。
- 在 S1 與 S2 預期值表補一列開頭連字號的檔(頂層與子資料夾各一)。
- 在〈範圍〉1 記下這條規則,否則一支怪檔名就能讓整條命令對該次改動失效。

### F3 改動只碰到被設定檔排除的檔時,SwiftLint 在快照根會整次判成「沒檢查到」
severity: minor
blocking: 否,結果是放行加記帳,不是誤擋,但會灌高 fail-open 統計,而且計劃把這當成新佔位符的優點、沒提這個副作用。
引句:「排除 .lumos | 五支 | 沒有報告(狀態是沒檢查到) | 五支,同直接跑」

重現(`g2` 專案):`.swiftlint.yml` 寫 `excluded: - Pods`,命令帶 `--force-exclude`,提交只改 `Pods/V/P.swift`。

- 模擬新佔位符的結果是「沒檢查到……env-unavailable」,結束碼 3。SwiftLint 回 `Error: No lintable files found at paths: 'Pods/V/P.swift'`,不產 SARIF。
- 同一次提交若混有 `Sources/S.swift`,就正常擋下 Sources 那條,Pods 被安靜排除。
- 這是 SwiftLint 對「點名的檔全被排除」的行為,ruff 在同樣情況不會失敗。
- 舊佔位符下 Pods 不會被排除,所以不會觸發。新佔位符讓每次只更新 Pods 的提交都變成一筆 fail-open。

建議:在文件與 SwiftLint 範本備註這個行為,或在閘裡把「所有目標都被設定排除」與「工具失敗」分開處理。至少在〈實測〉表補一列。

### F4 計劃對「快照根沒有設定檔」的描述是「用預設規則」,但 SwiftLint 會往上找到專案根甚至更上層的設定檔
severity: minor
blocking: 否,這跟舊佔位符的行為一致,只是文件寫得比實際窄。
引句:「工具讀清單外的設定檔(例如 flake8、pylint、golangci-lint、rubocop 自己的設定檔)時,舊佔位符在專案根執行讀得到、新佔位符在快照的根讀不到——工具會用預設規則跑」

實測(`up` 專案):
- 快照根沒有 `.swiftlint.yml` 時,SwiftLint 會一路往上找到專案根的設定,專案根也沒有就找到專案上一層。專案上一層的設定開了 `force_unwrapping`,結果真的生效。
- `excluded` 這類相對樣式相對的是被找到的那份設定所在的資料夾,也就是專案根。快照路徑 `.lumos/lintbase-X/head/Pods/...` 對不上 `Pods`,排除失效,跟舊佔位符一樣,所以不比舊的差,也不算誤差擴大。
- 快照根有設定檔時就停在那裡,不會跟專案根那份疊加(`up` 專案實測,沒有疊加)。
- ruff 同樣會往上找專案根的 `ruff.toml`。
- 這對「清單外設定檔」那條隱患的描述是修正:SwiftLint 與 ruff 在清單內檔名缺失時,會安靜套用上層設定,不是預設規則。對清單外檔名的工具(flake8、pylint 等)仍是預設規則。「確認告警數量沒有莫名變動」的建議照舊成立。

建議:把〈實務隱患〉改成「找不到就用預設規則,或往上用祖先目錄的設定,兩種都可能發生」。

### 驗過成立
- 〈實測〉表的 SwiftLint 七列都對得上:用 `*/Generated`、`Pods`、`Pods/**`、`**/Pods`、只納入 `Sources`、排除 `.lumos`、沒有設定檔七種設定,各跑一次。直接跑、舊(專案根加快照絕對路徑)、新(快照根加相對路徑)三種的檔集合都跟表上一致。
- 含空白與中文的檔名(`Sources/My App/S 中.swift`)在新佔位符下正確。含引號與金錢符號的檔名(`src/q$"w'.py`)經過閘後,放行指令也正確 quote。
- 巢狀設定(`AppTests/.swiftlint.yml` 關掉 `force_try`)在快照根執行時生效,跟直接跑一致。
- 〈實測〉最後一段的符號連結現象成立:舊佔位符經 `/tmp` 當 `--repo` 時被誤擋,檔名帶 `tmp/lumos-seat-work/…/lintbase-xxx/head/` 前綴;給 `/private/tmp` 則乾淨。新佔位符不論給哪個路徑都乾淨,所以〈範圍〉5 對新佔位符其實不必要,但對舊佔位符仍需要。
- 純新增、純刪除、改名的檔:閘只在有目標檔的那一邊執行(`if not targets: continue`),沒有「工具沒輸入檔」的問題。改名時,改動前那邊的快照放在新路徑。
- ruff 在快照根與在專案根的行為一致,`extend-exclude` 與 SARIF 位置的還原都正確(ruff 的 SARIF 是絕對路徑,SwiftLint 是相對路徑,閘兩種都能還原成專案相對路徑)。

總結:最高等級 major,blocking 共 2 條
