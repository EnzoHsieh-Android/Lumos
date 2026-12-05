severity: major

我只查了設計的退版面和新舊版混用,各節點下面各寫一句「不影響」或指出的洞。下面每條都附 spec 引句和程式佐證。

**入口與出口總表(非綠結果時使用者的出口,以及退版後還在不在)**

| 入口 | 非綠結果 | 出口 | 退版後 |
|---|---|---|---|
| 整專案命令的新增告警 | 擋下 | `lint-waive <指紋>`,出口只認指紋 | 還在,舊版也能寫放行檔 |
| `budget` | 擋下 | 只有改 `lint_new.budget_sec` 或 `LUMOS_SKIP_LINT_NEW=1`,擋下訊息沒印(見 F4) | 入口消失,出口不需要 |
| `env` | 自動放行並記帳 | 不需要出口 | 同上 |
| `uncovered` 與 `not-checked` | 不擋 | 不需要出口 | 狀態名與理由句留在治理帳 |
| `.lumos/lint-project.json` | 舊版整支忽略 | 無,舊版不報任何訊息 | 見 F1、F2 |
| 已抑制不算、`threading` 型樣 | 不用宣告就生效 | 無 | 隨提交還原,已抑制恢復算告警,出口是 `lint-waive` |

**F1:退版後已加宣告的消費專案是靜默放行,spec 寫成「不用跟著改」**

severity: major

blocking: 是。不改的話,實作者會把「退版後 C# 完全不查」當成零代價,回退節也就沒寫消費專案要補哪一步。

- spec 段落:〈回退〉。
- 引句:「已經加了宣告的消費專案不用跟著改,只是那道檢查不再跑」
- 問題:〈範圍〉第 10 點叫人把 `.lumos/lint.json` 的 `dotnet build` 那行改掉。照著改的專案,退版後 `.lumos` 底下只剩整專案宣告檔。舊版對這種專案沒有任何聲音,只回退出碼 0。
- 回退節沒有叫消費專案把那行寫回 `.lumos/lint.json`。
- file: `scripts/lumos:47220-47222`。舊的 `_lint_new_declared` 只看 `lint.json` 與 `lint-deps.json`,所以回 `no-config`。
- file: `scripts/lumos:47234`。專案若還有別種語言的宣告,改到 `.cs` 時走 `no-files`,結果一樣。
- file: `scripts/lumos:44773-44778`。`no-config` 的退出碼是 0,只多印一段說明。
- file: `scripts/lumos:45628-45631`。舊的 `cmd_lint_check` 遇到沒宣告就回 0,連 `--json` 都寫 `declared:false`。
- file: `scripts/lumos:86745-86748`。舊的 `_unseen_lint_seen` 只讀 `lint.json`。「新增告警閘沒看 .cs」那一行,只在專案宣告了測試平台時才唸。
- 具體後果:退版當天,所有靠整專案宣告檔擋 C# 的專案,告警閘靜默失效,而且沒有一條訊息說是退版造成的。
- 需要補的步驟:回退節加一條「消費專案若已刪掉 `lint.json` 的 `dotnet build` 行,把它補回去;補回去前 C# 沒進閘」。

**F2:新舊版混用沒有任何機械訊號,「本機新、CI 舊」是常態**

severity: major

blocking: 是。同一份根因,spec 只用一句「沒有機械檢查版本是否夠新」帶過。

- spec 段落:〈不做〉。
- 引句:「舊版工具(本機、專案內附、CI 任一處)遇到整專案宣告檔會整支忽略、不報錯也不跑」
- file: `.github/workflows/ci.yml:322`。CI 跑的是 repo 內附的 `python scripts/lumos code-loop check`。消費專案內附的版本會停在舊日期,spec 自己也寫 LandmarkMember 停在 2026-08-17。
- 情境一:本機新、CI 舊。本機擋、CI 靜默放行(走 F1 那條 `no-config` 或 `no-files`),兩邊結論不一致,沒有人被告知。
- 情境二:本機舊、CI 新。CI 在遠端擋下,本機舊版重現不了。
- 出口:`lint-waive <指紋>` 與工具版本無關(file: `scripts/lumos:45837-45880`,只寫放行檔),所以出得去。只是使用者要先讀懂為什麼本機沒擋。
- 需要補的做法:本機新版在推送前,若偵測到 `.lumos/lint-project.json` 存在而專案內附的 `scripts/lumos` 沒有 `_lint_project_load`,就印一行警告。新版在本機跑,看得到內附副本,這件事做得到,不必靠舊版配合。

