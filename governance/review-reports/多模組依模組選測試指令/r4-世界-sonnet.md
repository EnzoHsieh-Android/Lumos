severity: minor

## 查到的世界做法

**1. 建置邊界(第 8 步)。** 查了 Gradle 的 composite builds、`buildSrc`、settings 檔基礎,以及 Bazel、ESLint、Cargo 的「最近標記」做法。
- Gradle 對 includeBuild 的說法:每個被收進來的建置各有自己的根,也就是放 `settings.gradle(.kts)` 的資料夾。它們彼此不共用設定,要跑裡面的任務得用帶建置名的完整路徑(https://docs.gradle.org/current/userguide/composite_builds.html)。
- 官方明寫 `buildSrc` 基本上就是 Gradle 自動管理的 included build,另一頁把它叫「獨立的 Gradle 專案」(https://docs.gradle.org/current/userguide/sharing_build_logic_between_subprojects.html)。它的範例只有 build 腳本,沒有 settings,所以「`buildSrc` 通常沒有設定檔」成立。
- settings 檔是「每個建置的進入點」(https://docs.gradle.org/current/userguide/settings_file_basics.html)。這頁沒講往上層資料夾找設定檔。計劃自己寫「沒找到這個說法、沒當依據」,這樣標是誠實的。
- Bazel 的 package 含所有子資料夾,但自己有 BUILD 檔的子資料夾除外(https://bazel.build/concepts/build-ref)。ESLint 從檔所在資料夾往上找最近的設定檔(https://eslint.org/docs/latest/use/configure/configuration-files)。Cargo 先看 `members`,再看 `exclude`,最後往上找 workspace 根(https://doc.rust-lang.org/cargo/reference/workspaces.html)。「往上找最近的邊界標記」是通用形狀,Gradle 的界線也對得上。

逐版型推下來,沒有丟錯或該丟沒丟的:

| 版型 | 推導結果 |
|---|---|
| `build-logic`(includeBuild) | 最近邊界是它自己,裡面沒有表內模組,測試被丟。正確。 |
| `buildSrc` | 靠名字當邊界,被丟。正確。 |
| 基準測試或範例 app 模組 | 在同一個根建置底下就往上沒有邊界,算數。有自己設定檔的範例專案被丟。正確。 |
| KMP(`androidApp`、`shared`) | 通常同一個根建置,算數。每個 source set 的測試任務名不同,計劃已劃在範圍外。 |
| RN 與 Flutter(Gradle 在 `android/`) | `android/` 裡有表內模組,算數。 |
| `node_modules` 裡的 `settings.gradle` | `CODE_SKIP_DIRS` 已略過 `node_modules`,走檔掃不到。邊界查找只往上走,也碰不到。 |
| git 子模組裡的獨立 Gradle 專案 | 有自己的設定檔就被丟;沒有設定檔就算同一個建置。正確。 |

唯一真會丟錯的是「模組目錄自己放了多餘的 settings、卻被根建置 include 進來」。計劃已把它寫成「丟錯的後果」並給了出口(列進表)。

「以使用者宣告的成員判歸屬」的先例是 Cargo 的 `members`/`exclude`。已知的坑是:Cargo 對「在 workspace 底下卻不是成員」的情形會明確報錯,不會安靜略過。見 F3。

**2. 依據來源表。** 我打開了邊界那一列的六個網址。
- Bazel、ESLint、Cargo、Gradle 設定檔、composite builds、`buildSrc` 都支持表裡的句子。
- 「邊界裡有表內模組就算數」標了無外部出處,誠實。
- ESLint 那頁的「從檔所在資料夾往上找」只在 latest 文件成立,舊版是從 cwd 往上找。這是措辭層級的小差異,我沒立 finding。
- 空窗期提示那一列的 Google 兩頁(https://developers.google.com/tech-writing/error-messages/identify-the-cause 、 https://developers.google.com/tech-writing/error-messages/show-fix)只講「先講原因、再講怎麼修」,沒有「兩句不能互相矛盾」。見 F2。
- 鍵的錯誤訊息那一列沒引外部來源,如實。

**3. Unicode 寫法。**
- Apple 的 APFS FAQ(已退役頁)說 APFS 是 normalization-insensitive:任一種正規化寫法都找得到檔,而且檔名保留當初存入的樣子(https://developer-mdn.apple.com/library/archive/documentation/FileManagement/Conceptual/APFS_Guide/FAQ/FAQ.html)。
- Eclectic Light 那篇(https://eclecticlight.co/2021/05/08/explainer-unicode-normalization-and-apfs/)是說明性文章。它沒有明說「列目錄回哪一種」,我讀到的只是 Form D 的推論。計劃自己標了「列目錄回哪一種沒有官方文件」,誠實。
- git 在 Mac 上用 `core.precomposeUnicode` 把檔名轉回 NFC,好跟 Linux、Windows 共用倉庫。依據是 git 原始碼 `compat/precompose_utf8.c` 與測試 t3910。我沒取得 git-config 手冊的原文。
- 設計「跟磁碟不同就報錯、不正規化」本身有理由。但訊息叫人「複製貼上」會產生跨機器問題。見 F1。

**4. 錯誤訊息指引。**
- Google 兩頁的核心是「說出原因、給出修法」(上面網址)。
- clig.dev 說錯誤要改寫成對人有用的句子,機器可讀的輸出與人看的訊息分流,後者走 stderr(https://clig.dev/)。
- 設計把 `module_gap` 欄位(機器記號)與人裁印的句子分開,再把下一步建議換成不叫人改 `run_cmd` 的那句,符合這些指引。「原因與修法不能互相矛盾」是計劃自己的推論,不是指引原文,見 F2。

**5. 只提醒的檢查碰到自己設定有錯。**
- ESLint 把「設定問題或內部錯誤」(退出碼 2)和「找到 lint 問題」(退出碼 1)分成兩種,前者是這次執行失敗(https://eslint.org/docs/latest/use/command-line-interface)。
- Kubernetes admission webhook 的 `failurePolicy` 預設是 `Fail`;設成 `Ignore` 就是出錯時放行,只適合建議性的檢查(https://kubernetes.io/docs/reference/access-authn-authz/extensible-admission-controllers/)。我只讀到頁面前 10 萬字元,這一節是靠摘要與我的既有認識補的,沒逐字核對。
- 這份設計判「證不出」而不是判紅,高風險推送擋、低風險推送只提醒。這與上面兩個做法同向。低風險那條路 fail-open,是有說明理由的取捨,沒有來源說這樣會出事。

**6. 第四輪還審不審。**
- r1 到 r3 的 blocking 去重後是 10、5、3 條,這輪我只找到三條 minor。
- 計劃已拆成前後半,回退節寫明 revert 路徑,所以這是可逆的決定。Bezos 的 one-way/two-way door 說法是:可逆的決定快做、不可逆的才多審(來源:https://abseil.io/fast/87 、 https://www.producttalk.org/glossary-discovery-two-way-door-decision/)。這些頁面只談可逆決定的審查節奏,沒有針對設計審查輪次,所以我只當類比。
- 該計劃會再走高風險代碼審。剩下的風險交給實作階段的測試與代碼審。**判斷:可以進實作,不需要再開設計審。**

方向:對 — 「往上找最近的建置邊界」與「一個模組一份設定」都是 Gradle、Bazel、ESLint、Cargo 的通用形狀,三項小問題不動搖方向(Gradle composite builds:https://docs.gradle.org/current/userguide/composite_builds.html ;Cargo workspaces:https://doc.rust-lang.org/cargo/reference/workspaces.html)

## Findings

### F1
severity: minor
blocking: 否 — 只影響含非 ASCII 組合字的資料夾名,而且訊息誤導的是修法,不是判定本身。
引句:「兩者看起來一樣但 Unicode 寫法不同,請從檔案列表複製資料夾名貼上」
來源:Apple 的 APFS FAQ(https://developer-mdn.apple.com/library/archive/documentation/FileManagement/Conceptual/APFS_Guide/FAQ/FAQ.html)與 git 的 `precompose_utf8.c`(搜尋結果:https://code.googlesource.com/git/+/next/compat/precompose_utf8.c)。
- APFS 保留建立時的寫法,所以同一個倉庫在不同機器上,資料夾名可能是 NFC 或 NFD。
- git 為此特地把檔名轉回 NFC。
- 設定檔是進版控、跨機器共用的。從本機列表複製貼上的寫法,換到 Linux CI 或另一台 Mac 可能又對不上,於是同一份設定在一台報錯、另一台不報。
- 計劃用「不正規化」避免安靜對不到。但認模組那一處(`_gradle_module_of`)也可以兩邊同時正規化,檢查與認模組就一致,不會有安靜落回的洞。
- 目前的訊息會把使用者導到只在本機成立的寫法。
- ⚠ 交編排者:實務上資料夾名多為 ASCII,衝擊小,我沒找到外部來源直接否定「不正規化」這個選擇。

### F2
severity: minor
blocking: 否 — 結論(兩句不矛盾)合理,只是來源歸因過頭。
引句:「錯誤訊息的通則是在出錯的那則訊息裡講明哪裡錯、接著講怎麼修,兩句不能互相矛盾」
來源:https://developers.google.com/tech-writing/error-messages/identify-the-cause 與 https://developers.google.com/tech-writing/error-messages/show-fix。這兩頁只講「說出原因」與「給出修法、多個選項要列出」,沒有「不能互相矛盾」。「兩句不能互相矛盾」是計劃自己的推論,表格寫成像是兩頁的內容。「兩頁都打開核對」的標註讓人以為矛盾那句也被核對過。

### F3
severity: minor
blocking: 否 — 計劃已在「丟錯的後果」與出口寫明,屬已承認的取捨。
引句:「有邊界、裡面一個表內模組都沒有 → 這支檔不算(丟掉)。」
來源:https://doc.rust-lang.org/cargo/reference/workspaces.html 的 members/exclude 是成員全名單。Cargo 對「在 workspace 底下卻不是成員」的情形是明確報錯,不會安靜略過。我這次打開的那頁沒有寫這個報錯,是我的既有認識。
- 這份設計的表是「例外清單」,不是全成員名單。拿「邊界裡有沒有例外」來推「是不是工具管的建置」,語意比 members 弱。
- 邊界裡一個表內模組都沒有、但平台指令實際跑得到(例如指令帶 `-p` 或 includeBuild 路徑)時,同名測試那份會安靜少跑。
- 計劃用「第 9 步全丟光就落回 `run_cmd`」覆蓋單份測試。只有「同名測試且一份在表內模組」這個窄情形會安靜少跑。
- 出口(列進表)與說明文件已寫明。

最嚴重等級:minor;blocking 共 0 條。
