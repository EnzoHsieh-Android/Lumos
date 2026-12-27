severity: minor

以下五條都是文件跟現況對不上,沒找到會擋錯、放錯或裝到別的專案撞牆的問題。

### 1. `python直譯器選擇` 的白話段還在講舊行為
severity: minor
blocking: 否
引句:「提交前與推送前的掛鉤先問 lumos 要 3.14 的路徑,找不到就擋下並說明怎麼裝,不會拿舊版硬跑」
依據: file: `scripts/hooks/pre-commit:301`

位置:`docs/lumos-toolchain-knowledge/Systems/python直譯器選擇.md:40`。
提交前掛鉤現在只有改成一道一道跑時才呼叫 `_lumos_py314`。同一篇新加的條列寫的是「提交前掛鉤平常不先問 3.14 的路徑」,兩句互相矛盾。接手的人多半先讀白話段,會以為併跑前已經驗過版本。應把新行為改進白話段。

### 2. 「精簡版不帶提交前掛鉤」是錯的
severity: minor
blocking: 否
引句:「因:精簡版不帶提交前掛鉤,留著是沒人用的入口」
依據: file: `slim/README.md:225`

精簡版交付包有 `hooks/pre-commit`:`slim/hooks/pre-commit` 存在,`scripts/slim-gen.py:416` 的組包清單含 `"hooks"`,只是安裝器不自動掛。
剝掉 `commit-checks` 這個做法沒錯,但理由應是「精簡版的提交掛鉤是純 bash,不呼叫主程式」。
同一句也寫在 `scripts/slim-gen.py:305` 的註解,以及 `slim-gen-生成器.md:28`。照現在這句,下一個人可能以為精簡版沒有掛鉤要顧。

### 3. 新筆記說只提醒的兩道當掉時不會有人知道,被訊號結束時其實會印
severity: minor
blocking: 否
引句:「只提醒的那兩道,標準錯誤照舊丟掉;它們當掉時不會有人知道,這是原本的規則,沒有改。」
依據: file: `scripts/lumos_tests/test_commit_batch.py:275`

位置:`提交檢查併跑.md:33`。
`_commit_checks_judge` 只把 `lint` 種類排除在外。`cochange` 或 `delguard` 被 SIGKILL 時,母程序會印「這一道檢查沒跑完:「漏改夥伴檔」被訊號 9 結束」,上面那支測試也斷言要印。「不會有人知道」只適用於丟例外或回非 0 的情況。

### 4. S13 雲端量測沒照條款寫的方式做,計劃沒改
severity: minor
blocking: 否
引句:「雲端那次在實作分支的合併請求裡加一個暫時的工作流程(同一台機器先後跑、兩種順序)」
依據: file: `governance/review-reports/提交檢查併成一次啟動/量測-雲端.txt:1`

實際做法是用 `scripts/cloud_run.py` 送臨時測試,卷證自己寫「不是放行證據」。CLAUDE.md 也寫明雲端試跑的結果不能當放行證據,而 S13 是「沒到就不合」的驗收條款。雲端那次另外只量了全新專案。
數字本身遠過門檻(68% 對 40%)。要做的是在計劃記下改了量法、由誰同意,或照原條款補跑一次。

### 5. 預期值表有幾列跟測試實際驗的不一樣
severity: minor
blocking: 否
引句:「用管道收標準輸出與標準錯誤,兩邊都在 10 秒內讀到結尾,離開碼 0」
依據: file: `scripts/lumos_tests/test_commit_batch.py:374`

計劃在 `docs/lumos-toolchain-knowledge/Projects/提交檢查併成一次啟動_計劃.md`。
- **S10**:表寫背景程序睡 20 秒、10 秒內讀完。測試是睡 50 秒、`took < 25`。
- **S15**:表寫「5 秒內結束」(第 179 行)。測試只有 `timeout=60`(第 477 行),沒驗 5 秒。
- **S6**:表寫離開碼 0(第 170 行)。測試的情境最後被純 shell 那道擋下,驗的是 `rc == 1`(第 291 行)。
- **S11**:表列了「3.14 只裝在 uv 的目錄,照樣併跑」。`test_commit_batch.py` 裡沒有這個情境。這條路靠版本閘用 `os.execv` 重跑時保住描述子 3、5、6。我只讀過程式,看起來成立,沒有實跑。

表要改成現在的判準,或測試補上。

### 證據包四條(檔案 handle)
誤報: E8dc08cf51d62, E8bbbfa3a9ce0, Ec9f29fb53050, E20d53cc68137 理由:
- 子程序的空裝置描述子在 `dup2` 後立刻 `close`。
- 描述子 5、`told`、`seen[0]` 都用 `with open(...)` 收。
- `ready` 與 `seen[1]` 在父子兩邊都有關。
- 例外路徑上母程序直接 `os._exit`,描述子隨程序釋放。

### 固定席筆記
- **有硬合約的四篇**(lumos-cli-read、測試假綠形態、guard-kill、design-loop):不影響。這次沒動 search 的 superseded 濾網、guard kill 的離開碼與 JSON、設計審處置閘。新測試有前置與對照斷言,例如「條件都好時併跑」「開關少跑時看得出來」,符合假綠形態那條的要求。
- **slim-gen**:`_FULL_ONLY` 加一段、沿用同一套剝除規則,行為不受影響,理由寫錯見第 2 條。
- **每支檔有家、筆記內容閘**:`home check --staged` 與 `note-shape --staged` 在檢查表裡仍是連著寫的,上線點字樣沒斷。
- **測試執行器**:新分檔只用到隨工具一起裝的輔助函式,Windows 走既有的跳過寫法。
- **只列名的各篇**:推送掛鉤與工具檔清單這次沒改。cochange-guard 與 delguard 的接線句已更新。

### 查過沒問題的
- **指令總數**:`--help` 實際是 119 個,跟 ARCHITECTURE.md 與 reference.md 一致。
- **新舊混用**:新掛鉤配舊主程式時,argparse 在寫 `start` 之前就退出,掛鉤印一句後改成一道一道跑。舊掛鉤配新主程式不受影響。
- **手冊「自動跑的」那一頁與計劃的回條表**:跟掛鉤的 `case` 分支一致。

這次沒有跑任何 `test_lumos.py` 測試(開工時負載約 87),以上都是讀程式、卷證與一次 `--help` 得出的。
