severity: minor

### F1 雲端那道的字首用整條輸出串流做字串替換,沒走這個類別原有的依場合換字做法
severity: minor
blocking: 否
file: `scripts/lumos:121759`
引句:「return self.to.write(text.replace("[spec-gate 推送前]", "[choice-ci]"))」
依據: file: `scripts/lumos:118469`
- 輸入是 `lumos choice-ci` 的任何一行輸出。
- 既有做法是由呼叫端把場合傳進去:`_ChoicePushRun.P` 是類別屬性(`scripts/lumos:118469`),`_clause_check(tag=…)` 用參數組字首(`scripts/lumos:18834`)。
- 這份 diff 的其他場合差異也走 `site` 參數(`_choice_table_bad_text`、`_choice_nospec_exits`、`_choice_push_fix`、`fix()`)。
- 只有字首改用 `_ChoiceCiOut` 包住 stdout 和 stderr 事後替換。接手的人改字首字面時,要知道這裡有一份同樣的字面在比對。
- `scripts/lumos:69661` 有事後替換字首的先例,但它換的是回傳的行清單,不是串流,所以不判為第二種做法。

### F2 新的流程步驟補 origin/HEAD 的寫法,跟既有兩處不同
severity: minor
blocking: 否
file: `configs/new-project/ci/tail.yml:30`
引句:「git show-ref -q --verify refs/remotes/origin/HEAD || git symbolic-ref refs/remotes/origin/HEAD "refs/remotes/origin/$DEFAULT_BRANCH"」
依據: file: `scripts/lumos:90514`
- 這一行在新專案範本跑,也在 `_CHOICE_CI_STEP`(`scripts/lumos:90589`)裡給專案貼。
- 既有寫法在 `_DRIFT_CI_STEP`(`scripts/lumos:90514`)和 `.github/workflows/ci.yml:263`、`:367`、`:391`。
- 既有寫法先確認 `$DEFAULT_BRANCH` 非空、而且 `refs/remotes/origin/$DEFAULT_BRANCH` 存在,才建 symbolic-ref。
- 新寫法兩個前提都沒檢查,又跑在 `set -eu` 底下。既有那段的註解(`scripts/lumos:90501`)要求這幾行跟 ci.yml 逐字相同,現在同一件事有兩種寫法。

### F3 doctor 給專案貼的步驟用 python,同類貼用步驟用 python3
severity: minor
blocking: 否
file: `scripts/lumos:90592`
引句:「at=$(python -c 'import json; print(json.load(open(".lumos/vendored.json", encoding="utf-8")).get("source", "none") or "empty")' | tr -d '\r') || at=none」
依據: file: `scripts/lumos:90501`
- 專案沒接補查時,`lumos doctor` 印出 `_CHOICE_CI_STEP` 讓人貼進自己的流程檔。
- `_DRIFT_CI_STEP` 與 `_REVIEW_CI_STEP` 用 `python3`(`scripts/lumos:90517`、`:90542`),註解明寫 ci.yml 用 `python`、貼用範本用 `python3`。
- 新步驟三處都用 `python`。原因是它跟 `tail.yml` 共用同一份,但貼用範本的慣例因此出現例外。

## 三問

**1. 分層與依賴方向:對齊。**
- `cmd_choice_ci` 由 `main` 分派,再呼叫既有判定 `_choice_push_round(site="ci")`,跟 `cmd_codeloop_choice_only`(`scripts/lumos:121730`)同一條路,沒有另寫一套判定。
- 算範圍沿用 `_push_mainlines`、`_push_range_start`。判主線的方式同 `_es_judge`(`scripts/lumos:75790`),主線舊值不見時的處理同 `:75791`。
- `_toolkit_source_commit` 沿用 `_lens_git`、`_lens_full_sha`、`_mainline_ref(remote_only=True)`。
- `new_project.py` 經 `cx.core.choice_declared` 取用主程式,符合「它要什麼都從這裡拿」(`scripts/lumos:49503`)。
- 沒有跨層直呼。

**2. 命名與錯誤處理:大致對齊,例外是 F2、F3。**
- 函式命名(`cmd_*`、`_choice_*`、`_*_doctor_lines`)一致。
- 離開碼 0/1/2 與「擋下:」印到 stderr,同 `cmd_codeloop_choice_only`。
- doctor 那段的接法(try、軟提醒、算不出來時印類名)跟 `_codeloop_ci_doctor_lines` 那段逐項相同(`scripts/lumos:3433`)。
- 雲端不認單次略過、帶了就回 1,同 `secret-scan --ci`(`scripts/lumos:75096`)。

**3. 有沒有第二種做法:沒有到 major 的。**
- 開新指令、不在舊指令加 `--ci` 旗標:有 `ci-range`(`scripts/lumos:99844`)的先例。
- `configs/ast-grep/VERSION`:是把原本寫在 `action.yml` 的版本搬出來,仍只有一份,`action.yml` 檔頭也寫明例外。
- `_choice_ci_wired` 沿用 `_ci_workflow_texts` 加同樣的 yml 掃法。
- 字首替換見 F1。

## 固定席筆記
以下只從分層與一致性的角度判,沒跑合約測試。
- **lumos-cli-lifecycle**(re-inject 只改 sentinel 之間):`_vendor_toolchain` 只改了 `_vendored_manifest_write` 的參數,`_reinject_all` 沒動,不影響。
- **bound-tests-gate**(綁的測試紅就擋):`code-loop check` 的判定沒改。ci.yml 只在它後面多一步,不影響。
- **guard-kill**(回傳碼優先序、`--json` 純度):diff 沒碰 guard kill,不影響。
- **lumos-cli-read**(search 排除 superseded):diff 沒碰 search,不影響。
- **pitfalls-code-loop**:分級與留痕邏輯沒改;新增的敏感路徑改動照流程走審查,不影響。
- **專案檢查總表**:`_ci_state` 只在宣告了平台時多要一步,沿用既有的 `want` 字典寫法,不影響既有列。
- **測試執行器**:被審那一包是程式部分,沒有改執行器本身,不影響。
- **Issues/code-loop守衛main-direct盲區**:`new_project.py` 的改動不碰主線直推的守衛,不影響。
- **其餘只列名的節點**(超出上限):沒有逐篇開,依 diff 範圍判斷不涉及分層或做法的合約;這一項沒有逐篇查證。
- **新增殘留**:沒有新增。diff 沒有新的殘留索引或問答列。
- **證據包**:0 筆,無可答。

不對齊共 3 條,其中 major 0 條。

最高等級:minor
