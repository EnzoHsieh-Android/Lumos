severity: major

### F1 專案本來就有雲端檔時,初始化不提醒補鎖定檔核對,本機和雲端都可能放過有洞的套件
severity: major
blocking: 是
引句:「有鎖定設定的多核對一次鎖定檔:測試用不到正式版的套件清單,改了套件忘記重寫時測試照樣是綠的。」
file: `scripts/new_project.py:172`
依據: repro: 臨時 git repo 放 `settings.gradle.kts` 和一支只跑 `./gradlew test` 的 `.github/workflows/ci.yml`,提交後跑 `lumos init --new --stack kotlin --no-pull`(HOME 指到臨時目錄)
```
  ⚠ 雲端檢查檔裡沒有「裝釘版本的 osv-scanner」「套件漏洞」,雲端不會查;把這一段貼進步驟裡。…
      - name: 裝釘版本的 osv-scanner
      ...
      - name: 套件漏洞
        run: python scripts/lumos vuln-scan --diff "$FROM..$GITHUB_SHA" --ci
grep -c verifyDependencyLocks <整份輸出>  →  0
```
1. 輸入:已經有自己雲端檔的 Android 專案,這是用 Android Studio 開好再初始化時常見的情況。
2. `_write_ci` 不蓋舊檔。`_GATE_STEPS` 只點名裝工具和套件漏洞兩步。`_CI_BUILD` 看到 `gradlew test` 就當建置步驟已齊。
3. 使用者照提示貼了兩步,閘設成 block。之後把套件改成有洞的版本,忘了重寫鎖定檔。
4. 本機只讀舊鎖定檔,所以通過。雲端只跑 `./gradlew test`,沒有 `verifyDependencyLocks`。計劃記的實跑結果是這種情況測試照綠,所以雲端的漏洞掃描也掃舊清單,同樣通過。
5. 總表與 `Systems/套件漏洞閘` 都寫鎖定檔過期由雲端核對,這種專案實際上沒有。`grep -rn verifyDependencyLocks skills docs/指令參考.md` 零命中,手冊也沒有提這一步。
6. 修法方向:有 Gradle 鎖定設定、而雲端檔沒有 `verifyDependencyLocks` 字樣時,一併點名並印出要加的指令,手冊補一句。

### F2 C# 加 Kotlin 一起初始化時閘沒開,畫面卻說雲端的套件漏洞會是紅的
severity: minor
blocking: 否
引句:「用 `lumos init --new --stack kotlin` 開的會設成 block」
file: `scripts/new_project.py:221`
依據: repro: 臨時 repo 放一支 `.kt` 和 `settings.gradle.kts`,跑 `lumos init --new --stack csharp,kotlin --no-pull`
```
14:  ▶ 還差三步,沒做完之前雲端的「套件漏洞」會是紅的(專案根):
18:  · C# 起始檔一支都沒寫,套件漏洞與守門測試兩道檢查也沒開:專案已經有程式檔。…
.lumos/config.json:有 secret_scan、ef_guard、lint_new,沒有 vuln_scan
```
1. `_opens` 對含 csharp 的組合看 `no_starter`,所以閘不開。這是計劃定的行為。
2. `_write_locking` 不看閘有沒有開,固定印「會是紅的」,跟四行之後那句互相矛盾。使用者會以為 Android 的漏洞有在擋。
3. 同一句在「專案裡的 lumos 太舊、閘沒寫」那條路上也照印。
4. 指令參考與 `Systems/套件漏洞閘` 寫「選了 Kotlin 的新專案會打開」,沒提混合專案這個例外。

