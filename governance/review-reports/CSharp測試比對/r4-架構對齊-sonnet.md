severity: minor

審的範圍是 r4 折入差異。四件收回既有做法的折入,我都對照程式碼驗過,全部成立。差異沒有新引入第二種做法,只有四條 minor 的對齊問題,沒有 major。

## 先驗收上一輪四件折入

- **殘骸清理**:成立。主線已有 `_isolated_worktree_sweep(repo, prefix)`(`scripts/lumos:29207`),時限常數是 `_ISOLATED_WT_STALE_SEC`(`scripts/lumos:46935`),別處也這樣用(`scripts/lumos:29156`、`scripts/lumos:86568` 的 `"lumos-ckshard-"`)。折入後沒有擴 `_lint_new_clean_stale`(`scripts/lumos:47556`),也沒有前綴元組。選擇點那批的 `lumos-choice-` 目錄本來沒人清,這份是新增清理,不是另起一套。
- **C# 說明併回 `_TG_WHY`**:大方向成立。`_TG_WHY`(`scripts/lumos:58299`)是單一表,`_tg_cand`(`scripts/lumos:58328`)第一行直接 `_TG_WHY[rule]`,所以四條 C# 專用規則加成新列是對的。放文字的位置另見 F1。
- **事件名**:成立。`blocked` 在 `check-r`、`check-j`、`canary` 都是 `hard=True`(`scripts/lumos:2555`、`scripts/lumos:4155`、`scripts/lumos:20634`)。lint-new 鄰居的 `warned`、`waived`、`skipped` 都是單詞過去式(`scripts/lumos:47759`、`scripts/lumos:46303`)。`noted` 全專案沒有重名。`extra.scope` 有先例(`scripts/lumos:46303`),`_gate_event_fit` 也有先例(`scripts/lumos:83678`、`scripts/lumos:88740`),`_GOV_LOCAL_PAIRS` 是 (閘, 種類) 白名單(`scripts/lumos:1638`),加一對 `("lint-new","noted")` 形狀一致。
- **樣本自檢重用 `_choice_sample_marks`**:成立。`csharp-choice` 那批的 `configs/ast-grep/kotlin-android/check.py` 在 `cdd0f361d` 有 `_choice_sample_marks(samples_dir, ext=…)`(約第 1704 行)。標記正則 `[\w -]+?`(約第 1459 行)認得 `tg-call` 和 `syntax-error`。主線(l3)現在只有單參數版(`configs/ast-grep/kotlin-android/check.py:1658`)。計劃已把它列進〈落地順序〉的依賴,對。

## 四問

**1. 分層與依賴方向:對齊。**
- 規則包放 `configs/ast-grep/csharp-test-guard/`,結構照鄰居 `csharp-choice`(`sgconfig.yml`、`rules-*`、`samples/`)。
- 掃描共用 `_choice_scan*`,只加選填參數、預設照舊,選擇點呼叫端不動。
- 判讀留在 `scripts/lumos`。
- 候選走 `_tg_cand`,放行走 `lint-waive`,閘走 `_lint_new_guard` 與 `_codeloop_lint_new_step`,沒有另開閘。
- 訊息經 `_cl_say_lint_guard_notes` 與 `_cl_say_lint_block`,走既有出口。
- 暫存夾登記 `_LINT_WT_REG["work"]`,跟 `_choice_scan` 同款。
- 本輪折入沒有跨層直呼。
- 屬性名:唯一一處提到屬性名判法的折入是樣式檔那條,仍只經 `_cs_test_attr_pattern()` 與 `_CS_TEST_ATTR_NAMES`。`tg-call` 的斷言頭清單不是屬性名,不受那條前提管。

**2. 命名與格式:對齊。**
- `_TG_CS_TMP_PREFIX` 跟 `_FIX_CHECK_PREFIX = "lumos-fixcheck-"`(`scripts/lumos:24233`)、`_LINT_PROJECT_WT_PREFIX`(`scripts/lumos:47077`)同形,屬 `_TG_CS_*` 一族。
- `_TG_CS_CALL_HEADS` 同族。
- 查法函式名 `_tg_why`、`blocked`、`noted` 都跟鄰居同形。
- 規則代號 `tg-` 與 `syntax-error` 沿用選擇點的 `_CHOICE_SYNTAX_RULE` 做法。
- 新增的 REVISIT 行(ast-grep 文法、八成門檻重定)格式照規。

**3. 第二種做法:折入本身沒有,留兩處小分岔。**
- 提醒清單、原因代碼、分級表、截止時間都是沿用或單一表,沒新增平行機制。
- 放行率分子的判法等價於 `_lint_waiver_ai_unacked`(`scripts/lumos:46177`):`origin` 不是 `ai`,或 `acked` 為真,缺欄當人放。這是寫了一遍謂詞,沒有另立口徑。
- 剩下的分岔是 F1(說明文字的放置)、F2(斷言頭兩份拷貝)、F3(兄弟計劃的清理)。

