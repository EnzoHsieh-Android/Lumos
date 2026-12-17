severity: major

我實測了現有函式(用 python3.14、`-B` 把 `scripts/lumos` 當模組載入,只呼叫純函式)。逐節讀完,沒有跳段。

### b1 讀取結果的「還沒讀」和「讀過是空的」沒有區分,最常見的情況會每條路徑重讀 git
severity: major
blocking: 是。照字面實作,每個沒寫宣告的專案都會在每次分類時重跑 3 次 git,而且逾時後每次重試。
- 位置:〈讀哪一版〉第一條、〈不變的幾處〉第三條、〈實務隱患〉第四條、預期值表 S2 第三列。
- 問題:
  - 規格說「`_SRCSET_DECL` 是空的時候直接走原本路徑」,測試的還原寫法也是「還原成空」。「尚未讀取」和「讀過,結果是沒有宣告」用的是同一個值。
  - 照字面實作,沒寫宣告、可信版本沒設定檔、讀失敗、逾時這幾種情況,讀完還是空的,下一條路徑會當成「尚未讀」再讀一次。
  - 逾時情境:每次重讀都給一個新的 3 秒上限,每次還重印一行提醒。
  - S2 第三列(「之後連問兩條路徑,只讀一次」)沒寫輸入有沒有宣告。實作者只用有宣告的情況寫測試,就會綠燈放過這個洞。
  - 逾時、git 失敗後同一次執行「會不會再試」,規格正文與預期值表都沒寫。
- 佐證:
  - file: `scripts/lumos:79206`、`scripts/lumos:79292`。`_lens_git_dl` 在沒時間時回 None,現有的讀取路徑沒有任何「讀過一次」的記號。
  - file: `scripts/lumos:50052`。`_scan_test_path` 是逐檔呼叫,一次執行會對上千條路徑各問一次。
- 要補:
  - 「未讀」要用獨立的哨兵(sentinel)值。
  - 預期值表加兩列:空結果與失敗結果也只讀一次、只提醒一次。

### b2 `_srcset_decl_install` 沒有重置快取,而規格自己說「一次執行只對一個專案」,但測試是同一個行程跑很多次
severity: major
blocking: 是。換專案的第二次執行會沿用第一個專案的宣告,可能判錯,而且沒有訊息。
- 位置:〈讀哪一版〉第二條「一次執行只對一個專案,行程層的值不會混」、〈實務隱患〉第四條。
- 問題:install 只記專案根,規格沒寫它要清掉已讀的結果。同一個行程內,先對專案 X 讀過宣告,再對專案 Y 呼叫 install,Y 會拿到 X 的宣告。
- 佐證:file: `scripts/test_lumos.py:63983`。註解寫「十幾處行程內 m.main()」,測試確實在同一個行程裡呼叫入口。
- 規格只靠 `with` 區塊還原,但 `t_srcset_decl_cli` 走的是指令入口,沒有那個區塊。〈實務隱患〉也承認「沒有守衛測試」。
- 要補:install 必須重置快取,並加一列預期值:連續兩次 install 到不同專案,第二次不能看到第一次的宣告。

### b3 `_choice_skip_dir_ok` 的內層仍會呼叫「讀宣告」的 `_nodehome_is_test`,所以宣告成 test 會改變略過資料夾設定合不合法
severity: major
blocking: 是。S3 要求「略過資料夾設定的合法性跟沒裝宣告時相同」,照字面做會違反這條,預期值表也抓不到。
- 位置:〈宣告在哪裡生效〉最後一段第二條、〈不變的幾處〉第二條、預期值表 S3 倒數第二列。
- 問題:
  - 規格把 `_choice_is_test` 的內容搬成「只看名字的內層」。現有程式的第一行就是 `if _nodehome_is_test(rel, layout)`。
  - 規格同時讓 `_nodehome_is_test` 讀宣告(表格第 129 行),所以內層並不是「只看名字」。
  - 具體輸入:宣告 `app/src/debug`=test,略過資料夾設定寫 `app/src/debug`。
  - 沒宣告時 `_choice_skip_dir_ok("app/src/debug")` 回 `('app','src','debug')`(合法)。照字面實作裝上宣告後會被內層判成測試而拒絕,整個略過鍵不能用。
  - 預期值表唯一的列用 `abTest`=main。內層的字尾比對本來就會擋 `abTest`,這個例子抓不到洩漏。
