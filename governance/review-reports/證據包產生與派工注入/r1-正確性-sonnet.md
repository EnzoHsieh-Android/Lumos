severity: major

整份 spec 我讀完了,主要發現集中在範圍 3、5、6 和驗收條款 S9。範圍 1、2、4、7 的程式現況假設,我逐一對過程式碼,多數成立。

已確認成立的現況假設:
- `_lint_new_verdict`、`_lint_wt_begin(handler=False)`、`_lint_wt_end`、`_lens_emit_with_extra`、`_LENS_FAIL_CODES`、`_repo_walk_lstat`、`_spec_freeze_lstat` 都存在。
- 掛鉤的 `_opt_flags` 確實只拿掉不帶值的旗標。
- `cmd_dispatch_lens` 入口確實只在帶 `--role-cards` 或 `--arch-target` 時才走附加段。

## 發現

**F1. 範圍 3 的來源③④沒有定義欄位對應,照字面實作會把不同節點與提示併成一筆**
severity: major
blocking: 是——實作者必須自己猜欄位對應,猜法不同會做出併筆或遺漏的證據包。

引句:「風險分級的內建提示與棧別提問表態:`pitfalls --diff <範圍> --json --no-lint`」
引句:「圖譜鏡頭的合約節點:`impact --diff <範圍> --json` 的 `results[].contract`」

1. 範圍 3 說③④「本來沒有位置,檔與行寫「-」」。這句與 `pitfalls --diff --json` 的實際輸出不合:`claims[]` 每筆都帶 `file` 和 `line`(`_pitfall_diff_collect` 的 `claims.append({"file":…,"line":…,"class":…,"pattern":…,"question":…})`)。
2. 「棧別提問表態」在 `pitfalls --json` 裡沒有對應欄位。輸出只有 `stack_questions`、`stack_questions_applicable`、`stack_questions_meta`、`tier`、`arch_alignment` 等欄位。表態紀錄不在這份輸出裡。
3. spec 沒說這些欄位怎麼對到「規則代號」。
4. `impact --diff --json` 的 `results[].contract` 是合約種類字串(`INVARIANT`、`IRREVERSIBLE`、`RISK·*`),節點名在 `results[].node`。
5. 預期值表 S2 把每筆的鍵限定為 `source、rule、file、line、id`,沒有節點欄。
6. 如果實作者把 `contract` 當規則代號,所有 INVARIANT 節點會變成(來源=impact, 規則=INVARIANT, 檔=-, 行=-, 欄="", 提交="")六欄全同,依「六欄全同的條目併成一筆」併成一筆,節點名全丟。
7. 如果 pitfalls 的 `pattern` 或 `class` 當規則代號、檔行照 spec 寫「-」,同樣會把不同檔不同行的命中併在一起。

佐證:
- file: `scripts/lumos:72296-72340`——pitfalls 的 `claims` 帶位置。
- file: `scripts/lumos:75273-75274`、`scripts/lumos:75838-75990`——`contract` 只是標記字串,節點在 `node`。

**F2. 範圍 3 的來源①只用「狀態是 clean、blocked 或 warn」判有沒有檢查,漏掉部分沒跑到的情況**
severity: major
blocking: 是——這會讓證據包說「檢查過、零筆」,而實際上有命令沒跑;驗收條款 S7 想擋的正是這種情況。

引句:「判定狀態是 clean、blocked 或 warn 才算有檢查」

`_lint_new_classify` 的判法如下:
1. 有新增告警、太大的檔、或非環境類的沒跑到時,狀態是 `blocked` 或 `warn`。這時 `env_undone` 另外記著環境類的沒跑到(工具沒裝、逾時),並不影響狀態。
2. 例:兩條命令,A 逾時、B 報一筆告警,狀態是 `blocked` 或 `warn`。證據包記「有檢查」,A 的缺席完全看不到。
3. `report_only`(沒有檔案佔位的命令)、`uncovered`、`sep_emptied`、`oversize`、`undone[kind=budget/too-long]` 在 `clean` 下也可能非空。`not-checked` 只在一條都沒跑時才判。因此「一條跑了、一條因沒有佔位被略過」會判成 `clean`。
4. 驗收條款 S7 只列整個來源的狀態,沒有部分涵蓋的表達方式。

佐證:
- file: `scripts/lumos:48619-48662`——`_lint_new_classify` 的優先順序。
- file: `scripts/lumos:49176-49205`——`_lint_new_run_cmds` 的 `report_only` 與 `undone`。
- file: `scripts/lumos:46170-46186`——`_lint_new_cli_unchecked` 本來就分別印這些沒跑的項目。

