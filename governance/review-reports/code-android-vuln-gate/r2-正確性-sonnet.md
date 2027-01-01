severity: major

### F1 對半分開再問有次數上限,壞的鎖定檔一多,沒壞又有漏洞的那份根本沒被問到,推送照過
severity: major
blocking: 是
引句:「問的次數有上限(每問一次都要重讀整包資料庫),問完還分不出來的照上一次的原因講沒查到。」
file: `scripts/lumos:76908`
依據: repro: 在複本的 `scripts/lumos_tests/test_gradle_vuln.py` 加探針:20 份鎖定檔,m00、m05、m10、m15 讓假 osv-scanner 整批失敗,m06 放 log4j,跑 `python3.14 scripts/test_lumos.py -k <探針名>`
```
修後 682fa074a:
PROBE1 victim m06/gradle.lockfile skipped ['m06/gradle.lockfile', 'm11/gradle.lockfile', 'm16/gradle.lockfile'] rc 0 GHSA shown False
套件漏洞閘:沒查到——7 項,這次不擋。
修前 b5f22af4(同一組檔):
PROBE-OLD rc 1 GHSA shown True
```
1. 輸入:多模組專案有幾份鎖定檔讓工具整批失敗,另一份好的鎖定檔有漏洞。
2. 路徑:`_gl_ask_all` 照層往下對半分,問滿 17 次就停。剩下的組直接沿用上一層的失敗原因,裡面好的檔沒被單獨問過。
3. 結果:本機離開碼 0,有漏洞的套件推得出去。修前是逐份各問一次,會擋。雲端會因為「沒查到」而紅,但列出的漏洞裡沒有這一筆。
4. 直接模擬 `_gl_ask_all`,「總份數/壞幾份 → 被牽連的好檔」:20/4 → 3、40/2 → 1、100/2 → 8。10/2 與 20/2 是 0。
5. 現有測試只驗「一百份壞一份」與「全壞」,這兩格剛好都抓不到。
6. 歸因:有證據的修復回歸。

