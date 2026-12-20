severity: major

我只讀了 repo,沒有建暫存目錄,所以沒有東西要刪。

## 問 1 分層與依賴方向:對齊

- **接的位置一樣。**
  - 既有做法:單一測試判讀都掛在 `_tg_fn_findings`(file: `scripts/lumos:70086`)。沒斷言和 catch 沒 fail 兩條直接用 `f` 呼叫;其餘四條走 `(kf, spans)` 迴圈。規則 id 收進 `_TG_SINGLE_VERSION_RULES`(file: `scripts/lumos:69826`),紅燈版鏈靠 `single=False` 加這個常數過濾(file: `scripts/lumos:70490`)。
  - 計劃做法:新增判讀函式、`_tg_fn_findings` 呼叫它、id 收進同一個常數、經 `_tg_cand` 產候選(file: `scripts/lumos:69574`)。
- **沒有跨層直呼。** 切斷言沿用 `_tg_statement_spans`(file: `scripts/lumos:69080`),括號配對沿用 `_rg_bracket_map`(file: `scripts/lumos:65822`),文字基底用 `mbody`,跟 `_tg_catch_no_fail`(file: `scripts/lumos:69342`)同一套。
- **「明確失敗」不算第二套判讀。** `_TG_ASSERT_RE` 本來就收 `fail(` 和 `throw AssertionError`(file: `scripts/lumos:69061`),所以計劃的明確失敗只是 spans 的子集。
- **文件位置對齊。** 「抓什麼/抓不到」進 `test-quality-standard.md`〈推送前的防竄改檢查〉,跟 `_TG_LIMITS`(file: `scripts/lumos:70505`)逐字同步,既有就是這樣。型錄補在 TEST-39~42 之後(file: `skills/kotlin-idioms/checks-catalog.md:687-690`)。T4 的覆蓋統計加在原本那一節。
- **一個不對齊(minor):C# 那句放在「抓不到」之外。**
  - 既有:同一個限制已經寫在「抓不到」裡(file: `skills/lumos-project-notes/commands/test-quality-standard.md:39`;`_TG_LIMITS` 第一項,file: `scripts/lumos:70505`)。
  - 計劃:另起一個項目放 C# 的那句,等於同一類限制有兩個放法。
severity: minor
  - blocking: 否
  - 引句:「「抓不到」之後另起一個項目寫 C# 那一句(〈範圍〉第 8 項),不放進「抓不到」裡」

## 問 2 命名與錯誤處理:大致對齊,兩條小不一致

- **對齊的部分。**
  - 規則 id `tq/conditional-assert` 是 kebab-case,跟 `tq/dangling-assert` 一類一致。
  - 身分 `函式鍵 + \x00 + conditional` 有先例,`tq/not-run` 的 private 那半就用固定字(file: `scripts/lumos:70094`)。
  - 型錄 TEST-43 的通電批次寫法同 TEST-39~42。
  - 範本內性質名 `C01_…` 和 `L00_…` 同形;`MinHits` 是 PascalCase,跟 `Iter`、`Tolerance` 同。
  - `t_csharp_t5_concurrency_shape/_dotnet` 跟 `t_csharp_t4_recon_shape/_dotnet`(file: `scripts/test_lumos.py:128564`、`scripts/test_lumos.py:128625`)同形。
- **實跑開關名不對齊(minor)。**
  - 既有:開關用主題命名,`LUMOS_RECON_DOTNET`(file: `scripts/test_lumos.py:128625`)和 `LUMOS_ARCH_DOTNET`,各 3 處。
  - 計劃:T5 用節號 `LUMOS_T5_DOTNET`,出現第三種命名。
severity: minor
  - blocking: 否
  - 引句:「當 C# 範本 T5 實跑(設 `LUMOS_T5_DOTNET=1`)」
- **測試名自成一組(minor)。**
  - 既有:上一批四條規則各有一支 `t_tq_guard_<規則>`,另外共用 `t_tq_guard_new_rules_why_and_waive`(file: `scripts/test_lumos.py:139655`)、`t_tq_guard_new_rules_large_input`(file: `scripts/test_lumos.py:139690`)、`t_tq_guard_rb_chain_skips_single_version`(file: `scripts/test_lumos.py:139642`),把放行、大輸入、紅燈版鏈集中在共用測試裡。
  - 計劃:另開 `_gate`、`_large_input` 兩支專屬的,沒有接進共用那幾支。
  - 結構還是對的,只是共用測試不會涵蓋新規則,之後要維護兩處。
severity: minor
  - blocking: 否
  - 引句:「這條規則的耗時應不超過同一輸入上 `_tg_functions` 耗時的 3 倍(另有 0.5 秒下限),不丟例外」

## 問 3 第二種做法:一條 major