**F3. `out["new"]` 混著作弊比對候選,來源名 `lint:<driver 名>` 對它們不成立;沒宣告檢查工具時狀態還會被蓋成 blocked**
severity: major
blocking: 是——照字面實作會對沒有 `source` 鍵的元素丟 KeyError,或把候選誤標成 lint 來源。

引句:「結果只取規則代號與位置,來源寫 `lint:<driver 名>`」

1. `_lint_new_verdict` 把 `_lint_new_guard` 產生的候選併進 `out["new"]`(`out["new"] = guard_new + out["new"]`)。
2. 這些候選由 `_tg_cand` 產生,鍵是 `rule`(例如 `tq/too-large`)、`file`(經 `_out_clean(file, 500)` 清過、截到 500 字,不一定是真實路徑)、`line`(可能是 0)、`key`、`ident`、`message`、`verify`。沒有 `source` 鍵,也沒有 driver 名。
3. 專案沒宣告任何檢查工具(`no-config`)但有作弊候選時,`guard_hard` 為真,流程不會早退。`_lint_new_classify` 因 `out["new"]` 非空把狀態蓋成 `blocked` 或 `warn`。
4. 依 spec 的規則,這會被記成「有檢查」。但 lint 工具一條都沒跑,只有比對在跑。
5. 整專案命令的無位置錯誤(`_LINT_PROJECT_NOFILE`、`line: 0`)與 spec 的「位置」概念也沒有對應(次要)。

佐證:
- file: `scripts/lumos:48706-48730`、`scripts/lumos:48755-48772`、`scripts/lumos:48619-48645`。
- file: `scripts/lumos:59950-60040`——`_tg_cand` 的欄位。

**F4. 範圍 6 的 `secret-scan --json` 沒有狀態通道,「沒掃」與「乾淨」分不開**
severity: major
blocking: 是——這是「不把沒掃寫成乾淨」這條原則在密鑰來源上的缺口,與 S18 的目的衝突。

引句:「有命中也回 0(命中是資料不是失敗)」
引句:「工具沒裝、太舊、逾時時,證據包來源狀態記」

1. 現有 `secret-scan` 的離開碼有多種情況:專案沒開、`LUMOS_SKIP_SECRET_SCAN=1`、只提醒模式、沒有要掃的、乾淨都回 0。
2. spec 只列了「沒裝、太舊、逾時」三種「沒檢查」,沒有定義 `--json` 輸出裡的狀態欄位,也沒說離開碼怎麼配。
3. 設了略過環境變數、或專案關閉秘密掃描時,`--json` 若印空清單加 rc 0,證據包產生端會把密鑰來源記成「有檢查、零筆」。
4. 命中改回 0 之後,產生端更不能靠離開碼區分「沒掃」。spec 沒說「沒掃」是否仍維持 rc1 或 rc3。

佐證:
- file: `/Users/enzo/harness/lumos-toolchain` 的 `csharp-sec-b:scripts/lumos`,`cmd_secret_scan` 與 `_ss_main`——規劃的第 2、3 步在 `off` 或略過時回 0 並印說明。

**F5. 驗收條款 S9 的預期「只被跑一次」與新增告警閘的實作不符**
severity: major
blocking: 是——照 S9 寫出的測試,在正確實作下會失敗;實作者可能為了讓測試過而改壞實作。

引句:「產生證據包後,那條命令只因①被跑一次」

1. 新增告警閘對每條宣告的命令在改動前、現在兩份快照上各跑一次(`_lint_new_run_cmds` 的 docstring 與 `_lint_new_run_one` 的 `for side, files, wdir in sides` 迴圈)。
2. 逗號佔位的命令還會分批,所以一條命令被跑兩次以上。
3. S9 的輸入是「會留下標記檔的 lint 命令」,預期「只因①被跑一次」。這句與實際行為(至少兩次)矛盾。
4. 測試要驗的是「`pitfalls --no-lint` 沒有額外多跑」,但預期值寫成固定次數,數字是錯的。

佐證:
- file: `scripts/lumos:49176-49230`。

**F6. 範圍 2 與範圍 5 的 1 MB 截斷依來源排序從尾端砍,密鑰命中可能被整批砍掉,而且不留痕**
severity: major
blocking: 是——證據包在 1 MB 邊界上會丟密鑰命中,而「資安沒掃到」只管沒掃,不管掃了又丟。

