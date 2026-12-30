severity: major

先講查過、沒找到反例的部分。這些是讀碼推出來的,我沒有另外造筆記實跑:

- **先看檔名的篩選**:反查命中只有兩條路。一是抽出的路徑與 `rps` 字串相等,二是裸檔名整段等於 `bases`。抽出的字串都是原文的子字串(`_strip_fences_text` 只去掉整行,指令切詞和去行號只會截短),釘提交的寫法重組後在原文裡也是連續的。組合字、反斜線、尾端空白、測試分檔、開關設 0,都由 `bases` 加 NFC 兩次比對涵蓋。
- **兩段拆開後的參數**:設計寫明指令形切開、釘提交、存在判斷照原樣帶過去,裸名那條抽取路徑沒有動。

### F1 `--files-stdin` 沒說回的是哪一種格式,掛鉤與派工附筆記要的格式不同
severity: major
blocking: 是 — 照字面走 `--diff` 那條路,設計審派工附筆記會安靜地一篇都附不到
引句:「裡面走 `--diff` 已經在用的那條路:一份環境物件、逐支叫 `cmd_impact`、用 `payload` 與 `preloaded` 傳。」
佐證:
- file: `scripts/lumos:97734`,`--diff` 那條迴圈寫死 `ranked=True`,回的是 `{file, results, meta}`。
- file: `scripts/lumos:101706` 起的 `cmd_dispatch_lens_spec`,現在叫的是不帶 `--ranked` 的 `--json`,只讀 `homes`、`direct`、`incidents`、`indirect`。
- file: `scripts/hooks/claude/impact-hook.py` 的 `_impact_for_file`,叫的是 `--ranked --stdin-payload`。
- 設計的輸入格式每項只有 `file`、`incidents_only`、`payload`,擋下條件也沒提 `--ranked`、`--depth`、`--top`、`--min-score`、`--node`。

情境:實作者把共用迴圈照 `--diff` 固定成排序版。派工附筆記拿到 `results`,四個鍵全是空的,於是印出「沒牽到任何家、合約或事故的節點」。合約節點不見了,也不在略過清單裡。另一位實作者改成「看命令列有沒有 `--ranked`」,做出的是另一套介面,而第二份計劃還要靠這個介面。

建議:寫明 `--files-stdin` 照命令列的 `--ranked` 決定格式。掛鉤帶 `--ranked`,派工附筆記不帶。寫明 `--depth`、`--top`、`--min-score` 照單支的預設,跟 `--node` 併用要擋下。S5 兩種格式各比一次。

### F2 掛鉤「不看整體離開碼」之後,查失敗怎麼出聲、記什麼原因都沒定義
severity: major
blocking: 是 — lumos 整批失敗或某一項 `rc` 非 0 時,現有的失敗說明會消失,事件帳記成正常
引句:「完整的一行才算,最後半行丟掉;**不看整體離開碼**,也不因為逾時就丟掉已經收到的行。」
佐證:
- file: `scripts/hooks/claude/impact-hook.py:1001` 的 `_run_impact`,現在把逾時、啟動失敗、rc 3、其他非 0、輸出讀不懂分成五種原因放進 `fails`。
- 同檔 `_fail_notes`,說明文字「這次沒跑成」和事件帳的 `error`、`timeout` 只從這裡來。

情境:新 lumos 在建 `Env` 時丟例外(rc 1、零行),或回 rc 3。它不是離開碼 2,所以不走舊版退路。照字面,各項都算「沒收到」,結果是撤標記、列檔名。另一種是某一項回 `rc` 非 0,設計只寫要撤標記。兩種都不會進 `fails`,AI 看不到「推播壞了」,事件帳記 ok。設計那句「沒跑成要不要出聲,也照各組的工作區判」沒說哪些情況算沒跑成。S6 只考逾時的列名,抓不到。

建議:寫明對照表。
- 那一行 `rc` 非 0 算 `rc`。
- 逾時而沒收到的行算 `timeout`。
- 沒逾時但缺行的,照整體離開碼分 `no_vault`、`rc`、`bad_output`。
- 啟動失敗算 `spawn`。

S6 加考:整批 rc 1,以及單項 `rc` 非 0,都要出現失敗說明。

