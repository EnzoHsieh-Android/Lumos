severity: major

**1. 分層與依賴方向:大致對齊,有一處 ⚠**
- 八條改提示:清單放主程式,推送前與回合結束走同一支。這跟 `_TG_HINT_RULES`、`_tg_split_hints` 的做法一樣(`scripts/lumos:79372`、`:79452`)。規則檔留在 `rules/` 的理由也成立,因為 `sgconfig.yml` 只載入 `rules`。
- 純文件判斷重用 `_test_suite_for_range`(`scripts/lumos:95916`),掛在 `dotnet-checks` 自己那一層,掛鉤只看離開碼。對齊。
- 合併保護查詢:既有的 `gh` 入口是 `_ci_gh(repo_root, args, timeout)`(`scripts/lumos:98103`),實作應走它。計劃沒點名,但沒有另起做法,不列 finding。
- 用本機帳決定跳不跳,見 F4。

**2. 命名與錯誤處理:部分不對齊**
- 離開碼 4 接在既有的 0 到 3 之後(`scripts/lumos:77136` 起的 `cmd_dotnet_gate`),舊掛鉤走「其他非零」那一支(`scripts/hooks/pre-push:1064`)。對齊。
- 「真的:」「假的:」比照 `choice:` 的固定開頭分類(`scripts/lumos:121425`)。對齊。
- `gov --stats` 多一段,比照 `_render_gov_false_positives`(`scripts/lumos:25273`)。對齊。
- 帳的種類、分流、提示印法沒寫清楚,見 F2、F3。

**3. 第二種做法:有一處**
彙總檔新增第四種狀態 `not-run`,既有的 `skipped` 加理由就能表達,見 F1。

**4. 落點:部分不對齊**
- `kotlin規則包` 與 `CSharp起點檢查閘` 合理。
- `pitfalls-code-loop` 已約 152KB、沒寫負責範圍。新增告警閘的 WHY 行本來就在裡面(`docs/lumos-toolchain-knowledge/Systems/pitfalls-code-loop.md:89`),`kotlin規則包` 的負責範圍也指向它,照鄰居寫進去可以接受。⚠ 要不要趁這次另開「新增告警閘」一篇,交編排者。
- 漏了推送掛鉤與彙總的家,見 F5。

## F1 — 彙總檔另立 `not-run` 狀態,既有的 skipped 加理由就能用
severity: major
blocking: 是
引句:「掛鉤看到 4 就在彙總檔記 `not-run`。」
佐證行 file: `scripts/lumos:100837`
- 既有約定是 `_PUSH_GATE_STATES = ("blocked", "passed", "skipped")`,註解寫明只認這三個詞。掛鉤的 `pp_record_gate` 也只收 `passed`、`skipped`,其他值直接丟掉(`scripts/hooks/pre-push:171`)。
- 「刻意沒跑、不是沒查成」已經有表達方式:記 `skipped`,理由列進 `_PUSH_NOTHING_TO_CHECK`(`scripts/lumos:100875`)。
- 這樣彙總本來就把它列在「這次沒檢查」,跟「沒擋」分開。總表的 `hook_ok` 也收 `skipped`,會接著看更早那次,正是計劃要的行為。
- 另立第四種狀態要一起改掛鉤、狀態排序、`_push_summary_states` 和各個印法。
- 需求原話的「種類是沒跑」指的是帳;治理帳要用 `not-run` 不受這條影響。

## F2 — `not-run` 與提示帳沒交代本機帳分流和總表的認得清單
severity: minor
blocking: 否
引句:「**離開碼用新的 4**,帳記 `not-run`。」
佐證行 file: `scripts/lumos:2043`
- `dotnet-checks` 的 `passed`、`skipped` 列在 `_GOV_LOCAL_PAIRS`,理由是每次推送都有一筆,進版控帳會一直弄髒追蹤中的檔。`not-run` 同性質,應加進同一張表,並在 `_dn_record`(`scripts/lumos:77019`)用字面值寫入。
- 總表把不在 `_HARMLESS` 的種類一律當沒查成(`scripts/new_project.py:471`)。`not-run` 不加進去,就跟計劃「不把它當失敗」相反。
- 第一件「有提示的那次推送記一筆」沒給種類名。同一道閘的鄰居是 `guard-hint`,帶 `extra.at`(`scripts/lumos:123520`),它有列在 `_HARMLESS`。新種類要照樣命名並登記。

## F3 — 提示那一格沒說跟既有提醒通道的關係
severity: minor
blocking: 否
引句:「來源是 ast-grep、編號在清單裡的,移到「提示」那一格,不進會擋的那一格。」
佐證行 file: `scripts/lumos:55941`
- 既有提醒通道是 `suppressed_new`、`guard_hints`。擋下與放行兩條路共用 `_cl_say_lint_guard_hints`(`scripts/lumos:124827`),`lint-new` 文字輸出走 `_lint_new_cli_extra`,逐筆上限是 `_LINT_PROJECT_SHOW = 20`(`scripts/lumos:61675`)。
- 計劃另定上限 8、每行都以「提醒:」開頭,也沒說 `--json` 欄位名。
- 建議寫明:新欄位比照 `guard_hints` 命名,接在同一組印出函式上,上限沿用既有常數,或寫出為什麼要不同。

## F4 — ⚠ 跳不跳的判斷讀本機帳,跟「判定類讀者只讀版控帳」的慣例不同
severity: minor
blocking: 否
引句:「帳上最近一次起點檢查(不算「沒跑」)是完整通過」
佐證行 file: `scripts/lumos:2027`
- 既有註解寫明判定類讀者只讀版控帳(另見 `scripts/lumos:3053`、`:32369`)。`dotnet-checks` 的 `passed` 在本機帳,這裡卻拿它決定要不要跑檢查。
- 讀不到時是照跑,方向安全,所以只列 minor。
- ⚠ 交編排者:在計劃寫明這是刻意的例外,以及為什麼可以。

## F5 — lands_in 漏了推送掛鉤與推送彙總的家
severity: minor
blocking: 否
引句:「推送彙總把它跟「沒有擋下」分開列;專案總表不把它當有跑,也不把它當失敗」
佐證行 file: `docs/lumos-toolchain-knowledge/Systems/bound-tests-gate.md:8`
- 這篇的負責範圍明寫「推送前掛鉤的閘順序與一次列出全部擋下原因」,彙總檔幾個狀態的 WHY 也在這篇。
- 計劃要改掛鉤對離開碼 4 的處理和彙總,`lands_in` 只列了另外四篇。應加上 `Systems/bound-tests-gate`。
- 照 F1 改用 `skipped` 的話,改動變小,但掛鉤與彙總仍有改到。

不對齊共 5 條,其中 major 1 條

(本次只讀檔,沒建臨時目錄、沒跑測試、沒改任何檔。)