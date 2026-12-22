severity: clean

沒有找到不對齊的地方。這次只讀碼和文件,沒有跑測試,也沒有建臨時目錄,所以沒有要清的東西。

**第一問:分層與依賴方向 — 對齊。**
- 程式部分只改了 `_swift_lint_advice`(`scripts/lumos:44743`)回傳的文字。它的位置、呼叫方式和鄰居 `_kt_lint_advice`(`scripts/lumos:44776`)相同:只組建議字串加範本,由健檢印出。
- 閘和「沒接」判斷(`_lint_stack_unwired`,`scripts/lumos:44705`)沒有動。
- 測試端新增的 `_init_skeleton`(`scripts/test_lumos.py:126926`),由 `_kt_skeleton`(`:126938`)和 `_swift_skeleton`(`:127055`)往下呼叫,方向正常。

**第二問:命名與錯誤處理 — 對齊。**
- `_init_skeleton(prefix, files, extra)` 沿用鄰居的 `_…_skeleton` 命名,臨時目錄前綴照舊是 `gctl-…-`。
- 建議文字維持鄰居的「接法三步:①②③…細節看…範本:」格式。
- 「先更新內附的工具」和 C# 那節 `skills/csharp-idioms/SKILL.md:165` 的「先更新工具再加宣告」是同一個做法。
- 這次沒有新增任何錯誤回傳路徑。

**第三問:有沒有第二種做法 — 沒有需要列的。**
- **驗接法用的指令跟鄰居不同:**
  - Kotlin 和 eslint 用 `lint-check --smoke`(`scripts/lumos:4620`、`:4631`)。這個冒煙檢查不會跑整專案宣告,Swift 用不了。
  - C# 是開分支提交,再跑 `lint-new --diff main..HEAD`(`skills/csharp-idioms/SKILL.md:182`)。Swift 改用 `git stash create`,不提交。
  - 計劃〈範圍〉第 3 項寫的理由我核過,成立:提交掛鉤的第三道(`scripts/hooks/pre-commit:295` 起,擋下時在 `:325` 結束)在任何分支上都會擋「改了程式、沒動筆記」的提交,`.swift` 也算程式檔(`:254`)。
  - `lint-new --worktree` 只跑寫死的 ast-grep 白名單命令,不能拿來代替。所以這一項不報。
  - 附帶一點(不算本次發現):照同一個理由,C# 那節的驗法在裝了掛鉤的專案也會卡住。這次沒有改它,之後可以另外處理。
- **測試輔助:** `_init_skeleton` 是把原本 Kotlin、Swift 兩份重複的建專案程式收成一份,不是另造一支。
  - `_lint_hint_repo`(`scripts/test_lumos.py:126836`)只放假的 `.git`,給健檢用,init 測試需要真的 git。
  - `_lng_repo`(`:85572`)和 `_mmg_git_repo`(`:24834`)是別的情境用的,回傳值或提交行為不同。
- **新增的測試斷言:** ⑤、⑦寫在既有的 `t_swift_lint_template_valid` 裡,用同一套 `check` 寫法。

不對齊共 0 條,其中 major 0 條
