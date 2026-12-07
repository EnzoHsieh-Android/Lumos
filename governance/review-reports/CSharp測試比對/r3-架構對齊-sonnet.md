severity: major

下面的 `scripts/lumos` 行號都取自 l3 的 `HEAD` 版。選擇點那批的行號取自 l2b 的 `cdd0f361d`。

## 四問

**1. 分層與依賴方向:大致對齊,有一處靠近第二條路。**
- C# 比對沒有另開路。`.cs` 在 `_tg_kinds` 之前分流,但仍在 `_tg_analyze_full` 裡。`cmd_test_guard` 與 `_lint_new_guard` 照舊接新增告警閘、`lint-waive` 與 `_tg_cand` 指紋。薄包裝 `_tg_analyze` 留著,`_lint_new_off` 不動,都和 Kotlin 那條一致(`scripts/lumos:47816`、`:58328`)。
- 掃描入口共用選擇點的 `_choice_scan*`、`_choice_lang_exts("csharp")` 與 `_nodehome_cat_blobs_capped`,沒有另寫掃描器。r3 把副檔名常數改成取 `_choice_lang_exts`,已對齊 `cdd0f361d:scripts/lumos:84304`。
- 規則包路徑改走語言表的 `pack_cfgs`,「路徑只有一個決定處」,對齊 `cdd0f361d:scripts/lumos:84380`。
- 事件的寫入位置放在 `_codeloop_lint_new_step`,走 `_gate_event_fit`,對齊 android-e2e 的 `scripts/lumos:88740`。
- 兩本帳的分流用的是既有的 `_GOV_LOCAL_PAIRS` 白名單政策(`scripts/lumos:1638`)。`note-reread` 已有同一個閘的一部分種類進本機帳、一部分進版控帳的先例。
- 兩個 ⚠(不計入下面的條數):
  - C# 的「沒檢查到」不走誠實層的格子(`_codeloop_unseen_step`,`scripts/lumos:88142` 一帶),改由 `_cl_say_lint_guard_notes` 印(`:89641`)。這個函式本來就印作弊比對自己的提醒,所以我判為對齊。但誠實層的三格(選擇點、作弊比對、新增告警閘)各印各的,C# 變成例外,請編排者確認這是有意的。
  - C# 讀檔走 `_nodehome_cat_blobs_capped`,Kotlin 走 `_tg_read`。選擇點用的是前者,計劃也寫了嚴格解碼的理由,我判為對齊。

**2. 命名與格式:大致對齊。**
- 測試名 `t_tq_guard_cs_*` 對齊既有的 `t_tq_guard_*`(32 支)。
- 原因代碼 `cs-*` 用 kebab,規則仍用 `tq/`,規則代號 `tg-*`。`tg-constraint` 在 YAML 裡寫死 `Assert.That`,但 `csharp-choice` 的 `api.yml` 也有寫死名字的先例,所以不報。
- 暫存檔與規則包的目錄名對齊 `csharp-choice` 的 `rules-syntax` 與樣本標記格式。
- 原因代碼是機器可讀的字串,鄰居(`_unseen_files`)用的是短句。這沒有可對的先例,標 ⚠,不硬判。
- 偏的地方見 F3,另有輕微的命名不一致:`_TG_WHY_CS` 是後綴,`_TG_CS_RULE_LEVELS`、`_TG_CS_SHARE` 是前綴。我併進 F2。

**3. 第二種做法:有兩處。**
- 提醒清單與逐規則分級表(`notes`、`_TG_CS_RULE_LEVELS`):Kotlin 沒有逐規則決定擋或提醒的做法,沒有可對的鄰居,標 ⚠。
- 屬性名判法:正則只經 `_cs_test_attr_pattern()`。化簡函式只比自己列的非測試屬性名,r3 已寫明,符合編排者前提,不報。
- 暫存目錄殘骸清理是第二套,見 F1。
- 規則說明表是第二張,見 F2。
- 樣本自檢是第二個讀取點,見 F4。

**4. 落點:大致合理,有一個提醒。**
- 規格閘(300 行、160KB)本來就擁有選擇點掃描,放共用掃描器的新參數合理。
- test-guard(58 行、19.7KB,責任範圍含「接進新增告警閘那一層與關閘留帳」)放彙總事件合理。
- pitfalls-code-loop(371 行、112KB,沒有責任範圍)放誠實層改口,計劃已先替它補責任範圍,合理。
- test-quality-cli 管標準文件 `test-quality-standard.md`,放標準文件的 C# 小節合理。
- pitfalls-lint-adapter 放 `_lint_new_clean_stale` 的說明可以。只是目前沒有任何節點寫到這個函式,F1 處理後要連同 `_isolated_worktree_sweep` 的歸屬一起寫明。
- `Systems/csharp規則包` 目前責任範圍只管選擇點規則包。計劃要放寬它,並把 `csharp-test-guard` 各檔列進 `about_code`。計劃也寫了「照 `kotlin規則包` 一篇管兩個規則包」,但 Kotlin 沒有 test-guard 規則包,這一篇沒有先例可對。這點請編排者留意,不計入條數。

## 不對齊的條目

