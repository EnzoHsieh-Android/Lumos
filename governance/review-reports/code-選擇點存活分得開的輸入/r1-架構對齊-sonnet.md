severity: minor

我只看一件事:這份改動的寫法跟專案既有的是否一樣。結論是幾乎全部對齊,只有一條 minor。

## A1 感染觀測自己手寫一份「HEAD 有沒有變」的 git 呼叫,同檔已有 `_git_head`
severity: minor
blocking: 否
file: `scripts/lumos:83060`(`_ChoiceKillRun._infect_head_moved`)

- **這次的寫法**:`_infect_head_moved` 直接用 `subprocess.run(["git","-C",rr,"rev-parse","HEAD"], timeout=30)` 讀 HEAD,另一次讀 `self.head` 再比對。
- **既有做法在哪**:file: `scripts/lumos:22409`。`_git_head(repo_root)` 是專案讀 HEAD 的共用函式,讀不到回空字串,`scripts/lumos:24294`、`scripts/lumos:24394`、`scripts/lumos:22655` 等處都用它。
- **差別**:新寫法多了 timeout,也把 `self.head` 一併解成完整 sha。`_git_head` 沒有 timeout。這是第二份「讀 HEAD」的寫法,但讀不到就判「變了」的語意跟既有一致,所以只算 minor。
- **失敗場景**:舉不出會做錯的輸入。風險只在以後兩份寫法會各改各的。
- **建議**:`_git_head(self.rr)` 與 `self.head` 比對就夠。若要保留 timeout,改去擴充 `_git_head`,別在呼叫端另寫。

引句:「now = subprocess.run(["git", "-C", str(self.rr), "rev-parse", "HEAD"], capture_output=True, text=True, timeout=30).stdout.strip()」

## 對照紀錄(不是發現)
以下各項我都對照了既有程式碼,判為一致:

1. **`_KillCompileCore` 有被兩邊共用,行為不變。**
   - `_KillCompile` 與 `_InfectCompile` 都繼承它,共用 `compile`、`apply_compile`、`restore`、`suspects`。
   - 舊的 `restore` 訊息「合批編譯檢查還原…」由 `what` 屬性接上,字面不變。
   - `_KillCompile.run` 仍自己設 `t0`。
   - 搬走的 `apply_compile` 在 `keep=False` 時,路徑與原本逐行相同。
   - 引句:「class _KillCompile(_KillCompileCore):」
2. **`_kill_merge_pre` 判斷順序沒變。**
   - `_kill_merge_ready` 原本是:名稱檢查、讀結果檔的模組、結果資料夾、指令過長,最後才判「合併道不足 2 支」。新版呼叫順序相同。
   - 回給 `_kill_merge_off` 的原因字串逐字相同。
   - 引句:「pre, why = _kill_merge_pre(c, shape, methods)」
3. **`_kotlin_str_lit` 兩邊共用,輸出與原寫法等價。**
   - 架構範本的 `SCOPE_LIST` 改呼叫它,輸出等同原來的 `json.dumps(...).replace("$","\\$")`。
   - 我在 repo 裡找不到另一個 Kotlin 字串跳脫函式,所以沒有第二種做法。
   - 引句:「"SCOPE_LIST": ", ".join(_kotlin_str_lit(s) for s in norm),」
4. **`_InfectPrep` 照 `_KillPrep` 的慣例。**
   - 建構子注入 `req`、`on_result`、`deadline`。
   - 對外介面跟 `_KillPrep` 一樣:`run(c)` 回空清單配 `prep_only`、`interrupted`、`on_signal` 走 `_kill_signal_marked`。
   - 呼叫 `cmd_guard_kill` 的參數與 `reach_only` 那條相同(`recipes_override`、`source=_CHOICE_KILL_GATE`、`prep_only`)。
   - 訊號處理走既有的 `_situation_rule_signals(... on_first=...)`。
   - 它不帶事件初始化腳本,對應既有「不帶腳本」的後備路徑(`scripts/lumos:31063` 的 `init_off`、`scripts/lumos:31278` 的 `init=None`)。
   - 引句:「prep = _InfectPrep(req, on_result, deadline)」
