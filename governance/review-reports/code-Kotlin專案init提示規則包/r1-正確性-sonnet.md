severity: major

整體判斷:判定邏輯與 init、doctor 行為大致正確,範本照抄在本機真的能跑。但 doctor 端的範本測試擋不住最關鍵的改壞,另有一個 init 與 doctor 對不上的組合。

### F1 範本測試不驗 `{LINT_SARIF_OUT}`,拿掉輸出導向照樣全綠,貼出去的範本會被 lint-check 判壞
severity: major
blocking: 是
file: `scripts/test_lumos.py`:`t_doctor_lint_kotlin_hint`「Kotlin 無宣告:印可貼範本」那一條;產生處是 `scripts/lumos` 的 `_kt_lint_template`。
場景:有人把 `_kt_lint_template` 裡 ast-grep 那條的 `> {{LINT_SARIF_OUT}}` 與 detekt 那條的 `--report sarif:{{LINT_SARIF_OUT}}` 拿掉(例如改成 `--report sarif`)。測試只比對 `"kt"`、兩個 yml 路徑與 `{LINT_FILES_CSV}`,這些都還在。
引句:「          '"kt"' in f and "configs/ast-grep/kotlin-android/sgconfig.yml" in f and "{LINT_FILES_CSV}" in f and "configs/detekt/android.yml" in f, f[:1500])」
重現:我在臨時複本上把兩處改掉後執行 `python3.14 scripts/test_lumos.py -k t_doctor_lint_kotlin_hint`,輸出 `6 passed, 0 failed`。再把 doctor 印的範本原樣貼成 `.lumos/lint.json` 跑 `lumos lint-check --smoke`,得到:
- `✗ lint-check: .lumos/lint.json 有 2 個問題:`
- `[kt] 第 0 條命令缺 {LINT_SARIF_OUT} 佔位符(SARIF 無處輸出=不會被消費)`
- `[kt] 第 1 條命令缺 {LINT_SARIF_OUT} 佔位符(SARIF 無處輸出=不會被消費)`

這個測試沒有把範本解析成 JSON 再丟給 `_lintcheck_validate`,也沒有檢查佔位符。「範本照抄能用」是這次改動要交付的行為,測試卻沒守住。
佐證:file: `scripts/lumos:44962`(`_lint_load_and_validate`;`lint-check` 就是靠它加 `_lintcheck_validate` 驗格式)
修法:測試裡取出範本的 JSON 區塊,`json.loads` 之後確認 `_lintcheck_validate(...) == []`。

### F2 Kotlin 加 eslint 的 repo:init 叫人看 doctor 範本,doctor 卻不印
severity: minor
blocking: 否
file: `scripts/lumos`:doctor F 段的 `if _lint_hits: … elif not _lfv["declared"] and _kt_lint_unwired(...)`。
場景:根目錄有 `eslint.config.js`,又有 `src/A.kt`,沒有 lint.json。
- `lumos init` 印出 `⚠ Kotlin 規則包與 detekt 沒接…健檢 [F] 段會印一份可貼的範本:`。
- 接著 `lumos doctor`,F 段只印 eslint 範本,Kotlin 那句 0 次。
- 要等 eslint 接好、lint.json 存在之後,走「有宣告但沒 kt」那條才會出現。

我在臨時 repo 上實跑確認:init 印 1 次,doctor 印 0 次。
引句:「        elif not _lfv["declared"] and _kt_lint_unwired(_vault_repo_root(env)):」
重現:`git init` 後放 `src/A.kt` 與 `eslint.config.js`,再跑 `lumos init --name demo --no-hooks && lumos doctor`。
這種組合少見,而且接好 eslint 後會自癒,所以只算 minor。

### 本案鏡頭 a 到 f

**a. `_kt_lint_unwired` 的判定**
- `_stack_ext_counts` 用 `os.walk` 就地剪枝,略過 `node_modules`、`build`、`.gradle`、`vendor`、`.git`、`-knowledge`。
- 不看 `.gitignore`,所以 `out/`、`.idea/` 底下的 `.kt` 會被算進去。這只會讓提醒多印一則,沒有害處,我不報。
- 大 repo 效能:18000 個檔的臨時 repo 上,單次呼叫約 0.06 秒。doctor 的兩個呼叫點互斥,每次健檢最多叫一次。
- 宣告檔組合實測(`.kt` 存在、無 lint-project.json 時):

| lint.json 內容 | 回傳 |
|---|---|
| 頂層 `[]`、`null`、`"x"` | True |
| `{"kt": null}`、`{"kt": []}`、`{"kt": "x"}` | False |
| `{"py": ["a"]}` | True |
| 壞 JSON | False |