- 佐證:file: `scripts/lumos:95301`、`scripts/lumos:95332`。我實測 `_choice_is_test("app/src/debug/X.kt",({},{}))` 回 False,`_choice_skip_dir_ok` 回合法。
- 要補:
  - 規格寫明內層要呼叫不讀宣告的 `_nodehome_is_test`(例如同樣用 `grading`、或另一個旗標)。
  - 預期值表加一列 `kind=test` 的宣告對上略過資料夾設定。

### b4 `dir` 有多個寫法在合法性檢查之後仍永遠對不到檔,規格沒有警告也沒有正規化
severity: minor
blocking: 否。寫錯的人是自己,後果是宣告安靜失效;但這正是計劃要消滅的「沒有訊息」類失敗。
- 位置:〈設定鍵〉`dir` 規則、預期值表 S1 第四列。
- 具體輸入:
  - `" app/src/abTest"`(開頭空白)、`"benchmark "`、`"a/ b"`:`_config_glob_error`、`_path_special_chars`、`_choice_skip_dir_ok` 的規則都放行。其中 `_config_glob_error` 只擋全空白、不擋前後空白。結果變成永遠不命中的段。
  - 大小寫:`App/src/abTest` 對 `app/src/abTest`。比對只看 `_glob_first_match`(區分大小寫),在 macOS 上開發者看到資料夾正常,Linux 的 CI 卻不命中。
  - 路徑不存在或指到檔案:沒有檢查。
- 佐證:實測 `_glob_first_match("Benchmark/X.kt",["benchmark/**"])` 回 None;`" a b/**"` 對不上 `a b/X.kt`。
- 要補:規格寫明「不去空白、區分大小寫」,或擋前後空白;預期值表補列。

### b5 NFC 和 NFD 的順序沒寫,重複項檢查與路徑端的正規化沒有說明
severity: minor
blocking: 否。非 ASCII 的路徑少見,而且規則幾乎一定落在安全那一邊。
- 位置:〈設定鍵〉「結尾一個 `/` 先去掉;比對前轉成 NFC。同一個 `dir` 出現兩次算寫壞」。
- 問題:
  - 「同一個 dir 出現兩次」是比原字串、還是轉 NFC 之後比,沒寫。
  - `"é/x"` 和 `"é/x"`(NFD)在 `_config_glob_error` 與 `_choice_skip_dir_ok` 都合法。若以原字串比,兩項都留下。轉 NFC 後段數相同、種類可以相反(一個 test、一個 main),而規格的「段數最多的贏」沒有平手規則。
  - 檔案路徑端是否也轉 NFC,規格沒寫。`_srcset_hit` 現在不轉,既有的 `_choice_skip_hit` 有轉 `nfc(rel)`。
- 要補:寫明「先 NFC 再檢查重複」,並指定路徑端也轉 NFC。

### b6 「`main` 不能配有保證的前綴」只擋最後兩段,更深一層或上一層都繞得過
severity: minor
blocking: 否。繞過的方向是往嚴(測試被當正式碼,多要求、不少查),不會放掉擋人判定。
- 位置:〈設定鍵〉`kind` 為 `main` 的規則、預期值表 S1 第八列。
- 具體輸入:`app/src/test/java/com/x`=main、`app/src/test`=main 的上層 `app/src`、`app`=main 都通過這條規則。
- 效果:`app`=main 後,`app/src/test/...` 與 `app/src/androidTest/...` 的檔全被判成正式碼,與「建置外掛保證那不是正式碼,寫了就是寫錯」自相矛盾。
- `app/src/testFixtures`=main 會被擋(`testFixtures` 符合 `test` 加大寫開頭)。
- 佐證:`scripts/lumos:94823` 的 `_SRCSET_SURE_TEST_NAME_RE` 只看單一段的整個名字。
- 要補:要嘛寫明是刻意只擋最後兩段,要嘛擋「路徑中任何一段 `src` 後面接有保證前綴」。

