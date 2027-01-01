severity: major

### F1 既有雲端檔照手冊打開 Android 套件漏洞,鎖定檔過期沒有任何一邊會發現
severity: major
blocking: 是
引句:「自己打開時,雲端檢查檔也要加 `configs/new-project/ci/vuln.yml` 那一步、Android 再加 `kotlin.yml` 裝 osv-scanner 那一步」(引句在 4of4)
file: `scripts/new_project.py:172`
依據: repro: 臨時 Android 專案,自帶只跑 `./gradlew test` 的 `.github/workflows/ci.yml`;在專案根以臨時 HOME 執行 `python3.14 <複本>/scripts/lumos init --new --stack kotlin`,再跑 `grep -c verifyDependencyLocks .github/workflows/ci.yml`
```
  · .github/workflows/ci.yml 已經有了,沒動
  ⚠ 雲端檢查檔裡沒有「裝釘版本的 osv-scanner」「套件漏洞」,雲端不會查;把這一段貼進步驟裡。……
      - name: 裝釘版本的 osv-scanner
      ……
      - name: 套件漏洞
        if: always()
        run: python scripts/lumos vuln-scan --diff "$FROM..$GITHUB_SHA" --ci
(印出的整段到此為止)
grep -c verifyDependencyLocks → 0
寫出的設定:"vuln_scan": {"gate": "block"}
```
1. 專案已經有自己的雲端檔,照手冊、指令參考或初始化印的內容,只貼「裝 osv-scanner」和「套件漏洞」兩步。
2. 核對鎖定檔的 `verifyDependencyLocks` 寫在 `configs/new-project/ci/kotlin.yml` 的「Kotlin 建置與測試」那一步。`_GATE_STEPS` 不認它,手冊、兩份指令參考和 README 都沒提。
3. 之後有人把套件改到有漏洞的版本,忘了重寫鎖定檔。`./gradlew test` 用不到正式版的組態,照樣綠;本機和雲端的 `vuln-scan` 讀的都是舊清單,也是綠的,有漏洞的版本就出貨了。
4. 範本說明寫「verifyDependencyLocks 逐一核對…雲端每次都跑」,總表那一列寫「本機不核對鎖定檔是不是跟著改了(雲端核對)」。這條路上兩句都不成立。
5. 修法方向:缺這個字樣時一起點名並印出那一步;手冊和指令參考補上。

### F2 只有函式庫的 Android/Kotlin 專案,照初始化做完雲端建置仍會紅 ⚠ 未實跑
severity: minor
blocking: 否
引句:「有鎖定設定的多核對一次鎖定檔:測試用不到正式版的套件清單」(引句在 1of4)
file: `configs/new-project/kotlin/dependency-locking.gradle:411`
依據: file: `configs/new-project/ci/kotlin.yml:32`
1. `_write_locking` 不分專案種類,一律寫入 `gradle/dependency-locking.gradle`。
2. 核對工作只在套了 `com.android.application`、`dynamic-feature`、`application`、`org.springframework.boot` 的模組登記。
3. 雲端只要看到那支檔,就跑 `./gradlew test verifyDependencyLocks`。純函式庫專案沒有任何模組登記這個工作,Gradle 會回找不到工作。
4. 沒沒鎖定檔的訊息叫函式庫專案「自己放一份只寫 empty= 的鎖定檔」,照做只能讓漏洞那步過,建置那步仍紅。要刪掉那支設定檔,但沒有任何文件這樣寫。
5. 我不能跑 Gradle,這條是讀程式推的。照規則自降一級,請編排者用一個只有 `com.android.library` 的專案代跑確認;成立的話應升回會擋。

