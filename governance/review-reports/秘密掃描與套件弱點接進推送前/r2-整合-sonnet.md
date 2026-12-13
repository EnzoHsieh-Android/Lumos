severity: major

整體判斷:這份計劃把「推送前不吃專案設定、範圍用集合差、不明就當沒掃」都想清楚了。我照計劃的定版叫法用真的 gitleaks 8.30.1 實跑,另外讀了掛鉤、`_lint_spawn`、`_lint_wt_begin`、`lint-waive`、`_gate_event` 與治理帳分流相關程式,發現三條會讓實作做錯行為,其餘為落點、文件與條件措辭問題。

---

### a1 定版叫法沒釘死 `git log -p` 的輸出格式,使用者的 git 設定會改掉 gitleaks 讀到的內容

severity: major
blocking: 是
判準:照字面實作後,常見的 git 設定會讓檔名錯位、指紋對不上,或讓每次推送都被擋且訊息看不出原因。
引句:「每一樣為什麼要帶(都實測過,見〈實測〉):」

段落:範圍 1〈怎麼叫工具〉的固定參數與〈指紋〉。計劃只釘了 `--text --no-textconv`(屬性檔與文字轉換),沒釘 `git log` 其餘受使用者或版本庫設定影響的輸出。

實跑結果(三筆提交、假權杖當場亂數產生,命令和計劃的定版叫法一樣,範圍用 `HEAD --not --remotes=origin`):

| 設定 | 結果 |
|---|---|
| `diff.noprefix=true` | 離開碼 7、命中數正確,但報告的 `File` 被砍掉第一層:`src/deep/x.env` 變 `deep/x.env`,`設定/金鑰.env` 變 `金鑰.env`。根目錄的檔不受影響。 |
| `color.ui=always` 或 `color.diff=always` | `0 commits scanned`、離開碼 0、no leaks found。 |
| `format.pretty=oneline` 或 `log.date=relative` | 離開碼 7、命中數正確,但提交那欄是空字串,且說掃了 0 筆。 |

後果:
- 指紋要用 `File` 去 `git show <提交>:<檔>` 讀行。路徑錯了就讀不到,命中會變成「照樣算命中,但不給指紋、不能逐筆放行」。
- 同一筆命中在 `diff.noprefix` 機器和一般機器上指紋不同,放行檔不能跨機器共用。
- `color.ui=always` 時,每次乾淨的推送都會被「掃了 0 筆」判成沒掃而擋下。訊息只說筆數對不上,不會說是 git 設定的問題。

修法驗證:在同一份版本庫設定裡同時寫入 `color.ui=always`、`diff.noprefix=true`、`format.pretty=oneline`、`log.date=relative`,把 `--no-color --src-prefix=a/ --dst-prefix=b/ --pretty=medium --date=default` 接進 `--log-opts` 開頭後,5 筆命中、2 筆提交、檔名與提交編號全部正確。這是「git 設定改變 `git log -p` 輸出」這一個根因,不是各別參數的補丁,應統一加一條規則,並為每個受影響的設定各寫一支先紅的測試。

file: `scripts/hooks/pre-push:1-1101` 不涉及;相關現況是 `scripts/lumos:88962` `_choice_shard_scrub_env` 只刪協調變數,使用者的 git 設定原樣傳給子程序。

---

### a2 「`ERR`／`FTL` 開頭的錯誤行」對不上真工具的輸出

severity: major
blocking: 是
判準:這道防「掃描無聲失敗」的檢查,照字面寫出來,在真工具上根本不會觸發,而測試用假工具照樣全綠。
引句:「而且沒有 `ERR` 或 `FTL` 開頭的錯誤行,才是乾淨」

段落:範圍 1〈怎麼判讀〉離開碼 0 那一條,以及預期值表 S4 第三列、S7。

真工具的每一行都帶時間前綴,不帶 `--no-color` 與帶了都一樣,例如 `12:04PM INF 1 commits scanned.`、`12:36PM ERR [git] error: …`。卷證裡的輸出看起來沒有前綴,是因為落地與折入的指令檔 `scrub` 函式用 `sed 's/^[0-9:]*[AP]M //'` 把前綴剝掉了。計劃的「開頭」是從剝過的證據抄來的。

後果:實作者照字面用 `startswith("ERR")` 寫,會得到一個在真工具上永遠不觸發的檢查。S4 第三列用的假工具輸出是 `ERR` 開頭的行,測試會綠。真工具案例 S1、S10、S23、S38 只驗命中,沒有一條驗「有 `ERR` 行但筆數 ≥1」,所以抓不到。
- 另一個方向:若有人把「N commits scanned」那行也用 `^INF` 錨起來,真工具每次都讀不到筆數,每次推送都判沒掃。
- 應在計劃寫明:先剝時間前綴再比對等級字樣。S4 的假工具輸出也要帶時間前綴,或加一條用真工具造出「`ERR` 行加筆數 ≥1」的案例。

