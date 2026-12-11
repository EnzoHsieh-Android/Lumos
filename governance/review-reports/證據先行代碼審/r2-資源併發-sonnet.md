severity: major

先講結論,第 1 到 5 條會讓實作者做出壞系統,第 6 條只是銜接處的小矛盾。固定席節點(`hook逾時預算`、`lumos-cli-lifecycle` 等)我逐條判過,結果寫在最後。

**1. 鎖檔「逾時接手」跟現有 `_excl_lock_try` 的設計正面衝突,S25 會撞上它記下的 ABA 競態**
severity: major
blocking: 是——照 spec 做,會重引入程式碼註解明說已拔掉的雙重持有,或 S25 根本寫不出來。
1. 位置:〈範圍〉2 末段,以及 S25。
2. 問題:spec 要求「鎖檔超過『掃描逾時上限加 60 秒』視為殘留、可以接手」,S25 要求「鎖檔超過時限時下一個程序應接手」。
3. 重現:兩個程序同時看到同一把過期鎖,並同時接手。現有 `_excl_lock_try` 的 docstring 明寫:舊版按 mtime 判過期後 rename 接手,會讓後到者搬走前到者的新鎖,兩者都回 True。
4. 所以它現在是「不自動接手既有鎖」,`stale_sec` 只留作介面相容,「不得用來偷鎖」。
5. 另一個場景:鎖被接手的那一刻,原持有者其實還活著(掃描慢、機器休眠後醒來)。這時有兩個程序在跑同一批掃描,也都會寫快取。spec 沒寫原持有者收尾時怎麼避免刪到新持有者的鎖。
6. 現有鏡頭用 `_lens_report_lock_timeout`,逾時只報「鎖狀態未知,需人工確認」。
7. spec 若要自動接手,必須先說明為何這裡可以推翻那個決定,並給出不會 ABA 的接手法(例如接手時比對含隨機識別碼的內容)。沒說,S25 的「只有一個真的跑掃描」就是假的。
引句:「鎖檔超過「掃描逾時上限加 60 秒」視為殘留、可以接手」
佐證:
- file: `scripts/lumos:77951`(`_excl_lock_try` 的 docstring 與實作:只有 `O_EXCL` 建鎖,沒有任何接手分支)
- file: `scripts/lumos:78073`(`_lens_take_warm_lock` 傳入 `_LENS_LOCK_STALE_SEC` 也只是相容用)

**2. 沒有「證據包算完才派工」的順序保證;含沒檢查的 20 分鐘快取可能在派工、凍結之前先過期**
severity: major
blocking: 是——實作者會做出「同一輪各席看到不同證據、卷證檔又不存在」的流程。
1. 位置:〈範圍〉2 的快取與暖鏡頭段、〈範圍〉1 的卷證段、S8。
2. 最壞時序:
   - T0 派審前暖鏡頭,同時另開背景行程算證據包(掃描可能數分鐘,新增告警閘預設 `budget_sec` 就是 300 秒)。
   - 鏡頭約 25 秒就好,編排者輪詢到鏡頭 `cache_hit` 就派工。
   - 這時 lumos「只讀快取、不現場跑」,先派出的席拿到「證據包沒附上」,後派的席拿到完整包。
   - 同一輪的席看到的證據不一樣。
3. spec 沒寫編排者要等證據包出現才派工,也沒寫等不到時是擋、重試還是放行。
4. 「含沒檢查」那份快取只有 20 分鐘。派審、等席回報、凍結跨過 20 分鐘時,最需要被看見的「資安沒掃到」狀態恰好最先消失。
5. 〈範圍〉1 要求「派工當下編排者把同一份存進那一輪卷證 `rN-evidence.json`」。若派工當下快取已過期或還在算,卷證從哪來?
6. S8 只處理「載體帳記了路徑但檔不在或 sha 對不上 → 擋」,沒處理「從來沒有證據包的輪次」。依 S21,資安證據要有去向,沒包就無從判。
7. 讀端也有一個實作缺口。`_home_cache_read` 只用 mtime 對傳入的 ttl 判斷。「24 小時,含沒檢查改 20 分鐘」要先用 24 小時讀出內容、再按內容裡的旗標自己比 mtime,spec 沒寫。
引句:「產生時機沿用派審前「暖鏡頭」那一步,但另開背景行程、不佔鏡頭的等待時間。」
佐證:file: `scripts/lumos:76643`(`_home_cache_read` 的 ttl 是呼叫端傳入的單一值,依 mtime 判斷)

