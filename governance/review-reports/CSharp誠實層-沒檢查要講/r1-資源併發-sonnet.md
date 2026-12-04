severity: major
1. 新增的 git 呼叫沒有逾時預算,放行小結一旦出例外,推送會被擋
severity: major
blocking: 是——會把本來放行的推送變成 rc 1,等於改了 rc,違反「判定結果與 rc 不變」。
- spec 段落:〈範圍〉4 第二點、〈實務隱患〉效能、〈回退〉。
- 問題:新判斷要掛進 `_cl_say_ok_extras(dv)`,而這支函式沒有 `repo_root`、`diff_range`、`deadline` 參數,也沒有 try/except。
  - 它跑在 `lumos code-loop check` 已判 OK 之後。
  - 判定式用 `_codeloop_lint_new_step` 包了 `except Exception` 加 `_gate_failopen`,另有 `budget_sec` 的截止時間。
  - 新增的共用判斷在判定式之外,spec 沒要求它 fail-soft,也沒要求它受預算限制。
- 重現:C# 專案、淺層 clone 或缺物件。
  1. 判定式先過(rc 0)。
  2. 放行小結再跑新的 `git diff --name-status`,git 失敗或逾時。
  3. 若共用判斷照 `_ns_diff`(`scripts/lumos:53150`)與 `_kt_sit_hunks`(`scripts/lumos:43512`)的慣例丟 `_KtSitUnverifiable`,它會一路冒出成 Python traceback。
  4. traceback 的 rc 是 1。
  5. 掛鉤在 `scripts/hooks/pre-push:650` 把 `cl_rc -eq 1` 當擋下,放行被翻成擋下;只有 rc 非 0 非 1 才 fail-open(`scripts/hooks/pre-push:686`)。
- spec 只在 `choice-points` 寫了「範圍解不出來時照舊 rc 2,不印」,對 git 讀失敗沒有一句話。
- 缺口:沒有條款要求「新判斷任何例外一律吞掉、不印」,也沒有 S 條款測 git 失敗。
引句:「判定結果與 rc 不變,改壞的後果是多印或少印提醒行」
file: `scripts/lumos:87494`——`_cl_say_ok_extras` 簽名只有 `dv`,沒有 try。
file: `scripts/lumos:86427`——lint-new 那一道有 `except Exception` 與 `deadline`,新段沒有同等保護。

2. `choice-points` 在 try 區外先算沒看的檔,git 讀失敗時 rc 從 2 或 0 崩成 traceback
severity: major
blocking: 是——spec 自己要求這段放在所有提早結束之前,又沒說例外怎麼處理,現行 rc 契約被打破。
- spec 段落:〈範圍〉2。
- 問題:現行 `cmd_choice_points` 只在 `_choice_compute` 外包了 `except (_KtSitUnverifiable, OSError, subprocess.TimeoutExpired)`,其後回 rc 2。
  - spec 要「在任何提早結束(型錄缺檔、型錄壞、ast-grep 不在)之前」算沒看的檔,也就是插在 `_choice_range` 與 `_choice_tables` 之間,落在 try 外。
  - 那裡丟出的任何錯,都不會落進現行的 rc 2 或 rc 0 路徑。
- 重現:型錄缺檔的環境(現行回 rc 0 加一行提醒)。
  1. 範圍解得出來,但 git 讀不到。
  2. 新增的 `--name-status` 先炸。
  3. 原本回 0 的路徑變成崩潰。
- 另外:S1 的第二條只測 ast-grep 不在,沒測 git 讀失敗與型錄缺檔這兩條「提早結束」路徑。
引句:「`choice-points` 解出範圍後、在任何提早結束(型錄缺檔、型錄壞、ast-grep 不在)之前,先算沒看的檔」
file: `scripts/lumos:81731`——`cmd_choice_points` 在 `_choice_compute` 外沒有 try;`scripts/lumos:81743` 的 except 只罩 `_choice_compute`。