---

### a3 「沒檢查」「沒掃」等事件寫進版控的治理帳,沒裝工具的機器每次推送都會弄髒追蹤中的檔

severity: major
blocking: 是
判準:照字面實作會違反既有的「例行推送後版控檔一個位元組都不動」合約,最常見的情形(沒裝 gitleaks)每次推送都觸發。
引句:「沒掃、沒檢查、放寬延後各用一個新種類名」

段落:範圍 1〈治理帳〉、〈沒裝、沒掃時怎麼講〉第一列、判定順序第 5、6 步。

file: `scripts/lumos:1841-1847` `_gov_routes_local`:只有 `(閘名, 種類)` 在 `_GOV_LOCAL_PAIRS` 名單上、而且 `hard` 為 False 的事件才寫本機帳,其餘一律寫版控的 `docs/.governance-log.jsonl`。
file: `docs/lumos-toolchain-knowledge/Projects/治理帳例行紀錄分流_計劃.md:95` S1:「一次提交、推送…只產生例行紀錄時,所有進版控的檔應一個位元組都不變」,綁測試 `t_gov_split_routine_goes_local`。

計劃沒說新種類走哪一本帳。照字面實作,`secret-scan` 加新種類不在名單上,就寫進版控帳。判定順序是「第 5 步找工具(沒裝記沒檢查)」排在「第 6 步算要掃哪些提交(0 筆就不叫工具)」之前,所以沒裝 gitleaks 的機器上,連「沒有東西要掃」的推送也會多一行版控帳。
- 場景:一個人把 `secret_scan.gate` 提交進主線,其他沒裝 gitleaks 的機器(使用者原話就說新公司還沒定)每次推送後 `git status` 都有未提交改動,多機器還會在帳檔上衝突。
- 「沒檢查」是機器狀態的例行觀察,應進本機帳(要把 `("secret-scan","<沒檢查的種類名>")` 加進 `_GOV_LOCAL_PAIRS`);命中、沒掃、略過等人要看的事件才進版控帳。〈REVISIT 2027-01-31〉要數「沒檢查」幾筆,也要同步寫清楚去哪本帳數。

---

### a4 資源釋放的保證沒列掛斷(SIGHUP),掛斷時工具會變孤兒、暫存資料夾留下

severity: minor
blocking: 否
判準:不會放過秘密,但「暫存資料夾含提交者姓名與信箱、跑完就刪」的保證有一個沒講的破口。
引句:「正常結束、lumos 自己丟例外、按 Ctrl-C、收到 SIGTERM 都會收掉工具並刪掉暫存資料夾」

段落:範圍 1〈怎麼叫工具〉、〈實務隱患〉資源釋放、S45。

file: `scripts/lumos:46458-46486` `_lint_wt_begin` 只裝 SIGTERM 處理器;`scripts/hooks/pre-push:367-369` 的註解寫明終端掛斷時整個前景群組都收到 HUP。
實測:Python 程序只裝 SIGTERM 處理器、用 `start_new_session=True` 開子程序,對父程序送 SIGHUP,父程序以 129 結束、`finally` 沒跑,子程序仍活著。

後果:ssh 斷線或關終端時,lumos 直接死掉,gitleaks(在自己的 session)繼續跑完,暫存資料夾不會被刪。計劃只把 SIGKILL 列為清不掉的情形。應補一條 HUP 的處理(裝同一個處理器),或把它寫進〈照實講的限制〉並加回頭條件。S45 現在只驗 SIGTERM。

---

### a5 放行檔分桶多一類會讓既有測試解包失敗,而計劃的「照舊」清單點錯了測試

severity: minor
blocking: 否
判準:實作者跑相關子集就會發現,不會做出壞系統,但計劃的 [keeps] 沒涵蓋真正會壞的那支。
引句:「放行檔分類(`_lint_waivers_split`)多一類:`secret:` 開頭的自成一桶」

file: `scripts/lumos:47019` `_lint_waivers_split` 回三份;呼叫端 `scripts/lumos:47030`、`scripts/lumos:47046`;`scripts/test_lumos.py:156906` 的 `t_gov_stats_choice_dedup` 寫成 `lint, sit, choice = m._lint_waivers_split(wv)` 並斷言三桶。
回傳改成四份,這支會因為解包數量不對而失敗。S52 的 [keeps] 指的是 `t_lint_waive_choice_ai_summary`,不是這支。測試總檔是簽過名的檔,多改一支就多一輪重簽。建議計劃明列要改的呼叫端與測試,或改成不動回傳形狀、另開一支函式。

---

### a6 文件同步漏了技能型錄與已寫死的閘數