**4. 落點:大致合理,有一處說明落點不穩(F4)。**
- 大小:`Systems/test-guard` 約 19.7KB,負責範圍已含「接進新增告警閘的那一層與關閘留帳」,放彙總事件合理。
- `Systems/規格閘` 約 161KB,`_choice_scan` 本來就在它三處提到,新增的選填參數放這裡跟既有位置一致。這篇已經是巨型節點,可以留意,但不是本輪新問題。
- `Systems/pitfalls-code-loop` 約 112KB,沒有負責範圍,計劃已寫「先補負責範圍」。
- `Systems/csharp規則包` 約 11.7KB,只在選擇點那批(`cdd0f361d`)存在,計劃寫的是放寬責任,合理。

## 不對齊項

F1. C# 版說明文字放進函式本體,不在 `_TG_WHY` 模組表
severity: minor
blocking: 否 — 結構是單一入口、對的,只有文字放的位置跟鄰居的模組層表格慣例不同
引句:「C# 版文字寫在這個函式裡,不放模組層的第二張表,沒有別的讀者」
佐證:file: `scripts/lumos:58299`、`configs/ast-grep/kotlin-android/check.py:731`
- 鄰居的說明文字都在模組層常數,`tq_wiring_problems` 靠 `getattr(lumos, "_TG_WHY")` 逐條驗規則 id 有沒有說明。
- 共用代號的 C# 版文字藏在函式裡,沒有任何東西能列舉它們。某條規則漏寫 C# 版時,會無聲退回 JUnit 用語的 Kotlin 版。
- 「沒有別的讀者」只對現狀成立,日後想驗 C# 版說明有沒有齊就沒有入口。
- ⚠ 專案沒有「依語言取說明」的先例,這點交編排者裁。

F2. 斷言頭清單與前綴容忍在 Python 與 YAML 各有一份
severity: minor
blocking: 否 — 有機械的一字不差測試守著清單,不是無人看管的第二套
引句:「規則包是靜態 YAML、讀不到 Python 常數,所以組出的正則寫進」
佐證:file: `configs/ast-grep/csharp-choice/rules-choice/api.yml:9`(`cdd0f361d`)
- 鄰居 `csharp-choice` 的呼叫名正則只存在 YAML,Python 不重做一份。
- 這份讓 `_TG_CS_CALL_HEADS` 常數與 YAML 的 `constraints` 正則同時存在,「去 `global::`、去命名空間前綴」的容忍也在 Rust 正則與 Python 正規化各做一次。
- S3 只比清單字面一字不差,沒比兩邊容忍行為是否等價。
- 計劃同一節仍寫「怎麼判留在 `scripts/lumos` 一個地方」,跟 `tg-call` 的篩選正則已在 YAML 裡這件事自相矛盾。
- ⚠ 鄰居的做法是把判斷正則放 YAML,所以這份的「單一處」原則本身就跟鄰居不一致。

F3. 兩份兄弟計劃落地後會有兩種殘骸清理做法
severity: minor
blocking: 否 — 這份已用既有函式,分岔在另一份計劃,而且這份已註明「各自呼叫、互不相依」
引句:「那份現在的寫法仍是擴充 `_lint_new_clean_stale` 認結果夾前綴,這份不改它」
佐證:file: `scripts/lumos:47556`、`scripts/lumos:29207`
- 〈綁定測試讀結果檔〉計劃仍寫擴充 `_lint_new_clean_stale` 加系統暫存區目錄分支與前綴元組。兩份都落地後,同一個「清系統暫存區同前綴舊目錄」的需求會有兩條機制。
- 這份把「要不要改」丟給那份自己的審查。
- 建議編排者在那份的審查時要求它也改呼叫 `_isolated_worktree_sweep`。
- 那份〈落地順序〉裡「先落地的那份建前綴元組」的說法也已過期,要一起改。

F4. 暫存夾清理的說明落點在 `Systems/pitfalls-lint-adapter`,不穩
severity: minor
blocking: 否 — 只是說明落點,不影響程式結構
引句:「C# 比對的暫存夾也走 `_LINT_WT_REG` 的 `work` 槽、殘骸改由 `_isolated_worktree_sweep(repo, _TG_CS_TMP_PREFIX)` 收」
佐證:file: `docs/lumos-toolchain-knowledge/Systems/pitfalls-lint-adapter.md:7`、`docs/lumos-toolchain-knowledge/Systems/guard-kill.md:93`
- `pitfalls-lint-adapter` 的負責範圍是檢查工具那一半,明寫「不負責作弊比對的規則與它接進閘的那一層」。
- 在 `Systems/` 下搜 `LINT_WT_REG`、`_isolated_worktree_sweep`、`_lint_wt_reap` 都沒有命中。計劃說的「`_LINT_WT_REG` 收尾的說明在那篇」找不到對應文字。
- `_isolated_worktree_sweep` 已記載的家是 `guard-kill` 與〈代碼審修正關卡〉,後者寫著「修正關卡會在開頭清掉同前綴、超過一天的殘骸」。
- 同一份計劃另有一句把「C# 入口呼叫殘骸清理的時機與前綴常數」寫進 `Systems/test-guard`,清理說明被拆成兩處。
- 建議只寫進 `Systems/test-guard` 那一處,再用 `SEE:` 連到 guard-kill 與〈代碼審修正關卡〉。

## 子一範圍
無。本輪折入沒有碰到共用清單那份已定案的效能形狀。

不對齊共 4 條,其中 major 0 條
