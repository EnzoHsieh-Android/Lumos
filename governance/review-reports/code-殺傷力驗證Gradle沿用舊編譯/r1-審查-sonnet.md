severity: minor

我逐 hunk 讀完 diff,每個可疑處挑一個具體輸入追過一遍,沒找到 blocker 或 major。`-k nowatch` 子集 27 項全過。

## c1 規則 ②把「值本來就是 false」的合法寫法擋下,訊息還講錯
severity: minor
blocking: 否
引句:「what = next((f"把 org.gradle.vfs.watch 設成「{mm.group(1)}」" for mm in re.finditer(r"org\.gradle\.vfs\.watch[=:][\"']?([A-Za-z0-9_-]*)", run_cmd, re.I)」
file: `scripts/lumos:30306` 起的 `_kill_nowatch_problem`

- **輸入一**:`sh -c "./gradlew -Dorg.gradle.vfs.watch=\"false\" t"`。
  - 值前面只跳過一個引號,碰到反斜線,`group(1)` 取到空字串,`"" != "false"`,判成關不掉。
  - 訊息印「設成「」」,但使用者其實寫了 false。我實跑確認過。
  - 這是在 `sh -c "..."` 裡寫 false 時很自然的跳脫寫法,監看其實關得掉,屬誤擋。
  - 計劃也承認多擋是已知方向,但訊息誤導,改法(拿掉反斜線)使用者看不出來。
- **輸入二**:`-Dorg.gradle.vfs.watch=0`。
  - Java 的 `Boolean.parseBoolean("0")` 是 false,監看其實是關的,規則仍擋下。
  - 這條是我依 Java 語意推的,沒實跑 Gradle 驗。
- **漏擋**:找不到真實會出現的漏擋寫法。我另外試了前後空白、`\t`、`-D'org…'`、`_JAVA_OPTIONS`、`--watch-fs=true`,結果合理。包裝腳本與 `env -i` 屬計劃已承認的看不到。

## c2 S3「選擇點合併快篩、合批編譯、覆蓋、感染觀測的測試子程序都看到關監看」沒有行為測試,只有原始碼掃描
severity: minor
blocking: 否
引句:「if "nowatch=False" in line and ("_kill_run(" in line or "_cs_trx_run(" in line or (i > 0 and "_cs_trx_run(" in src[i - 1])):」
file: `scripts/test_lumos.py` 的 `t_kill_nowatch_only_kill_sites`

- **現況**:行為測試只跑一般 `guard kill` 的基準與壞法兩次,另加冒煙探針與 `_cs_trx_run` 的轉傳。
  - 計劃預期值表 S3 列的「合併快篩、合批編譯、覆蓋都開」「九處全部吃到」沒有行為驗證。
  - 這幾處靠 `self.runner = _kill_run` 或 `_kill_run(..., merge=...)` 吃預設(`scripts/lumos:31776`、`32133`、`32526`、`32794`、`32851`、`32997`)。
- **會漏掉的改壞**:
  - 把 `self.runner` 換成 `functools.partial(_kill_run, nowatch=False)`。
  - 或把 `nowatch=False` 換行寫在 `_kill_run(` 的下一行。
  - 兩種都不會被掃描式的 `owners` 檢查抓到(那一行沒有 `_kill_run(`,前一行也不是 `_cs_trx_run(`),測試照綠。
- **沒重現**:我沒實際改壞再跑,只是依程式走一遍推出來的,所以維持 minor。

## c3 新測試每次都留 4 個暫存資料夾
severity: minor
blocking: 否
引句:「d = Path(tempfile.mkdtemp(prefix="gctl-nowatch-"))」
file: `scripts/test_lumos.py` 的 `t_kill_run_disables_gradle_watch`、`t_kill_nowatch_only_kill_sites`

- **現象**:`gctl-nowatch-`、`gctl-nowatch-log-`、`gctl-nowatch-probe-`、`gctl-nowatch-cs-` 這四個 `mkdtemp` 都沒刪,每跑一次就多留四個。
- **影響**:這正是全域規則「測試暫存要清」要避免的累積。
- **修法**:改用 `TemporaryDirectory` 或在 finally 刪掉。

## 圖譜鏡頭逐條判定

這次派工沒附固定席筆記(鏡頭計算超時),我也沒補算。以下只依 diff 裡的筆記改動與計劃,回答我看得到的部分。

- **(a) `_kill_run` 的所有呼叫端**
  - 我 Grep 了全部,包含 `self.runner = _kill_run`(`scripts/lumos:31776`、`32133`)與 `cmd_guard_kill` 內的基準和壞法呼叫(`scripts/lumos:30889`、`30951`)。
  - 跑壞法的路徑(基準、壞法、合併快篩、合批編譯、覆蓋基準、感染觀測、C# 跑法)都吃預設的真。
  - 明寫 False 的四處(專案層程式檢查、冒煙探針、合約測試閘一般路徑、合約測試閘 C# 路徑)跑的都是沒改壞的程式。沒有跑壞法卻被傳 False 的,也沒有跑沒改壞程式卻吃預設的。
  - 殺傷力驗證與選擇點都走 `cmd_guard_kill`(`scripts/lumos:89109`、`93034`、`93140`),所以 `_kill_nowatch_problem` 的檢查涵蓋選擇點。
- **(b) 三條規則**:除 c1 的誤擋外,沒有漏擋或其他誤擋。規則 ③ 只看變數名是否整詞出現。把原值讀進來再接上的寫法,例如 `GRADLE_OPTS="$GRADLE_OPTS -Xmx"` 搭配 `JAVA_OPTS`,會被多擋。計劃已承認多擋的方向。
- **(c) 驗收條款與預期值表**
  - S1、S2 的每一列都由 `t_kill_run_disables_gradle_watch` 的行為測試驗到。
  - S4 的單元列與端到端的 `--watch-fs` 都驗到。
  - S3 的「合約測試閘一般與 C#、專案層程式檢查」只靠原始碼掃描,不是行為驗證。選擇點各路徑的缺口見 c2。
  - S5 標為 `[manual:]`,實作紀錄有記冒煙次數。
- **內部一致性**:`_kill_run` 的 docstring 與 `_cs_trx_run` 的 `nowatch` 轉傳寫法一致。替身不收新參數時,預設不傳、傳 False 才轉傳,有 spy 測試守著。
- **殘留徽章**:這次沒有帶「⚠帶殘留」的合約行,也沒有「這次新增的殘留」段,不適用。

總結:這輪最高等級是 minor
