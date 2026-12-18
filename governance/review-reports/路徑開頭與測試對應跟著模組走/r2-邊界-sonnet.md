severity: minor

整體判斷:沒有會讓照字面實作就做出壞系統的 blocker 或 major。下面 8 條都是規則沒講全或數字寫錯,每條附具體輸入。已用 python3.14 載入 `scripts/lumos` 實測現況。我另把 `_SRCD_CARRIERS` 加上 `_nodehome_mark_note_content` 後,在臨時副本裡跑了 `t_srcset_decl_wiring`,13 項全過,所以 S6 可行。臨時目錄已用字面指令刪除。

**b1**
severity: minor
blocking: 否。兩種讀法只差一兩個資料夾名,不會做出壞系統,但斷言寫不死。
spec 段落:〈共用的開頭與正規式〉第一點。
問題:「固定六種不占這 200 個」沒說專案根實際有 `app`、`lib`、`src` 這類固定名稱的資料夾時,它們算不算進「符合條件的實際資料夾」那一組再取前 200。
具體輸入:專案根有 `app`、`lib`、`src` 加 `m000`…`m199`(共 203 個真資料夾)。
- 讀法 A,固定名稱算進那一組:排序後前 200 是 `app`、`lib`、`m000`…`m197`,`m198`、`m199` 被丟掉。
- 讀法 B,先排除固定名稱再取 200:`m000`…`m199` 全留。
- 預期值表 S1 第三列只測了「沒有固定六種名字」的情況,斷言分不出這兩種讀法。
引句:「符合條件的實際資料夾超過 200 個時照排序取前 200 個,固定六種不占這 200 個(所以最多 206 個)。」
file: `scripts/lumos:6614`:`CODE_SKIP_DIRS` 不含固定六種,所以固定六種名字的實際資料夾確實會落進符合條件的那一組。

**b2**
severity: minor
blocking: 否。數字寫錯,但最後一道總字數上限(12000)仍擋得住。
spec 段落:〈略過的要講〉第三點。
問題:「兩行合計最多約 5 千字,留得下節點內容」不成立。名字出口先截 120 字再跳脫,跳脫會把字數放大。
實測:
- 118 個 ESC 字元的名字,出口印出 712 字。
- 118 個 U+1F600 的名字,印出 122 字。
- 20 個 712 字的名字乘兩行約 28k 字,超過 `_LENS_SPEC_TEXT_MAX`(12000)。
後果:最後一道整段截斷會把排在說明行後面的節點內容整段吃掉。
引句:「兩行合計最多約 5 千字,留得下節點內容。」
file: `scripts/lumos:87998`:`_lens_spec_names_line(names, limit)` 的 `limit` 是跳脫前的字數。
file: `scripts/lumos:88307`:`_LENS_SPEC_TEXT_MAX = 12000`。
建議:改寫成「跳脫後最壞約 6 倍」,或把兩行各加一個總字數上限。S3 的 ESC 哨兵列只驗「沒有原樣 ESC」,不驗長度。

**b3**
severity: minor
blocking: 否。程式行為沒錯,是文件與測試覆蓋的缺口。
spec 段落:〈名詞〉遞迴找模式、〈效能〉、預期值表 S5。
問題:只寫「行為類先找 `androidTest`」。實際上狀態類(`state`)在 kotlin-junit 與 java-junit 的設定也是 `["androidTest","test"]`,新規則同樣讓它兩個名字都找、也可能被擋。S5 沒有任何狀態類的列。
具體輸入:`app/src/androidTest` 加 `core/src/test`,狀態類合約,`about_code` 是 `core/src/main/java/M.kt`。
引句:「變成兩個名字都找,多一次整個專案的遞迴找」
file: `scripts/lumos:6795-6799`:kotlin-junit 的 `behavioral` 與 `state` 兩項相同。
file: `scripts/lumos:6809-6813`:java-junit 同樣。