**3. 「子程序、暫存目錄沿用新增告警閘收尾」只對 Ctrl-C 與整專案命令成立;背景證據包被 SIGTERM 或 SIGKILL 時掃描孤兒與 `lintbase-*` 不收**
severity: major
blocking: 是——〈實務隱患〉資源那條的答法站不住。
1. 位置:〈範圍〉6 第二點、〈實務隱患〉「資源」。
2. spec 說外部掃描「由新增告警閘照它既有的做法執行、逾時、在暫存工作樹跑、收子程序」,並且可以宣告在 `.lumos/lint.json` 或 `.lumos/lint-project.json`。
3. `lint.json` 的檔案命令走 `_lint_new_run_one`、`_lint_spawn`:
   - 每條命令開在自己的 session(`start_new_session`)。
   - 只有 `KeyboardInterrupt` 才會收掉整個群組。
   - 只有 `_LINT_WT_REG` 不是 None 時(`--worktree` 模式)才裝 SIGTERM 處理器並登記群組。
   - 該處註解寫「主程式原本沒有訊號處理器」。
4. 證據包走 `--diff` 路徑,而且是脫離終端的背景行程,不會收到 Ctrl-C,只會收到 SIGTERM 或 SIGKILL:
   - 預設 SIGTERM 讓行程當場死亡,`finally` 不跑。
   - semgrep 孤兒繼續跑到自己結束,沒人強制逾時。
   - `.lumos/lintbase-*` 殘留到下一次 `_lint_new_clean_stale`(一天以上才清)。
5. 只有 `lint-project.json` 的整專案命令被 `_situation_rule_signals` 包住。
6. spec 沒要求新的 `evidence-pack` 指令裝訊號處理器、沒說被殺時怎麼收。
7. 再配合第 1 條的接手:鎖逾時後新程序又開一個 semgrep,而舊孤兒可能還在跑,兩個同時吃 CPU 與記憶體。
8. 要補的是:證據包行程要裝處理器、登記群組;或明說只支援整專案命令的宣告。
引句:「外部掃描由新增告警閘執行,逾時、暫存工作樹、子程序收尾沿用它;證據包自己只負責讀結果與組字」
佐證:
- file: `scripts/lumos:46604`(`_lint_wt_begin` 才裝 SIGTERM 處理器)
- file: `scripts/lumos:47810`(`_LINT_WT_REG` 為 None 時不登記群組、不登記暫存檔)
- file: `scripts/lumos:49141`(只有整專案路徑包了 `_situation_rule_signals`)
- file: `scripts/lumos:48840`(檔案命令走 `.lumos/lintbase-*`,不是 `_isolated_worktree`)

**4. 〈範圍〉6 說「證據包只讀、不另外執行」跟 S3、S22 的「逾時」互相矛盾,造成第 3 條沒有責任歸屬**
severity: major
blocking: 是——不先裁定,實作者不知道產生行程要不要開外部程序。
1. 位置:S15 與預期值表 S15、〈範圍〉6 第二點與〈實務隱患〉資源,對照 S3 與 S22。
2. S15 要求「證據包產生過程沒有執行那條命令」。
3. S22 的輸入是「第一次產生時 semgrep 逾時」,S3 要求「沒裝、逾時或跑失敗」記成「沒檢查」。
4. 現況查證:`_lint_new_verdict` 沒有任何存下來可讀的判定(「檢查本身不寫治理帳」),要拿到 SARIF 新增清單只有重跑一次,而且是整道閘的所有宣告命令,不只資安那條。
5. 兩種讀法互斥:
   - 讀法一:證據包行程自己呼叫 `_lint_new_verdict`。S15 就假,第 3 條變成必須處理。
   - 讀法二:讀別處存好的判定。spec 沒說誰存、存在哪、多久過期。
6. 現有路徑裡新增告警閘預設 `mode=block`、`budget_sec=300`。證據包呼叫後,只是「讀」的行程實際上會跑滿 300 秒。
引句:「由新增告警閘照它既有的做法執行、逾時、在暫存工作樹跑、收子程序、讀 SARIF 與分類「沒檢查」;證據包讀新增告警閘的判定」
佐證:
- file: `scripts/lumos:47889`(`_LINT_NEW_DEFAULTS` 的 `mode`、`budget_sec`)
- file: `scripts/lumos:45993`(註解:「檢查本身不寫治理帳」,沒有可讀的存檔判定)