### F3 手冊與 README 仍把新專案自動開的閘講成只有 C#
severity: minor
blocking: 否
引句:「新開的 C# 專案預設開著資料庫升級、套件漏洞與起點檢查，其他要自己開」(引句在 1of4)
file: `README.md:235`
依據: file: `skills/lumos-project-notes/commands/07-安裝維運.md:7`
1. 新 Kotlin 專案現在也會寫 `vuln_scan.gate: block`(F1 的重現輸出可見),同一節 README 上面幾行也這樣說,下面這句卻只講 C#。
2. 手冊 07「從空資料夾開 C# 或 Kotlin 專案」那一列沒改:漏洞閘仍寫在「C# 而且…」底下;第一次推送要裝的工具只列秘密掃描與語法比對,沒有 `osv-scanner`;也沒提鎖定檔三步與測試檔的無障礙規則。
3. 照這一列做 Kotlin 專案,會漏裝工具、漏做三步,到雲端才紅。初始化有印三步,所以不升級。

### F4 型錄的會擋列數仍把只提示的八條算進去
severity: minor
blocking: 否
引句:「而且現成規則欄或實測狀態欄提到至少一條 `rules/` 底下的規則 id):132」(引句在 4of4)
file: `skills/kotlin-idioms/checks-catalog.md:1663`
依據: file: `skills/kotlin-idioms/checks-catalog.md:12`
1. 同一份型錄第 12 行寫八條例外:放在 `rules/`、只提示不擋。
2. 統計行的標題仍是「被會擋的規則守到的列數」,算法是「提到任一 `rules/` 規則」。像 UI-1 這種靠只提示規則守的列也會算進去,132 這個數高估了實際會擋的範圍。

### F5 英文 README 沒講 Android 要先裝 osv-scanner
severity: minor
blocking: 否
引句:「`osv-scanner` compares the lockfiles against a database downloaded to your machine, so your package list is never sent out.」(引句在 1of4)
file: `README.en.md:579`
依據: file: `README.md:232`
1. 中文版寫推送前要裝齊 `gitleaks`、`ast-grep`,Android 再加 `osv-scanner`。
2. 英文版的安裝提醒仍只在 C# 那條列前兩個,Android 那條只描述 `osv-scanner` 做什麼。照英文版做的人本機只會看到沒查到。

### 機械清單逐條
- `kotlin-hints.yml:29`(E849b47a95498):誤報: E849b47a95498 理由:`with open(...) as fh`,會關。
- `scripts/lumos:76653`(Eef62e1761833):誤報: Eef62e1761833 理由:背景執行緒只往清單塞一個布林值,併發類在本 repo 範圍外。
- `scripts/lumos:76662`(E1f3e55bb0047):誤報: E1f3e55bb0047 理由:`with open` 讀檔。
- `scripts/lumos:76897`(Ee998e51ef311):誤報: Ee998e51ef311 理由:`open(conf, "w").close()` 當場關閉。

### 固定席節點(只從本包角度判,多數沒有重讀節點全文)
- `code-loop守衛main-direct盲區`、`lumos-cli-read`、`guard-kill`:不影響。掛鉤的改動只在起點檢查加離開碼 4 的分支和註解,沒碰代碼審守衛、search 或 guard kill。
- `bound-tests-gate`:不影響。合約講的 `code-loop check` 跑綁定測試那段沒改;新增的 WHY 跟掛鉤一致。
- `回合結束寫法檢查`:只提示用 `systemMessage`、同批只印一次,跟掛鉤程式一致。
- `kotlin規則包`:分流寫法跟 `_lint_new_keep` 一致;型錄統計見 F4。
- `pitfalls-code-loop`:「判過要指紋、編號、理由開頭三件都對」跟 `_lint_hint_verdict` 一致。
- `套件漏洞閘`:「鎖定檔有沒有跟著改只在雲端核對」在既有雲端檔的路徑不成立(F1)。
- 只列名的節點:沒逐篇讀。

### 其他對照結果
- 起點檢查離開碼 4 的條件、記成沒跑、掛鉤記 skipped:手冊、指令參考、README 跟程式一致。
- 雲端範本拼接順序:手冊 07 跟 `ci_text` 一致。
- osv-scanner 最低版本 2.5.1、只擋隨 App 出去的套件:跟程式一致。
- 沒跑測試套件、沒跑 Gradle、沒下載 osv-scanner。臨時目錄 `/tmp/lumos-seat-work/code-android-vuln-gate/整合-sonnet` 已照指定指令刪除。

最高等級:major
