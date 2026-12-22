severity: major

我把計劃現況描述、S1–S6、預期值表和三支先寫的測試都對過程式碼。我在臨時目錄複製了 scripts/ 與 skills/(沒動 repo),補上最小實作(具名常數加 Swift 判斷,接進健檢 F 段),然後跑了測試。已清掉自己那層臨時目錄。

### F1 S6 的測試在 macOS 預設暫存目錄下,對正確實作也會紅
severity: major
blocking: 是,實作者照字面做完仍過不了自己的驗收測試,而且會誤判成實作有錯,或誤把閘的路徑邏輯當成沒問題。
引句:「閘實際給的是快照裡各檔的絕對路徑、再把報告位置的前綴剝掉還原;這條路由〈實測〉第一列(經過閘、擋下強制 try,專案放在 /private/tmp 底下)驗過」

這段話只對「專案路徑本身就是真實路徑」成立。用常數寫成跟計劃完全一樣的命令後,我跑了 `t_lint_new_swiftlint_real_blocks_new`,結果依 TMPDIR 不同:
- 預設 TMPDIR(`/var/folders/...`,`/var` 是指向 `/private/var` 的捷徑):第三條斷言紅。新增告警的檔名變成 `var/folders/.../.lumos/lintbase-xxx/head/Sources/App/Beta.swift`,是帶著快照前綴的壞路徑,不是 `Sources/App/Beta.swift`,而且 `weak: True`。
- TMPDIR=`/tmp/...`(`/tmp` 也是捷徑):同樣紅,檔名變 `tmp/...`。
- TMPDIR=`/private/tmp/...`(真實路徑):全綠。

原因是 SwiftLint 回報的是真實路徑的絕對位置,閘卻拿捷徑路徑的專案根去相對化,前綴剝不掉。這是閘既有的行為,計劃宣稱「檔案清單的寫法對得上」只在專案放在不含捷徑的路徑時成立。

兩個後果:
- 開發者的 Mac 預設 TMPDIR 讓這支測試一律紅,CI 的 Linux 又整支略過,等於沒有守衛。
- 真實專案若放在含捷徑的路徑(`/tmp`、`/var`、外接碟連結),擋下訊息會印壞檔名,放行指令很可能對不上。

⚠ 交編排者決定三選一:測試先把暫存目錄 `resolve()`;修閘的相對化邏輯;或在計劃與技能文件寫明限制。前兩種要加條款。

### F2 Swift 沒接遇到 eslint 設定檔的共存,spec 沒寫、測試也沒守
severity: minor
blocking: 否,只影響提醒會不會被藏起來,不影響閘的判定。
引句:「健檢那一段原本在「完全沒有宣告檔」時會印一則通用的「沒有接 linter」;Swift 沒接的那一則印了,通用那一則就不再印(Kotlin 既有同樣的避開),免得同一件事講兩次。」

F 段現況是 Kotlin 那則先印,接著 `if _lint_hits`(eslint)印,再 `elif ... _kt_unwired: pass`,最後才是通用那則。照字面做,Swift 要和 Kotlin 一樣放在 eslint 之前、並接進 `elif` 的避開條件。我的實作這樣做是對的。

但 spec 只講了「通用那則」,沒講 eslint 那則。Swift 加 package.json/eslint 的專案(例如混編專案)實務上存在。
- 如果實作者把 Swift 放進 `_lint_hits` 之後的 elif 鏈,eslint 設定檔會把 Swift 提醒吃掉。
- 預期值表沒有這一列。
- 三支測試都沒有 Swift 加 eslint 的案例。Kotlin 有 `t_doctor_lint_templates_pass_lint_check` 的共存條,Swift 沒有。

這個錯誤實作會讓三支測試全綠。建議補一列預期值(兩則都印、各一份範本)和一條共存斷言。

### F3 S6 的「明講跳過、不算通過」沒有接上執行器的跳過機制
severity: minor
blocking: 否,不影響實作行為,只影響守衛的可信度。
引句:「本機沒裝 SwiftLint 時這支測試要明講跳過、不算通過」

測試是 `print("(本機沒有 swiftlint,略過真跑)")` 後 `return`,執行器把它算成通過。執行器的 `SKIPPED_NAMES` 跳過機制(`scripts/test_lumos.py` 的執行器段)沒被用上。條款字面「不算通過」與實際行為不符。