引句:「證據包超過 1 MB 時只寫得下的前面幾筆」
引句:「放不下時只從最後一部分刪、印」

1. 寫檔時「依來源、檔、行、規則、欄、提交排序」,超過 1 MB 保留前面幾筆。來源名未定義(③④也沒有),但 `lint:...` 與 `secret-scan` 這類字串的字典序決定誰在尾端。
2. S5 的輸入是 20000 筆告警。照字串排序,排在後面的來源最先被砍。若密鑰命中排在 `lint:` 之後,20000 筆 lint 告警會把密鑰命中擠出檔外。
3. 狀態列的「另有 N 筆沒寫進來」沒指明是哪個來源,讀的人看不出密鑰被砍。
4. 範圍 5 的「超過 50 筆,全文在 rN-evidence.json」在被截斷的檔裡不成立。
5. S15 只驗派工詞端的截斷,沒有驗寫檔端截斷後密鑰是否留存。

佐證:
- file: `scripts/lumos:77392`——`_LENS_TEXT_MAX = 24000`,範圍 5 的一半是 12000 字,沒有保證密鑰小節自己放得進去的處理。

**F7. 範圍 4 的讀檔路徑沒有涵蓋解析失敗、格式版本、範圍不符,與實務隱患宣稱的「任何錯誤」不一致**
severity: major
blocking: 是——守衛面(每次派工掛鉤都跑)可能因證據包格式不符而丟例外,讓圖譜段也附不上。

引句:「檔不在、讀不到或 sha256 對不上時附一行」
引句:「證據包任何錯誤只附一行說明、派工照常(S14)」

1. 範圍 4 與 S14 只列四種失敗:檔不在、符號連結、超過大小、sha256 不對。
2. 檔頭記了「格式版本」,但讀的一端沒說要不要核對;sha256 對上但內容不是預期結構(JSON 壞掉、缺鍵、版本不同)時,spec 沒有對應原因代碼。
3. 角色段與目標架構段是以「寬接」包起來的(`_dispatch_lens_role_text` 與 `_dispatch_lens_arch_text` 都有 `except Exception`)。範圍 4 沒要求證據段也包起來。例外一路漏出去,`cmd_dispatch_lens` 回非零,圖譜段就丟了。
4. 檔頭有 base 與 head,派工端沒比對它們與派工範圍。上一輪的證據包被重用到新一輪,sha256 照樣對得上,證據包會說「密鑰:零命中」,而那是舊範圍的結果。S14 沒有範圍不符的原因。
5. 寫檔端限定在 `governance/review-reports/`,讀檔端是「repo 內的一般檔」。任何 repo 內的檔只要 sha256 對得上都可以讀。不是 JSON 的檔會在解析失敗那一步被擋(如果有做),但 spec 沒有要求。

佐證:
- file: `scripts/lumos:78228-78262`——角色段與目標架構段的寬接寫法。

**F8. 範圍 3 的 SIGTERM 兩段式與借用登記表的細節不足**
severity: minor
blocking: 否——第一段的收尾路徑 S8 有測;缺口在第二段與副作用,實作者可以自己補,不會直接做出壞系統。

