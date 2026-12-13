severity: major

**F1. 超過 1 MB 的截斷會先砍掉密鑰命中,而且不留痕**
severity: major
blocking: 是——實作者照字面做,密鑰命中會在大證據包裡被悄悄丟掉,而證據包仍顯示密鑰掃描成功。

spec 段落:範圍 1(排序)、範圍 2(大小上限)、範圍 5、S5、S15。

1. 範圍 1 規定條目依「來源、檔、行、規則、欄、提交」排序。範圍 2 規定超過 1 MB 時只寫前面幾筆。
2. 輸入:新增告警閘因設定檔或大規模改動產生 20000 筆告警(S5 的情境),另有 3 筆密鑰命中。
3. 來源字串 `lint:<driver>` 排在密鑰來源之前,所以密鑰命中落在被截掉的尾端。
4. 來源狀態只多一列「另有 N 筆沒寫進來」,沒說明被截的是哪個來源。密鑰來源的狀態仍是「成功」,不會觸發「資安沒掃到」。
5. 派工端的優先順序(範圍 5、S15)只能處理檔裡有的筆。檔裡已經沒有的密鑰命中,「逐條必答」小節無從列出。
6. S5 只驗「檔 ≤ 1 MB 且狀態列有寫另有幾筆」,沒驗任何來源優先權,測試抓不到這個洞。

引句:「證據包超過 1 MB 時只寫得下的前面幾筆,來源狀態多一列」
引句:「放不下時只從最後一部分刪、印」

佐證:spec 沒有規定來源之間的排序或截斷優先權。範圍 5 只管派工詞那一層(S15),檔層的截斷沒有對應規則。

**F2. 新增告警閘判成 blocked 或 warn 時,證據包會把部分沒跑的命令算成「有檢查」**
severity: major
blocking: 是——審查員會把「lint 已檢查、只有這幾筆」當成完整結論,違反 S7 想守的「不把沒跑寫成乾淨」。

spec 段落:範圍 3①、S7、實務隱患「資源」。

1. 範圍 3① 規定判定狀態是 clean、blocked 或 warn 才算有檢查,其餘才記「沒檢查」。
2. 輸入:`.lumos/lint.json` 宣告兩條命令。ruff 報出 1 筆新增告警,另一條(例如 semgrep)卡住逾時。這就是題目裡的「外部掃描卡住不回」。
3. 走到的程式:逾時的命令記為 `undone` 的 env 類。`_lint_new_classify` 在有 env 類未完成時,若同時有新增告警就判成 `blocked` 或 `warn`。`env-unavailable` 只在沒有任何 hard 項時才出現。
4. 結果:狀態是 blocked,spec 把它當「有檢查」,只取那 1 筆。逾時命令的資訊、檔太大沒掃(`oversize`)與預算不足沒跑(budget)的訊息都沒進證據包。
5. 借用 `_LINT_WT_REG` 還會連帶改變另一件事。`_lint_run_and_parse` 在登記表有值時套 64 MB SARIF 讀取上限,超過就回「沒跑」。推送閘(登記表為 None)沒有這個上限。大型專案推送閘能解析、證據包卻記成沒跑,兩邊結論分岔。spec 沒提到這個副作用。

引句:「判定狀態是 clean、blocked 或 warn 才算有檢查;其餘(off、no-config、no-files、not-checked、env-unavailable)來源狀態記」

佐證:
- file: `scripts/lumos:48619`——`_lint_new_classify`,`hard` 與 `env_undone` 並存時判成 blocked 或 warn。
- file: `scripts/lumos:47870`——`wt = argv is not None or _LINT_WT_REG is not None` 套 SARIF 上限。
- file: `scripts/lumos:47911`——`_LINT_SARIF_MAX_BYTES = 64 MB`,註解寫明推送前閘刻意不套。

**F3. 派工端只驗檔與 sha256,不驗證據包屬於這次派工的範圍**
severity: major
blocking: 是——重跑、修補輪、複製舊標記行時,舊證據包會被當成現在的證據附上,而且沒有任何警示。

spec 段落:範圍 4、S14。

