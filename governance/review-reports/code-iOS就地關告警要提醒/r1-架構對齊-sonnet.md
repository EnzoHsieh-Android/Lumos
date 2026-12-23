severity: minor

### F1 章節搬到 gates.md 後,程式訊息與型錄筆記仍只寫技能名加節名,沒點到新檔

severity: minor
blocking: 否
引句:「空的 catch、`@ObservedObject` 自己建物件、就地關告警沒寫理由；另有兩條停放」
file: `scripts/lumos:44054`
file: `scripts/lumos:44735`
file: `scripts/lumos:44750`
file: `scripts/lumos:114070`
file: `docs/lumos-toolchain-knowledge/Systems/linter精選目錄.md:327`
依據: 本專案指向「附檔裡的節」時會寫出附檔名。例如 `scripts/lumos:49695` 寫「csharp-idioms 的 test-templates.md〈T4〉」,`scripts/lumos:3879` 寫「lumos-project-notes 的 reference〈…〉」,`scripts/lumos:55058` 寫「lumos-code-loop 技能的 reference〈…〉」。

使用者跑 `lumos doctor`,或被推送閘的逾時訊息指路時,看到的仍是「swift-idioms 技能〈檢查閘接法〉」。入口頁 `SKILL.md` 已經沒有這一節,讀的人要再靠入口頁的指路表轉一次到 `gates.md`。linter精選目錄那一列本次有改,還是沒補檔名。指路表還在,所以找得到,只是跟鄰居的寫法不一致。`t_skill_reference_pointers_resolve` 只掃 `skills/`,不會抓到這些地方。

### F2 新拆出的 gates.md 超過 100 行,開頭沒有目錄

severity: minor
blocking: 否
引句:「寫 Swift 的規則本身在入口頁 [SKILL.md](SKILL.md)；每條規則包規則的代號」
file: `skills/swift-idioms/gates.md:1`
file: `docs/lumos-toolchain-knowledge/Projects/技能檔矛盾清理與拆檔_計劃.md:35`
依據: 該計劃第 35、43、90 行定的做法是「超過 100 行的附檔開頭放目錄」。同類拆檔的 `skills/csharp-idioms/security.md`、`performance.md`、`analyzer-recipe.md` 開頭都有目錄。

`gates.md` 共 156 行,開頭一段指路之後直接進〈回合結束檢查〉,第二節〈檢查閘接法〉從第 38 行才開始。模型只讀前段時看不到這支檔有哪些節。⚠ 既有附檔不是全部守這條(`skills/kotlin-idioms/checks-catalog.md`、`skills/lumos-android-evidence/reference.md` 沒有目錄),要不要照辦交編排者判。

## 三問

**1. 分層與依賴方向:對齊。**
- 新規則放在 `configs/ast-grep/swift/rules/`,由既有的 `sgconfig.yml` 整個資料夾收進去,跟 `sw-empty-catch.yml`、`sw-observedobject-owned.yml` 一樣。
- 好例與壞例放在 `samples/{good,bad}/<規則 id>/`,結構相同。
- 閘的程式沒改,`scripts/lumos` 只改了 `_SKILL_TOKEN_LIMITS` 的一個值(約 `scripts/lumos:5442`)。
- 實算 swift-idioms 入口頁約 5941 token、上限 6000,符合那段註解「往上取到 500 的整數」的做法。

**2. 命名與錯誤處理:大致對齊,指路寫法見 F1。**
- 規則 id `sw-` 開頭。訊息格式是「`[SGS-n]` 問題;改法」,`severity: warning`,`ignores` 是同一份七項,跟鄰居規則一致。
- 代號 SGS-5 接在 `checks-catalog.md:11-14` 的 SGS-1 到 4 之後,沒有重用。
- 測試名 `t_swift_rulepack_suppress_*` 與 `t_lint_new_worktree_swift_suppress`,跟 `scripts/test_lumos.py` 既有的 `t_swift_rulepack_*`、`t_lint_new_worktree_swift_pack` 同一套。

**3. 第二種做法:沒有看到。**
- 規則沿用 ast-grep 規則包,理由寫法用 SwiftLint 與 Swift 自己的語法,沒有自建忽略寫法對照表。這跟 `Projects/行內忽略註解要留紀錄_計劃` 的首選方向一致(Lumos 自己的規則包另寫規則)。
- 放行仍走既有的 `lint-waive`。
- ⚠ 一個政策上的差別,不計入不對齊:閘對整專案命令的「程式內註記關掉」只提醒(`scripts/lumos` 約 58349 行的 `suppressed_new`),這裡對 Swift 是沒理由就擋。計劃已寫明為什麼不接那條通道(那條只有整專案命令有),擋的位置也是既有的規則層。
- 附檔拆分沿用 csharp-idioms 與 lumos-code-loop 的做法:入口頁留指路表,附檔回連 `SKILL.md`。比對舊版兩節,只有規則條數、新規則三行、「已知的洞」那一句有改,其餘原文搬移。

不對齊共 2 條,其中 major 0 條。

## 固定席筆記的回答

- **帶合約的節點**(lumos-cli-lifecycle、bound-tests-gate、guard-kill、測試假綠形態、design-loop、lumos-cli-read):本次對 `scripts/lumos` 只改技能長度上限的一個值,沒碰 re-inject、合約測試閘、guard kill、處置閘、search 的行為。
- **swift規則包[家]**:本次有同步更新,`about_code` 加了新規則與 `gates.md`。
- **其餘只列名的節點**:我沒有逐篇打開。依 diff 的檔案清單,它們只是因為家檔含 `scripts/lumos` 或 `test_lumos.py` 而被列出。
- **新增殘留**:機器那段說算不出來。我查了範圍內的檔案清單,`governance/residual-index.json` 沒有改動;`docs/.governance-log.jsonl` 與 `.canary-log.jsonl` 的新增行裡沒有含 residual 的列。所以沒有新殘留,也沒有換編號或改字重問的情況。

## 實際跑過的指令

- 讀凍結 patch、派工詞與固定席檔。
- `ls`、`cat` 三棧的規則與 skills 資料夾。
- `grep` 查指路字串、目錄慣例與既有測試名。
- `git show 5f18e8d57:skills/swift-idioms/SKILL.md` 與 `gates.md` 比對。
- `git diff --name-only` 與治理帳的差異。
- 用 `python3.14 -I` 載入 `scripts/lumos` 算入口頁 token。

沒有跑測試,沒有跑規則掃描,也沒有做改壞實驗。比對用的一支暫存檔放在 scratchpad,已刪掉;席位的 `/tmp` 目錄沒有建立。