3. 「同一範圍只算一次」不成立:三道的範圍本來就不同,至少重算三次
severity: major
blocking: 是——spec 的效能宣稱與程式現況矛盾,大 repo 的成本估算是錯的。
- spec 段落:〈實務隱患〉效能、〈用詞〉沒看的檔、〈範圍〉1。
- 問題:三道用的範圍由三套不同的函式算出。
  - 選擇點用 `_choice_range`,範圍是 `A..B`,A 是 `_range_start_sha` 或 `_push_range_start`。
  - 作弊比對用 `_tg_start`,起點是 `_lens_fork_point`(跟主線的分岔點),只有找不到才退回 `base`。
  - 推送判定給 `lint-new` 的是 `diff_range`。
  - spec 自己在〈用詞〉分開寫了「`_choice_range` 算出的範圍」與「`_tg_start` 算出的起點到終點」。
  - 所以「推送判定合併三道時同一範圍只算一次」不成立。
- 實際成本:
  - 選擇點一次 `--name-status`。
  - 作弊比對的 `_tg_start` 一次 `merge-base`,加一次 `--name-status`,範圍不同,沒法共用。
  - `_vendored_skip` 的 `_vendored_range_states` 要對起點、終點各做一次工具檔狀態判斷。
  - `test-guard` 指令本身另有 `_tg_changes` 與 `_tg_read`。
  - 這些新增的 `.cs` 判斷都是額外多算,不會重用。
- spec 沒說三道的名單快取在哪、由誰傳、失效條件是什麼。
引句:「推送判定合併三道時同一範圍只算一次」
file: `scripts/lumos:57294`——`_tg_start` 另算 fork point。
file: `scripts/lumos:81669`——`_choice_range` 用的是另一套起點。
file: `scripts/lumos:37632`——`_vendored_skip` 在無 `paths` 時會跑 `_vendored_range_states`。

4. 大 repo 的 diff 名單成本:`-M` 改名偵測,以及 spec 沒要求的路徑過濾
severity: major
blocking: 是——spec 寫「只讀檔名不讀內容」,但成本分析沒涵蓋重做改名偵測與逾時,也沒涵蓋 `--name-status` 在大輸入下輸出巨大。
- spec 段落:〈範圍〉3、〈實務隱患〉效能。
- 問題:
  - 作弊比對的口徑是「有任何改動(新增、修改、刪除、改名)」,所以必須帶改名偵測才分得出 R,而 `_ns_diff` 慣例是 `-M`。
    - `-M` 在上萬支檔、大量刪增時,git 的改名比對成本是 O(刪除數乘新增數),受 `diff.renameLimit` 影響。
    - 超過上限時 git 會靜默退回不偵測改名,「改名」就被當成刪加一對,計數與去重口徑會變,spec 沒講。
  - spec 沒寫要用 pathspec(例如只問 `*.cs`)先縮小名單,也沒寫逾時值。
    - 現有 `_lens_git` 預設逾時 20 秒,逾時回 None,spec 沒定義 None 時是「不印」還是「印未知」。
    - 上萬支檔的 `--name-status` 輸出可達數百 KB,spec 沒說要不要截。
- 推送判定本身受 `lint-new` 的 `budget_sec` 預算管,新段卻沒掛進同一個預算,等於在既有時間預算之外另開無上限的時間。
引句:「共用判斷每道多跑一次 git diff 名單(`--name-status`),只讀檔名不讀內容」
file: `scripts/lumos:72897`——`_git_timeout(deadline, cap=20)` 需要傳 `deadline` 才吃預算;新段簽名沒有。

5. 共用判斷「讀不到就回空」會把「沒看」變成靜默——正好是這份 spec 要消滅的缺陷
severity: major
blocking: 是——這是設計層面的內部矛盾,不只是實作細節。
- spec 段落:〈用詞〉測試平台宣告、〈範圍〉1。
- 問題:spec 規定兩種失敗都回空,也就是不唸。
  - 第一種是設定讀取失敗。
  - 第二種是範圍的 git 讀取失敗(未明寫,但「讀不到就回空」的句子涵蓋它)。