**b4**
severity: minor
blocking: 否。看實作者怎麼寫才會出事,但 spec 沒講清楚。
spec 段落:〈測試骨架找目錄〉第一點。
問題:「兩邊都先解成實體路徑、換成相對平台根的路徑再比」只對 `near` 寫了「不在平台根底下的不用」,候選那邊沒有同樣的規則。另外 `resolve()` 不正規化 Unicode,沒講模組名比的是字串還是檔案系統查得到。
具體輸入:
- 候選 `app/src/test` 本身是指到平台根外的符號連結。實體路徑在根外,直接 `relative_to` 會丟 `ValueError`,`guard scaffold` 會崩潰而不是擋下。
- `about_code` 寫 NFC 的 `café/src/main/java/A.kt`,磁碟資料夾是 NFD(macOS 上 git 檢出常見)。若用字串比對模組,結果是「那個模組一個候選都沒有」,原因訊息不對。
引句:「兩邊都先解成實體路徑、換成相對平台根的路徑再比」
file: `scripts/lumos:30910-30916`:現有的 `rglob` 與 `d.parts` 判斷是對未解析的路徑做的。

**b5**
severity: minor
blocking: 否。需要套件名剛好叫 `src` 才會碰到。
spec 段落:〈測試骨架找目錄〉步驟 1。
問題:「上一層正好叫 `src`」只排除了套件名叫 `test` 的情況,沒排除套件資料夾名叫 `src`。
具體輸入:`a/src/test` 加 `a/src/main/java/src/test`。後者的上一層正好叫 `src`,也進候選,而且從它自己的路徑切出的「模組」是 `a/src/main/java`。
- 只有它一個候選時,步驟 2 直接回它,沒檢查。
- 它與真正的 `a/src/test` 並存時,靠 `near` 才挑得對。
S5 預期值表沒有這一列。
引句:「只留上一層正好叫 `src` 的資料夾(套件名剛好叫 `test` 的資料夾不算)」
file: `scripts/lumos:94890`:實測 `_srcset_hit("a/src/main/java/src/test/X.kt")` 停在 main(位置 2),切法本身沒問題。

**b6**
severity: minor
blocking: 否。認不得那一行的過濾條件有邊上的輸入沒講到,最壞是多印一行。
spec 段落:〈略過的要講〉第二點(`unknown_prefix_files` 的條件)。
問題:實測 `_arch_target_spec_bt_paths` 的輸出。
- `.x/a.kt`、`$x/a.kt`、`a/../b.kt`、`node_modules/x.js`、`A://b/c.kt` 都先被收進來,再由 spec 的條件正確濾掉。
- `a/..b/c.kt` 留下,合理。
- 條件寫「不是 `~`」。`~x/a.kt`(`~user` 家目錄寫法)不是 `~`,會被當認不得列出,而預期值表只測了 `~/a/b.kt`。
- 套件路徑 `com/x/Foo.kt`、網址 `github.com/x/y.git`、數字 `1/2.0`、Windows 路徑 `C:/x/y.kt` 都符合「有斜線、結尾點加英數字」,全會列為「寫法像檔案路徑、但開頭不認得」。S4 自己就用 `com/x/` 套件路徑,這些字面常在筆記裡出現,預期值表沒有決定列不列。
- 同一段文字 `legacy-app/x.kt` 會同時被裸路徑正規式抽成候選 `app/x.kt`,又被列進認不得那一行。同一支檔一邊說算了、一邊說沒算,spec 沒講這樣印。
引句:「第一段不是 `.`、`..`、`~`,不以 `.` 或 `$` 開頭」
file: `scripts/lumos:88676`:`_arch_target_spec_bt_paths` 只看結尾「點加英數字」與中間有斜線,沒有其他過濾。

