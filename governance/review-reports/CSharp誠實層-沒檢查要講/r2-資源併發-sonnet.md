severity: major
第 2 輪資源併發席審完:3 條 finding,其中 1 條 major、2 條 minor,blocking 1 條。

1. 
severity: major
blocking: 是(推送判定新增的 git 呼叫沒有整體截止時間,也沒有「逾時就別再算」的短路,會把既有時間預算擠掉)
spec 段落:〈實務隱患〉效能條、範圍 4 判定那一步。
問題:效能條只算三次 `--numstat`(每次 20 秒),漏算了「三道各用自己的範圍」要先算出的範圍,那些 git 呼叫全在 20 秒上限之外。
- 作弊比對的範圍來自 `_tg_start`。它先跑 `_lens_fork_point`,內部是兩次 `_lens_default_base`,每次有 `_push_mainlines`、`merge-base --all`、`_push_pick_base` 等多個 git 呼叫,再加一次 `_lens_full_sha`。
- 選擇點的範圍來自 `_choice_range`,內部有 `symbolic-ref`、`_lens_full_sha`、`_lens_default_remote` 等一串 `_lens_git` 呼叫。
- 這些 `_lens_git` 預設各自 20 秒上限,沒有共同截止時間。
- 既有的 lint-new 步驟已經算過作弊比對起點(`_lint_new_guard` 回 `g["start"]`,而且有傳 `deadline`),spec 卻沒說要重用,也沒說新呼叫要傳 `deadline`,等於同一份範圍在同一次推送裡再算一遍。
- 三道依序算,第一道逾時後,第二、三道照樣各自再等一輪;spec 沒寫「第一次逾時就把後兩道直接記成算不出來」。

重現:推送判定時 git 被卡住(網路磁碟、鎖、超大 repo)。輸入是一次推送,走到 `_codeloop_guard_verdict` 新增的三次共用判斷,每道都先吃範圍計算的多個 20 秒、再吃 numstat 的 20 秒,三道相加遠超 spec 寫的 60 秒。壞在 `pre-push` 檔頭那段「13 秒」與「每個 ref 60 秒、多 ref 相加」的估算沒有計入這段,一次推多個 ref 時用戶體感是卡死。

引句:「推送判定多三次 `git diff --numstat -z`(三道範圍不同,不共用),每次上限 20 秒;只讀檔名與行數,不讀內容。」

file: `scripts/lumos:57294`(`_tg_start`)
file: `scripts/lumos:73329`(`_lens_default_base`)
file: `scripts/lumos:81669`(`_choice_range`)
file: `scripts/lumos:47056`(lint-new 已算過作弊比對起點且帶 deadline)
file: `scripts/hooks/pre-push:441`(時間預算說明)

2. 
severity: minor
blocking: 否(只是多幾十次子程序,不翻 rc、不會卡死,屬成本低估)
spec 段落:〈實務隱患〉效能條末句。
問題:這句話跟程式不符,有兩處。
- `_vendored_skip` 的「只在改動含工具檔名才讀」前提是呼叫端傳 `paths=`(`scripts/lumos:37632` 的 early return)。spec 範圍 1、4 沒要求共用判斷傳 `paths`,三道各自的範圍也不共用 `states`。沒傳 `paths` 時,每次呼叫都走 `_vendored_range_states`。
- 就算傳了 `paths` 且含工具檔名,`_vendored_state` 讀的也不是「那幾支檔」,而是對 `sorted(_VENDORED_ALL)` 全部 34 支各跑一次 `git show`,起點與終點各一輪。

重現:C# 消費專案推一次 `lumos update`,改動含 `scripts/lumos`。輸入是這次推送,判定那一步三道各呼叫一次 `_vendored_skip`,每次約 68 次 `git show`,共約 204 次。其中 `scripts/lumos` 約九萬行,每次整份讀進記憶體。壞在這些 `_lens_git` 預設逾時是各 20 秒、沒有截止時間,慢機器上不是「既有行為」可以一句帶過。這條跟第 1 條同源:新增的呼叫都沒掛進同一個預算。

引句:「`_vendored_skip` 在改動含工具檔名時會讀那幾支檔的內容比指紋,這是既有行為。」

file: `scripts/lumos:37574`(迴圈走全部 `_VENDORED_ALL`,`_lens_git` 無 deadline)
file: `scripts/lumos:37632`(`paths` 才能提早回空)

3. 
severity: minor
blocking: 否(缺的是逾時路徑的測試,不是已知會壞的行為)
spec 段落:範圍 1 與〈驗收條款〉S1、S3。
問題:spec 要求 `_sc_changed_files` 加逾時參數,但沒寫逾時怎麼收。
- 現有函式只 `except OSError`,`subprocess.TimeoutExpired` 不是 OSError,會直接丟出去。
- 範圍 1 靠共用判斷的「任何例外」兜住,這一點成立。但 `subprocess.run` 逾時與 Ctrl-C 時對 git 的收法(只殺 git 本體、不殺行程群組)沒人驗。
- S1 只驗「git 讀不到」,S3 用替身丟例外,都沒走真實的 numstat 逾時,所以「逾時不殘留孤兒、回算不出來」沒有測試釘住。

重現:輸入是 numstat 超過 20 秒,走到 `subprocess.run(timeout=...)` 丟 `TimeoutExpired`。沒有測試時,日後有人把 `except` 改窄,或換成不殺子程序的寫法,守衛仍全綠。

引句:「宣告成立而 git 讀不到、逾時或任何例外,回「算不出來」與原因,不丟例外。」

file: `scripts/lumos:17155`(`_sc_changed_files` 現只捕 `OSError`)

逐類結論:
- 孤兒行程:無。`subprocess.run` 逾時與 `KeyboardInterrupt`(任何例外)時會先殺子程序,`git diff --numstat` 不產生孫行程。範圍是 commit 對 commit,不寫 index,不會留 `index.lock`。唯一缺口是第 3 條說的沒有測試。
- `--numstat -z` 在上萬支改動時的記憶體:無。每筆約百位元組,一萬支約 1 MB,解碼加切分是線性的,可以忽略。
- 時間預算:見第 1、2 條。

最嚴重 severity: major,blocking 共 1 條。
