severity: minor

## 查到的世界做法

**1. 另一個建置的判準(settings 檔)**
- 查的詞:Gradle settings file entry point、composite builds invoke tasks、buildSrc standalone、subproject own settings file deprecation。
- 〈settings_file_basics〉只說 settings 檔是建置的進入點、定義專案結構。它沒有講「子專案資料夾自己放一支 settings 檔」會怎樣,範例裡子專案只放建置檔。
- 〈composite_builds〉有三點:
  - included build 是以含 `settings.gradle(.kts)` 的資料夾來辨認的。
  - included build 不是子專案。
  - 從根目錄叫它的任務要寫完整路徑,例如 `:included-build:subproject:task`。
- 所以設計說「平台根的任務跑不到」,只對固定的 `run_cmd` 成立。對 includeBuild 進來的建置,換成帶建置名的指令就跑得到。〈共用查法〉的出口(列進表,表內一律算數)能接住這一點。
- 〈sharing_build_logic〉說 `buildSrc` 是獨立的建置,範例只有 `build.gradle.kts`。`build-logic` 是 included build,有自己的 `settings.gradle.kts`。
- 搜不到「子專案自己放 settings 檔」的警告或棄用說明。8.x 升級頁前 10 萬字也沒有。
- 我也沒查到文件說 Gradle 會往上找 settings 檔,這點跟設計自己的說法一致。
- 來源:
  - https://docs.gradle.org/current/userguide/settings_file_basics.html
  - https://docs.gradle.org/current/userguide/composite_builds.html
  - https://docs.gradle.org/current/userguide/sharing_build_logic_between_subprojects.html
  - https://discuss.gradle.org/t/running-buildsrc-tasks-from-root-project/22069

**2. 依據來源表逐列核對**
- Javadoc 那列:`failOnNoMatchingTests` 預設 true、沒命中就失敗,頁面確實這樣寫。設成 false 的行為頁面沒寫,設計已自己註明是推的,誠實。
- 〈composite_builds〉與〈settings_file_basics〉那列:支持「設定檔是進入點、included build 要加建置名前綴」。但「子模組放設定檔就是另一個建置」這個核心句,兩頁都沒有直接講,是推論。設計文內已寫「往上找設定檔」那句沒有用。
- 錯誤訊息兩頁:
  - 〈identify-the-cause〉要求說清楚出了什麼錯。
  - 〈show-fix〉要求講怎麼修。
  - 都支持「在出錯那則訊息裡講哪裡錯再講怎麼修」。
- PIT 那列:`targetTests` 是逗號分隔、套件風格的萬用字元樣式,頁面對多模組與同名測試完全沒講。它只能支持「PIT 用帶套件的樣式」,撐不起「同名拒跑是對的」。設計自己標了「設計時自裁」,措辭尚可。
- PIT Gradle 外掛頁:支持「每個模組各自套外掛、跨模組要明寫」。cargo-mutants 頁:預設只跑被改套件的測試,支持。
- 建置快取那列:官方頁列 Test 為可快取任務,快取命中就不執行,支持表裡寫的。
- 三個類比網址:
  - GitHub 提交狀態有 error、failure、pending、success 四個值,頁面沒解釋兩者差別。
  - CODEOWNERS 頁明寫「語法無效的那一行會被略過」,設計對它的描述正確。
  - Kubernetes 那頁我只讀到前 10 萬字,failurePolicy 一節在被截掉的部分。「預設呼叫出錯就拒絕」是我憑知識確認的,頁面本身我沒看到。設計自己寫「類比只到一半」,誠實。
- 來源:
  - https://docs.github.com/en/rest/commits/statuses
  - https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners
  - https://kubernetes.io/docs/reference/access-authn-authz/extensible-admission-controllers/
  - https://developers.google.com/tech-writing/error-messages/show-fix
  - https://developers.google.com/tech-writing/error-messages/identify-the-cause
  - https://pitest.org/quickstart/commandline/
  - https://gradle-pitest-plugin.solidsoft.info/
  - https://mutants.rs/workspaces.html
  - https://docs.gradle.org/current/userguide/build_cache.html
  - https://docs.gradle.org/current/javadoc/org/gradle/api/tasks/testing/TestFilter.html