1. 範圍 1 規定檔頭記 base 與 head 的完整提交編號。範圍 4 的讀檔只做防符號連結、大小上限與 sha256 比對。
2. 輸入:r1 的證據包是針對 r1 的 head。修補後 HEAD 前進,編排者在 r2 派工詞沿用 `LUMOS-EVIDENCE: …r1-evidence.json#<sha>` 那一行,或把它貼進修補差異範圍的派工詞。
3. 檔沒變,所以 sha256 對得上,證據包段被附在 r2 的圖譜段之前。上面還寫著 r1 的「lint 零筆」與密鑰命中,審查員會把它當成現在的結果。
4. `--evidence` 的讀端沒有限制路徑在 `governance/review-reports/` 底下(寫端有)。這項是順帶記一筆,不單獨計。

引句:「比對 sha256,把證據包段組在輸出最前面」
引句:「檔不在、讀不到或 sha256 對不上時附一行」

佐證:spec 的原因代碼清單(S14 列的幾種)沒有「範圍不符」或「版本不符」一項,spec 全文也沒有拿檔頭的 base/head 對照派工範圍的步驟。

**F4. 兩段式 SIGTERM 的例外型別、第二段、巢狀處理器與 SIGHUP 都沒定義,S8 只測第一段**
severity: minor
blocking: 否——主路徑(第一段、用既有的 KeyboardInterrupt 慣例)收得掉,缺的是第二段與邊角,殘留靠既有的一天清殘骸兜底。

spec 段落:範圍 3①、S8。

1. spec 寫「第一次轉成例外」,沒指定例外類別。範圍版判定裡的作弊比對有 `except Exception` 包住整段。若自訂的中斷例外繼承 `Exception`,SIGTERM 落在這段時會被記成 `guard` 錯誤,程序繼續跑完並寫檔,等於沒被中斷。
2. 既有的 `_situation_rule_signals` 已經做這件事,轉成 `KeyboardInterrupt`。spec 沒說要重用它。
3. 範圍版判定跑整專案命令那段,自己又裝了一層 `_situation_rule_signals`。該處第二個訊號走 `_situation_rule_force_exit` 然後 `os._exit(130)`,只收 `_KILL_RUN_LIVE`,不收 `_LINT_WT_REG` 的 `work`,也不刪 `.lumos/lintbase-*`。spec 的第二段「強制結束」沒寫要收登記表,實作者可能照這條既有路徑寫,留下 lintbase。
4. 只裝 SIGTERM。`evidence-pack` 要「放背景跑」,關終端或工具逾時送的 SIGHUP 預設直接殺程序,沒有任何收尾。既有 `_situation_rule_signals` 三種訊號都接。
5. S8 只驗第一段送 SIGTERM。第二段與 SIGHUP 沒有測試。

引句:「第一次轉成例外走 finally 收掉登記的群組與暫存、並提示再送一次強制結束,第二次強制結束」

佐證:
- file: `scripts/lumos:48809`——作弊比對的 `except Exception`。
- file: `scripts/lumos:49141`——整專案命令段的 `_situation_rule_signals(... force_rc=130 ...)`。
- file: `scripts/lumos:83619`——`_situation_rule_force_exit` 只收 `_KILL_RUN_LIVE` 後 `os._exit`。
- file: `scripts/lumos:83637`——`_situation_rule_signals` 同時接 SIGTERM、SIGHUP、SIGINT。

**F5. 密鑰掃描、風險分級與影響節點三個來源,在程序內或另開程序、逾時與中斷收尾上都沒寫清楚**
severity: minor
blocking: 否——spec 只說「呼叫」,依實作方式有一種會留下孤兒程序與暫存目錄,但不影響產出內容的正確性。

spec 段落:範圍 3②③④、範圍 6、實務隱患「資源」。

1. spec 只寫「呼叫 `lumos secret-scan --json`」。若實作成另開程序:SIGTERM 轉成例外後,`subprocess.run` 只殺直接子程序(SIGKILL)。secret-scan 自己開的 gitleaks(`_lint_spawn`,獨立 session)和 `lumos-secret-scan-*` 暫存目錄在 SIGKILL 後都沒人收。
2. 若實作成程序內呼叫:csharp-sec-b 的 secret-scan 只在 `own`(登記表為 None)時才把暫存目錄寫進登記表的 `work`。evidence-pack 已建登記表,所以暫存目錄只靠 `finally` 收,第二段強制結束時會留下。
3. 實務隱患只交代新增告警閘有 300 秒預算。secret-scan 自己有另一個預算,兩者與 pitfalls、impact 合起來沒有整體逾時。
4. S8 只測 lint 命令。S17、S18 沒有中斷測試。