severity: minor
blocking: 否
判準:上線後會有幾處文件講的話變成假的,讀它的 AI 會被誤導。
引句:「兩份 README 講 gitleaks 的那兩段」

段落:範圍 4。計劃列了兩份 README、掃描參考檔、A 的計劃、新指令登記處,但漏了:
- file: `skills/csharp-idioms/checks-catalog.md:262`、`:259`、`:290`:〈資安涵蓋〉寫「沒有檢查(工具鏈不跑秘密掃描)」「工具鏈沒有檢查」,B 落地後對開了這道閘的專案不再成立。
- file: `skills/csharp-idioms/security-scans.md:243` 末尾寫「接進推送前…另外兩件事,各自另開(…都待開)」;計劃只說「補一段」,沒說要改這句。
- file: `docs/lumos-toolchain-knowledge/Systems/bound-tests-gate.md:167`、`:206`:寫死「全套測試之前的 10 道閘」「先過 pp_stop_if_signaled 的…變成 7 道」,多一道後變 11 與 8。計劃只說「補一行這道閘排在哪」。
- 另外,技能 `SKILL.md:217-220` 的「工具鏈沒有檢查」語氣同上,請一起確認。

---

### a7 手動模式與掛鉤模式共用同一個 `--diff` 卻沒分清語意;專案沒開時也可能被擋

severity: minor
blocking: 否
判準:實作者會在邊界上猜,風險是手動指令靜默回 0,或掛鉤把新分支首推當用法錯而放行。
引句:「起點或終點不存在是用法錯(離開碼 2)」

兩個具體走法:
1. 掛鉤把 `$_rsha..$_lsha` 原樣交出去,新分支首推時 `$_rsha` 是 40 個 0,強推沒抓取時是本機不存在的值。若照上面這句字面實作,離開碼 2,而掛鉤把 2 對映成「沒檢查,放行」,新分支首推就整個放行。計劃另一處說「跟遠端舊值無關」,但沒寫掛鉤模式的起點不驗證。S26 的新分支首推案例會抓到,但應在計劃寫清楚。
2. 手動模式在專案沒開(預設)時,照判定順序第 2 步「什麼都不印、離開碼 0」,使用者手動跑會得到一片靜默,看起來像乾淨。第 1 步「解不開被推的那一筆 → 沒掃」又排在第 2 步前面,所以專案沒開時,推一個指到檔案物件的 tag 也會被擋,跟 S11「沒開的專案不受影響」矛盾。

file: `scripts/lumos:58774-58776` Room 守衛的 `_rg_precheck` 與 `scripts/lumos:61478` `_note_audit_start` 的做法:掛鉤模式的起點交給共用算法處理,零值與找不到都不算用法錯。

---

### a8 命中很多時沒有處理上限

severity: minor
blocking: 否
判準:不會放過秘密,但大量命中(測試資料目錄)會讓推送卡很久且輸出爆版。
引句:「那幾行的內容由 lumos 自己用 git 讀命中那筆提交的那支檔」

實測:300 支檔、各 20 把假權杖(6000 筆命中),gitleaks 0.13 秒、報告 3.7 MB;對每筆命中各跑一次 `git show` 讀行,共 108 秒。計劃沒說:(1) 指紋計算在不在 `budget_sec` 內、(2) 是否按「提交加檔」批次讀、(3) 擋下訊息要不要設列出筆數上限。實作者照字面逐筆讀會卡兩分鐘,再印出六千行。請補上限與批次讀法(或單次最多列幾筆)。

---

### a9 RETIRE-IF 第一個條件自相矛盾,與 REVISIT 的判準也不同

severity: minor
blocking: 否
判準:撤除條件幾乎不可能同時成立,等於寫了一條不會觸發的撤除條件。
引句:「治理帳閘名 `secret-scan` 的命中擋下連續 12 週是 0、而且同期放行檔」

「命中擋下連續 12 週為 0」與「同期 `secret:` 新放行條目多過 5 筆」基本互斥:放行是在被擋之後才做的(先有一筆擋下事件才有人放行),同期放行 5 筆就代表同期至少有擋下事件。除非是事先放行,或警告模式不記擋下。〈REVISIT 2027-01-31〉另寫「放行多過真命中就照 RETIRE-IF 處理」,判準也不一樣。建議改成「放行條目數大於同期擋下事件數」之類可成立的式子。

---

### a10 落地順序最後一步漏了新家節點自己的回頭條件

severity: minor
blocking: 否
判準:改狀態那一次推送會多被一條點名而被預設擋下,計劃沒預料到。
引句:「B 轉成完成的那次推送會被那條回頭條件點名」

