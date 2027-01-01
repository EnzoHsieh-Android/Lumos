severity: blocker

## F1 一般 JVM 與 Spring Boot 模組的出貨套件會被當成「只在編譯或測試用」
severity: blocker
blocking: 是 — 照字面做會放過出貨套件的漏洞,那類專案的雲端還會一直紅
引句:「也就是組態名結尾是 RuntimeClasspath、而且名字不是測試用的(不以 test 開頭、也不含 Test)」

- **問題**:Java/Kotlin JVM 模組的正式執行組態就叫 `runtimeClasspath`(小寫開頭),結尾比對 `RuntimeClasspath` 不成立。
- **失敗情境**:Spring Boot 專案帶 log4j-core 2.14.1,鎖定檔寫的是 `=compileClasspath,runtimeClasspath`。
  - 閘判成不擋,只講「只在編譯或測試用」。
  - 〈做法〉2 要求底下要有「記著正式執行路徑」的鎖定檔。這份不算,所以接好鎖定後仍是沒查到,雲端永遠紅。
- **設計自相矛盾**:〈做法〉3 明說要鎖「一般 JVM 程式、Spring Boot」。預期值表也寫了 JVM 的測試組態叫 `testRuntimeClasspath`,卻漏了主組態的名字。S13 只用 Android 樣本 App,測不到。
- **佐證**:實跑 `'runtimeClasspath'.endswith('RuntimeClasspath')` 得 `False`,`releaseRuntimeClasspath` 得 `True`。
- **建議**:改成「等於 `runtimeClasspath` 或結尾是 `RuntimeClasspath`,且不是測試用」。預期值表加一列 JVM 模組,S13 加一個 JVM 樣本。

## F2 已初始化過的專案升級會靜默沒查,或突然整批擋測試檔
severity: major
blocking: 是 — 升級路徑會出現假通過與大量誤擋,計劃沒寫
引句:「已經開著漏洞閘、同一個 repo 又有 Gradle 專案的,更新後雲端會因為沒有鎖定檔變紅」

用全域的新版 lumos 對舊 Kotlin 專案跑 `init --new --stack kotlin`,會出三件事:

1. **專案內附的舊版工具不會更新。** 已有圖譜且沒帶 `--force` 時,只重注入說明檔。
   - file: `scripts/lumos:49566` 走 `_reinject_all` 就返回。
   - 推送掛鉤與雲端用的是這份舊版。
2. **漏洞閘假通過。** 設定被補成 block,舊版對純 Kotlin 專案印「沒有東西可查——沒有 .NET 專案檔」並記 passed。
   - file: `scripts/lumos`,`_dn_look` 的 `_dn_record(... "passed", "沒有東西可查" ...)`。
   - 舊工具提醒只認 `dotnet-checks` 這個字串(`scripts/new_project.py`,`_write_ci` 尾段),12-30 之後裝的版本不會被點名。
3. **測試檔全部規則開擋。** 舊版認得 `include_test_paths`,不認得 `test_path_rules`,正是量到 995 筆的那種吵法。

另外兩種情況:

- **已自己開 `include_test_paths` 的專案**:`_merged` 會遞迴補缺鍵(`scripts/new_project.py`,`_merged`),於是被補上只含一條規則的清單。原本測試檔全算,變成只算一條。這正是預期值表 S11 說要避免的「少擋」。
- **C#+Kotlin 舊專案只跑 `lumos update`**:雲端檔沒有裝 osv-scanner 那一步,補了鎖定檔仍然紅,也沒有任何地方會點名。〈實務隱患〉只提了缺鎖定檔。

**建議**:
- `--new` 寫這幾格前,先確認專案內附工具認得;不認得就不寫並要求 `--force`。
- `include_test_paths` 已存在時,不補 `test_path_rules`。
- 升級者缺裝工具那一步時,讓「沒查到」的訊息直接印該貼的段落。

## F3 新的無障礙規則直接放進會擋的那一級,違反規則包既有做法
severity: major
blocking: 是 — 與家筆記的明文流程衝突,範圍也漏了型錄與樣本
引句:「規則包會擋的那一級加一條:原始碼集名稱以 test 開頭的(`src/test`、`src/testDebug`)裡呼叫 `enableAccessibilityChecks`」

- **衝突**:kotlin規則包寫明新規則一律先放 `rules-review/` 或 `rules-unwired/`,對真專案量過誤報低於一成才升 `rules/`。
  - file: `docs/lumos-toolchain-knowledge/Systems/kotlin規則包.md:169`
  - `configs/ast-grep/kotlin-android/check.py` 頂部註解同樣寫明。
- **沒量過**:〈依據來源〉量的是既有四條測試規則,這條新規則沒量,計劃也沒說要翻掉這個做法。
- **漏列工作**:規則訊息要掛型錄編號,型錄列要有查證過的出處,還要 bad/good 樣本。〈範圍〉與〈做法〉4 都沒列。現有 UI-106 列講的是觸控目標大小,不是「放錯地方」。
- **會誤擋的形狀**:`src/testFixtures` 也以 test 開頭,但它可以給裝置上的測試共用。放在那裡的無障礙 helper 是在裝置上跑,會被擋。
- **建議**:寫明量測或翻案理由;型錄與樣本列進範圍;排除 `testFixtures`。

## F4 回退段不成立
severity: major
blocking: 是 — 照著回退會留下靜默通過與大量誤擋
引句:「還原程式提交即可。已經寫進專案的鎖定設定與鎖定檔留著照常能用。」