引句:「新增告警閘自己的預算(預設 300 秒)照用,編排者放背景跑」

佐證:
- file: `/Users/enzo/harness/lumos-toolchain` 的 `csharp-sec-b:scripts/lumos`,約 61080 行:`own = _LINT_WT_REG is None`,只在 own 時設 `_LINT_WT_REG["work"] = tmp`。
- file: 同分支 `scripts/lumos`,約 60668 行:`_ss_spawn_wait` 走 `_lint_spawn`,工具群組只登記進當前程序的登記表。

**F6. 硬連結寫檔沒規定暫存檔的名稱、位置與清理**
severity: minor
blocking: 否——實作者若照既有慣例寫就沒事,spec 沒釘死,選錯會讓 S4 的併發保證失效。

spec 段落:範圍 2、S4。

1. 硬連結要求暫存檔與目標同一檔案系統,所以暫存檔必在 `governance/review-reports/<編號>/`。那是會被提交進 git 的卷證目錄。
2. 若暫存檔名取固定的 `<out>.tmp`:兩個程序同時寫時,A 開檔寫入後 B 用 `"w"` 截斷覆寫,再由 A 對目標建連結。目標內容變成 B 的資料,A 卻回報成功。這正好破壞 S4 的「只有一個成功」。
3. 兩段之間被強殺時(第二段訊號或 SIGKILL),暫存檔留在卷證目錄。後續 `git add` 該目錄會把它收進提交。
4. 既有的 `_write_bytes_atomic` 已經用 pid 加 uuid 加 `O_EXCL` 命名,並在任何 BaseException 時刪暫存檔。spec 沒說要重用,也沒說暫存檔名的規則。

引句:「先寫暫存檔、再用硬連結建目標(目標已存在就失敗、不覆蓋)」

佐證:file: `scripts/lumos:35042`——`_write_bytes_atomic` 的暫存檔命名與 BaseException 清理。

**F7. 衝突時叫人刪舊檔,但舊檔的 sha256 可能已寫進進行中的派工詞**
severity: minor
blocking: 否——只會讓後續席位附不上證據包(附一行「沒附上」,派工照常),不會讓派工壞掉。

spec 段落:範圍 2、S4。

1. 兩個會談對同一範圍同時跑 `evidence-pack`。證據包內容含逾時、工具沒裝這類與負載相關的狀態,兩次結果常常不同,輸的一方被要求刪檔。
2. 輸入:A 先寫成,並把 `LUMOS-EVIDENCE: …#<shaA>` 放進派工詞。B 被擋下,照訊息印出的 `rm` 刪掉舊檔,重跑寫出新內容(shaB)。
3. A 之後再派的席位拿 shaA 去對,檔已換成 shaB,於是 sha 對不上。證據包段附一行「沒附上」,卷證裡的檔也換成 B 的版本。
4. 訊息只講「刪掉舊檔」,沒提示先確認有沒有派工詞已引用它。

引句:「內容不同就拒絕,訊息印出刪掉舊檔的字面指令或改用下一輪的檔名」

**F8. 「逐條必答」小節加來源狀態列可能就超過 12000 的段上限,spec 沒說超過時怎麼辦**
severity: minor
blocking: 否——只影響罕見的大量密鑰命中,但行為未定義會導致實作任意選邊。

spec 段落:範圍 5、S15。

1. 段上限是 `_LENS_TEXT_MAX` 的一半,也就是 12000 字。必答小節最多 50 筆。
2. 每筆至少有規則、檔路徑、行、提交前 8 碼、編號。C# 專案路徑常有一百多字,50 筆很容易接近或超過 12000 字。
3. spec 規定「只刪最後一部分」。若必答小節加狀態列本身就已超過上限,沒寫應該超過上限照附,還是截掉必答、再印另有 N 筆。S15 只測「必答小節在、其他證據被刪」。