**F3:退版後留下的殘骸沒人收**

severity: minor

blocking: 否。只是磁碟與登記殘留,不影響判定。

- spec 段落:〈實務隱患〉資源。
- 引句:「由下一次整專案命令開跑前的殘骸清掃(同前綴、超過一天)收」
- file: `scripts/lumos:29005-29010` 與 `scripts/lumos:29049-29056`。`_isolated_worktree_sweep` 只在 `_isolated_worktree(..., sweep_repo=…)` 建樹前呼叫,而且只清傳進去的那個前綴。
- 退版後 `lumos-lintproj-` 這個前綴再也沒有程式碼會呼叫清掃。被 SIGKILL 留下的資料夾(含整棵樹與 bin/obj 建置輸出)留在系統暫存區。消費專案 `.git/worktrees` 裡的登記也沒人 `prune`。
- 〈回退〉節沒有一次性清理步驟。

**F4:`budget` 擋下沒有印出口**

severity: minor

blocking: 否。出口存在,只是訊息沒講,可以事後補。

- spec 段落:〈驗收條款〉S4。
- 引句:「第一邊跑完後剩餘時間不足保底秒數時 應 同樣記 `budget`」
- file: `scripts/lumos:87941-87948`。`_cl_say_lint_next` 只對 `guard` 類印 `LUMOS_SKIP_LINT_NEW=1 git push`。`budget` 類走 `_lint_new_block_bits`(file: `scripts/lumos:46968` 一帶),只印「N 條命令因為時間預算沒跑到」。
- 逾時那條 `env` 的 `detail` 有寫「可調 lint_new.budget_sec」,`budget` 擋下沒寫,但它是會擋人的那一種。
- 預設總預算 300 秒、單條保底 30 秒(file: `scripts/lumos:46411-46412`)。專案很大或冷快取時,第一邊吃太久,第二邊會被擋,使用者看不到出路。

**F5:退版本身要簽章,無人值守時退不了**

severity: minor

blocking: 否。只影響退版的速度,不影響設計對錯。

- spec 段落:〈回退〉。
- 引句:「測試總檔是錨點檔,實作與還原都要 `lumos anchor approve`」
- 簽章要使用者在對話裡核可。出事時只能等人,spec 沒給應急路徑。
- 這個我是靠記憶裡「簽章走對話核可」那條推的,沒另外查程式。

**其他已查、無 finding 的項目**

- 放行紀錄:放行檔以指紋為鍵,`_lint_waivers_parse` 只認 `key` 欄(file: `scripts/lumos:46916-46931`)。新版寫的放行舊版讀得懂,spec 說的新舊版互讀無礙成立。
- 治理帳:新增告警閘的事件是 `(種類, 說明)` 兩欄,說明截 120 字(file: `scripts/lumos:86884`)。含「整專案命令」的理由句舊版當自由文字讀,不會壞。
- `_lintcheck_validate` 多擋 `{LINT_SARIF_DIR}`:退版後舊版根本不會看到這種宣告,因為那個寫法本來就被新版擋掉。
- 已抑制不算、`threading` 型樣:退版後方向是變嚴,出口是 `lint-waive`,不會卡死。
- 守衛面(測試路徑樣式):這份計劃把 C# 測試路徑認法移到第 3 層,沒動 `_stack_changed_ok`,沒有原本會被檢查的檔變成不檢查。已讀,無 finding。

**計劃牽連節點**

- `Systems/pitfalls-code-loop`:不影響。我查到的 RULE 都是審查席範圍與資安席的口徑,沒有合約行(INVARIANT)會被這份設計破壞。
- `Systems/pitfalls-lint-adapter`、`Systems/lint-declaration-health`、`Systems/linter精選目錄`:不影響。這三篇沒有 INVARIANT 或 RULE 行。我沒讀全文,只 grep 了這兩個標記,所以「不影響」只限於合約行。
- 這份設計新增的是平行入口,舊的檔案命令路徑照舊(S2 最後一句釘住),所以沒有破壞既有宣稱的行為。

**總結:** 最嚴重是 major,共 5 條 finding,blocking 共 2 條(F1、F2)。

臨時目錄我沒建,所以沒有要刪的東西。