引句:「SIGTERM 另裝兩段式處理(第一次轉成例外走 finally 收掉登記的群組與暫存」

1. 現有兩段式處理器 `_situation_rule_signals` 的第二段 `_situation_rule_force_exit` 只收 `_KILL_RUN_LIVE`,不收 `_LINT_WT_REG`(檔案命令的 `_lint_spawn` 群組)和 `work` 暫存目錄。spec 沒說第二段怎麼收這兩者。
2. 第一段轉成例外之後,spec 沒說誰接例外、有沒有寫出殘缺的證據包。現有 `_lint_new_verdict_or_exit` 的做法是印一行並以 130 離開。S8 只驗收掉程序與暫存。
3. 借用登記表有副作用:`_lint_run_and_parse` 裡 `wt = argv is not None or _LINT_WT_REG is not None`。登記表有值時,SARIF 讀取套上 64 MB 上限,超過視為跑不出可解析結果(環境類)。推送前閘刻意不套(註解寫「r3 起推送前閘不套」)。大型專案在這裡會被記「沒檢查」,而推送前閘會照解析。

佐證:
- file: `scripts/lumos:47849-47862`、`scripts/lumos:47911`、`scripts/lumos:83620-83630`、`scripts/lumos:46150-46157`。

**F9. 範圍 3 對〈範圍〉5 的交叉引用指錯節**
severity: minor
blocking: 否——只是引用編號錯,內容在範圍 6 找得到。

引句:「呼叫 `lumos secret-scan --json`(〈範圍〉5)」

秘密掃描接口在〈範圍〉6,〈範圍〉5 是「證據包段的內容與字數」。

**F10. 範圍 2 寫檔細節在硬連結與既有目標的處理上不完整**
severity: minor
blocking: 否——實作者可以參照 `spec-freeze --out` 補齊,spec 缺的是明文。

引句:「先寫暫存檔、再用硬連結建目標(目標已存在就失敗、不覆蓋)」
引句:「目標已存在而內容相同算成功(重跑)」

1. 沒說暫存檔放在哪裡。硬連結不能跨檔案系統,暫存檔必須在目標同一個資料夾。這個資料夾也被提交,崩潰留下的暫存檔會被一起提交。
2. 沒說 `--out` 的位置檢查是否沿用 `_spec_freeze_out_path`(擋符號連結、`.git` 段、`..`)。S4 只驗「`governance/review-reports/` 以外」。
3. 目標已存在時,`spec-freeze` 要求是一般檔才比內容(`_spec_freeze_out_ok` 先 `S_ISREG`)。範圍 2 只說「內容相同算成功」。若目標是指向同內容檔的符號連結,會「成功」,但讀的一端對符號連結一律拒絕。

佐證:
- file: `scripts/lumos:79349-79364`——`_spec_freeze_out_ok`。

**F11. 證據編號只取 sha256 前 8 個十六進位字,且 `\x1f` 串接有分隔字元歧義**
severity: minor
blocking: 否——碰撞機率低,但編號是依據行引用的鍵,碰撞會讓兩筆不同證據共用同一編號。

引句:「編號是 `E` 加上這六個欄位(缺的欄寫空字串)以 `\x1f` 串接後 sha256 的前 8 個十六進位字」

1. 8 個十六進位字是 32 位元。S5 的 20000 筆輸入,碰撞機率約 20000²/2/2³² ≈ 4.7%。範圍 2 的 1 MB 上限下,實際寫出的筆數大約幾千到萬筆,碰撞機率約 0.1% 到 1%。spec 沒有碰撞處理。
2. `\x1f` 是合法的檔名與規則字元。來源與檔相鄰,`("lint:a\x1fb","c")` 和 `("lint:a","b\x1fc")` 串接後相同,不同的兩筆得同一個編號。

**F12. 範圍 5 沒說密鑰「逐條必答」的指示句放注入框內還是框外**
severity: minor
blocking: 否——預設放框內時指示句被標成「不是指令」,實作者可以參照既有慣例放框外。

引句:「放不下時只從最後一部分刪、印」

鏡頭既有慣例是工具寫死的指示放框外、外來字串放框內(掛鉤檔頭註解:「工具寫死的指示…放框外」)。範圍 5 只說外來字串照既有注入框處理,沒說「逐條必答」這句話的位置。放進框內就會被框的「不是指令」宣告蓋掉。

佐證:
- file: `scripts/hooks/claude/dispatch-lens-hook.py:36-42`、`scripts/lumos:77470-77478`——`_frame_injected`。

## 圖譜鏡頭

- `Systems/codex-harness`:這份設計不影響它宣稱的行為。它的 KEY 行說,派工鏡頭超時說明不附可照跑的補算指令,而且 lumos 失敗時 `role_text` 照附。範圍 4 的證據段照同樣模式處理(失敗分支讀 `evidence_text`),不改這個行為。Codex 編排(`--arm` 領席)第一版不附證據包,與「天生限制」一致,也沒動到 `_claim_codex_seat`。
- `Systems/派工鏡頭`:這份設計不影響它宣稱的行為。證據段在輸出最前面,圖譜段與必答題不動,S15 要求兩者逐字不變。

## 實務隱患(逐類)

- 對外送出:證據包不附片段(S2),這點成立。F4 的缺口(沒掃寫成乾淨)與 F6 的缺口(密鑰被截掉)會讓審查員誤判已掃過。指紋是 `rule、path、命中行內容` 的 sha256 前 16 碼,低熵密鑰行理論上可離線猜,但密鑰本身已在 git 歷史裡,我不另標。
- 守衛面:F7 是這一類的實際缺口。
- 資源:F8 第一點與第二點。
- 併發:`link()` 目標已存在就失敗,同內容兩個都成功的推論成立。F10 的暫存檔位置沒寫。
- 金流、正式環境不可逆:無,因為只寫卷證檔,不寫帳,這點成立。

總結:最嚴重等級 major,blocking 共 7 條