5. **infect 事件的讀寫接在既有附帶事件那條路上。**
   - 寫:走 `_choice_gate_event(... list_key=..., hard=False, head_sha=..., nodes=[], extra=...)`,與 `cov-audit` 和 `layer` 同形(`scripts/lumos:82844`、`scripts/lumos:84098`)。
   - 讀:`_choice_ledger_aux` 的白名單、型別表、同鍵最後一筆規則都照 `reach`/`layer` 擴充。
   - 關門分類:`LOOP_NOT_CLOSE_EVENTS` 加了 `("choice-kill","infect")`。
   - 治理帳欄位:`_GOV_FIELD_TYPES` 與 `_gov_row` 白名單都補了。
   - 計數:`_gov_choice_count_one` 的分派表加了 `infect`。
   - 引句:「("choice-kill", "infect"),」
6. **新旗標的形狀同 `--no-merge`。**
   - `--no-infect` 配環境變數 `LUMOS_SKIP_CHOICE_INFECT`,寫法是 `not no_infect and os.environ.get(...) != "1"`,跟 `scripts/lumos:84283` 的 merge 那行同形(只認 1)。
   - `--help` 的 `HELP_WHEN` 與 `add_argument` 的 help 都補了。
   - 引句:「kr.infect_on = not no_infect and os.environ.get("LUMOS_SKIP_CHOICE_INFECT") != "1"」
7. **提示行走既有印行處,沒有另開輸出。**
   - `_choice_hint_lines` 的結果接在原本「為什麼行為不同」那行之後。涵蓋 `_choice_points_lines`、choice-kill 判存活的兩處、存活清單、判讀材料。
   - 規則包的 `CHOICE_KILL_HINTS` 與 `_choice_hint_problems` 照 `CHOICE_TIERS` 與 `_choice_tier_problems` 的寫法(`configs/ast-grep/kotlin-android/check.py:1420`、`:1566`)。
   - 引句:「probs = _choice_tier_problems() + _choice_hint_problems()」
8. **有兩個觀察,但舉不出會壞的場景,所以不列為發現。**
   - `scripts/lumos:84826` 手寫的 aux 條目形狀沒帶 `"infect"` 鍵,但推送閘只讀 `seg`。
   - `_choice_hint_lines` 的 docstring 提到的 `_cks_after` 實際在 `scripts/test_lumos.py:156601`,不在 `scripts/lumos`。

## 圖譜鏡頭(固定席必答)
範圍:`LUMOS-IMPACT: 4797d02522e4f743adbd2340b25ae96c04240b2b..966aaaf7298a1eca6a6706fe79bd7484f793f6bd`。我用 `lumos impact --diff` 跑過。

- **家節點 `Systems/guard-kill.md`(最高分、帶 ★INVARIANT★)**:合約是「rc 優先序」與「`--json` 成功時 stdout 恰一行」。
  - 這份改動沒動 `cmd_guard_kill` 的 rc 與 JSON 路徑。
  - 感染觀測那次呼叫用 `contextlib.redirect_stdout` 把輸出收起來,不碰這兩條。
- **筆記同步**:`guard-kill.md`、`kotlin規則包.md`、`規格閘.md`、`選擇點存活回指條款_計劃.md` 與指令手冊都在 `r1-pack-notes.patch` 裡有對應更新,新的 WHY 都附了 `[test:]`。
- **其餘固定席**(`bound-tests-gate`、`lumos-cli-lifecycle` 等):只因為「同改 `scripts/lumos`」而上榜,從我這個鏡頭看不出具體牽連。

最嚴重 severity:minor;blocking 共 0 條