另外,S6 測試的 docstring 寫「同一個提交沒動的另一支檔不被算進去」,但 Alpha.swift 在同一提交裡也改了(`return 1` 改成 `return 3`),只是沒新增告警。斷言本身沒問題,措辭不準。

### F4 〈不做〉裡「留給設計審判」的那一條:我的判斷是不處理,但文件還不夠
severity: minor
blocking: 否,不處理本身可接受,缺的是回頭條件。
引句:「要不要在這一塊就改成擋,留給設計審判。」

我開程式確認過現況:
- `_lint_new_classify` 把「工具沒裝、逾時」歸成 env 類並自動放行,見 `scripts/lumos:55285` 起的 `_lint_new_classify`。
- `_codeloop_lint_new_step` 對 `autopass` 呼叫 `_gate_failopen` 記帳,見 `scripts/lumos:104688` 起。
- 推送前的摘要有印「自動放行並記帳(原因)」。
- 程式裡有 2026-11-06 編排者裁定的先例:工具沒裝只提醒不擋。
- `_lint_new_autopass_count` 把數字留給健檢統計。

這是閘對所有技術棧的統一行為。若為 Swift 單獨改成擋,會在 CI 與沒裝 SwiftLint 的機器上卡住所有 Swift 推送,而且與 Kotlin(detekt)不一致。判斷:不處理,spec 寫「照實寫進技能文件」足夠。

但依 CLAUDE.md 鐵則 4,承認風險要附回頭看的條件,spec 沒有。建議補一行 `REVISIT:` 或事件條件(例如 Swift 消費專案出現自動放行紀錄時重審)。

另有一個相關的小矛盾:既有筆記 `Systems/linter精選目錄` 寫「接 Swift 專案的命令要自己帶上工具鏈路徑」,而範本命令沒有帶,spec 的〈範圍〉4 換 Swift 段時沒說要如何調和這句。

### 其他已讀節與逐項判定
- 範圍 1 的共用判斷函式:已讀,無 finding。Kotlin 判法只對 Kotlin 成立的細節是 `.kts` 不算,而這是 `_stack_ext_counts` 以副檔名分鍵數的結果,抽成收鍵名與副檔名的函式後不變。S5 的 `t_doctor_lint_kotlin_hint` 與 `t_init_kotlin_lint_hint` 守得住。判斷中 `"swift" in c` 對 `{"swift": []}` 也算已接(`_lintcheck_validate` 另會唸空列表),與 Kotlin 行為一致,不算問題。
- 範圍 3 與 S4:已讀,無 finding。範本通過 `_lintcheck_validate` 且同時含 `{LINT_FILES}` 與 `{LINT_SARIF_OUT}`。我的實作跑 `t_swift_lint_template_valid` 五條全綠。錯誤實作的挑戰:範本印對但常數不同會被 ④ 抓到,資料夾寫法會被 ③ 抓到,通用那則照印會被 ① 抓到。這支測試夠硬。
- 範圍 4(文件):已讀,無 finding。我對過:`_LINT_STACK_ADVICE["swift"]` 在 `scripts/lumos:43558` 存在;技能文件現在只有一行接線表(`skills/swift-idioms/SKILL.md:173`),符合計劃的描述;spec 內部引用的節點(iOS平移總路線、新增告警閘、CSharp檢查閘真的擋、lint接線收口)都存在於 `docs/lumos-toolchain-knowledge/Projects/`。另外,spec 說 `_lint_stack_advice` 的 Swift 那句改後只剩邊角會印到,這句與程式一致。
- 初始化收尾(S2):已讀,無 finding。`_init_lint_hint` 只看 `lint.json` 與 eslint 偵測,與 Swift 提醒互不排斥,可並存印出。
- 圖譜固定席(`lumos-cli-lifecycle` 的 re-inject 合約 ★INVARIANT★):不影響。這份設計只加提醒文字與判斷,不碰 CLAUDE.md 的 sentinel 注入;`linter精選目錄` 無合約行。
- 實務隱患鏡頭:
  - 金流、對外送出、不可逆:無,只加文字與範本,與 spec 自述一致。
  - 效能:無(新增一次 `_stack_ext_counts`,健檢本來就跑它)。
  - 路徑與符號連結:有,見 F1。
  - 多會談併發寫入:判範圍外。
  - 資安:無(不新增外部呼叫或使用者輸入)。

總結:最高等級 major,blocking 共 1 條