F1. 系統暫存區目錄的殘骸清理多了第三套
severity: major
blocking: 是 — 同樣的「清系統暫存區同前綴、超過一天的目錄」已經有 `_isolated_worktree_sweep(repo, prefix)`,計劃另在 `_lint_new_clean_stale` 開前綴元組加新分支,接手的人要在兩套之間猜。
引句:「認得的前綴放在一個前綴元組常數(例如 `_LINT_NEW_STALE_TMP_DIRS`)」
- 既有的 `_isolated_worktree_sweep` 掃的就是系統暫存區同前綴目錄,時限用 `_ISOLATED_WT_STALE_SEC`,等於 `_LINT_NEW_STALE_SEC`,註解說「規則借 `_lint_new_clean_stale`」。`lumos-ckshard-` 呼叫它時還註明「不另寫掃描」。
- 計劃全文沒有提到這支函式。
- 呼叫點在「C# 掃描入口開暫存夾之前」,跟 `_isolated_worktree_sweep` 的用法同形,所以不需要新分支。建議 C# 入口與綁定測試那份各呼叫 `_isolated_worktree_sweep(rr, <前綴>)`。
- 前綴要有具名常數,鄰居有 `_FIX_CHECK_PREFIX`、`_LINT_PROJECT_WT_PREFIX`。計劃只寫「例如 `lumos-tg-`」,同一個字串會同時出現在掃描參數與清理元組。
- 同一個入口開了兩個暫存目錄(樣式檔一個、掃描一個)。掃描目錄登記進 `_LINT_WT_REG["work"]`,樣式檔目錄只靠 `with` 與一天後的清理,收尾政策不一致。
- file: `scripts/lumos:29207`(`_isolated_worktree_sweep`)、`:46935`(`_ISOLATED_WT_STALE_SEC`)、`:47556`(`_lint_new_clean_stale`)、`:86568`(既有呼叫點)

F2. 規則說明另開 `_TG_WHY_CS`,又多一張表加一條退回查法
severity: major
blocking: 是 — 一個規則代號的說明現在有兩張表和一條「先查新表、再退回舊表」的鏈,還要讓 `tq_wiring_problems` 認兩張表的聯集。
引句:「C# 的說明表另開 `_TG_WHY_CS`」
- 專案裡「依語言變化的資料」的慣例是一張以語言為鍵的表(`_CHOICE_LANGS`)。同一份計劃的分級表用 `(語言, 規則)` 當鍵,說明表卻另開一張平行的 `_TG_WHY_CS`。同一份計劃對同一類資料用了兩種形狀。
- 理由只寫「`_TG_WHY` 的鍵不改、既有讀者照舊」,這是為了方便,不是約束。
- 命名上 `_TG_WHY_CS` 是後綴,`_TG_CS_*` 一族是前綴。
- 建議做法:用同一個查法函式,並讓鍵帶語言,或把 C# 版放進同一張表。
- file: `scripts/lumos:58299`(`_TG_WHY`)、`:58328`(`_tg_cand` 第一行直接 `_TG_WHY[rule]`)、`configs/ast-grep/kotlin-android/check.py:725`(`tq_wiring_problems`)、`cdd0f361d:scripts/lumos:84246`(語言表)

F3. 事件種類的命名跟同一個閘的鄰居不同
severity: minor
blocking: 否 — 結構對(走既有分流、`_gate_event_fit`),只是種類字面不跟鄰居。
引句:「kind 取能看出是擋下的名字,不沿用 r1 的 `guard-run`(那個名字留給下一種)」
- `lint-new` 這個閘現有的種類都是不帶前綴的單詞:`warned`、`no-baseline`、`relax-deferred`、`skipped`、`waived`,度量讀取器的 `_SLOT_METRIC_KINDS` 也用 `blocked`、`warned`。
- 計劃新增 `guard-blocked`、`guard-run`,是帶前綴的新形狀。
- 另外,warn 模式的作弊候選現在已經會記一筆 `warned`,C# 再記 `guard-run`,同一件事記兩筆。計劃寫了舊的那筆「照舊留著不動」,但沒說兩筆的分工,接手的人會猜。
- file: `scripts/lumos:47759`、`:47786`、`:48291`、`:4967`

F4. 規則包樣本自檢另寫一個讀標記的專用測試
severity: minor
blocking: 否 — 結構沒有另開路,只是沒有點名要重用現成的讀取函式。
引句:「自檢用專用測試讀這些標記,不掛 `check.py --choice-pack`」
- 選擇點那批的 `check.py` 已經有可帶樣本目錄與副檔名的標記讀取函式 `_choice_sample_marks(samples_dir, ext)`,和 `choice_sample_problems(sg, tables, rules_dir, ext, strict)`。
- 計劃不掛 `--choice-pack` 的理由(綁型錄)只擋得住後者。計劃沒有寫專用測試要不要重用前者。
- 若重寫一份,會多一個解析 `// HIT`、`// MISS` 的地方。
- file: `cdd0f361d:configs/ast-grep/kotlin-android/check.py:1704`、`:1724`

## r3 折入差異有沒有新引入第二種做法

- `pack_cfgs`:沒有新增第二個決定處,對齊。
- `tg-constraint`:不是第二種做法,它只是 `tg-call` 在另一個範圍的補充,對齊。
- 兩本帳的事件分流:用的是既有的 `_GOV_LOCAL_PAIRS`,結構對齊,只有種類命名偏離(F3)。
- `_TG_WHY_CS`:是新引入的第二種做法(F2)。
- 前綴元組分支:是新引入的第二種做法(F1),r3 才加。

子一範圍:無。

不對齊共 4 條,其中 major 2 條