- **問題**:寫進專案的不只鎖定檔,還有 `vuln_scan.gate=block`、`lint_new.include_test_paths`、`test_path_rules`、雲端檔裡的裝工具與漏洞步驟。
- **失敗情境**:還原工具鏈並 `lumos update` 後:
  - 舊版讀 `include_test_paths`、忽略 `test_path_rules`,測試檔所有規則開始擋。
  - 純 Kotlin 專案的漏洞閘回到「沒有 .NET 專案檔,通過」,看起來像有在查。
- **建議**:回退段逐格列出要從專案拿掉什麼。

## F5 沒接上鎖定的模組,手放或殘留的鎖定檔會被當成查過
severity: minor
blocking: 否 — 要人手動移除接法或手放檔案才發生
引句:「不核對鎖定檔與建置是否一致:加了套件沒重寫,建置自己會紅」

- 這句只在那一行 `apply` 還在時成立。閘不看建置檔有沒有接。
- 有人解衝突時刪掉那行,或在 App 專案手放 `empty=releaseRuntimeClasspath`:建置照綠,鎖定檔停在舊版,閘回報查過。
- 建議:至少檢查最外層建置檔有沒有提到那支腳本,沒有就講一句。

## F6 「只提示」的 Lint 步驟仍可能讓整個工作逾時變紅
severity: minor
blocking: 否 — 只在慢的中大型專案發生
引句:「命中寫成雲端的提示,那一步永遠不讓整次變紅」

- 雲端工作整體上限 30 分鐘(file: `configs/new-project/ci/head.yml`,`timeout-minutes: 30`)。
- Lint 本機量到 213 到 645 秒,雲端冷快取更慢,前面還有建置與測試。撞到工作上限時整次被取消,`continue-on-error` 擋不住。
- 建議:這一步自己設步驟級逾時,放在最後,超時印「沒檢查到」。

## F7 照訊息做仍可能走不出來
severity: minor
blocking: 否 — 手冊可補救
引句:「訊息印三步:放那支設定檔、在最外層建置檔加哪一行、用哪個指令寫鎖定檔。」

- **寫鎖定檔的指令**:全文沒寫是哪一個。常見的 `./gradlew dependencies --write-locks` 只解最外層專案,`app` 不會產生鎖定檔(依我對 Gradle 行為的了解,未實跑)。請寫死指令,並列進 S13。
- **擋下訊息**:沿用的那句只說升級套件(file: `scripts/lumos`,`_DN_GATES["vuln-scan"]["out"]`)。使用者改了版本號再推,鎖定檔沒重寫,會看到一模一樣的擋下。Gradle 的訊息要加「重寫鎖定檔並提交」,S1 一起驗。

## F8 要同步的字句沒列進範圍
severity: minor
blocking: 否 — 只是說明過期
引句:「手冊與 [[Systems/linter精選目錄]]:怎麼接鎖定、改了套件要重寫鎖定檔、連去哪裡抓什麼。」

以下仍寫「只查 C#」,範圍 6 沒點名:
- file: `scripts/lumos:125481` 與 `scripts/lumos:127622` 的指令說明;`_DN_GATES` 的 `unit`「個專案」
- file: `scripts/hooks/pre-push:1032` 註解
- file: `docs/指令參考.md:225`
- file: `skills/lumos-project-notes/commands/06-代碼審與推送.md:21`
- README 兩語版、`CHANGELOG.md`
- [[Systems/套件漏洞閘]] 開頭欄位的 `responsibility`(「不負責 .NET 以外的語言」)

另外,總表的帳分開記時,`red` 也要分開。C# 那一列現在用 `checked` 或 `red` 判有沒有跑(`scripts/new_project.py`,C# 套件漏洞列的 `("checked", "red")`),只分 `checked` 時,Gradle 的紅會讓 C# 列顯示有在跑。

## 使用者路徑
- **①空資料夾先初始化**:實跑 `init --stack kotlin`,再加一支 `gradle/*.gradle` 做第一次提交,沒被擋。放範本後本機放行、雲端紅,符合計劃;卡點見 F7。
- **②先有 Android Studio 專案**:不帶 `--new` 會提示要加,走得出來;卡點見 F7。
- **③舊版升級**:見 F2。
- **④C#+Kotlin**:已有程式時兩邊都不開閘,是計劃明寫的取捨;其餘見 F2。
- **⑤第一次提交、推送、雲端**:JVM 專案見 F1,雲端逾時見 F6。

## 各節與相關節點
- **已讀,無 finding**:〈白話〉〈需求原話〉〈用自己的話重述〉〈為什麼〉、〈不做〉除 F5 外、〈審計修正紀錄〉(空)。
- **gradle模組認法**:只借「看設定檔」的認法,不改既有行為。
- **套件漏洞閘**:「查整份、查不到時本機放行雲端紅」保留。「C# 不另裝 osv-scanner」的取捨不受影響。負責範圍那句要改(F8)。
- **專案檢查總表**:不破壞「不印已生效」;帳的分欄見 F8。
- **kotlin規則包**:會破壞升級流程的既有做法(F3)。
- **pitfalls-code-loop**(標了風險):風險分級的測試檔排除沒改,只改新增告警閘的過濾。`head.yml` 改 JDK 與加步驟不動代碼審判定那一步;逾時見 F6。
- **linter精選目錄**:只加文件,不影響。

## 實務風險類
- **相容**:F2。
- **回滾**:F4。
- **效能**:F6。
- **安全**:F1、F5 是漏查;鎖定檔只讀不執行,沒問題。
- **外部呼叫失敗**:本機放行、雲端紅,沒問題。
- **併發**:沒看出問題。
- **金流、個資、不可逆**:不碰。

附註:試跑 `init` 時它也做了全域掛鉤同步,輸出顯示 settings.json 與 hooks.json 已是最新、無需修改。我的臨時目錄已刪。

最嚴重等級為 blocker;blocking 共 4 條(F1、F2、F3、F4)。
