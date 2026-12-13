severity: minor

我沒有跑任何測試或腳本,只讀了 r3-delta.patch、r3-snapshot.md 和既有程式。下文的行號指 `/Users/enzo/harness/lumos-evidence-first-design` 裡的 `scripts/lumos`,另有標明的除外。

**1. 分層與依賴方向:大致對齊,有一處漏寫。**
- 帳欄命名對齊既有做法:`evidence_path` 與 `evidence_sha256` 比照 `report_path`、`snapshot_path`、`snapshot_sha256`(`scripts/lumos:17700`、`:20601`)。
- 讀報告走 `_report_reader`(`:41477`),由 `canary record` 帶 `--report` 時呼叫,跟逐條放行核對同一支,沒有跨層直呼。
- 生效日用常數加環境變數覆寫,跟 `_FINDING_SEAT_SINCE`(`:20845`)同一種做法。
- 新欄位登記進 `_GOV_FIELD_TYPES`(`:19656`),跟 `finding_seats` 同一處。
- 新指令 `evidence-pack --out` 的限制與衝突規則比照 `spec-freeze`(`:79464`)。
- 不對齊:認 `LUMOS-EVIDENCE:` 標記行的層沒寫對。既有做法是掛鉤用正則認標記行,再傳旗標給 `lumos dispatch-lens`(`scripts/hooks/claude/dispatch-lens-hook.py:30`、`:35`、`:553`、`:574`)。掛鉤還有舊版 lumos 不認旗標時拿掉再重叫的退路(`:579`)。計劃寫成 lumos 自己認派工詞裡的標記行,沒提掛鉤與新旗標。見 finding 1。
- 不對齊:計劃說證據包用 `--worktree` 模式呼叫新增告警閘判定,這跟既有模式的用途對不上。見 finding 2。

**2. 命名與錯誤處理:大致對齊,有一處設定鍵形狀不同。**
- 工具來源名 `lint:<driver 名>` 跟既有(`:47711`、`:47763`)一致。
- 來源狀態的「沒檢查」沿用新增告警閘的環境類分類(`:48623` 一帶)。
- 證據包編號後綴、`LUMOS-EVIDENCE:` 標記行與 `rN-evidence.json` 檔名,都跟 `LUMOS-SPEC` 和 `rN-snapshot.md` 同型。
- 不對齊:兩個設定開關的形狀見 finding 3。

**3. 第二種做法:沒有整套另一種做法,只有設定開關寫法偏離。**
- 資安掃描沒另開宣告與執行,併進新增告警閘的宣告(`.lumos/lint-project.json`、`.lumos/lint.json`),這點對齊。
- 只有 finding 3 的設定鍵寫法算第二種寫法,但只動命名、不動結構,所以判 minor。
- ⚠ 我判不準兩處:
  - 密鑰掃描沿用 `csharp-sec-b` 分支的 `secret-scan`,它自己會寫治理帳事件,計劃沒說證據包呼叫時怎麼處理。
  - 計劃的狀態詞彙跟它自己的不同。
  - 兩處都在未合進主線的分支上,我標 ⚠ 交編排者。

**4. 落點:大致合理,有幾支檔的家沒列。**
- `Systems/派工鏡頭` 有寫負責範圍、管 spec-freeze 與注入,裝注入那一半合理。
- `loop-convergence-recording` 管帳欄與記帳。`convergence-evidence-gate` 管凍結閉包,只多收一個檔。`reversibility-governance-ledger` 管 `_GOV_FIELD_TYPES` 與 `gov --stats`。三篇都合理。
- 另開 `Systems/證據包` 管產生、編號、來源狀態合理,不該塞進上面任何一篇,它是新指令加新檔案格式。
- 不對齊:計劃動到的幾支檔,家沒進 `lands_in`。見 finding 4。

**1. 標記行的認法漏寫掛鉤這一半**
severity: minor
blocking: 否
file: `scripts/hooks/claude/dispatch-lens-hook.py:30`
引句:「派工詞有 `LUMOS-EVIDENCE:` 那一行時,`lumos dispatch-lens` 讀那份檔、比對 sha256」
- 既有做法:掛鉤獨立檔,掛鉤認標記行後,再把旗標傳給 lumos。計劃的 S7、S8 測試和 `evidence_pack` 開關都只寫 lumos 那一半。
- 要補的有三項:新的標記行正則、傳給 `dispatch-lens` 的新旗標,以及舊版 lumos 退路(`_opt_flags`,`:579`)要不要加。

**2. 用 `--worktree` 模式跑只看範圍的掃描,用途對不上**
severity: minor
blocking: 否
file: `scripts/lumos:46830`
引句:「用 `--worktree` 那種模式:在暫存工作樹跑、登記子程序群組、裝 SIGTERM 處理」
- `--worktree` 判定(`_lint_new_wt_verdict`)看的是這一回合還沒提交的改動,基準由 `since` 決定,不吃 `<base>..<head>` 範圍。
- 它只在 `_lint_new_cli_worktree`(`:46090`)裡才有 SIGTERM 收尾。
- 計劃要的是已提交範圍的結果。可行做法是呼叫範圍版 `_lint_new_verdict(repo, diff_range)`(`:48676`),再自己用 `_lint_wt_begin` 與 `_lint_wt_end` 包起來。choice-kill 就是這樣借用登記表(`:89556`)。
- 計劃的 S6 與〈實務隱患〉把它說成直接用現成模式,描述要改成這個做法,不然實作時會踩錯。

**3. 兩個新設定開關的形狀跟既有區塊不同**
severity: minor
blocking: 否
file: `scripts/lumos:80901`
引句:「開關兩個,都在 `.lumos/config.json`,值 on/off」
- `.lumos/config.json` 的區塊全是物件:`note_lint.gate`、`note_shape.test_refs`、`bound_tests.parallel`、`lint_new.*`,讀法在 `:13222` 和 `:80901`。
- 計劃卻用光禿的頂層鍵 `evidence_pack`、`review_basis`,值寫 on/off。
- 對齊的寫法是 `evidence_pack.gate`、`review_basis.gate`,值域與讀不懂時的警告走既有慣例。
- 計劃說不需要 warn 期,這點可以保留。

**4. 計劃動到的檔,家沒進 lands_in**
severity: minor
blocking: 否
file: `scripts/hooks/claude/dispatch-lens-hook.py:1`
引句:「替它加結構化輸出(新增 `--json`,只印規則、檔、行、提交前 8 碼與指紋)」
- 動到的檔有兩支:掛鉤檔(見 finding 1)和 `secret-scan` 的家 `Systems/secret-scan`。
- 計劃的 `lands_in` 兩者都沒列。專案鐵則 5 要求改到的每支檔都要先有家。
- `Systems/secret-scan` 目前只在本機分支 `csharp-sec-b`,計劃已寫明合進主線前不實作這一項。
- 另外,`Systems/證據包` 在凍結提交裡本來就找不到,這是新開的節點,不算錯字。

不對齊共 4 條,其中 major 0 條