引句:「小節(最多 50 筆,超過印」
引句:「不動圖譜段的上限與鏡頭快取(總長因此可能超過」

**F9. 掛鉤沒規定 `LUMOS-EVIDENCE` 值含 NUL 或無法編碼字元時怎麼辦,例外會讓圖譜段一起丟掉**
severity: minor
blocking: 否——需要寫歪的標記行才觸發,但後果是圖譜段全丟,與 spec 自己宣稱的守衛面承諾矛盾。

spec 段落:範圍 4、S10、實務隱患「守衛面」。

1. 輸入:派工詞裡有一行 `LUMOS-EVIDENCE: a\0b#<sha>`,或值含單獨的 surrogate。
2. 既有掛鉤只對 `LUMOS-IMPACT`/`LUMOS-SPEC` 的值檢查 NUL(`"\0" in (rng or spec)`)。新的證據包值要傳進 `subprocess.run(argv)`,NUL 會丟 `ValueError`,surrogate 會丟 `UnicodeEncodeError`。`main()` 只接 `TimeoutExpired` 與 `OSError`。
3. `guard(..., swallow=False)` 把例外往上丟,掛鉤整個失敗,圖譜段一併附不上。
4. spec 的 S10 只驗「路徑含空白」,沒有 NUL 或不可編碼的案例。

引句:「證據包任何錯誤只附一行說明、派工照常」

佐證:
- file: `scripts/hooks/claude/dispatch-lens-hook.py:540`——只對 `rng or spec` 做 NUL 檢查。
- file: `scripts/hooks/claude/dispatch-lens-hook.py:576`——`subprocess.run` 只接 `TimeoutExpired` 與 `OSError`。
- file: `scripts/hooks/_hookevent.py:176`——`guard` 在 `swallow=False` 時重新丟出例外。

**F10. 範圍 3② 的交叉引用指向錯的條目**
severity: minor
blocking: 否——只是引用錯號,讀者會找不到密鑰掃描接口的定義,不影響實作決定。

spec 段落:範圍 3②。

1. 範圍 3② 寫「呼叫 `lumos secret-scan --json`(〈範圍〉5)」。
2. 範圍 5 是「證據包段的內容與字數」。密鑰掃描接口在範圍 6。

引句:「(〈範圍〉5)。③風險分級的內建提示與棧別提問表態」
引句:「(依賴 Systems/secret-scan,寫這版時在本機分支」

**其餘各節**
- 白話、為什麼、PRIOR-ART、RETIRE-IF、範圍 7(開關)、不做、依據來源、REVISIT:已讀,無 finding。
- 回退:已讀。gate off 與「只寫卷證檔」的說法站得住。要注意,還原掛鉤那支檔屬 ANCHOR_FILES,需要 `lumos anchor approve --note`,spec 沒寫(見下方固定席判定)。
- 預設姿態逐項:
  - 外部掃描卡住:見 F2、F4、F5。
  - 兩會談併發:見 F6、F7。
  - 派工詞撐爆:見 F8。
  - 掛鉤時間上限:evidence 讀 1 MB 加 sha256 不是熱路徑,無 finding。
- 風險類:
  - 對外送出:不附片段的設計成立。F1 是漏掉資料,不是外洩。
  - 金流、正式環境不可逆:無,只寫卷證檔。
  - 守衛面:見 F9。

**固定席節點逐條判**
- `Systems/anchor-integrity`(RISK):不影響合約。掛鉤在 `ANCHOR_FILES` 內,實作時要跑 `lumos anchor approve --note`。回退「還原掛鉤」只要還原到已簽版本就能過 verify。~/.claude/hooks 的副本在錨點之外,本來就是既有邊界。
- `Systems/bound-tests-gate`(INVARIANT):不影響。spec 沒動 code-loop 的綁定測試閘判法。
- `Systems/lumos-cli-lifecycle`(INVARIANT):不影響。re-inject 的 sentinel 行為沒被動到。掛鉤與 lumos 版本錯開靠 S11 退路處理。
- `Systems/canary-audit`(INVARIANT):不影響。沒碰 canary record 或 second 的落盤與 rc 行為。
- `Systems/design-loop`(INVARIANT):不影響。處置閘、審材格式與 [SN] 綁定測試這幾條不受影響。
- `Systems/nested-agent-permission-scope`(RISK):不影響。該節點管 autonomous-loop 的 claude -p 子程序權限,本計劃只改派工詞附加內容。
- `Issues/派工鏡頭跨repo用不了的說明埋太深`:不影響。證據包讀檔限本 repo,跨 repo 時會落到原因代碼附一行,與該 Issue 的行為相容。
- `Systems/codex-harness`:不影響。spec 明說 Codex 編排第一版不附證據包。

總結:最嚴重等級 major,blocking 共 3 條
