severity: major

### F1 「一份查不成就逐份重查」沒有任何測試守著,拿掉整段仍全綠

severity: major

blocking: 是

引句:「check("真的叫過", len(calls) >= 1, calls)」

file: `scripts/lumos:76959`

依據: repro: 在自己的複本把 `if why and len(want) > 1 and not run.gave_up:` 換成 `if False:`,再逐支跑 `python3.14 scripts/test_lumos.py -k <名>`
```
t_vuln_gradle_never_sends_list   改壞前 4 passed → 改壞後 2 passed, 0 failed
t_vuln_gradle_unknown_is_said    29 passed, 0 failed
t_vuln_gradle_blocks_and_waives  13 passed, 0 failed
t_vuln_offline_does_not_wait      7 passed, 0 failed
t_vuln_gradle_and_dotnet          4 passed, 0 failed
```

1. 輸入:兩個模組各有鎖定檔,其中一份讓 osv-scanner 整批失敗,另一份有洞。
2. 現在的程式會退回逐份查,有洞那份照擋。
3. 拿掉這段後,整批記成沒查到,本機回 3 放行,有洞那份不擋。
4. 計劃的 S4 要求「別份鎖定檔查到的漏洞應照擋」。它綁的測試只用「多一行亂寫」這種情形,不會讓工具失敗。
5. `t_vuln_gradle_never_sends_list` 的說明寫「退回逐份查時也一樣」,但只斷言呼叫次數 ≥1。改壞後只剩 1 次呼叫,照樣綠。
6. 假工具只有全域 `fail`。需要讓它只對某一個路徑失敗,並斷言另一份的洞仍回 1。

### F2 只有 `empty=` 或 0 位元組的鎖定檔也算「查過一份」,沒裝工具時從「沒查到」變成通過

severity: minor

blocking: 否

引句:「looked = run.checked + run.lock_checked」

file: `scripts/lumos:76937`

依據: repro: 在複本加一支臨時測試,`osv=False`,`app` 放有洞的鎖定檔,分三種情形跑 `vuln-scan`
```
只有 app                          rc=3  帳 skipped  lock_checked=0 lock_undecided=1
app + 一份只寫 empty= 的模組       rc=0  帳 passed   lock_checked=1 lock_undecided=1
app + 0 位元組的模組鎖定檔          rc=0  帳 passed   lock_checked=1 lock_undecided=1
```

1. 輸入:多模組專案,某個模組的鎖定檔沒有任何套件,而本機沒裝 osv-scanner、資料庫抓不到或逾時。
2. `_gl_judge` 對沒有套件的鎖定檔直接執行 `run.lock_checked += 1`,工具沒叫到也算。
3. `_dn_finish` 因此認為「有查到東西」,回 0、帳記 `passed`。掛鉤彙總會列成「沒擋」,不是「這次沒檢查」。
4. 實際上一個套件都沒比過。畫面上仍印「沒查到——1 項」,雲端帶 `--ci` 仍會擋。

### F3 函式庫、或還沒接上鎖定設定的 Kotlin 專案,雲端「建置與測試」那一步會因找不到工作而紅

⚠ 未能重現(本機不准跑 gradle),自原判降一級,請編排者代跑。

severity: minor

blocking: 否

引句:「if [ -f gradle/dependency-locking.gradle ]; then set -- verifyDependencyLocks; else set --; fi」

file: `configs/new-project/ci/kotlin.yml:32`

依據: file: `configs/new-project/kotlin/dependency-locking.gradle:9`

1. `init` 只要選了 kotlin,就寫入 `gradle/dependency-locking.gradle`。雲端看到這支檔就跑 `./gradlew test verifyDependencyLocks`。
2. 這個工作只在套用 `com.android.application`、`dynamic-feature`、`application`、`org.springframework.boot` 這四種外掛時才登記。
3. 情形一:剛初始化、還沒加 `apply(from = …)`。此時 Gradle 找不到工作,整步紅,測試也沒跑。印出的三步只說「套件漏洞」會紅。
4. 情形二:純函式庫專案(`com.android.library`,或 `java-library` 加 Kotlin JVM)。三步做完仍沒有這個工作,雲端一直紅。
5. 閘自己的訊息還教函式庫專案放一份只寫 `empty=` 的鎖定檔,照做也解不了這個紅。
6. `t_newproj_ci_android_vuln` 用假的 gradlew 只記參數,測不到工作存不存在。
7. 要驗的指令:在只套用 `java-library` 的最小專案放範本並加 apply 行,跑 `./gradlew test verifyDependencyLocks`。

### F4 雲端檔裡出現 `osv-scanner` 字樣就當成已有安裝步驟

severity: minor

blocking: 否

引句:「and not any(mark in t for t in texts)]」

file: `scripts/new_project.py:355`

依據: file: `scripts/new_project.py:370`

1. 輸入:專案既有的工作流用 `uses: google/osv-scanner-action/…`。這個 action 不會把執行檔放進 PATH(這點依我對該 action 的認識,沒有實跑)。
2. `_ci_lack` 的標記是子字串 `osv-scanner`,所以不再提示貼「裝釘版本的 osv-scanner」那一步,總表也認為沒少。
3. 使用者只貼「套件漏洞」那一步,雲端會紅「找不到 osv-scanner」。紅得看得見,訊息也指得到那一步。

### 機械清單與證據包
- 誤報: E849b47a95498 理由:`kotlin-hints.yml` 第 29 行是 `with open(...)`,離開區塊就關檔。
- 誤報: Eef62e1761833 理由:`_dn_reachable` 的背景執行緒屬併發類,本 repo 判範圍外。
- 誤報: E1f3e55bb0047 理由:`_dn_read` 用 `with open` 讀檔。
- 誤報: Ee998e51ef311 理由:`open(conf, "w").close()` 開完立刻關。
- 秘密掃描有 1 支檔太大或讀不到。證據包沒指出是哪支,我沒有另外查。

### 固定席節點
- **套件漏洞閘:** F1、F2 落在它身上。
- **bound-tests-gate、guard-kill、lumos-cli-read:** 我讀的段落沒有改到合約綁定測試、guard kill、search 的行為,判不影響。
- **kotlin規則包、回合結束寫法檢查、pitfalls-code-loop:** 八條提示規則另放 `rule_hints`,審查證據仍收得到,沒看到破壞。
- **code-loop守衛main-direct盲區:** 我這包沒有改到代碼審留痕的判定,判不影響。
- **其餘只列名的節點:** 沒有逐篇開讀。

### 看過、沒找到問題
- 放行到期日當天仍有效,隔天重新擋。
- CRLF 鎖定檔、帶空白與冒號的資料夾名,有對應測試。
- 純文件推送裡夾改名或刪除程式檔:兩道範圍判定都用 `--no-renames`,會照跑。
- 副檔名不明的檔會照跑。
- 帳本的壞行只跳那一行。

### 實跑範圍
只跑了上面列的單支測試和一支臨時探針,沒跑整套,沒跑 `gradle`、`dotnet`、`osv-scanner`。我的臨時目錄已刪,探針紅掉時留下的那個 `gctl-run-*` 現場也刪了。

最高等級:major