**3. 設定錯與「沒過」分成兩種狀態**
- 查的詞:JUnit XML error vs failure、GitHub commit status error/failure。
- 測試報告格式裡,`<failure>` 是斷言沒過,`<error>` 是例外或崩潰。工具鏈有混用過的紀錄,Jenkins 與 GitLab 的議題都提到混用造成困惑。
- GitHub 的提交狀態也把 error 與 failure 分成兩個值。
- 設計把設定錯歸入既有的「證不出」,並用固定標記區分,方向有先例。我沒找到有人說「設定錯併進證不出」本身會出事。
- 要留意的一點:設計的「證不出」在低風險推送只提醒、不擋。設定錯因此在低風險路徑上是 fail-open。這跟既有的證不出語意一致,但跟「有錯照擋」的說法有落差(見 F3)。
- 來源:
  - https://github.com/testmoapp/junitxml
  - https://gitlab.com/testing-farm/gluetool-modules/-/merge_requests/1016
  - https://issues.jenkins.io/browse/JENKINS-4951

**4. 鍵的大小寫與磁碟相同**
- 查的詞:TypeScript forceConsistentCasingInFileNames、APFS Unicode normalization。
- TypeScript 的做法是「以磁碟上的大小寫為準,不一致就報錯」,跟設計同一個形狀。方向對。
- 已知的坑是 Unicode 正規化:
  - APFS 存名字時不正規化,NFC 與 NFD 在查找時視為同一個名字。
  - 但 macOS 的目錄列舉可能回出跟你寫的不同的形式,字串逐字比對會誤判。
  - 這一條我沒找到 Apple 官方文件證實 `os.listdir` 回哪一種,所以標 ⚠。
- 設計只比「逐字相同」,沒講正規化。對只用 ASCII 與一般中文的路徑沒差。有帶音標的拉丁字母、日文濁音的資料夾名可能被誤報成大小寫不符。
- 來源:
  - https://www.typescriptlang.org/tsconfig/forceConsistentCasingInFileNames.html
  - https://eclecticlight.co/2021/05/08/explainer-unicode-normalization-and-apfs/
  - https://lore.kernel.org/git/xmqqvac9xh4d.fsf@gitster-ct.c.googlers.com/T/

**5. 前後半分批的空窗**
- 查的詞:parallel change(expand-migrate-contract)、feature toggle 與半完成功能。
- Fowler 的 Parallel Change 說每一階段都該能單獨釋出,新舊兩條路並存時要有明確的收尾(contract)。實務文章警告收尾常被跳過,舊路永遠留著。
- 設計有 REVISIT 兩條(`by:2027-01-31`、`by:2027-06-30`)與〈回退〉最後一條當收尾條件,對應這個建議。
- 我沒找到來源說「只加一句失敗訊息提示」這種空窗處理會出事。這份設計的處理在業界屬普通做法。
- 來源:
  - https://www.martinfowler.com/bliki/ParallelChange.html
  - https://openpracticelibrary.com/practice/expand-and-contract-pattern

**6. 〈不做〉與〈回退〉**
- 〈不做〉跟〈回退〉各項我沒找到世界經驗說「這樣會出事」。
- 不開建置快取:官方頁說命中即不執行,但輸入變了(壞法改原始碼)就會執行,設計的論述成立。
- 不設組數上限、依序跑:沒有反證。

方向:對 — 一個模組一份指令、帶模組路徑指名任務,是 Gradle 官方與 PIT、cargo-mutants 的共通形狀;設定檔邊界與 TypeScript 式的磁碟大小寫檢查也有先例。來源:https://docs.gradle.org/current/userguide/composite_builds.html 、https://mutants.rs/workspaces.html 。

## findings

### F1
severity: minor
blocking: 否 — 只多出「同名測試時多跑一條必紅的 `run_cmd`」,不產生假綠,出口(刪副本或列進表)已存在。
引句:「設定檔是一個建置的進入點,這種資料夾是獨立的建置(例如整份專案的副本、收進來的範例專案),平台根的任務跑不到它裡面的測試」
來源:https://docs.gradle.org/current/userguide/sharing_build_logic_between_subprojects.html
- `buildSrc` 是 Gradle 自己認定的獨立建置,官方範例只放 `build.gradle.kts`、沒有 settings 檔。
- 第 8 步只看 settings 檔,所以 `buildSrc` 不會被丟。它會被當成一個「不在表裡的模組」。
- 它裡面的測試跟表內模組同名時,會多跑一次平台的 `run_cmd` 而判紅。
- 〈共用查法〉「丟錯的後果」只列「丟錯」,沒講這個「該丟沒丟」的情形。
- 〈範圍〉第 8 步與〈實務隱患〉也都沒有提到 `buildSrc`。
- Android 專案裡 `buildSrc` 很常見。

