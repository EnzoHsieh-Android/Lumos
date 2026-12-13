severity: major

**F1 證據包沒有檢查是不是這一輪範圍的證據**
severity: major
blocking: 是——審查席會把別的範圍的證據當成這一輪的,而且發現不了,實作者會做出會誤導審查的系統。
1. spec 範圍 4:派工掛鉤只轉 `LUMOS-EVIDENCE: <路徑>#<sha256>`,lumos 端只做「比對 sha256」。證據包檔頭雖記了 base 與 head 的完整提交編號(範圍 1),但 `dispatch-lens` 不拿它跟自己的 `<base>..<head>` 比。
2. S14 的失敗清單是「檔不在、符號連結、超過大小、sha256 對不上」,沒有「範圍不符」。
3. 具體場景:代碼審修補輪的派工詞還貼著上一輪 `r1-evidence.json` 的標記行。檔存在、sha256 也對,lumos 把 r1 的證據(例如密鑰命中為空)原樣放在 r2 的派工詞最前面。sha256 只防檔案被改,防不了貼錯輪。
4. 派工掛鉤只是照派工詞的標記轉旗標,所以這個洞靠 lumos 端補。
- 引句:「檔頭記 base 與 head 的完整提交編號、格式版本」
- 引句:「檔不在、讀不到或 sha256 對不上時附一行「證據包沒附上」與原因代碼」
- 佐證 file: `scripts/lumos:78314` `_dispatch_lens_graph` 在這裡已經算出 `base_sha`、`head_sha`,證據包比對可以直接用它們。

**F2 檔案寫入大小截斷時,密鑰命中最先被丟掉**
severity: major
blocking: 是——超過 1 MB 時,最該保留的證據被靜默刪掉,而且丟了哪一類看不出來。
1. 範圍 1 規定條目依「來源、檔、行、規則、欄、提交」排序。範圍 2 規定超過 1 MB 時「只寫得下的前面幾筆」。
2. 來源字串是 `lint:<driver 名>`(`scripts/lumos:47763`,`"source": f"lint:{driver_name}"`)。以來源排序,`lint:*` 排在 `secret-scan` 之前。
3. S5 本身就用 20000 筆告警。數量一大,被截掉的是排最後的密鑰命中。來源狀態只多一列「另有 N 筆沒寫進來」,沒講是哪個來源被截。
4. 派工端 S15 的「密鑰逐條必答」最多 50 筆,資料來自這份檔,檔裡沒有就答不了。
5. 範圍 5 的「放不下時只從最後一部分刪」是派工段的順序,檔案寫入的截斷沒有同一條優先順序。
- 引句:「證據包超過 1 MB 時只寫得下的前面幾筆,來源狀態多一列「另有 N 筆沒寫進來」。」
- 引句:「條目依「來源、檔、行、規則、欄、提交」排序」

**F3 新增告警閘的判定結果沒有逐項對應,spec 會漏掉三類東西**
severity: major
blocking: 是——spec 只寫「clean/blocked/warn 才算有檢查」,照字面做出的證據包會把沒掃的檔記成有掃。
1. `_lint_new_verdict` 範圍版的 `out["new"]` 是 `guard_new + out["new"]`(`scripts/lumos:48731`)。前半是測試防竄改的候選,由 `_tg_cand` 產生(`scripts/lumos:59861`),格式是 `{rule,file,line,side,key,ident,message,verify}`,沒有 `source` 鍵。spec 要求「來源寫 `lint:<driver 名>`」,對這些候選沒有 driver 可寫。
2. 沒宣告任何 lint 工具、但有作弊候選時,`guard_hard` 為真,狀態照樣走到 blocked 或 warn。spec 把它當「有檢查」,來源名稱卻無處可填。
3. 「clean/blocked/warn」下面還藏著沒掃的部分:
   - `out["oversize"]`:太大不掃的檔。
   - `out["undone"]`:預算不足沒跑到的命令,以及 env 類的失敗。
   - `out["uncovered"]`、`out["sep_emptied"]`。
   - `waived`:已放行的告警被 `kept` 過濾掉(`scripts/lumos:48905`)。