### F3 `--diff` 的迴圈要被抽出共用,但沒有任何條款比對 `--diff` 的新舊輸出
severity: minor
blocking: 否
引句:「不另寫迴圈,把 `--diff` 那段抽成共用的。」
佐證:
- file: `scripts/lumos:97726-97745`,`--diff` 迴圈遇到 rc 3 整批回 3,其他非 0 `continue`,例外不接。
- S1 只比反查結果與單支完整輸出。S4 比的是同一版新碼的多支與單支。

情境:新需求「某一項丟例外就繼續下一項」若寫進共用迴圈,`--diff` 原本會因例外整個失敗,改後會安靜少掉那支檔的固定席。代碼審的派工附筆記與推送前點名都吃 `--diff`。斷詞快取省最多的也是這條路。

建議:寫明接例外只放在 `--files-stdin` 那層。S1 的腳本加比幾段範圍的 `--diff --json`。

### F4 逾時拿到的位元組整段轉文字,半個中文字會讓掛鉤自己壞掉
severity: minor
blocking: 否
引句:「逾時拿到的內容可能是位元組,要先轉成文字。」
佐證:`cmd_impact` 用 `ensure_ascii=False` 印中文節點名。`TimeoutExpired.stdout` 是位元組,砍掉的位置可能落在多位元組字的中間。
情境:照順序「先轉成文字,再丟半行」做,嚴格解碼丟 `UnicodeDecodeError`。已算完的行全部沒推,已認領的冷卻標記也沒撤,那幾支檔 20 分鐘不推。
建議:改成先在位元組上按換行切、丟掉最後半行,再逐行解碼。S6 的卡住題讓半行停在中文字中間。

### F5 派工附筆記收到 `result` 是 `null` 的行要怎麼辦,沒寫
severity: minor
blocking: 否
引句:「收到幾行用幾行,沒收到的照舊列為略過。」
佐證:file: `scripts/lumos` 的 `cmd_dispatch_lens_spec` 後面直接做 `data.get(...)`。S11 只有「卡住」題,沒有「某支查失敗」題。
情境:某支回 `{"rc":1,"result":null}`。它算「有收到」,不列略過。實作者寫 `result or {}` 就安靜少一支;不寫就 `AttributeError`,整份鏡頭沒了。
建議:`rc` 非 0 或 `result` 是 `null` 的項目列進略過清單,S11 加一題。

### 風險類
- **併發**:多支檔的冷卻標記改成一批認領,撤的時候仍比憑證;缺口是 F4 的當掉路徑。
- **效能**:一個程序查多支有實測支持;S8 量的是代碼範圍那條路,設計審附筆記改一個程序沒有另外量。
- **資源釋放**:逾時由 `subprocess.run` 收掉子程序;原文快取隨程序結束。
- **回退**:沒有存檔格式;舊掛鉤只用 `--file`,順序寫明了。
- **快取過期**:快取只活在一次查詢內,無。
- **狀態同步**:掛鉤與 lumos 一新一舊由 S9 處理。
- **認證、遷移、個資、限流**:無,只讀本機筆記。

### 附帶的合約與事故筆記
- **改檔前推播**:照 F2 不補,「沒跑成要出聲」會被破壞。
- **派工鏡頭**:照 F1 做錯,固定席會消失。
- **hook逾時預算**:20 秒在現有外層 30 秒的七成(21 秒)以內,不會破壞;實作要保留現有的 `_inner_budget` 上限。
- **retrieval-ranking**:分數公式與排序不動,不會破壞。
- **lumos-refcheck**:拆兩段由 S7 守,不會破壞。
- **anchor-integrity**:設計寫了改掛鉤與測試總檔要重簽,不會破壞。
- **design-loop 的不變量**:不碰處置閘,不會破壞。
- **lumos-cli-lifecycle 的不變量**:不碰 re-inject,不會破壞。
- **canary-audit**:不碰記帳,不會破壞。
- **bound-tests-gate**:S 條款照常綁測試,不會破壞。
- **nested-agent-permission-scope**:不碰權限,不會破壞。
- **派工鏡頭跨 repo 說明那篇 Issue**:不改用法與說明,不影響。

我沒有跑任何實驗,也沒有改 repo。指定的暫存目錄沒有建立過,清除那一行照跑了。

blocking 共 2 條
