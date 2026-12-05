severity: minor

這輪修補沒有引入第二種做法或跨層直呼。有一處訊息文字取出的寫法跟鄰居不同(a1),另有一處宣告檢查的嚴格度不一致(a2)。我沒有跑任何改壞實驗或測試。`-k t_cs_gate` 跑到一半我停掉了,沒有結果,所以「正常路徑仍成立」我標未判定,只做了靜態對照。

## 第 1 問:分層與依賴方向
對齊。
- `_lint_sarif_locless`(`scripts/lumos:46435`)只由 `_lint_sarif_claims`(`:46457`)的 `except (KeyError, IndexError)` 分支呼叫,並且要 `locless=True` 才走,依賴方向跟 `split_suppressed` 的既有做法一樣。
- `_lint_new_verdict_or_exit`(`:44915`)被 `cmd_lint_new` 與 `_codeloop_lint_new_step` 共用,沒有繞過判定函式直接進內層。
- `_lint_new_verdict(..., worktree=True)`(`:44858`)沒套這層包裝。回合結束檢查不跑整專案命令(計劃寫明),所以我沒把它算成不一致。
- 觸發改看 `unscanned`、改名對照用 `all_pairs`,都是沿用 `ctx` 與 `_lint_new_cmd_targets`,沒有新增另一條判法。

## 第 2 問:命名與錯誤處理
大致對齊,有一處不一致(a2)。
- 輸出消毒用既有的 `_kill_esc`。`_lint_show` 只是它的包裝,參數與 `_lint_project_tail`(`:47600`附近)、`_lint_project_run_one` 的呼叫一致。包裝與直呼並存,我沒有列為 finding。
- 被中斷印一行、以 130 離開,跟 `scripts/lumos:81082` 的 guard kill 回 2 不同。計劃寫明理由是推送前掛鉤把 2 當成工具出錯而放行,這是有理由的差異,不是不一致。
- `"project": True` 欄位取代用字串開頭判斷,其他地方不是用字串開頭判斷,所以跟專案寫法一致。

## 第 3 問:第二種做法
沒有第二種做法,只有一處重複(a1)。

### a1 取出 SARIF 訊息文字的寫法又多了一份
severity: minor
blocking: 否
引句:「text = msg if isinstance(msg, str) else str((msg or {}).get("text", "")) if isinstance(msg, dict) else str(msg or "")」
file: `scripts/lumos:46440`;鄰居 `scripts/lumos:46486`(v1)、`scripts/lumos:46498`(v2.1)
場景:同一個函式裡,取訊息文字已有 v1、v2.1 兩份寫法,這是第三份,而且是巢狀三元運算,三份的型別容錯也不同。例如 v1 的 `(msg or {}).get("text","")` 在 msg 是非字串的 list 時會丟例外。目前沒有讓行為出錯的輸入,只是維護上要同步三處。
歸因:未判定。這是修後新增的程式,修前版本沒有這支函式;我沒有跑兩版的對照命令。

### a2 整專案宣告的鍵形狀會驗,檔案命令宣告不驗
severity: minor
blocking: 否
引句:「if not re.fullmatch(r"[a-z0-9_+-]+", str(stack)):」
file: `scripts/lumos:46821`;鄰居 `scripts/lumos:44210`(`_lintcheck_validate`)沒有鍵形狀檢查
場景:`.lumos/lint.json` 的鍵寫成 `".cs"` 或 `"CS"` 時,同樣會永遠不被觸發,但 `_lintcheck_validate` 不報問題。`lint-project.json` 同樣的寫法會報。這是兩支宣告檔的檢查嚴格度不對稱,不影響正確性。
歸因:未判定。這是修後新增的檢查,修前版本沒有這行;我沒有跑兩版的對照命令。

## 三問回答
1. 原問題的修復效果有何行為證據:我沒有跑任何改壞實驗或測試,所以未判定。
   - 要看的案例入口是 `t_cs_gate_project_locless_errors` 與 `t_cs_gate_project_interrupt_cleanup`。
   - 靜態對照只能確認程式路徑存在,不能當證據。
2. 修補處的正常、錯誤與相鄰呼叫路徑是否仍成立:
   - 靜態對照下,相鄰路徑沒有被改動:`_lint_sarif_claims` 預設 `locless=False`,回到原本的 `continue` 行為,檔案命令那一路不變。
   - 但這是讀碼得到的結論,不是跑出來的,所以未判定。
3. 新發現的同一案例在修前、修後各是什麼結果:a1、a2 都是修後才有的程式,我沒有取修前版本實跑對照,所以未判定。

不對齊共 2 條,其中 major 0 條。

已驗主張證據(claim / input / expected / case_source / before / after / comparison / attribution):
- 沒有位置的 error 收成專案層級的一條:
  - claim:沒有位置的 error 級 SARIF 結果會被收成一條 `nofile` 告警,不再被丟掉。
  - input:一份帶 `locations` 缺漏的 error 級結果。
  - expected:`_lint_sarif_claims(..., locless=True)` 回一條告警。
  - case_source:`t_cs_gate_project_locless_errors`。
  - before、after:未跑。
  - comparison:無。
  - attribution:未判定。
- 預設呼叫不受 `locless` 影響:
  - claim:`locless` 預設 `False`,檔案命令與其他呼叫端的結果不變。
  - input:不帶 `locless` 的既有呼叫。
  - expected:`except` 分支仍是 `continue`。
  - case_source:讀碼,`scripts/lumos:46457`。
  - before、after:未跑。
  - comparison:只有靜態對照。
  - attribution:未判定。

未驗範圍:所有測試的實際紅綠,以及兩版的行為對照。

我沒有建臨時目錄。