- 重現:C# 專案,git 在放行小結這一步逾時。
  1. 判定本身已經放行。
  2. 共用判斷回空。
  3. 放行小結不印任何「提醒:」。
  4. 使用者看到的是跟現在一樣的靜默,以為 `.cs` 被檢查過。
- 這是整份 spec 要處理的那個靜默,卻在 git 讀失敗時原樣重現。
  - 設定壞掉不唸可以接受,因為沒有宣告的前提。
  - 但 git 讀失敗時,宣告是成立的,應該印「提醒:沒看的檔算不出來」,spec 沒要求。
- 〈天花板〉只列了「沒有測試平台宣告的專案不唸」,沒列 git 讀失敗不唸。
引句:「宣告讀法照〈用詞〉測試平台宣告,讀不到就回空。」

6. 〈範圍〉4 第三點只改字面,漏掉 `report_only`、`oversize_waived`、`autopass` 等其他「沒檢查」狀態與 `warn` 狀態
severity: minor
blocking: 否——是遺漏的平行路徑,但不改判定,只影響提醒是否一致。
- spec 段落:〈範圍〉4 第三點、〈用詞〉新增告警閘四種狀態。
- 問題:`_cl_say_lint_ok` 現行只對 `not-checked` 與 `env-unavailable` 印「★這次改動沒有被檢查★/沒能完整檢查」。
  - `no-config` 與 `no-files` 在 `_cl_say_lint_ok` 開頭就被 `if status not in (off, no-config, no-files)` 整個略過,根本不進那個函式。
  - spec 〈範圍〉4 第一點要把 no-config 的沒看放進新的獨立段落,這點方向對。
  - 但「新增告警閘是 not-checked 或 env-unavailable 時,那一行改成『提醒:』開頭」只涵蓋兩種,`autopass`(放行檔讀不了、版本代號解析不出)也是「沒檢查」,仍是「新增告警閘:…自動放行並記帳」那一行,不含「提醒」,會被掛鉤的 grep 吞掉。
  - S4 列的四種狀態也沒涵蓋它。
file: `scripts/lumos:87514`——`_cl_say_lint_ok`;`autopass` 的位元組在 `_bits` 裡,整行仍是「新增告警閘:…」開頭。

7. S4 的轉印守衛沒有涵蓋「提醒」只出現在行中間、或單行超過百字的情形
severity: minor
blocking: 否——防護面小缺口。
- spec 段落:〈範圍〉5、〈實務隱患〉第三點。
- 問題:掛鉤過濾是 `grep -E '提醒|受波及合約測試|表態閘|安全證據'`,只要行裡任何位置有關鍵字就穿過。
  - 守衛測試只驗「穿得過」,沒驗「不被誤穿成噪音」。
  - spec 要求提醒行不超過一百字,卻沒有條款或測試去量這個上限,是無法驗收的敘述。
- 〈範圍〉5 還說樣式「從掛鉤檔讀出」。
  - 現行掛鉤有兩條過濾:`scripts/hooks/pre-push:687` 與 `scripts/hooks/pre-push:719`,樣式不同,後者是 `提醒|安全證據|沿用結果`。
  - spec 沒說是哪一條,若測試取錯,會對 `提醒` 外的字樣失準。
file: `scripts/hooks/pre-push:687`——放行路徑的過濾樣式。

已讀,無 finding 的節:白話、為什麼、不做(第二點的「不在那道另印」與現行 `_choice_push_round` 吻合)、依據來源、回退。

實務隱患逐類:
- 逾時與時間預算:有,見 1、3、4。
- 大輸入:有,見 4。
- git 讀失敗:有,見 1、2、5。
- 重複計算:有,見 3。
- 金流、對外送出、不可逆:無,spec 已排除,輸出只到本機終端,不寫檔。
- 併發:無。放行小結只讀 git,不寫任何共用狀態。

固定席(`Systems/回合結束寫法檢查`):不影響。spec〈不做〉第三點明寫該檢查對 C# 不動,新段只改 `code-loop check` 放行小結輸出,不碰回合結束的檢查邏輯。

最嚴重 severity:major,blocking 共 5 條(第 1、2、3、4、5 條)。