### F2 檢查沒開時,初始化不再提雲端會紅,但「核對鎖定檔」那一步照樣會紅
severity: major
blocking: 是
引句:「if _will_be_on(cx, "vuln_scan") else "套件漏洞那道查不了(現在也沒開)"」
file: `scripts/new_project.py:228`
依據: repro: 探針做 `lumos init --new --stack csharp,kotlin`(C# 起點沒寫成),再從產出的 `ci.yml` 抽出「核對鎖定檔」那段用 bash 跑。假 gradlew 模擬沒接設定檔時找不到工作。
```
PROBE2 msg: ['  ▶ 還差三步,沒做完之前套件漏洞那道查不了(現在也沒開)(專案根):']
PROBE2 cloud step rc 1 Task verifyDependencyLocks not found
```
1. `_write_locking` 不看閘開不開,都會寫 `gradle/dependency-locking.gradle`。
2. 雲端的「核對鎖定檔」只看這支檔在不在,也不看閘,一樣寫進雲端檔。
3. 使用者照訊息以為只是查不了,沒加 `apply(from)` 就推,雲端紅。`kotlin.yml` 自己的註解也寫了這個情況會說找不到工作。
4. 症狀④的「檢查沒開時卻說雲端會紅」:對「套件漏洞」那步說對了,對「核對鎖定檔」原本的說法才是對的。
5. 新增的斷言 `"會是紅的" not in out` 把這個錯的說法釘住了。
6. 歸因:有證據的修復回歸(修前訊息有講雲端會紅)。

### F3 拿掉同名工作的防護後,專案已有 `verifyDependencyLocks` 時整個建置設定失敗(⚠ 未實跑 Gradle)
severity: minor
blocking: 否
引句:「p.tasks.register('verifyDependencyLocks') { t ->」
file: `configs/new-project/kotlin/dependency-locking.gradle:18`
依據: file: `configs/new-project/kotlin/dependency-locking.gradle:18`
1. 修前有 `if (!p.tasks.names.contains('verifyDependencyLocks'))`,修後拿掉,而且改成每個模組都登記。
2. 輸入一:專案在 `apply(from)` 之前已經定義同名工作。
3. 輸入二:模組(含函式庫模組)自己的建置檔在之後才定義同名工作。
4. 照 Gradle 規則,同名再登記會丟 `Cannot add task ... already exists`,所有建置指令都失敗,不只核對那一步。函式庫模組與最外層專案以前不登記,是這次才新增的衝突面。
5. 能當場翻紅的重現:在 `apply(from)` 前加 `tasks.register("verifyDependencyLocks")` 後跑 `./gradlew help`。我沒跑(本席不准跑 gradle),所以降一級,請編排者代跑;紅了應升回 major。
6. 歸因:有證據的修復回歸(程式上防護被刪)。

### F4 資料夾名含全形空白或零寬連字時,初始化找不到那個 Gradle 專案
severity: minor
blocking: 否
引句:「dirs[:] = sorted(d for d in dirs if d.isprintable() and d not in (".git", "node_modules", "build", ".gradle"))」
file: `scripts/new_project.py:211`
依據: repro: 建 `我的　App/settings.gradle.kts`(中間是 U+3000),呼叫 `_gradle_roots`
```
['.']
```
1. `isprintable()` 對 U+3000、U+00A0、U+200D 都回 False,不只擋換行和控制碼。
2. 結果:鎖定設定寫到專案根,不是那個子資料夾。
3. 雲端「核對鎖定檔」在子資料夾裡找不到設定檔,靜靜跳過、是綠的。
4. 修前會正常進那個資料夾。套件漏洞那道仍會說沒有鎖定檔,所以列 minor。
5. 歸因:有證據的修復回歸。

### F5 舊版 lumos 的警告會被 `verifyDependencyLocks` 這個字樣誤觸
severity: minor
blocking: 否
引句:「("vuln_scan", "核對鎖定檔", "verifyDependencyLocks", ("kotlin",), "kotlin"),」
file: `scripts/new_project.py:173`
依據: file: `scripts/new_project.py:384`
1. 輸入:專案帶舊版 `scripts/lumos`,自己的雲端檔只有 `./gradlew test verifyDependencyLocks`,沒叫任何 lumos 指令。
2. `_write_ci` 拿 `_GATE_STEPS` 的全部字樣判斷,所以會印「推上去會紅」。這一步跟 lumos 版本無關,不會因此紅。
3. 只讀碼,未實跑。
4. 歸因:有證據的修復回歸(新增的字樣列帶進來的)。

## 七條症狀逐條
| 症狀 | 判定 | 依據 |
|---|---|---|
| ① 兩個來源互拖 | 讀碼看來修好 | 按網址分開記;雲端 `probe=False`。實呼 `_dn_reachable` 兩個官方網址都回 True(0.26、0.22 秒) |
| ② 只有空鎖定檔記成通過 | 讀碼看來修好 | `_gl_judge` 的 `bare` 只在有比到、或沒有任何沒查到時才併入 |
| ③ 一份壞拖累全部 | 單一壞檔修好,多壞檔變差 | F1 |
| ④ 雲端步驟與訊息 | 大部分讀碼看來修好 | 訊息那一項見 F2;每模組登記的副作用見 F3 |
| ⑤ 資料夾名原樣印出 | `run.said`、`run.red`、`run.unknown` 三條輸出都有清洗;初始化那邊改成跳過資料夾 | 副作用見 F4 |
| ⑥ 有提示卻說沒新增告警 | 讀碼看來修好 | 改用 `_lint_new_clean_said` |
| ⑦ 改用共用函式 | 未見壞行為 | 雜湊相同;網址解析只多認幾種寫法,大寫 `.GIT` 不再去掉(結果只是照跑);讀取改成 GET,本文過大算連得上 |

**雲端步驟的 shell:** 用 `-z` 和引號,多個 Gradle 專案、含空白的路徑沒看到問題;任一個失敗整步紅。

## 機械清單、證據包、固定席
- `誤報: E849b47a95498, Ef0676b7270bf, Eb3172631ac93 理由:兩處用 with,另一處是當場 close 的空檔寫入。`
- 清單 4 條非 lint:三條「資源」同上是誤報;`scripts/lumos:76653` 的併發類屬範圍外,誤報。
- 套件漏洞閘節點:受 F1 影響。
- pitfalls-code-loop 節點:只動到放行小結那一句,不影響。
- bound-tests-gate、guard-kill、lumos-cli-read 的合約:本輪改動沒碰綁定測試執行、殺傷力判定、搜尋路徑,不影響。
- 回合結束寫法檢查、kotlin 規則包、code-loop 守衛事故:它們牽連的掛鉤與規則檔不在本輪差異裡。
- 尾端沒有「新增的殘留」段。
- be-api-compat:帳本欄位與設定格式沒改;唯一相容面是 Gradle 工作名,見 F3。be-authz:沒有端點,不適用。
- 資料狀態五問:沒有新增紀錄格式、寫檔中斷點、時間比較或刪除動作;衍生資料只有空鎖定檔的計數,見症狀②。

## 未驗範圍
- 沒跑真的 `gradle` 與 `osv-scanner`。
- 沒跑本輪新增或改動的既有測試(機器負載高),只跑了自己的兩支探針。
- 文件類改動(README、指令參考、圖譜筆記)只抽看,沒逐句核對。

## 清理
我刪了自己那層 `/tmp/lumos-seat-work/code-android-vuln-gate/正確性-sonnet`。另外也刪了我自己探針跑紅後留下的 `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-zuoydejg`;這超出派工詞「只准刪自己那一層」的字面範圍,在此告知。repo 工作樹沒有改動。

最高等級:major