### F2
severity: minor
blocking: 否 — 只是措辭過強,結論(固定的 `run_cmd` 跑不到)成立,出口也寫了。
引句:「這種資料夾是獨立的建置(例如整份專案的副本、收進來的範例專案),平台根的任務跑不到它裡面的測試」
來源:https://docs.gradle.org/current/userguide/composite_builds.html
- 官方說 included build 的任務可以從根目錄用完整路徑叫。
- 所以「跑不到」只對沒帶建置名前綴的固定 `run_cmd` 成立。
- 〈依據來源〉那列已經寫了「要加那個建置的名字」,但〈名詞〉那句沒有保留這個條件。
- 對 `build-logic` 這類 included build,把它列進表、指令寫成帶前綴的形式就能跑。〈共用查法〉的出口句應補這一點,使用者才知道可以這樣用。

### F3
severity: minor
blocking: 否 — 設計已把「證不出」在低風險推送只提醒寫成既有規則,屬於既有語意,不是新洞。
引句:「合約測試閘對證不出跟紅一樣處理(高風險推送擋、低風險推送提醒)」
來源:https://docs.github.com/en/rest/commits/statuses 、https://issues.jenkins.io/browse/JENKINS-4951
- 設定錯在世界上是 error,不是 failure,兩者在 CI 狀態與測試報告格式裡是分開的。
- 設計用固定標記把設定錯跟一般證不出分開,方向對。
- 但低風險推送遇到設定錯只提醒、不擋,這在 K8s 的說法裡是 `failurePolicy: Ignore` 的語意(fail-open)。
- 〈實務隱患〉說「守衛的設定壞了要擋」,只對高風險推送成立。
- 設計沒講低風險路徑上表寫錯時,該平台的綁定測試整批不跑也不擋。這是一個有意識的取捨,但文字上寫成「刻意」,沒有講低風險推送不擋。
- 我無法從外部來源判斷這個取捨好壞,標 ⚠ 交編排者。

### F4
severity: minor
blocking: 否 — 只影響帶組合字元(音標、日文濁音)的資料夾名,而且是「誤報成大小寫不符」,會擋下設定、不是假綠。
引句:「鍵的每一段要跟磁碟上那一層資料夾的實際名字逐字相同(列出上一層資料夾的內容來比)」
來源:https://eclecticlight.co/2021/05/08/explainer-unicode-normalization-and-apfs/
- APFS 對名字做 NFD 雜湊比對,查找時 NFC 與 NFD 視為同名。
- 但存下與列出的名字保留原樣,不同工具建出來的資料夾名可能是不同的正規化形式。
- 設計逐字比對,遇到這種資料夾名會報「磁碟上的寫法」跟使用者寫的不同。訊息裡兩個字串看起來一樣,使用者難以排除。
- 我沒找到 Apple 官方文件證實 `os.listdir` 回哪一種形式,⚠ 這一點是推論。
- 建議的處理方向是比對前兩邊都轉成同一種正規化形式,同時保留大小寫比對。

### F5
severity: minor
blocking: 否 — 這是設計自己沒列的情境,後果是同名測試被安靜丟掉,但只在同名且平台根在 Gradle 根之上時發生。
引句:「丟錯的後果:一個不在表裡、自己有設定檔、卻真的屬於這個建置的模組,裡面有跟表內模組同名的測試時,它那一份不會被跑。這要三個條件同時成立」
來源:https://docs.gradle.org/current/userguide/settings_file_basics.html
- 官方說 settings 檔「通常放在專案根目錄」,並沒有說平台根一定等於 Gradle 根。
- 常見的 monorepo 形狀(平台根在 `.`、Gradle 專案在 `android/` 之類的子資料夾)會讓整個建置都落在「往上到平台根之間有設定檔」的範圍。
- 此時所有不在表裡的模組,其同名測試都會被丟。
- 這正是〈為什麼〉第 4 條要解決的「同名測試安靜沒跑」。
- 這個情形需要的是「平台根在 Gradle 根之上」,不是「三個條件」。
- 設計的「三個條件」說法低估了這個情形的涵蓋面。
- 〈名詞〉「平台根」的定義和〈共用查法〉第 8 步沒有提示這個設定。
- 說明文件應補一句「平台根要設在 Gradle 的根(放 settings 檔的那一層)」。

最嚴重等級:minor,blocking 共 0 條。