- **Kotlin 範本小節不照既有結構(major)。**
  - 既有:T4 的組成是 `### 測試:<版本>`、`### 好寫法`、`### 壞寫法:<規則> …`,最後 `### 紅綠矩陣`(file: `skills/kotlin-idioms/test-templates.md:2555`、`skills/kotlin-idioms/test-templates.md:2849`、`skills/kotlin-idioms/test-templates.md:3004`)。檔頭規定每一格都實跑(file: `skills/kotlin-idioms/test-templates.md:3`)。測試也卡矩陣列,例如 T4 要有「沒加鎖 … 斷言紅」那一列(file: `scripts/test_lumos.py:143604`)。
  - 計劃:在 T4 加一個〈並行請求每筆回應都要歸類〉小節,沒有〈測試〉、〈壞寫法〉、〈紅綠矩陣〉列。實跑證明只放在 S13 的 `[manual:]`,結果寫進驗證紀錄。
  - 這會讓 Kotlin 範本多出一種「只有說明、矩陣沒列」的小節。
  - 建議:照〈測試:…〉、〈壞寫法:…〉、矩陣列補齊;或明說這是「寫法說明」小節並把它排除在矩陣規矩之外(這樣就得開例外,不推薦)。
severity: major
  - blocking: 是
  - 引句:「T4〈HTTP 邊界〉加一小節〈並行請求每筆回應都要歸類〉」
- **C# T5 的形狀沒寫清楚(minor)。**
  - 既有:T4 有〈抓什麼、不抓什麼〉、使用前提、三個圍欄、〈怎麼證明它有用〉。有入口:SKILL.md 指過去(file: `skills/csharp-idioms/SKILL.md:112`),檢核題 `cs-ledger`、`cs-recon` 的題目原文指過去(file: `scripts/lumos:49337`)。檔頭第 5 行還逐節交代 T3、T4 不是資安範本(file: `skills/csharp-idioms/test-templates.md:5`)。實跑也有固定接法:夾具加 `_cs_restore_build` 加 `_kt_fence_blocks`,另有 `_t4_section`/`_t4_shape_problems`(file: `scripts/test_lumos.py:128564`)。csharp規則包記過「另寫一套子程序封裝會成第二種做法」(file: `docs/lumos-toolchain-knowledge/Systems/csharp規則包.md:152`)。
  - 計劃:T5 只寫「同步起跑、歸類、兩種壞法」,沒說誰指向它(`cs-dedupe` 題?SKILL.md?)、沒更新檔頭那段、沒說實跑與形狀檢查是重用 T4 那套輔助還是另寫。
  - 只要寫明這三點就不會變成第二種做法;不寫就有長出第二套實跑接法的風險。
severity: minor
  - blocking: 否
  - 引句:「新增 T5「並行請求的回應歸類」:同步起跑(`Barrier` 或 `TaskCompletionSource`)送 N 個請求」

## 問 4 落點合不合理:合理,一個 ⚠ 交編排者

- **三個落點都合理。**
  - `Systems/test-guard` 只有 65 行、管 1 支檔,負責範圍就是各條 `tq/` 規則與指紋。
  - `Systems/kotlin規則包` 有 173 行,about_code 已含 `checks-catalog.md` 和 `test-templates.md`(file: `docs/lumos-toolchain-knowledge/Systems/kotlin規則包.md:12`、`docs/lumos-toolchain-knowledge/Systems/kotlin規則包.md:14`)。
  - `Systems/csharp規則包` 有 219 行,T4 的 WHY 本來就記在這裡(file: `docs/lumos-toolchain-knowledge/Systems/csharp規則包.md:151`)。
  - 不需要另開新篇,三篇的體量也都沒到要拆的程度。
- **⚠ 範圍 3、4 的文件沒有明確的家。**
  - 計劃改了 `skills/lumos-project-notes/reference.md`、`commands/test-quality-standard.md`、`commands/03-寫回圖譜.md`,但 `lands_in` 沒列任何對應節點。
  - 我用 `grep "^  - <路徑>"` 掃 `Systems/*.md`,這三支檔都沒找到 about_code 登記,只找到 `lumos-design-loop/templates.md` 掛在「每輪修補差異派工」。
  - 這可能是我的查法漏了(家用別的欄位登記),我不硬判。
  - 若確實沒家,依專案規則 5(改到的每支檔都得先有家),編排者要決定:補家,還是把這幾處說明寫進 `Systems/test-guard`。

不對齊共 5 條,其中 major 1 條

相關檔案(絕對路徑):
- /Users/enzo/orca/workspaces/lumos-toolchain/sailfish/governance/review-reports/測試訊號三條補強/r1-snapshot.md
- /Users/enzo/orca/workspaces/lumos-toolchain/sailfish/scripts/lumos
- /Users/enzo/orca/workspaces/lumos-toolchain/sailfish/scripts/test_lumos.py
- /Users/enzo/orca/workspaces/lumos-toolchain/sailfish/skills/kotlin-idioms/test-templates.md
- /Users/enzo/orca/workspaces/lumos-toolchain/sailfish/skills/csharp-idioms/test-templates.md
