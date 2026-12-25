severity: major

### C# 類別只按「整支檔」核對,同檔有別的類別就誤判早就有
severity: major
blocking: 是 — 照字面實作會讓新測試放行,正是這份計劃要堵的洞。

引句:「去掉註解與字串之後有沒有用」

引句:「巢狀與部分類別照樣看同一支檔」

1. 輸入:舊版本的一支 `.cs` 檔裡有 `class OrderTests { [Fact] void Refund_ok() }` 和 `class PayTests { [Fact] void Other() }`。計劃之後才替 `PayTests` 加 `Refund_ok`,條款綁 `PayTests.Refund_ok` 並標 `[keeps]`。
2. 走到哪:方法名在舊清單上,且「有這個方法的檔」宣告了 `PayTests`,判「早就有」。外層類別包巢狀類別也一樣。
3. 壞在哪:`PayTests.Refund_ok` 是新行為,卻被放行,選擇點檢查還會跳過它。S3 與預期值表只驗了「兩個類別分在不同檔」那一種。
4. 建議:用大括號配對,確認那個方法落在那個類別的本體裡。部分類別就合併各檔的本體。測試要加「同檔兩類別」與「巢狀」兩個反例。

### C# 繼承來的測試一律判不出,風險低會被擋死
severity: major
blocking: 是 — 早就存在的測試被擋,講的出口也走不通。

引句:「方法在、類別對不上是「判不出」」

1. 輸入:舊版本有 `abstract class PayTestsBase { [Fact] public void Refund_ok() }` 和 `class SqlPayTests : PayTestsBase {}`,條款綁 `SqlPayTests.Refund_ok`(測試工具實際回報的類別名)。
2. 走到哪:有這個方法的檔只宣告 `PayTestsBase`。兩個類別分檔時判「判不出」。
3. 壞在哪:風險低的計劃直接擋下。建議的出口「改綁對的類別」會叫人改綁抽象基底類別,而基底類別名不是測試工具回報的名字,跑的時候對不到,只剩改成靠人驗。
4. 建議:沿 `: 基底類別` 在舊版本裡往上找。做不到就在 spec 寫明這是天花板,並給能走通的出口。

### 設定檔壞掉不會丟例外,結果是「當時沒有」而不是「沒驗」
severity: major
blocking: 是 — spec 對程式現況的假設不成立。

引句:「平台設定讀不動時印「沒驗既有行為」,不靜默跳過」

1. 輸入:`.lumos/config.json` 是 `{"test_profile":"python",}`(多一個逗號)。profile 名打錯、完全沒設定檔也走同一條路。
2. 走到哪:`load_platforms` 接住例外,退回 `csharp-xunit`。實跑確認:只印兩行警告,不丟例外。file: `scripts/lumos:8551`
3. 壞在哪:實作者照現有寫法接 `ValueError` 和 `OSError`,永遠接不到。Python 專案的舊清單會是空的,每條 `[keeps]` 都判「當時沒有」。風險高的懸空原本只提醒,這次在規格閘與推送前都變成硬擋。
4. 建議:用 `_platform_decl_cfg` 或 `_platform_decl_unset` 先判「設定讀不動」和「沒宣告」,各自規定答什麼。S6 加這個案例。

### 測試檔本身是符號連結時,早就有的測試判成當時沒有
severity: major
blocking: 是 — 違反 S1,會誤擋。

引句:「取這個平台副檔名的一般檔」

引句:「名字不在舊清單,而現在宣告它的檔在子模組、內層 repo 或符號連結底下」

1. 輸入:`android/test_link.py` 是指向 `../shared/real_impl.py` 的符號連結,裡面有 `test_linked`。
2. 走到哪:現行 `_walk_test_files` 會讀檔案型的符號連結。實跑清單含 `test_linked`。舊版本的 `git ls-tree` 給這支的模式是 `120000`,不是一般檔,所以被丟掉。
3. 壞在哪:「符號連結底下」讀起來是指資料夾。但 `os.walk` 本來就不進符號連結資料夾,那一支條件永遠碰不到。真正會碰到的檔案型連結沒有規定,照字面就是「當時沒有」。LFS、git-crypt 這類靠過濾器還原的測試檔同形:舊版本讀到的是指標或密文。
4. 建議:`120000` 的項目解讀目標後取同版本的內容。解不了(指到 repo 外)或是過濾器管的檔,就判「判不出」。

