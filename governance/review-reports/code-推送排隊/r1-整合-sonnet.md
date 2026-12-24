severity: major
模型:Sonnet 5.6(`claude-sonnet-5-6`)

整體結論:範圍 1–7 的行為大多做到了。兩個重大問題:有一支新測試在消費專案會直接紅;S6 要求的「排隊要在第一道閘之前」沒有測試守住。

## 發現

### F1 消費專案跑隨附的測試檔,`t_push_queue_load_wait` 一定紅
severity: major
blocking: 是
引句:「拿到鎖之後負載超過核心數 3 倍就再等;剛好 3 倍不算;5 分鐘或總上限先到就放行並講明(假時鐘、假負載)。」
file: `scripts/test_lumos.py:149738`
依據: repro: `HOME=<假家> python3.14 <沙盒>/scripts/test_lumos.py -k t_push_queue_load_wait`(沙盒只放 `scripts/lumos`、`test_lumos.py`、`hooks/`)
```
t_push_queue_load_wait
  ✗ t_push_queue_load_wait EXCEPTION: [Errno 2] No such file or directory: '.../consumer/scripts/push_queue.py'
0 passed, 1 failed
```
1. `test_lumos.py` 在安裝清單 `_VENDORED_TOOLKIT` 裡,會裝進消費專案;`push_queue.py` 不裝(這是刻意的)。
2. 其他排隊測試先叫 `_pq_need()` 或 `_need_src()`,在消費專案會記成略過。只有這支直接叫 `_load_push_queue()`。
3. 所以消費專案跑這支,或跑整套,會固定紅。這正是 `t_vendored_consumer_srconly_skip_regression` 要防的那一類。
4. 修法:開頭加 `_pq_need()`;這支不需要檔案鎖,只加 `_need_src("scripts/push_queue.py")` 也可以。

### F2 S6 的「先排隊再跑第一道閘」沒有測試守住
severity: major
blocking: 是
引句:「S6 先印在等誰,才跑測試」
file: `scripts/test_lumos.py:149899`
依據: rule:Projects/推送排隊與挑測試修復_計劃#S6
1. S6 寫「掛鉤應先等再跑第一道閘」。測試只比「在等」是否出現在「推送前先跑全部測試」之前,而且場景用的假 lumos 讓各道閘都不出聲。
2. 我在沙盒副本把 `scripts/hooks/pre-push` 的 `pp_queue` 呼叫(原第 447 行)拿掉,改插到所有閘之後、開跑測試的那行之前。
3. 跑 `-k t_prepush_queue_before_gates`,結果 6 passed, 0 failed。
4. 這樣改壞之後,合約測試閘、漂移檢查這些會跑東西的閘就不在排隊保護內,互搶假紅照舊。
5. 修法:讓假 lumos 在第一道閘(例如 `anchor verify`)印一個記號,斷言「在等」出現在它之前;或讓它記下當時鎖是不是握著。

### F3 專案說明對關鍵字子集的描述沒補上時間上限
severity: minor
blocking: 否
引句:「改到程式但判成 light 的、或推的是功能分支(不是 main、master、遠端預設分支)的,跑文件子集加」
file: `CLAUDE.md:110`
依據: rule:Projects/推送排隊與挑測試修復_計劃#S13
1. 那段仍寫成「跑原始碼提到改到的函式或檔名的測試」。
2. 現在實際上最多跑耗時表 20 分、超過的會略過,另外還會收讀主程式原文的守衛和改到的測試本身。
3. 照字面讀的人會以為本機跑過所有提到改動名字的測試。補一句「有時間上限,略過的由雲端跑」即可。

### F4 雲端真紅的次數,筆記之間寫法不一
severity: minor
blocking: 否
引句:「七次雲端真紅的推送在這個上限下都挑得到」
file: `docs/lumos-toolchain-knowledge/Systems/測試執行器.md:40`
依據: file: `scripts/test_lumos.py:58`
1. 同一件事,`_KEYS_BUDGET` 的註解與計劃〈現況〉、〈依據來源〉寫「六支」或「六次真紅重放」,這篇筆記寫「七次」。
2. 請核對實際重放數後統一。

## S1–S19 與範圍逐條
- **S1–S5、S7–S19:** 讀程式與對應測試,沒發現做法與條款不一致。我沒有逐支實跑。
- **S6:** 程式做到了,測試沒守住順序(F2)。
- **範圍 1–7:** 與程式相符。`push_queue.py` 不在安裝清單,消費專案的錨點清單會自動排除它。唯一漏接的是 F1。
- **舊說法:** 我搜了 `skills/`、`CLAUDE.md`、`scripts/templates`、`README*` 與 `.github`,沒看到打架的背景推送時限。CI 不用 `--suite keys`,所以 20 分上限不影響雲端。除了測試檔自己的切片,沒找到其他程式會不帶參數呼叫整套測試。
- **簽名基準(收尾待辦,不算缺陷):** `anchor verify` 目前對 `pre-push` 與 `test_lumos.py` 不符,`push_queue.py` 也還沒進基準檔。需要使用者簽核後 `anchor approve`。

## 證據包
誤報: Eaa6c5744c5ec, E1cb66acddfb8, Ec0b18374f82c, Ecec7d97034a1, Efd5da2dd1c6e 理由:描述子是刻意握著或隨程序結束釋放,0.5 秒輪詢是設計,這支檔沒有非同步事件迴圈。

## 圖譜鏡頭(前 8 篇)
- **`code-loop守衛main-direct盲區`、`lumos-cli-read`、`guard-kill`、`loop-convergence-recording`、`lumos-cli-lifecycle`:** 這次沒碰它們守的判定(`code-loop check`、search 濾網、guard kill 回傳碼與 JSON、re-inject 哨兵區)。`CLAUDE.md` 改的那行在哨兵區外。
- **`bound-tests-gate`:** 合約測試閘的邏輯沒動。掛鉤多了排隊、關鍵字變多,筆記有跟著改。
- **`pitfalls-code-loop`:** `affected_keys` 的定義改了,分級不受影響,筆記有更新。
- **`測試執行器`:** 行為與筆記相符,只有 F4 的數字不一。

## 我做了什麼
實驗都在自己的沙盒,一次只跑一支測試,共跑了 4 次。沙盒已刪,也刪了 F1 那次紅燈留下的 `gctl-run-kmnjh1yr`。repo 的檔案我沒有改。
