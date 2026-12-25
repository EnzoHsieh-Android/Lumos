severity: minor

## 審查結果:審查證據不隨工作區取出 r2(整合席)

沒有擋下級發現,只有 5 條小問題。

我另外在臨時 repo 用 git 2.54 實測過:非目錄模式下,全新迴圈先把資料夾加進取出範圍,之後 `git add` 離開碼 0,這項前輪修補成立。`reapply --no-cone` 轉換後可以再加檔名樣式。

### F1 目錄模式下,資料夾名的樣式字元照 spec 跳脫會補不到
severity: minor
blocking: 否。失敗時是擋下,不會放行;現有迴圈資料夾名沒有一個含 `[]*?` 或反斜線。
- **輸入**:目錄模式的稀疏工作樹,沒取出的資料夾叫 `x[1]`。
- **實測**:
  - `git sparse-checkout add 'x[1]'` 與 `add 'x\[1\]'`(皆帶完整前綴)都回離開碼 128,訊息是 `specify directories rather than patterns ... pass --skip-checks`。
  - 跳脫後再加 `--skip-checks`:離開碼 0,但規則被寫成 `x\\\[1\\]`,檔仍是 S。
  - 只有原名加 `--skip-checks` 才補得到。非目錄模式則必須跳脫。
- **缺口**:S20 的預期值列沒寫模式,只在非目錄模式測會過。要寫明兩種模式的寫法不同。
- 佐證 file: `scripts/lumos:2320`(既有程式也用 `git sparse-checkout add` 指路)。上面的行為是臨時 repo 實測。

引句:「資料夾名裡的樣式字元(`*`、`?`、中括號、反斜線)要跳脫,照字面比。」

### F2 原始碼掃描守衛跟「按最末層子指令登記」對不上
severity: minor
blocking: 否。登記成任何非「不需要」的種類即可繞過,執行結果不受影響。
- **走到哪壞**:`code-loop` 的 check、pass、skip 共用一個函式 `cmd_code_loop`。它會呼叫 `_fr_pass_hint`,一路到讀卷證的 `_fr_loop_dirs`。
- **結果**:用靜態呼叫圖判「叫得到」,`code-loop check` 與 `code-loop skip` 就不能登記成不需要,即使它們根本不讀證據。測試會對正確的登記表翻紅,實作者只好錯登或放寬守衛。
- **同一支測試的另一個洞**:`_mr_read_decls` 這類從帳列路徑讀檔的函式,原始碼裡沒有證據資料夾字面值。spec 沒定義「會碰」怎麼判,只比字面值會漏掉。
- 佐證 file: `scripts/lumos:115703`、`scripts/lumos:58083`、`scripts/lumos:49209`

引句:「一支測試掃主程式原始碼:會碰證據資料夾的函式只准是名單上的」

### F3 寫入前的範圍查詢需要較新的 git,spec 沒寫版本下限
severity: minor
blocking: 否。只影響舊 git 加稀疏工作樹,而且是擋下。
- **走到哪壞**:現成的查詢指令是 `git sparse-checkout check-rules`,據我所知 git 2.41 才有(⚠ 沒有舊版可實測)。
- **結果**:舊版 git 上,凍結快照、證據包、回顧骨架、壓縮、記帳五支寫入指令在稀疏工作樹一律失敗。
- **用法也要寫明**:非目錄模式下拿資料夾路徑去問,我只驗到「沒加的資料夾回空」;拿其中一個檔路徑問才會回該路徑。中文名的輸出預設還會被引號跳脫,要用 `-z`。
- 佐證 file: `scripts/lumos:57875`(全 repo 目前沒有 `check-rules` 呼叫,也沒有 git 版本下限可沿用)

引句:「都先確認那個迴圈資料夾在取出範圍裡(git 有現成指令可問),不在就加進去。」

### F4 從掛鉤原文抽子指令,照字面抽會漏掉 `doctor` 與 `python-path`
severity: minor
blocking: 否。名單本身正確,缺的只是測試的抽法。
- **走到哪壞**:健檢的呼叫是 `"$PY" "$GRAPHCTL" "${_DOCTOR_ARGS[@]}"`,子指令藏在陣列變數裡。`python-path` 用的是 `"$REPO_ROOT/scripts/lumos"`,不是 `$GRAPHCTL`。
- **結果**:簡單的抽法會靜默漏掉這兩支。最需要守的 `doctor`(唯一會掃全部迴圈的掛鉤指令)反而沒被核對。
- **建議**:測試要斷言抽到的名單含 `doctor` 與 `python-path`。
- 佐證 file: `scripts/hooks/pre-push:560`、`scripts/hooks/pre-push:556`、`scripts/hooks/pre-push:272`

引句:「一支測試從推送前掛鉤的原文抽出所有叫到的子指令,逐一核對不是用 1」

### F5 模組缺了一律回 1,跟〈離開碼〉節的「其他用 2」不一致
severity: minor
blocking: 否。兩種離開碼都是失敗,不會放行。
- **走到哪壞**:稀疏工作樹缺模組時,〈範圍〉7 讓所有指令回 1,包括不在掛鉤裡的 `loop next`、`loop status`、`loop replay`。
- **結果**:這幾支的 1 原本可以代表「判定沒過」,〈離開碼〉節把其他指令定成 2 就是為了分開。接手的人照那一節寫呼叫端會判錯。應註明模組缺了是例外。
- **回放腳本**:非 0 且沒有紅燈字樣時記成錯誤,所以不會被記成證據被動過。
- 佐證 file: `governance/autonomous_loop/replay_weekly.py:134`

引句:「有就擋下、離開碼 1、叫人 `lumos update`」

### 固定席節點
| 節點 | 判定 |
|---|---|
| `lumos-cli-lifecycle`(re-inject 合約) | 不破壞,spec 沒動紀律區塊注入 |
| `bound-tests-gate` | 不破壞;入口擋下時回 1,推送仍擋 |
| `lumos-cli-read`(search 合約) | 不破壞 |
| `guard-kill`(離開碼與 JSON 合約) | 不破壞;入口回 2 屬合約已排除的早退路徑 |
| `test-quality-cli` | 載入器抽成共用時,要保留原本的「配套未完整部署」訊息與不拖垮其他指令的行為;spec 沒宣稱改它 |
| `loop-convergence-recording`、`pitfalls-code-loop` | 照 spec 看不到會破壞的地方 |
| `Issues/CSharp選擇點代碼審末輪放行待修` | 無關 |

臨時目錄 `/tmp/lumos-seat-work/審查證據不隨工作區取出/整合-sonnet` 已照指定指令刪除。repo 裡沒有寫任何檔。

**總結:最嚴重等級 minor,blocking 0 條。**
