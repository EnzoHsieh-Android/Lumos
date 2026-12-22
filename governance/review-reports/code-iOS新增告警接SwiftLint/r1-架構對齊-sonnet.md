severity: minor

### A1 Swift 的臨時骨架測試輔助是 Kotlin 那支的複本
severity: minor
blocking: 否，只影響測試輔助，不影響產品行為與分層
引句:「def _swift_skeleton(extra=None, swift=True):」
依據: file: `scripts/test_lumos.py:126926`

- **既有做法**：`_kt_skeleton(extra, kt)` 做的事是開臨時目錄、`git init`、鋪檔、合併 `extra`，對照組換成一支 `main.py`。
- **這裡哪裡不一樣**：`_swift_skeleton` 把同一段流程整段抄了一次，只換暫存資料夾前綴和預設鋪的檔。之後改骨架的建法要改兩處。
- **建議**：抽一支收「前綴、預設檔」的共用建骨架函式，兩支改成呼叫它。計劃〈不做〉只講常數不收成表，沒有涵蓋測試輔助。

### A2 Swift 技能文件教的驗接法跟 C# 那節不同
severity: minor
blocking: 否，只是文件步驟寫法不一致，結構仍相同
引句:「看完丟掉這個實驗提交：確認沒有別的未提交內容後跑」
依據: file: `skills/csharp-idioms/SKILL.md:182`

- **既有做法**：C# 的〈檢查閘接法〉教人開一個分支、加一條違規，跑 `lumos lint-new --diff main..HEAD`，不用改寫歷史。
- **這裡哪裡不一樣**：Swift 的同名節教人直接在目前分支提交，用 `HEAD~1..HEAD` 比對，再用 `git reset --hard HEAD~1` 丟掉。健檢建議 `_swift_lint_advice` 用的也是同一個範圍。
- **建議**：技能文件改成跟 C# 一樣開實驗分支，`_swift_lint_advice` 的第③步跟著對齊。

### 第一問：分層與依賴方向（對齊）
- `_lint_stack_unwired` 放在 `_kt_lint_unwired` 旁（`scripts/lumos:44697`、`:44705`）。Kotlin 與 Swift 兩支都委派給它，沒有另寫第二套判斷。
- 健檢 [F] 段的 Swift 區塊緊接 Kotlin 那段（`scripts/lumos:4606` 起），同樣用空清單 `warn`、不寫治理事件。
- 「沒有接 linter」的避讓沿用同一條 `elif`。
- init 收尾的 `_init_swift_lint_hint` 排在 `_init_kt_lint_hint` 之後，結構與 `scripts/lumos:44682` 一致。
- 範本走既有的整專案宣告與 `{LINT_SARIF_DIR}`，閘本身沒改，也沒有加語言專屬分支。

### 第二問：命名與錯誤處理（對齊）
- `_SWIFT_LINT_UNWIRED`、`_WHY`、`_TEMPLATE_HOME`，以及 `_swift_lint_unwired`、`_template`、`_advice`，逐一對應 Kotlin 那組（`scripts/lumos:44692` 起）。
- 命令另存成具名常數，跟 eslint 的 `_ESLINT_LINT_CMD`（`scripts/lumos:44642`）同一種做法。
- 壞宣告、工具鏈本體的處理經共用函式，與鄰居完全相同。
- 輸出的 `⚠` 加獨立一行 `lumos doctor` 也一致。
- 指路目標是技能文件而不是圖譜筆記，跟 C# 的依棧指路（`scripts/lumos:44040`）一致。

### 第三問：第二種做法（產品碼對齊）
- 產品碼沒有引入新做法。
- 真跑測試重用了 `_csg_declare`（`scripts/test_lumos.py:195841`）、`_lng_repo` 與 `_lng_module`（`:85563`、`:85572`）。
- 沒裝工具就印略過的寫法，跟 `t_lint_new_detekt_real_two_files`（`:147352`）相同。
- 範本格式驗證併進既有的 `t_doctor_lint_templates_pass_lint_check`。
- 只有 A1 是複製了鄰居已有的測試輔助。
- 範本只存在工具裡、技能文件不另貼（C# 那節是直接貼範本），計劃範圍 3 給的理由是避免兩份分歧，跟 Kotlin 由健檢印範本的做法一致，理由成立，不另報。

這次只做靜態對照，沒有跑測試，也沒有建臨時目錄。

不對齊共 2 條,其中 major 0 條