### 平台根大小寫跟 git 裡不同時,風險高永遠只提醒
severity: minor
blocking: 否 — 只在設定寫錯大小寫時發生,而且不會誤判早就有。

引句:「舊版本裡沒有平台根這個資料夾」

1. 輸入:macOS 上 git 裡是 `android/`,設定寫 `"root":"Android"`。
2. 走到哪:現行走檔正常(實跑列得出測試)。`git ls-tree HEAD -- Android/` 回空、離開碼 0。
3. 壞在哪:判「舊版本沒有平台根」。風險高只印提醒,這項檢查等於一直沒開;風險低被擋,而原因講錯。
4. 建議:空結果時不分大小寫與 Unicode 寫法再比一次,講出 git 裡的實際寫法。比法可參考 `_module_cmds_disk_issue`。

### 路徑與寫檔的少見輸入沒定義
severity: minor
blocking: 否 — 屬實作時要補的精度,多數情況會偏向擋下。

引句:「舊版本有兩個檔只差大小寫、暫存資料夾放不下」

1. 沒規定 `git ls-tree -z`。中文、引號、換行檔名會被 git 加引號轉義,副檔名變成 `.py"` 而被靜靜丟掉,判成「當時沒有」。要寫明用 `-z`、以 bytes 處理。
2. 非 UTF-8 檔名(Linux 投稿者提交的)在 macOS 寫不進暫存資料夾。實跑得到 `Illegal byte sequence`。這種情況不在「判不出」清單裡。
3. 只要任一處有兩支只差大小寫的同副檔名檔(例 `Utils.js` 與 `utils.js`),整個版本就判不出,連清單上找得到的名字也是。建議每支檔各寫一層獨立資料夾,或只在名字找不到時才用這個理由。

### 缺物件時 git 離開碼是 0;部分複製會連網
severity: minor
blocking: 否 — 要倉庫缺物件或是部分複製才會碰到。

引句:「git 只看離開碼,不看錯誤輸出有沒有字」

引句:「只讀本機的 git,不連外部服務」

1. `git cat-file --batch` 遇到缺的物件,在標準輸出印 `<oid> missing`,離開碼 0(實跑)。spec 要寫明解析到 `missing` 算「判不出」,否則那支檔會靜靜消失,判成「當時沒有」。
2. `--filter=blob:none` 的部分複製,`rev-parse --is-shallow-repository` 回 `false`。`cat-file` 讀舊物件時會向遠端抓:離線實跑得到 rc 128 與 `could not fetch … from promisor remote`。在線時就是連外部服務。
3. 建議:設 `GIT_NO_LAZY_FETCH=1`,並把 `missing` 歸到「歷史沒抓全」。

### 取出的是全部原始碼,不只測試檔
severity: minor
blocking: 否 — 只影響速度與空間。

引句:「暫存資料夾會多佔一份測試檔的空間」

1. 取檔條件只看副檔名。C#、Swift、Kotlin 沒有檔名錨,等於整個平台的原始碼。Jest 會連提交進版控的幾十 MB 打包檔一起讀進記憶體、寫到磁碟,之後才由走檔規則丟掉。
2. 建議:取物件前先套 `file_name_match` 與 `CODE_SKIP_DIRS`,分批讀回,並修正那句隱患描述。

### 其他檢查結果
- **固定席節點 `Systems/規格閘`**:沒有合約行,不破壞合約。它的兩行 `KEY:` 寫「整字存在(git grep -w)」,上線後會過時,spec 的收尾已涵蓋。
- **節點 `Issues/標錯既有行為的測試沒有可靠的檢查`**:上面第一條表示 C# 類別那一型沒有完全解掉,不宜直接結案。
- **併發**:無,暫存資料夾各次獨立。
- **回退**:已讀,無 finding。
- **不做、依據來源**:已讀,無 finding。
- **刪舊函式**:`_test_exists_before`、`_test_name_in_rev` 只在 `_spec_gate_twoway_static` 一帶用到,宣稱成立。
- **實驗與清理**:第一、二條(C#)是照 spec 規則推演,新功能還沒有程式可跑。自己那層臨時目錄已刪。過程中一行指令寫錯,讓我自己開的 `bash` 卡住,已只按它的 pid 停掉。

最嚴重是 major(C# 類別核對誤放行與誤擋、壞設定判成當時沒有、符號連結測試檔誤判),blocking 共 4 條。