- 頂層非物件時 doctor 會同時印「頂層必須是 dict」和 Kotlin 那則,兩則講的是不同事,不矛盾。
- `{"kt": []}` 時 doctor 印的是「[kt] 命令列表為空」那則,由既有檢查負責,沒有被吞掉。
- `.lumos/lint-project.json` 有 kt 鍵時 init 與 doctor 都不印,一致。

**b. 範本與指令是否可用**
- 臨時骨架實跑 `lumos init --name demo --no-hooks` 與 `lumos doctor`,輸出符合 diff 宣稱。
- 把範本貼成 `.lumos/lint.json` 後 `lumos lint-check` 與 `--smoke` 都是「冒煙通過」。本機有 `/opt/homebrew/bin/ast-grep` 與 `/opt/homebrew/bin/detekt`,所以這是真跑。
- 範本裡指的兩支設定檔 `configs/ast-grep/kotlin-android/sgconfig.yml` 與 `configs/detekt/android.yml` 都存在。
- 範本印出的是 `sgconfig.yml`、`android.yml` 的 `$HOME/harness/lumos-kotlin-init/configs/...`,`$HOME` 由 shell 展開,smoke 認得。
- 「brew install ast-grep detekt」:兩個套件我本機都已裝在 `/opt/homebrew/bin`,所以這個指令可行。
- 一個小落差:範本含 `$HOME`,所以 `_detekt_cli_codes` 把參數當成看不到完整內容(`"$" in a`),不報 T1「沒帶 --classpath」。還好 T4 與範本旁的文字都有提到型別規則要靠 CI,資訊沒有真的丟。

**c. `$HOME` 路徑**
- `_kt_toolchain_root` 在 `skills/lumos-project-notes` 存在時用腳本旁邊那份,否則走 `_lumos_src()`。
- 我把工具鏈複製到 `$HOME/tool chain 中文/`,用 `HOME=<假家目錄>` 跑:
  - 範本印成 `$HOME/'tool chain 中文'/configs/...`。
  - smoke 通過。
  - `_lint_wt_allow` 對這條 ast-grep 命令通過,回傳改寫後的真實路徑。
- 工具鏈不在家目錄底下時,印成 `'<絕對路徑含空白>'`(整段加單引號),smoke 也通過。
- `HOME` 是符號連結時,兩邊都 `resolve()`,結果一致。

**d. 與既有提醒的重疊**
- 無宣告且無 eslint:Kotlin 句取代通用「沒有接 linter」,不重複。
- 有宣告但沒 kt:Kotlin 句另起一則,與宣告形狀提醒、detekt 提醒、A1 各自獨立,沒有互相矛盾。
- 唯一衝突就是 F2。

**e. `not root` 那道分支**
- `_vault_repo_root(env)` 一律回 `Path`:先找 `.git`,找不到退 `env.vault.parent.resolve()`,沒有回空的路徑。
- doctor 端不可達。init 端傳進來的 `root` 也是路徑。
- 即使把這行拿掉也無害:`_is_toolchain_repo(None)` 內部 `Path(None)` 丟 TypeError 被 except 接住回 False,`_lint_load_and_validate(None)` 直接回空結果,`_stack_ext_counts(None)` 走不存在的 `cwd/None` 回空,最後回 False。這是死守衛,不用測。

**f. 兩支測試的翻紅**
- `t_init_kotlin_lint_hint` 10 條全過。
- `t_doctor_lint_kotlin_hint` 6 條全過。
- docstring 的翻紅主張:
  - 判定函式的幾道門(kt 鍵、lint-project、壞宣告、有無 `.kt`)由 init 測試的對照組各自覆蓋,看起來成立。
  - 工具鏈本體那條由 doctor 測試覆蓋。
  - 我沒逐一改壞重驗。
- 漏掉的分支:
  - 範本內容只做字串子集比對(見 F1)。
  - doctor 端沒測 lint-project.json 有 kt、壞宣告、eslint 加 Kotlin 共存。

### 固定席筆記判定
- `pitfalls-code-loop`(RISK)、`loop-convergence-recording`(RISK):這份 diff 沒碰推送閘或收斂記錄,不影響。
- `lumos-cli-read`、`lumos-cli-lifecycle`(re-inject)、`guard-kill`、`bound-tests-gate`、`測試假綠形態`、`design-loop` 的 INVARIANT:改動只動 init 收尾輸出與 doctor F 段文字,沒碰 search 排除邏輯、sentinel 外保留、kill rc、綁定測試閘、處置閘,不影響。
- `lumos-cli-lifecycle` 補一句:`_init_additive_setup` 只多印兩行,不寫檔,不影響「sentinel 之外 byte-equal」。
- `測試假綠形態`:本案 F1 就是同一型的「測試綠但沒測到被保護行為」,留意即可,沒有因此違反該合約。
- 殘留與 governance:`docs/.governance-log.jsonl` 新增那行是 `note-reread` 的 `recorded`,不是 `residual-ask`,沒有新殘留。

總結:最高嚴重度 major