### F3 只有函式庫模組的 Android 專案,照三步接上後雲端建置步驟會找不到核對工作(未能重現)
severity: minor
blocking: 否
引句:「if [ -f gradle/dependency-locking.gradle ]; then set -- verifyDependencyLocks; else set --; fi」
file: `configs/new-project/ci/kotlin.yml:32`
依據: file: `configs/new-project/kotlin/dependency-locking.gradle:10`
1. 輸入:只有 `com.android.library` 模組的 SDK 專案。跨平台函式庫等沒套那四個外掛的專案也一樣。
2. 鎖定腳本只在 `com.android.application`、`dynamic-feature`、`application`、Spring Boot 四種外掛下登記 `verifyDependencyLocks`。
3. 雲端只看腳本檔在不在,就把這個工作名傳給 `gradlew`。依 Gradle 對不存在工作的行為,會以 `Task 'verifyDependencyLocks' not found` 失敗,而且每次推送都紅。
4. `scripts/lumos:76871` 給函式庫的解法是手放一份 `empty=releaseRuntimeClasspath`。它只解決漏洞閘,解不了建置步驟。
5. 我不准跑 gradle,所以沒有實跑,依規則降一級。請編排者用只有 library 模組的樣本跑一次 `./gradlew test verifyDependencyLocks`。紅了就該升為 major。

### F4 計劃要求「沒查到」訊息直接印出該貼的雲端步驟,實作只指向一支專案裡沒有的範本檔
severity: minor
blocking: 否
引句:「不是用初始化開閘、雲端少了裝工具那一步的,」
file: `scripts/lumos:76880`
依據: file: `scripts/lumos:76880`
1. 輸入:既有專案手動開閘,雲端沒裝 osv-scanner。
2. `_gl_osv` 的訊息只寫「雲端檢查檔照 configs/new-project/ci/kotlin.yml 的…那一步」,沒有印出那段內容。
3. 範本只在工具庫裡(`new_project.py` 開頭寫明不裝進使用者專案),使用者在自己的 repo 打不開這個路徑。

### 機械檢查清單(非 lint 的 4 條)
誤報: E849b47a95498 理由:`kotlin-hints.yml` 的 `open` 包在 `with` 裡。
誤報: Eef62e1761833 理由:背景執行緒只往區域串列 append 一次,主執行緒 join 後讀,沒有需要上鎖的共享狀態。
誤報: E1f3e55bb0047 理由:`_dn_read` 的 `open` 包在 `with` 裡。
誤報: Ee998e51ef311 理由:`open(conf, "w").close()` 當場關閉。

`secret-scan` 有 1 支檔太大或讀不到,那一支等於沒掃。

### 固定席節點(只就我這一包)
- `bound-tests-gate`、`guard-kill`、`lumos-cli-read` 的合約行:這一包只動筆記、範本與規則,沒碰合約描述的執行路徑,不影響。掛鉤與主程式的改動在別包。
- `kotlin規則包`:新規則 T45 進會擋那一級。在複本跑 `check.py` 得到「規則 228 條,問題 0 個」,不影響。
- `套件漏洞閘`:「鎖定檔過期由雲端核對」在 F1 的情況不成立。
- `回合結束寫法檢查`、`code-loop守衛main-direct盲區`:相關程式不在這一包,這一包沒有影響它們的改動。
- 其餘超出上限只列名的節點:沒有逐篇開。這次沒有附殘留段。

### 其他查過的事
- osv-scanner 2.5.1 linux amd64 的校驗碼,跟 GitHub 發行頁公布的 digest 一致(`gh api` 查中繼資料,沒有下載)。雲端步驟先核對再 `chmod`,核對失敗會讓該步變紅。
- 鎖定腳本的正式組態正規式,跟主程式 `_gl_shipped` 的認法一致。
- 雲端 Lint 提示步驟永遠是綠的,跑不起來、逾時或沒有報告都會印「沒檢查到」,符合計劃。
- 沒跑 gradle、dotnet,也沒跑測試套件。
- 自己的臨時目錄 `/tmp/lumos-seat-work/code-android-vuln-gate/通才-sonnet` 已刪,別席的沒動。

最高等級:major