4. `_lint_new_classify`(`scripts/lumos:48619`)的順序是:有新增告警、oversize 或 hard_undone 就先判 blocked 或 warn。`uncovered` 與 `sep_emptied` 的「沒檢查」只在沒有任何 hard 項時才出現。所以「有一筆新增告警、另有 3 支檔沒被涵蓋」會判成 blocked。spec 把它記成已檢查,那 3 支檔的「沒檢查」資訊就丟了。
5. 這違背範圍 3 自己的原則:「不把沒跑當乾淨」(預期值表 S7)。
- 引句:「判定狀態是 clean、blocked 或 warn 才算有檢查;其餘(off、no-config、no-files、not-checked、env-unavailable)來源狀態記「沒檢查」並附狀態。」
- 引句:「結果只取規則代號與位置,來源寫 `lint:<driver 名>`」
- 佐證 file: `scripts/lumos:48619` 是 `_lint_new_classify`。

**F4 範圍 3 的 ③④ 對輸出形狀的假設跟程式不符**
severity: major
blocking: 是——欄位對不上,規則代號不存在,檔與行的宣稱是錯的。
1. spec 說「③④本來沒有位置,檔與行寫「-」」。`pitfalls --diff --json` 的 `claims[]` 其實有 `file` 與 `line`(`scripts/lumos:72250`,`{"file","line","class","pattern","question"}`),只有 `stack_questions` 沒位置。
2. 帶 `--no-lint` 時走 `scripts/lumos:72306` 的 fallback,claims 沒有 `source`,也沒有 `rule` 鍵。可用欄位是 `class`、`pattern`(正規式字串)與 `question`(整句問題文字)。spec 的「規則代號」要填什麼、「不收工具訊息」時 `question` 算不算工具訊息,都沒有定義。S2 只驗「一筆有位置的新增告警」,沒有驗 ③。
3. ④ `impact --diff --json` 讀的是會談工作樹的圖譜,`_vault = _vault_in(repo_root)`(`scripts/lumos:75822`)。`dispatch-lens` 圖譜段是刻意從 base 讀,理由見 Systems/派工鏡頭 WHY:「設計審從分支工作樹讀,印自由文字等於讓分支作者把話塞進審查員的派工詞」。④ 的節點名來自工作樹,等於被審分支新增的節點名可進派工詞。
4. 範圍 5 的注入處理清單只列「規則代號、檔名、driver 名」,沒有節點名與 `class`,S16 也沒測。④ 的 `rule` 欄位要放什麼同樣沒定義。
- 引句:「③④本來沒有位置,檔與行寫「-」。」
- 引句:「會進派工詞的外來字串(規則代號、檔名、driver 名)照鏡頭既有的注入框與控制字元處理。」
- 佐證 file: `scripts/lumos:72306`(no_lint 的 fallback 沒有 source 鍵),`scripts/lumos:75822`(impact 讀工作樹圖譜)。

**F5 借用子程序登記表會連帶改變 SARIF 讀取行為,證據包與推送閘的判定會分岔**
severity: minor
blocking: 否——結果是誠實標「沒檢查」,不會把沒掃的標成乾淨。實作者做出的是偏嚴但不誤導的證據包。
1. spec 的依據只寫「`_lint_spawn` 在登記表有值時本來就登記子程序群組」。
2. 登記表有值還會改變 `_lint_run_and_parse`:`wt = argv is not None or _LINT_WT_REG is not None`(`scripts/lumos:47849`),SARIF 超過 `_LINT_SARIF_MAX_BYTES`(64 MB)就當成「這條跑不出可解析結果」。同檔的說明明寫「推送前閘超過上限會被歸成環境不可用、自動放行 …… 那條照舊整份解析」(`scripts/lumos:47911` 註解寫「r3 起推送前閘不套」)。
3. 場景:Roslyn 整個方案的大報告,推送閘會完整解析並判擋,證據包卻因為借用登記表而記「沒檢查 env-unavailable」。同一個範圍,兩邊判定不同,spec 沒有提到。
4. `_lint_spawn` 在登記表有值時還會封鎖 SIGTERM 到開完程序為止(`scripts/lumos:47633`),屬於預期行為,不是問題。
- 引句:「`_lint_spawn` 在登記表有值時本來就登記子程序群組」
- 佐證 file: `scripts/lumos:47849`,`scripts/lumos:47911`。