file: `docs/lumos-toolchain-knowledge/Systems/secret-scan.md` 的 `REVISIT:[when-status:Projects/秘密掃描與套件弱點接進推送前_計劃=done|superseded][by:2027-06-30]`:計劃轉成 done 的那一次要把這篇從設計說明改成現況說明。計劃的落地順序與範圍 4 只提了 A 那一條,沒提這一條。

---

### a11 `_lint_spawn`、`_lint_wt_begin` 的現有決策不在 `lands_in` 列的家,A 的 RETIRE-IF 一句也與 B 矛盾

severity: minor
blocking: 否
判準:文件落點錯位,讓下個人找不到、或兩篇互相矛盾。
引句:「補放行分類多一類與 `_lint_spawn` 多三個選用參數」

- 現有 `_lint_spawn`「只有一種傳法」的決策寫在 `Systems/pitfalls-code-loop.md:99`,`pitfalls-lint-adapter` 裡沒有 `_lint_spawn` 或 `_lint_wt_begin` 的字樣。`_lint_wt_begin` 的訊號處理器決策在 `Systems/hook逾時預算.md:22`,不在 `lands_in`。〈依據來源〉那一列指向的 `Systems/回合結束寫法檢查` 管的是鉤子檔,不是 `scripts/lumos`。同一個函式的理由會散在三篇。
- A 的計劃:B 列了要改的「待開」兩處(`CSharp資安第三方掃描_計劃` 第 23、95 行)與回頭條件(第 154 行),這部分對。但漏了 A 的 RETIRE-IF(第 74 行)「(秘密掃描那段)B 落地 → 改成指到 B 的機制,刪掉『專案自己跑』的手動步驟」。B 明說整段貼上的正向對照區塊不動、手動步驟保留,兩邊互相矛盾。應一併改 A 那句,不然 B 落地後 A 的撤除條件永遠是「該刪卻沒刪」。
引句(第二點):「那條綁 B 狀態的回頭條件(B 落地那一次把掃描參考檔改成指到 B 的機制)在落地的同一次推送結掉」

---

## 實務隱患(此功能碰到的風險類)

- 並行:每次掃描用自己的暫存資料夾;放行檔寫入走既有的上鎖函式。無新隱患。
- 效能:見 a8。多 ref 各計時沒有總上限,計劃已自己講明。
- 資源釋放:見 a4。
- 回滾:見 a3(版控帳)與計劃自己講的「還原後舊版不認得設定鍵」。
- 守衛面:
  - 沒開的專案:沒有輸出,但每個 ref 多一次約 1 秒的 lumos 啟動(實測 `room-guard --help` 約 1.0 秒),與 Room 守衛、存量漂移同量級。
  - 沒裝工具的專案:見 a3。
  - 已登記資安護欄的專案:兩道各判各的,不會對同一件事給矛盾結論。B 的結果不算證據,所以威脅類別「秘密管理」仍要走人工審查的替代路,計劃已自己講明。

## 圖譜鏡頭

- `Systems/pitfalls-lint-adapter`:不破壞它宣稱的「放行檔與 lint-waive」,但分桶回傳形狀會讓一支既有測試失敗(a5)。
- `Systems/bound-tests-gate`:其 ★INVARIANT★(code-loop check 對固定席合約綁的測試逐支真跑)不受影響,計劃不碰 code-loop check;但裡面寫死的閘數會過期(a6)。
- `Systems/安全證據閘`、`Systems/hook信任邊界`:不影響。證據閘自己不跑工具,B 也不餵它;B 解析工具用的是同一支拒絕專案內執行檔與 PATH 相對項的解析函式。
- `Systems/room-guard`、`Systems/csharp規則包`:不影響它們宣稱的行為與綁定測試;技能型錄的「工具鏈不跑秘密掃描」句會過期(a6)。
- `Issues/推送前其他閘的範圍在合過主線時會多算`:新增的那一段與實測相符,不矛盾。

## 已讀、無 finding 的部分

- 摘要、白話、為什麼、用詞、實測表、範圍 2 的離開碼對映與出路段、〈每樣接在哪一道〉、〈不做〉、〈舊否決比對〉、驗收條款其餘條、〈回退〉。
- 計劃說「沿用某函式」的那些,我逐一開檔確認:`_lint_wt_resolve_tool`、`_semver_parse`、`_nodehome_reader`、`_lint_new_relax`、`_push_range_start`、`_lint_waive_origin`、`_say_block`、`_out_clean`、掛鉤的 Room 守衛段與「中斷就停」清單,都存在且接得上。
- 實測驗證成立:`--not --remotes=<遠端名>` 在 `--log-opts` 裡可用;`GIT_DIR` 加空來源資料夾在連結工作樹也可用;中文與含空白的路徑原樣回報。

最嚴重的是 major,blocking 共 3 條(a1、a2、a3)。

(補充:實驗用的暫存目錄已刪除。)