### b7 邊界值在預期值表缺列,驗收條款涵蓋了但無法直接寫成斷言
severity: minor
blocking: 否。
- 位置:預期值表 S1。
- 缺的輸入:
  - 剛好 200 項(應合法;表只有 201)。
  - `source_sets: []`(是否出聲)。
  - `source_sets: null`(`_choice_skip_dirs_config` 對 None 視為沒有且不出聲,規格沒寫)。
  - 頂層是清單。
  - 同一項的重複鍵:`json.loads` 會合併成「正好三個鍵」而通過,後面的值蓋掉前面的。
  - 檔案路徑剛好等於 `dir`(沒有下一段)。
- 佐證:實測 `_glob_first_match("benchmark",["benchmark/**"])` 回 None,所以現行比對法下它不命中,但規格只寫了「落在 dir 底下」。
- 要補:預期值表補這幾列。

### b8 規格沒寫比對法,預設的 `_glob_first_match` 在宣告多時偏慢
severity: minor
blocking: 否。數字在可接受範圍,但規格提到「幾萬條路徑 × 200 項」卻沒給預算。
- 位置:〈效能〉最後一段。
- 問題:
  - 實測用 200 條 `dir/**` 對 20000 條路徑呼叫 `_glob_first_match`,約 1.9 秒(每條約 95 微秒)。
  - 九支判斷各自重做一次,實務上約 50000 條路徑時可能多 10 秒以上。
  - 現有的 `_glob_first_match` 只回第一個命中的項,而規格要的是「段數最多的」,實作者得另寫比對。規格沒指定。
- 要補:規格改用段 tuple 的前綴字典(或逐層查表),不走 fnmatch;並寫明上限。

### 其他逐節結論
- 〈名詞〉〈為什麼〉〈需求原話〉〈現況〉〈範圍〉〈不做〉〈依據來源〉〈回退〉:已讀,無 finding。
- 路徑端的反斜線、開頭 `./`、絕對路徑:git 給的路徑不會出現這些,實測 `_glob_first_match` 對它們都回 None,無風險。
- 刪除的檔、改名的檔:判斷只看路徑,沒有額外問題。
- 設定檔很大、非 UTF-8、頂層是清單、深層巢狀:`_lumos_config_at_ref` 與 `_json_at_ref` 已用嚴格 UTF-8、容許 BOM、接住 `RecursionError`,規格的狀態機對得上。無 finding。
- `why` 全標點、含控制字元、幾 MB:`_real_chars` 只數字母數字,全標點得 0 會被擋。5MB 的字串能正常計數。警告不回填值,沒有注入風險。無 finding。
- 預期值表 S3 倒數幾列的「沒宣告時」數值,我逐格對過現有程式,吻合:`app/src/main/java/com/x/test/Foo.kt` 的 `_scan_test_path` 真、`_stack_changed_ok` 假、`_nodehome_is_test` 真、`_is_code_file` 假。

### 固定席節點判讀
- `Systems/gradle模組認法`:不影響合約。0 條合約,新增的宣告只在名字規則之前先問,沒宣告時照舊。
- `Systems/pitfalls-code-loop`、`Systems/棧別提問表態閘`、`Systems/每支檔有家`、`Systems/android-e2e-acceptance`、`Systems/test-guard`、`Systems/規格閘`:都沒有合約行。不影響,因為規格明列「宣告成測試不改風險分級、風險型樣照掃」。但 b1、b2、b3 若不修,會在沒寫宣告的專案或同一行程的測試裡改變這幾篇描述的行為。

### 實務隱患鏡頭
- 併發:行程層的值在同一個行程內共用。見 b1、b2。程式裡有 daemon 執行緒(`scripts/lumos:91203`),但我沒查到分類函式在其中被呼叫,不列。
- 效能:見 b8。
- 資源:設定檔大小沒有上限,但 `_json_at_ref` 讀的是 `git show` 的輸出,規格也只允許 200 項;無問題。
- 回滾:規格〈回退〉寫得夠具體;b1、b2 若造成「沒寫宣告的專案答案變了」,正好落在規格自己的退版條件。
- 金流、對外送出、不可逆:規格已排除,我同意,無。

最嚴重 severity 是 major,blocking 共 3 條(b1、b2、b3)。