**5. 密鑰命中的切片只遮「命中那行」,多行密鑰(私鑰區塊)會把金鑰本體送進派工詞**
severity: major
blocking: 是——〈實務隱患〉對外送出的處理在多行密鑰上失效。
1. 位置:〈實務隱患〉對外送出、〈範圍〉6 第一點、S14。
2. 輸入:某提交放入 PEM 私鑰(`-----BEGIN ... PRIVATE KEY-----` 後接數十行 base64),之後被刪掉。
3. secret-scan `--json` 只印「規則、檔、行、提交前 8 碼與指紋」,只有一個行號,沒有結束行。
4. spec 規定切片是「命中那行整行遮罩」加前後各 5 行,而且取自命中所在提交的舊版檔。
5. 結果:BEGIN 那行被遮,但後面 5 行金鑰 base64 原樣進了 `rN-evidence.json`、快取與每席派工詞。
6. S14 的測試只用「一串假密鑰」單行,抓不到這個情況。
7. 我手上沒有 `csharp-sec-b` 分支的程式,所以 gitleaks 輸出有沒有 `EndLine` 要實作時對一次。⚠ 交編排者確認。
8. 另外,同檔相鄰行的別組金鑰若沒被規則命中(例如 `.env` 形狀),也會原樣出現。這些行在 head 已被刪除,審查席本來讀不到,不能套用「審查席本來就會讀到這些檔」那條理由。
引句:「密鑰命中的切片取自命中所在提交的那一版,可能是 head 已刪的內容,所以這類切片只附遮罩後的那一行與前後各 5 行、命中那行整行遮罩。」
佐證:spec 範圍 6 第一點(同檔)說 `--json` 只印規則、檔、行、提交與指紋。

**6. 鎖檔接手門檻引用的「掃描逾時上限」沒有定義,而且只涵蓋掃描、不涵蓋整個產生流程**
severity: minor
blocking: 否——判準:實作者會挑一個值,風險集中在第 1 條,不另造新壞系統。
1. 位置:〈範圍〉2 末段「掃描逾時上限加 60 秒」。
2. 查不到這個常數或設定名。新增告警閘預設總預算 300 秒,專案可調(`lint_new.budget_sec`)。
3. 鎖卻罩住整個證據包產生,包含密鑰掃描(掃範圍內每個提交)、選擇點存活、受影響測試、風險分級等,這些都沒有時限規定。
4. 專案把 `budget_sec` 調大時,鎖門檻要跟著動,spec 沒寫從哪讀。
5. 另外,證據包自己的鎖檔正常結束與例外時由誰清,spec 也沒寫:`_lens_release_owned_lock` 的檔名樣式寫死為 dispatch-lens 目錄下的 `[0-9a-f]{64}\.json\.warming`,不會清 `evidence-pack` 子目錄的鎖。
引句:「同一範圍同時有兩個會談暖鏡頭時用鎖檔只讓一個產生」
佐證:file: `scripts/lumos:78140`(`_lens_release_owned_lock` 的檔名樣式與目錄寫死)

**已讀、無 finding 的部分**
- 〈範圍〉1 的編號算法、S1、S2 對撞號的處理、〈範圍〉3 的四種依據判法:前後一致,指到的程式識別名都存在。
- 〈範圍〉2 的上限算術:`_LENS_TEXT_MAX` 確為 24000,「42 秒」是 `HOOK_BUDGET` 的 60 乘 0.7,查證吻合。
- 〈範圍〉4、5、7:銜接處沒有時序或資源問題。
- 7 天清檔:`_home_cache_evict` 已有 `_trusted_private_dir` 檢查,清檔與讀端競爭時,`_home_cache_read` 的 `OSError` 路徑會安全回 None,無 finding。
- 寫入:`_home_cache_write` 是 mkstemp 加 `os.replace`,同一檔案不會寫成半份。

**固定席逐條判**
- `Systems/hook逾時預算`、`Systems/hook卸載殘留註冊`、`merge-claude-settings.py`:不影響。spec 只引用 `HOOK_BUDGET` 的數字,沒有要改它;證據包放背景,不佔掛鉤預算。
- `Systems/lumos-cli-lifecycle`(sentinel 之外 byte-equal):不影響。spec 沒有碰 re-inject。
- `Systems/design-loop` 的 INVARIANT:不影響。計劃是 `.md`,條款有 `[test:]`。
- `Systems/bound-tests-gate`:不影響,spec 不改綁定測試閘。
- `Systems/lumos-cli-read` 的 INVARIANT:不影響,spec 不改 search。
- `Systems/codex-harness`:不影響。派工詞消毒沿用既有注入框。
- `Systems/csharp規則包`:不影響。Semgrep 不寫成預設,只跑專案宣告的命令。

總結:最嚴重等級 major,blocking 共 5 條