**F6 SIGTERM 轉成的「例外」型別沒指定,有一處會吞掉它**
severity: minor
blocking: 否——只要實作者照既有慣例選 KeyboardInterrupt 就沒事,但 spec 沒要求,S8 又只驗「命令子程序被收、lintbase 被刪」。
1. 範圍 3 說「第一次轉成例外走 finally」。`_lint_new_verdict` 範圍版的內層有 `_lint_new_guard` 的 `except Exception`(`scripts/lumos:48809`),把「比對工具任何程式錯」記成沒跑完。
2. 若實作者用一般 `Exception` 子類,第一個 SIGTERM 在比對階段被吞掉,後面的 lint 命令照跑,等於沒中止。
3. 既有慣例是 KeyboardInterrupt,理由也寫在 `_lint_new_run_projects` 的註解(「不是 Exception …… 被中斷不會變成放行」)。
4. 同一段還有一個重複點:範圍 3 沒提到整專案命令(`.lumos/lint-project.json`),`_lint_new_verdict` 會連它一起跑。那段已經自己用 `_situation_rule_signals`(`scripts/lumos:49141`)裝兩段式處理,離開時還原成外層的處理器。外層另裝兩段式後,兩層各自計「第一個訊號」,第二個 SIGTERM 在整專案命令之外會被當成第一次,不會強制結束。
5. S8 沒涵蓋整專案命令路徑。
- 引句:「SIGTERM 另裝兩段式處理(第一次轉成例外走 finally 收掉登記的群組與暫存」
- 佐證 file: `scripts/lumos:49141`,`scripts/lumos:48809`。

**F7 密鑰掃描 `--json` 的狀態與寫帳面不夠分**
severity: major
blocking: 是——規格只定義了「有命中」那一格,其他格會讓證據包把沒掃的記成乾淨,或在 `--json` 下仍然寫帳。
1. 現行(`csharp-sec-b`)的 `cmd_secret_scan` 離開碼是:乾淨、沒有要掃的、關掉、只提醒模式、專案沒開都回 0;命中或沒掃回 1;工具沒裝或太舊回 3(`scripts/lumos:60896`)。spec 把 `--json` 定成「有命中也回 0」,但沒定義另外幾種狀態的 `--json` 輸出。
2. 專案沒開(gate off)和 `LUMOS_SKIP_LINT_NEW` 同類的 `LUMOS_SKIP_SECRET_SCAN=1`,回 0 且無命中,和「掃過、乾淨」無法分辨。S18 只測「gitleaks 沒裝」,不測 off、略過、逾時。
3. 這幾條路原本都會寫治理帳:`skipped`、`skipped-env`、`not-scanned`、`warned`、`relax-deferred`、`blocked`、`passed`(`csharp-sec-b:scripts/lumos` 行 60854、60858、60863、60882、60963、61132)。S17 只在「命中」那條路驗「治理帳行數不變」。要寫成「`--json` 一律不寫」,每個 `_ss_record` 與 `_ss_state_save` 呼叫點都得改。
4. 逾時在現行是 rc1(沒掃),被 spec 的「有命中也回 0」只覆蓋命中;逾時要不要也回 0 沒寫,證據包靠什麼分辨沒定義。
- 引句:「`--json` 模式**不寫治理帳**、有命中也回 0(命中是資料不是失敗)」
- 引句:「工具沒裝、太舊、逾時時,證據包來源狀態記「沒檢查」並另標「資安沒掃到」。」
- 佐證 file: `csharp-sec-b:scripts/lumos:60896`(離開碼說明),`csharp-sec-b:scripts/lumos:60847-60882`(`_ss_record` 與各路徑寫帳)。

**F8 派工掛鉤的「原因句表」沒有資料來源,路徑與重叫邊界也沒定**
severity: minor
blocking: 否——實作者會自己補,但可能做出一份用不到的表。
1. 範圍 4 說「掛鉤另立對應的原因句表」,但 JSON 欄位只定了 `evidence_text`。「證據包沒附上」那行是 lumos 組好放進 `evidence_text` 的文字,掛鉤沒有原因代碼可查。表沒有輸入通道。若要掛鉤自己組句,JSON 要多一個欄位(像現有失敗列的 `lens_fail`),spec 沒寫。
2. `--evidence` 的路徑要相對誰:派工掛鉤在 `CLAUDE_PROJECT_DIR` 下叫 `lumos --repo`,證據包由編排者在別的目錄(或工作樹)寫。「只收 repo 內的一般檔」,但 S10 的例子 `/tmp/a b/r1-evidence.json` 在 repo 外。範圍 1 印的 `<路徑>` 是相對 cwd 還是相對 repo 根沒定。spec-freeze 用 `_spec_freeze_rel(top, prefix, plan)` 處理這件事(`scripts/lumos:79495`)。
3. 讀檔與寫檔的收範圍不同:寫只收 `governance/review-reports/`,讀只收「repo 內的一般檔」,所以派工詞可指向 repo 內任何檔(只要 sha256 對得上且能解析成證據包)。
4. 派工掛鉤的重叫條件是「rc2、stdout 沒內容、argv 帶選配旗標」(`scripts/hooks/claude/dispatch-lens-hook.py:580`)。新版 lumos 遇到語法錯誤(例如路徑值以 `-` 開頭被 argparse 當成選項)也回 rc2 空輸出,會被當成舊版靜默拿掉證據包,不附「沒附上」那一行。
- 引句:「檔不在、讀不到或 sha256 對不上時附一行「證據包沒附上」與原因代碼,派工照常、rc 不變;」
- 引句:「掛鉤另立對應的原因句表。」
- 佐證 file: `scripts/hooks/claude/dispatch-lens-hook.py:579`(`_opt_flags` 與重叫條件),`scripts/lumos:79495`(spec-freeze 的路徑規格化)。

**F9 `evidence_pack.gate` 預設值沒寫**
severity: minor
blocking: 否——只影響預設行為,實作者可自行補,但 S12 與 S19 需要先約定。
1. 範圍 7 只寫「值 on/off」。`note_lint.gate` 先例的缺省行為各不相同(`scripts/lumos:13229` 起的註解:沒設是 on 還是 warn 要看該區塊)。spec 沒說沒設時是 on 還是 off,也沒說看不懂的值怎麼辦(先例有 warnings 行)。
2. 依賴預設的測試有 S12(預期附上)與 S19(顯式 off)。缺省不寫,S12 在沒有設定檔的測試倉裡會因實作者選擇而紅或綠。
- 引句:「`.lumos/config.json` 的 `evidence_pack.gate`,值 on/off(比照既有 `note_lint.gate` 等區塊的形狀);」
- 佐證 file: `scripts/lumos:13229`。

**逐節與實務隱患簡述**
- 白話、為什麼、PRIOR-ART、RETIRE-IF、回退、不做、依據來源、REVISIT:已讀,無 finding。
- 內部交叉引用:〈範圍〉5、〈範圍〉6、〈不做〉都指到存在的節,無壞引用。
- 範圍 2 寫檔規則:硬連結建檔的併發語意成立,目標已存在回 EEXIST 再比對內容。spec 沒寫暫存檔放在哪、被 SIGTERM 或例外時誰刪。暫存檔必須與目標同目錄才能 link,所以殘檔會留在 `governance/review-reports/<編號>/`,有被 `git add` 進卷證的風險。S8 只驗 lintbase。這屬於資源類,併入 F8 的「實作者會自己補」層級,不另立。
- 圖譜鏡頭(固定席節點):
  - Systems/派工鏡頭的 WHY「設計審從分支工作樹讀,印自由文字…」:本設計的 ④ 破壞了這條精神,見 F4。
  - 同一份節點的 `_LENS_FAIL_CODES` 與掛鉤 `LENS_FAIL_REASONS` 相等守衛:spec 另立 `_LENS_EVIDENCE_FAIL_CODES` 是正確的做法,不影響。
  - Systems/codex-harness:Codex 編排不附證據包,與「SubagentStart 領席」那段合約不衝突,不影響。KEY「超時說明不附可照跑的補算指令」:本設計附的「另有 N 筆,全文在 rN-evidence.json」不含可執行指令,不影響。
- 實務隱患的風險類:
  - 對外送出:「不附程式片段」站得住;但 ④ 的節點名與 `class` 沒進消毒清單,見 F4。
  - 守衛面:S11、S13、S14 的做法站得住。外層逾時丟證據包是〈不做〉已寫明的取捨。
  - 資源:SIGTERM 與暫存目錄見 F5、F6。
  - 併發:`--out` 的硬連結成立;`_lint_new_clean_stale`(`scripts/lumos:48533`)只清超過一天的 `lintbase-*`,不會誤刪同時在跑的證據包。
  - 金流與不可逆:正確排除。

總結:最嚴重等級 major,blocking 共 5 條