**b4b**
severity: minor
blocking: 否。同一種情境(測試檔對應列管檔)兩條規則的覆蓋缺口,不會讓使用者錯。
spec 段落:〈補測試檔〉第一、二點。
問題:列管的檔本身是測試原始碼集裡的檔時,規則也會成立,`_srcset_hit` 的「任何種類」把測試集算進去了。
具體輸入:列管 `app/src/test/java/com/x/FooTest.kt`,改到沒列管的 `app/src/androidTest/java/com/x/FooTest.kt`(`_nodehome_is_test` 判測試)。按字面第三條會補,但預期值表 S4 沒有這一列,意圖也沒寫(要不要補另一個測試集的同名測試)。
引句:「切得出原始碼集(任何種類)、而且原始碼集名後面至少還有兩段」
file: `scripts/lumos:71814`:`_note_reread_given` 現有候選條件。

**b7**
severity: minor
blocking: 否。測試寫不出來,但補一行 fixture 就行。
spec 段落:〈預期值表〉開頭的 fixture 描述。
問題:S1 第七、八列(`c++`、`a.b`、`app2`、`core-ui`)需要的資料夾不在 S1 到 S3 的共用 fixture 裡。其中 `app` 與 `app2` 要同時存在,而 fixture 已有 `app`,所以得另建根或補資料夾。
引句:「S1 到 S3 的假專案根底下有資料夾 `app`、`core`、`feature`、`notes`、`build`、`.github`、`my dir`,與一支檔 `README.md`。」

**b8**
severity: minor
blocking: 否。只在沒有 `.git` 的專案上出現,而 spec 已對測試場景提了這件事。
spec 段落:〈測試骨架找目錄〉第一點與預期值表開頭。
問題:`_vault_repo_root` 找不到 `.git` 時退回 `vault.parent`,也就是 `docs/`,不是專案根。`about_code` 的路徑接在 `docs/` 後面,全部落在平台根外,「不在平台根底下的 `near` 項不用」會讓每項都被丟掉。結果是多模組專案一律被擋,而且原因訊息講成「筆記列管的檔切不出模組」,講錯。
spec 只在測試 fixture 加了 `git init`,沒決定真實使用時這個情況怎麼印。
引句:「把合約所在筆記的 `about_code` 逐項接在 repo 根(`_vault_repo_root(env)`」
file: `scripts/lumos:30990`:`cmd_guard_scaffold` 現有的 `repo_root = _repo_root_from_env(env)` 與新規則用的是兩支不同的找根函式。

**其他段落**

已讀,無 finding:
- 〈名詞〉、〈為什麼〉、〈需求原話〉、〈現況〉。
- 〈上一批留下的兩件〉:對照實測,S6 條款成立。
- 〈不變的幾處〉、〈不做〉、〈回退〉。

〈同一支測試檔同時對得上兩支列管的檔〉:`orphans` 是對 `ch` 迴圈 append 一次,不會重複,無 finding。

〈三種擋的原因訊息同時成立〉:零個模組、分散、沒有測試資料夾這三種互斥,沒有兩種同時成立而 spec 沒講印哪一句的輸入,無 finding。

〈near 項是資料夾或萬用樣式〉:`core/src/main/**` 切得出模組 `core`,與 spec「停在 `src` 之前的項不算」一致;`near` 重複項經取集合處理,無 finding。

固定席節點:
- 派工鏡頭、lumos-cli-read、筆記內容審、test-profile-multiplatform、gradle模組認法都不影響。這份只新增參數與兩行說明,現有合約與 INVARIANT 不被破壞,版型語料那八格(`noted[1:5]` 乘兩個判斷)正好是已知答錯清單。
- `lumos-cli-read` 的「search 預設排除 superseded」INVARIANT 與路徑開頭無關,不影響。

實務隱患鏡頭:
- 併發:只讀檔案系統與 git,無競態,無。
- 效能:兩行名字的字數見 b2;超過上限後的掃描停在 200 個存在的檔,每個候選一次 `is_file`,受共用時間預算管,可接受。
- 資源:不開長駐程序、不留暫存檔,無。
- 回滾:整個提交 revert、不改帳格式,無。

最嚴重 severity 是 minor,blocking 共 0 條。
