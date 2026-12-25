---
type: project
status: doing
created: 2026-12-25
updated: 2026-12-25
tags:
  - type/project
  - status/doing
  - scope/guards-gates
lands_in:
  - Systems/test-guard
  - Systems/test-quality-cli
  - Systems/pitfalls-lint-adapter
related:
  - "[[Projects/iOS平移總路線_計劃]]"
  - "[[Projects/CSharp測試比對第二版_計劃]]"
  - "[[Projects/Android測試防竄改檢查_計劃]]"
  - "[[Issues/停用的Swift測試會被當成跑過]]"
  - "[[Issues/Swift測試包進Task後斷言沒人等看不到]]"
---
# iOS測試防竄改_計劃

## 白話

[[Projects/iOS平移總路線_計劃]] 第 3 層第一塊。推送前拿改動前後兩版的測試來比:測試有沒有被刪、被跳過、斷言有沒有變弱、預期值有沒有被改。Kotlin 與 C# 已經有這道檢查,現在 Swift 測試怎麼改都不會被列出來。規則引擎、放行、推送前擋人的流程不動。要加的是 Swift 的判讀函式,以及三類檔案的讀法:`.swift`、測試計劃檔、快照基準檔。

「合約綁到停用的測試照樣判綠」([[Issues/停用的Swift測試會被當成跑過]])是第二塊,另開計劃。

## 名詞

- **XCTest**:蘋果舊的測試框架。測試寫成 `XCTestCase` 子類別裡 `test` 開頭的方法。
- **Swift Testing**:蘋果新的測試框架。測試是標了 `@Test` 的函式,斷言寫 `#expect`、`#require`。
- **候選**:工具列出來要人看的一條,可以附理由放行(`lumos lint-waive`)。
- **提醒通道**:只印、不擋的那一種。
- **語言登記表**:`scripts/lumos` 的 `_TG_LANG_OPS`,每種語言一列判讀函式,逐支測試比對時查它。切函式、找跳過與門檻字樣由各語言自己的「一支檔怎麼比」函式做,不經過這張表。
- **規格閘**:動工前檢查計劃條款、並確認新測試先紅的指令 `lumos spec-gate`。
- **新增告警閘**:推送前擋住「這次改動帶進來的新告警」那一道,候選也算在裡面。
- **指紋**:一條候選的固定代號,放行時記的就是它。
- **天花板清單**:這道檢查看不到什麼的說明(`_TG_LIMITS`)。
- **原型、量測腳本**:寫計劃前先做的 Swift 判讀試作與跑開源專案的腳本;實作後把量測做法與輸出存進卷證資料夾。
- **測試計劃檔**:Xcode 的 `.xctestplan`(JSON),寫著要跑哪些測試目標、略過哪幾支。
- **資料列**:參數化測試的一組輸入,Swift Testing 寫在 `@Test(arguments: …)`。
- **誠實層**:推送前會講「這幾支檔沒比過」的那段提醒。
- **紅燈版**:規格閘判紅當下存起來的測試內容。

## 需求原話

- 2026-12-18:「我想調研IOS的平移」
- 2026-12-25:「繼續」(回覆編排者的提議「接著做第 3 層嗎?就是防止有人偷偷跳過 Swift 測試,或把斷言改弱」)

## 實測(2026-12-25,Xcode 27.3、Swift 6.4.4)

**哪些寫法真的不會跑**(自造套件 `swift test`):

| 寫法 | 結果 |
|---|---|
| XCTest 的 `private`、`fileprivate`、`static`、有回傳值、帶參數、名字不是 `test` 開頭(`_testX`、`disabled_testX`) | 不執行,沒有任何提示 |
| 巢狀類別、`extension` 裡的 XCTest 方法 | 會執行 |
| `@Test private func` | 會執行 |
| 沒有父類或只繼承 `NSObject` 的類別、`private extension` 裡的方法、`@nonobjc` 方法 | 不執行,沒有任何提示 |
| 泛型的 `XCTestCase` 子類別 | 本身不執行;有具體子類別時,子類別會跑它的測試 |
| `.disabled`、`.enabled(if: false)`、`.disabled { true }`、`.enabled { false }`、`@Suite(.disabled)`、`arguments` 給空陣列 | 略過,整體算通過 |
| `@available(macOS 99, *) @Test func` | 略過,整體算通過;標在外層型別或 `extension` 上編譯不過 |
| XCTest 方法加 `@available(macOS 99, *)` | 照樣執行 |
| `setUp`、`setUpWithError`、輔助函式裡丟 `XCTSkip` 或呼叫 `XCTExpectFailure`;`init` 裡 `Test.cancel` | 那個類別的測試全部略過或失敗不算 |
| `XCTSkip` 一族、`Test.cancel` | 略過或取消,不算失敗 |
| `XCTExpectFailure`、`withKnownIssue` | 斷言失敗照樣通過 |
| `catch` 接住 `XCTUnwrap`、`#require` 丟的例外 | 接不掉:失敗在當下就記了 |

最後一列跟 Kotlin、C# 不同。Swift 真正悄悄變綠的是:例外被接住、後面的斷言沒跑到;或該丟例外卻沒丟、只有 `catch` 裡有斷言。

**21 個開源專案**(11571 支測試檔、116906 支測試、305770 句斷言;實作後用正式程式重量):

- 27235 個 `@Test` 全部切得到;沒有例外、沒有解析不了的檔、沒有一支超過 1 秒。
- 只看單版的規則命中很少:沒有斷言 1005、不會執行 203、自己比自己 70、斷言全在條件裡 51、例外被接住 50。
- `XCTAssertEqual` 的常值在右邊 10377 句、左邊 3144 句;`==` 的常值在右邊 35992 句、左邊 21 句。所以不能像 JUnit 那樣固定哪一邊是期望值。
- 用 Nimble 的只有 1 支檔,沒有主流的替身框架。
- `@available` 標在兩成的 `@Test` 上(26793 個裡 5322 個,用原型量的),多半是正常的版本下限。所以只列既有測試新加或改掉的,新寫的不列。
- 開源專案最常見的跳過手法是改名:`disabled_test…`、`_test…`、`x_test…`。

**4 個專案的 1400 個真實提交**(479 個改到測試):156 個有候選,約每 9 個提交一個。改動前有的測試不見 163、預期值被改 126、沒有斷言 63、斷言變弱 60、跳過 16、資料列變少 14、逾時調大 9、條件裡 7、例外被接住 2(實作後用正式程式重量)。每類抽看 6 到 8 條,列出來的都真的改了。第一輪審查把跳過、版本標註、`#if`、常值那幾條收緊後重量,有候選的提交數沒有變多。

- 舊框架搬到新框架時 `testFoo` 會變成 `foo`。兩邊對起來之後,「不見了」少 25 條,「斷言變弱」多 13 條:不對起來就看不到搬家時少掉的斷言。
- 測試計劃檔另外查了 8 個專案抓得到的歷史:三個專案共被改 11 次,列了 1 次,是真的新增略過。原型另外列的一次是把「整個類別略過」改成「只略過其中六支」,那是多跑、不該列。

PRIOR-ART: 沒有找到現成的 Swift「拿兩版測試來比」工具(查過 SwiftLint 規則表、GitHub、論文)。SwiftLint 的 `empty_xctest_method`、`test_case_accessibility`、`xct_specific_matcher` 只看單版、都要自己打開,沒有針對 Swift Testing 的規則(https://realm.github.io/SwiftLint/rule-directory.html )。EvilGenie 把改動測試檔當成作弊偵測的一種(https://arxiv.org/abs/2511.21654 );RewardHackingAgents 也把動測試與評分當成要防的面(https://arxiv.org/abs/2603.11337 )。引擎沿用本專案 Kotlin 與 C# 那一套。

RETIRE-IF: 已知的 iOS 消費專案到 2027-12-31 沒有一個出過 Swift 候選;或連續 50 條 Swift 候選裡,人判成誤報而放行的超過一半。

## 範圍

1. 認得 Swift 測試檔與測試函式:`.swift` 要讀內容才知道是不是測試檔,用自己的讀取額度;沒比過的照實說。
2. 兩版比對的規則:測試不見、跳過、斷言變弱、預期值被改、資料列變少、逾時調大、快照基準與門檻。
3. 只看單版的規則:沒有斷言、自己比自己、不會執行、例外被接住、斷言全在條件裡;「只檢查有值」走提醒通道。
4. 測試計劃檔新增的略過與停用。
5. 訊息、天花板清單、說明文件與筆記更新;大輸入不變慢;Kotlin 與 C# 的結果不變。

## 做法

**讀檔與切函式**

- 現在 `.cs` 有一條「先讀內容再判」的路,寫死 C#。改成一張小表,每列寫副檔名、內容判法、路徑判法、一支檔怎麼比;C# 與 Swift 各一列,同一支迴圈跑。副檔名那一欄取自既有的 `_choice_lang_exts`,不另列一份。兩種語言各讀一次、各用自己的額度,不互相擠掉。誠實層「哪些真的比過」也走同一張表。
- `.swift` 不加進 `_TG_SRC_EXTS`:那個常數的意思是整個副檔名都比過,而且紅燈版只收它列的副檔名。
- 是不是測試檔:剝掉註解與字串後有 `@Test` 或 `@Suite`(測試寫在別支檔的 `extension` 時,停用寫在只有宣告的那支);或有 `func test…()`,而且匯入測試框架、寫到 `XCTestCase`、或路徑像測試。匯入用既有的 `SWIFT_TEST_IMPORT_RE`,路徑用 `_cs_choice_test_name`,跟合約綁定走訪 Swift 測試檔同一套(那支的說明寫明 Swift 走訪也用它)。或匯入測試框架、寫到 `XCTestCase`、路徑像測試,而且檔裡有跳過呼叫(只有 `setUp` 的共用基底類別檔、輔助檔就是這種:那裡加一句跳過,所有子類別都不跑)。兩版任一版符合就比。小表的路徑判法也填這一支;選擇點專用的 `_sw_choice_test_name` 只看資料夾名,這裡不用。
- 測試函式:標了 `@Test` 的;或直接寫在 `class`、`extension` 本體裡、`test` 開頭、沒有參數的方法。後者有兩種不算:檔裡只匯入 Testing 沒有 XCTest;那個類別在同一支檔裡看得到而且沒有父類、或只繼承 `NSObject`。所以改名成 `disabled_test…`、加上參數、拿掉 `XCTestCase`,都等於測試不見了。
- 測試的鍵是型別路徑、名字與參數標籤。任一版有標籤一樣的同名多載時,那一組兩版都改用帶型別的鍵。
- 括號配不平而檔裡有 `#else` 時,兩版都退回只留第一個分支再切(C# 的 `_tg_cs_parse_pair` 改成兩種語言共用);第二個分支沒比,寫進天花板清單。
- 換行是 CRLF 的先換成 LF 再判。
- `#if` 疊超過 100 層的檔列成判讀不了。一支測試的斷言原文加起來超過 200 萬字時,之後每一句只逐字取開頭 2000 字,其餘用摘要代表:內容變了照樣看得到,不會因為斷言一個包一個而變成平方級。
- 快照資料夾底下的 `.swift` 是基準檔,不當程式讀。
- 剝註解與字串沿用 `_strip_c_comments` 這個入口,加一個 `swift=True`,跟 Kotlin、C# 那兩個並排:認得巢狀註解、多行字串、`#"…"#`、`\( )` 插值、反引號名稱、正規式字面值,只走一趟、不遞迴。既有的呼叫端都沒有傳它,所以別的檢查不變;選擇點剝 Swift 仍用 Kotlin 那一支,這次不動。沒收尾的 `#/` 只往後找一次,不逐個重找。
REVISIT:2027-03-31 看選擇點的 Swift 那一列要不要也改用新的剝法(同一支檔兩道檢查剝出不同結果時就換)
- 期望值是哪一邊,照順序看:單純常值那邊(數字、字串、布林、`nil`、`.成員`與它們組成的陣列);名字帶 `expected` 的那邊;引數都是常值的大寫建構式(後面帶 `!` 也算)或 `Type.case` 那邊;再分不出就取右邊。左邊是 `makeUser("a")` 這種小寫輔助函式、右邊也不是常值時,改左邊看不到,寫進天花板清單。不做「配不到就換另一邊當鍵再配一次」:那樣單純改變數名稱會被報成預期值被改。
- 斷言拆成「種類、實際、運算子、期望」同一種形狀,`XCTAssertEqual(a, 1)` 跟 `#expect(a == 1)` 拆出來一樣。所以只換框架不會被列。
- 條件只看最外層:括號裡的內容與成對的 `<型別清單>` 先抹掉,剩下剛好一個比較運算子才拆成兩邊。Swift 的比較運算子不能連寫,所以 `Set<String>(…) == x` 的角括號一定是泛型。最外層還有冒號才是三元(標籤都在括號裡),`try?`、`as?` 不算。
- 開頭的 `!` 只管緊接著的那個值:`!a == b` 的預期值是 `b`;整句只有一個值、或整個包在括號裡才是反面。`!ready == false` 跟 `ready` 是同一件事。
- `XCTAssertThrowsError` 拆成「丟任何例外」、`XCTAssertNoThrow` 拆成「不丟」,跟 `#expect(throws:)` 同一種形狀;從任何例外換成指名哪一種是收緊,不列。
- 字串外的 `Bool(true)`、`Bool(false)` 當成字面:Swift Testing 常這樣寫來避開「永遠成立」的警告。
- 換框架的對齊:同一個型別裡,名字去掉開頭的 `test`、底線與大小寫後一樣、兩版各只有一支、而且框架不同,就當同一支比。這一步在 Swift 的「一支檔怎麼比」裡做:先把舊版那支的鍵換成新名字,再交給引擎,引擎的改名配對不用動。

**兩版比對**

- 跳過(`tq/skip-added`):`.disabled`、`.enabled(if:)`(`@Test` 與 `@Suite` 都看;特徵後面接括號或大括號都認)、`XCTSkip`、`XCTSkipIf`、`XCTSkipUnless`、`Test.cancel`、`withKnownIssue`、`XCTExpectFailure`,以及排在最後一個檢查之前的 `return`(帶值的也算)。停用條件先取名字再掛到測試上的(`extension Trait` 裡的靜態成員、型別寫成 `ConditionTrait` 的變數與函式),看它的定義:改定義就能停掉一整批,寫在別支共用檔也列在那支檔下。定義裡省略開頭的點(`disabled()`)、大括號放下一行、三元分行寫的都認;寫在 `@Test(…)` 裡面的只算一次。
  - 跳過與提早離開的身分都帶著外面包的條件:每一層 `if`、`guard`、`else`(連同前面幾段)、迴圈、`catch`、`switch` 加上所在的 `case`、函式裡的 `#if`。只數跳過有幾個的話,把 `if isCI { throw XCTSkip() }` 改成一律跳過看不出來。條件有變就列,放寬或收緊都一樣(跟 `XCTSkipIf` 的條件同一個判法)。
  - 檢查跟〈單版規則〉「沒有斷言」用同一份:斷言、等待類、`.verify…` 這類方法、同一支檔裡有斷言的輔助函式。
  - 呼叫那幾種掃整支測試檔,不只測試函式:寫在 `setUp`、`init`、輔助函式裡的記在檔案名下。
  - `.disabled`、`.enabled` 的身分帶條件原文(停用理由與空白不算;條件可以寫在 `if:`、直接接的大括號、或括號之後的大括號 `.enabled("說明") { hasNet }`):`.enabled(if: hasNet)` 改成 `if: false`、`.disabled(if: isCI)` 改成一律停用都要列。只看 `arguments:` 之前的引數:參數化的值也可能叫 `.disabled(…)`。
  - 既有的 `@Test` 函式新加 `@available`、多一個平台或版本調高要列;調低、原本整個停用的平台改成某版以上、新寫的不列,XCTest 的方法不看。從 XCTest 搬過來而對得起來的算既有。
  - `return` 後面(含換行)接著一句斷言時,Swift 只跑那一句、後面都不跑,所以照列;只有接的是直接判失敗(`return XCTFail()`)或剛好是最後一個檢查才不列。新寫的測試比照「先斷言過」不列。
  - `return` 在閉包裡、或同一層先直接判失敗過的不列。同一層指同一對大括號,`switch` 是同一個 `case`。`Issue.record(…, severity: .warning)` 不會讓測試失敗,不算;這份「直接判失敗」跟例外被接住、自己比自己、條件裡的斷言三條共用。
  - `return` 前同一個區塊只是先斷言過、或只是 `guard #available(…) else { return }` 的:新寫的測試不列,既有測試這次才加的照列。不然加一句必過的斷言就能躲掉。
- 等待整個拿掉(`tq/assert-weakened`):舊版有等待呼叫、`confirmation`、`withCheckedContinuation` 這一族、號誌或群組的 `.wait()`,新版一個等待都沒有(`await …{ }`、`.value`、`.wait()`、`sleep` 這些都算有),而且斷言還留在原本負責通知「做完了」的那個回呼裡(隔幾層都算)。測試結束時那個回呼可能還沒跑。負責通知的回呼從舊版找,照它交給哪個函式認:
  - 寫著 `fulfill()` 的那個閉包,連同包在外面的每一層;`confirmation`、`withCheckedContinuation` 裡面寫著斷言的閉包。
  - 通知寫在別處(先存成變數、傳方法參照、鏈的另一節,或用號誌、群組通知)時,改看等待之前的斷言在哪個閉包。等待之後的閉包本來就沒有人等,一定是當場跑完的。
  - 不算回呼的:`forEach`、`autoreleasepool` 這種一定當場跑完的,以及把等待也包在裡面的外層包裝。`map`、`sync` 這種名字有歧義(標準庫的當場跑完,專案自己的 `syncService.sync` 可能是回呼),只在整路沒有別的名字時才算,收最外面那個。
  - 交給 `Task`、`async` 的,只要舊版有上面那些等待就算。舊版直接寫 `try await`、這次整段包進 `Task` 的看不到([[Issues/Swift測試包進Task後斷言沒人等看不到]])。
  - 舊版只靠 `sleep`、`RunLoop` 等的不算:拿掉固定睡一下多半是好的改寫。
- 資料列(`tq/data-row-removed`):`arguments:` 的陣列元素、`zip` 的每一欄、範圍的字面,少掉或換掉就列。最外層用 `+` 串接的逐段拆開比。被同一組參數裡新的一列整個包住的不算少:數字範圍放大(`0..<3` → `0..<30`)、`[K.a]` 或 `[.a]` 換成 `K.allCases`。另一組參數裡的 `allCases` 不能抵。
- 快照(`tq/snapshot-changed`):`__Snapshots__`、`ReferenceImages`(含 `ReferenceImages_64` 這種帶尾碼的)底下的基準檔被改或被刪,圖片與文字都算;新增不列,第一次跑就會產生。另開一條分大小寫的資料夾判法,不併進不分大小寫的 `_TG_IMG_DIR`:Jest、syrupy、Snapshooter 用小寫的 `__snapshots__`,併進去會讓那些專案的推送開始被擋。
  - `ReferenceImages` 這個名字太通用(辨識圖也叫這個):尾碼只收數字、只收圖片、上層資料夾名要以 Test 或 Tests 結尾。
  - 門檻只看名字帶 image 或 snapshot 的呼叫裡的 `precision:`、`perceptualPrecision:`,而且只列既有測試放寬的。沒寫當 1(完全一樣);收緊、新寫的測試不列。別的呼叫的 `precision:` 多半是領域參數。

**單版規則**

- 不會執行(`tq/not-run`):XCTest 方法是 `private`、`fileprivate`、`static`、`class func`、有回傳值、標了 `@nonobjc`、寫在 `private extension` 裡;既有測試的類別這次才變成泛型(新寫的泛型基底類別有子類別會跑,不列);既有測試的類別這次拿掉 `XCTestCase`、剩下的名字都不含 Test、Case、Base、Spec(只剩協定),而且兩版都還是 XCTest(搬到 Swift Testing 的本來就不需要父類)。
- 被 `#if` 包住也算不會執行,分兩種看:
  - 新寫的測試:條件裡有自訂旗標才列。`DEBUG`、`os()`、`canImport()`、`swift()`、`compiler()`、`targetEnvironment()`、`arch()` 不算自訂旗標。
  - 既有測試這次才被包住:一律列,只放過 `DEBUG`、`os(iOS)` 與它們用 `&&` 接起來的。
  - 函式本體裡的 `#if`:包住檢查、條件不在放行名單才列,一組最多一條;有 `#else` 而且每個分支都有檢查的不列。只換平台寫法、檢查在外面的不列。
  - 既有測試比的是「原本一定會編譯的檢查,這次有沒有被包進去」,不比條件字串:沿用本來就有的條件再多包幾句、把那一段往下延伸、整支外面再包一次,都要列;原本的檢查都還在外面、只是在 `#if` 裡多加一句的不列。
  - `#elseif` 串的條件寫成前面各分支的否定加自己。既有的共用函式把組好的條件又拿去組,每多一個分支長度就翻倍(26 個分支用到 3.9 GB);改成只存原始條件、最多寫前 50 個否定。這支 C# 也在用,C# 第三個分支之後的條件文字會變短,判定不變。
- 例外被接住(`tq/catch-no-fail`):照上面實測那兩種判。`catch` 裡直接判失敗的是正常寫法,不報;`do` 裡先直接判失敗的(沒丟例外就會紅)、`do` 裡有 `fulfill()` 而後面在等它的也不報;跟那段例外無關的等待不能當理由放過。這裡的「在等」只認真正的等待呼叫,不含名字像斷言的方法。
- 沒有斷言(`tq/no-assertion`):`XCTAssert…`、`#expect`、等待類(`wait(for:)`、`fulfillment(of:)`、`confirmation`)、系統的 `performAccessibilityAudit`(發現問題自己會判失敗)、名字以 `assert`、`verify`、`expect`、`validate`、`check` 開頭的函式呼叫、`.assert…`、`.verify…`、`.expect…`、`.should…` 開頭的方法呼叫,以及同一支檔裡本體有斷言的輔助函式,都算有斷言(後面接括號或直接接大括號 `assertThrowsError { … }` 都算)。`fatalError()` 不算:假物件常寫它,會讓同名的正式碼呼叫被當成檢查。字首後面要接大寫、底線或直接是括號:`checkout()`、`sut.checkout()` 不算。
- 哪些測試要判,照引擎現在的規則:新寫的、或本體與屬性有改的都判;本體沒動不判;只有外面的 `#if`、所在型別的泛型與父類、`extension` 的存取層級變了時,只判「不會執行」。「只檢查有值」只看新寫的。

**測試計劃檔**

- `.xctestplan` 兩版都當 JSON 讀(先去掉檔首的 BOM),照測試目標比:多出來的略過項目、`enabled` 變成 `false`、目標不見、`selectedTests` 從沒有變成有或少了項目,以及目標底下其他名字以 `skip`、`select` 開頭的欄位(用標籤挑的 `skippedTags`、`selectedTags`)新出現或內容變了。整個類別原本就略過時,底下多列一支方法不算。整份檔被刪也列一條。
- 目標的鍵是 `containerPath` 加 `identifier`(沒有就用名字),同一個鍵出現兩次取聯集。兩邊各剩一個同名目標配不到時,當成搬了位置、照同一個目標比;同名不只一個就不猜、照列。
- 原本就停用的目標被拿掉不列:沒有少跑。不成對的代理字元換成 `?` 再比,不然算指紋時會當掉。
- 新增的檔沒有舊版,當成舊版沒有任何目標,不列;改名成別的副檔名的那一版當成檔案不存在。
- `skippedTests`、`selectedTests` 有兩種寫法:字串清單,或把 Swift Testing 與 XCTest 分開列的物件(`suites`、`xctestClasses` 底下的 `xctestMethods`)。兩種都攤平成「類別/方法」的集合再比(方法名尾巴的 `()` 去掉),所以換寫法不列。物件裡有認不得的鍵時,那個鍵的內容有變就算一項。
- 一種少跑的方式一條候選:每個目標的略過、停用、目標不見、只跑清單各自一條 `tq/skip-added`。指紋含目標、種類與排序後的項目:略過放多出來的,只跑清單放被拿掉的,挑選條件放新的內容。所以放行過一次之後,同一個目標再多略過一支要重新放行。
- 解析出來不是 JSON 物件、`testTargets` 不是陣列、或裡面有一項沒有 `target` 就列 `tq/unparsable`;略過欄位的型別不對時整段當成一項,內容有變就列。都不丟例外。`null` 當成沒寫。
- 這條規則的共用說明改成兩種情形都講得通的句子,再在括號裡指明是「測試計劃檔不是 JSON 物件」或「括號配不平」,不另開覆寫說明的做法。

**訊息與文件**

- 說明裡寫死 JUnit 或 C# 的那幾條,Swift 的字樣放在語言登記表的 `why`。跳過與門檻那兩條的候選產生時不帶語言,用共用說明(共用說明沒有寫死語言);快照基準檔那條比照 C#,產生時帶語言。`tq/data-row-removed` 的共用說明現在寫死 `[InlineData]`,把那串搬到 C# 的 `why`。
- `_TG_LIMITS` 加「Swift:」開頭的句子,跟測試品質標準的「抓不到」逐字同步。
- 會跟著改的既有斷言:`t_tq_guard_cli_contract`(天花板清單每句的開頭只准三種,加「Swift:」)、`t_honest_test_guard_names_unseen_cs`(誠實層結尾那句,與「C# 測試檔判讀沒做完」那句)與 `t_lint_new_says_cs_tests_not_compared`(結尾那句)。
- `_TG_HINT_EXTS` 加 `.swift`。誠實層的結尾改成「作弊比對只看 Kotlin/Java 與認得出測試的 C#、Swift 檔」。另外兩句寫死 C# 的一起改:`_cl_say_lint_ok` 的放行小結、誠實層「判讀沒做完」那一行,語言字樣從小表取。
- 跨語言共用的 `_tg_cs_…` 輔助函式不改名(改名會動到 C# 整段),在說明裡註明 Swift 也用。
- 一起改:`test-guard` 的指令說明、指令手冊 `skills/lumos-project-notes/commands/06-代碼審與推送.md`、測試品質標準 `skills/lumos-project-notes/commands/test-quality-standard.md` 的〈推送前的防竄改檢查〉與升級說明。

- 筆記會過期的四處一起改:`Systems/test-quality-cli`(天花板清單只有三種開頭的那條 WHY)、`Systems/pitfalls-lint-adapter`(逐字引誠實層舊句子的 PITFALL)、`Systems/test-guard`(負責範圍加 Swift、測試計劃檔、快照資料夾;只講 C# 逐檔判、另開讀取額度、提醒通道的那幾條 WHY 一起補 Swift)、`Issues/停用的Swift測試會被當成跑過`(這一塊只抓「這次新加的跳過」,合約綁到早就停用的測試仍要第二塊)。

## 不做

- 斷言自己的替身回傳值、斷言開頭沒接判斷:Swift 沒有對應的主流寫法(實測)。
- 正式碼偵測自己在不在測試裡(`NSClassFromString("XCTest")` 一類):C# 也沒做。App 常用這個判斷關掉統計或動畫,還沒量過誤報多少。
- Swift 的紅燈版:C# 也沒收,之後兩種一起決定。
- `.xcscheme` 裡停用測試目標、CI 設定讓測試不跑:跟現有「建置檔與 CI 不比」同一條天花板。
- `.timeLimit` 調大:語料裡很少,而且它不影響斷言。
- 跨檔的斷言輔助函式:要整個專案的符號表。那支測試會被列成沒有斷言,人放行。

## 舊否決比對

- 〈iOS規則包接回合結束檢查〉一帶否決過「自建 swift-syntax 工具」(要編譯、要跟 Swift 版本)。這次也不採,繼續用字面判讀。
- C# 第二版的〈不做〉列了「正式碼偵測測試環境」與「紅燈版收 C#」(後者寫的是要另開計劃),這次 Swift 比照。
- 「放進 test-guard」曾因抓的不是同一件事而被否決(測試互相汙染那條)。這次加的都是斷言敷不敷衍、測試還在不在,屬於這道檢查本來的範圍。

## 驗收條款

- [S1] [scope:1] 當推送範圍改到有 `@Test` 或 XCTest 測試方法的 `.swift` 時,系統 應 比對兩版;沒有測試的 `.swift` 應 不產生候選;只有 `setUp` 的共用基底類別檔新加跳過時 應 照樣比;Swift 檔把額度用完時 C# 與 Kotlin 的測試檔 應 照樣比到 [test:t_tq_guard_sw_routing]
- [S2] [scope:1] 當解析 Swift 測試檔時,巢狀型別、`extension`、參數標籤、反引號名稱、多行字串、`#""""#`、插值、正規式字面值、巢狀註解 應 都不影響切出的測試函式;字串與註解裡的 `@Test` 應 不算 [test:t_tq_guard_sw_parse]
- [S3] [scope:1] 當推送範圍有比過與沒比過的 `.swift` 時,誠實層 應 只列沒比過的那幾支,結尾那句 應 提到 Swift [test:t_tq_guard_sw_unseen]
- [S4] [scope:2] 當測試被刪、改名成 `disabled_test…`、加上參數、或整支檔改成不會編譯的副檔名時,系統 應 列 `tq/test-removed`;拿掉 `XCTestCase` 父類 應 同樣列(還掛著協定的列 `tq/not-run`);只換框架而名字對得起來時 應 不列,但搬家時少掉的斷言 應 列 `tq/assert-weakened` [test:t_tq_guard_sw_removed_and_migrated]
- [S5] [scope:2] 當既有測試新加任一種跳過寫法時(含寫在 `setUp`、輔助函式或共用基底類別裡、`@Test` 加 `@available`、換掉啟用條件(三種寫法)、在只有宣告的檔停用整組、先斷言過才 `return`、只靠等待或輔助函式驗的測試提早 `return`),系統 應 列 `tq/skip-added`;閉包裡的 `return`、先判失敗才 `return`、新寫的測試裡單純的版本檢查 應 不列 [test:t_tq_guard_sw_skip]
- [S6] [scope:2] 當同一支測試的期望值改了、斷言變少、相等換成不等或較弱的檢查時,系統 應 列對應規則;只換框架寫法、只改訊息、只改空白時 應 不列 [test:t_tq_guard_sw_expected_weakened]
- [S7] [scope:2] 當 `arguments:` 少一個或換一個元素、快照基準檔被改或刪、快照門檻放寬、等待逾時調大時,系統 應 列對應規則;新增元素、範圍放大、新增快照檔、門檻收緊、小寫 `__snapshots__` 底下的檔、不在測試資料夾底下的 `ReferenceImages` 應 不列 [test:t_tq_guard_sw_rows_snapshots]
- [S8] [scope:3] 當新寫的測試沒有斷言、自己比自己、不會執行、斷言全在 `if` 裡,或既有測試的檢查這次才被 `#if` 包住(含沿用本來就有的條件)時,系統 應 列對應規則;同檔輔助函式裡有斷言、等待類呼叫、`===` 比同一個屬性、`if`/`else` 兩邊都斷言、本體裡只換平台寫法的 `#if` 應 不列 [test:t_tq_guard_sw_single]
- [S9] [scope:3] 當例外被 `catch` 接住後測試照綠時,系統 應 列 `tq/catch-no-fail`;`catch` 裡直接判失敗、`do` 裡先判失敗、後面有等待會逾時的 應 不列 [test:t_tq_guard_sw_catch]
- [S10] [scope:3] 當新寫的 Swift 測試只檢查有值時,系統 應 走提醒通道、不擋推送;另有一句驗內容的 應 不提醒 [test:t_tq_guard_sw_presence_hint]
- [S11] [scope:4] 當測試計劃檔新增略過、停用目標、拿掉目標、縮小只跑的清單、用標籤略過或整份被刪時,系統 應 列 `tq/skip-added`,放行後再多略過一支 應 再列;只改別的設定、拿掉略過、類別已略過再多列方法、清單與物件兩種寫法互換、新增整份檔時 應 不列;內容不是 JSON 物件或目標讀不出來時 應 列 `tq/unparsable` [test:t_tq_guard_sw_testplan]
- [S12] [scope:5] 當 Swift 候選出現在推送範圍時,新增告警閘 應 擋下並印放行指令,放行後 應 不再擋;訊息 應 是 Swift 的字樣,C# 資料列那條候選的說明 應 不變;天花板清單 應 跟測試品質標準逐字一致 [test:t_tq_guard_sw_gate_and_docs]
- [S13] [scope:5] 當輸入放大 4 倍(斷言、資料列、`do/catch`、`return`、巢狀大括號、巢狀插值、連續引號、沒收尾的 `#/`、同名函式、`#elseif` 串)時,耗時 應 不超過 8 倍,而且不丟例外 [test:t_tq_guard_sw_scale]
- [S14] [scope:5] 當既有的 Kotlin 與 C# 比對測試照跑時,結果 應 跟改動前一樣 [test:t_tq_guard_skip_added] [test:t_tq_guard_cs2_skip_attr] [keeps]
- [S15] [scope:5] 當拿正式程式對四個開源專案的真實提交重跑時,各規則的數量 應 跟原型量到的相符,差異逐條說明 [manual:跑量測腳本並把輸出存進卷證]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 改 `Tests/CartTests.swift` 把 `#expect(t == 90)` 換成 `#expect(t == 100)` | 一筆 `tq/expected-changed` | 需求:防止斷言被改 |
| S1 | 只改 `Sources/Cart.swift` | 0 筆 | 不是測試 |
| S1 | 讀取額度調到只夠一支 Swift 檔,同時改一支 Kotlin 測試 | Kotlin 那支照樣列 | C# 同規則:各用自己的額度 |
| S2 | `let s = "@Test func x() {}"`、`/* /* @Test */ func testA() {} */` | 0 支測試 | 字串與註解不是程式 |
| S2 | `let q = #""""#` 後面接 `@Test func a()` | 1 支,鍵 `a()` | 實測:四支開源檔因此解析不了 |
| S2 | `XCTestCase` 子類別的 `extension` 裡 `func testA()` | 1 支 | 實測:會執行 |
| S3 | 同時改有測試的 `A.swift` 與 `Mock.swift` | 只列 `Mock.swift` 沒比過 | 誠實層的目的 |
| S4 | `func testPay()` 改成 `func disabled_testPay()` | 一筆 `tq/test-removed` | 實測:不會執行 |
| S4 | `func testPay()` 改成 `func testPay(x: Int = 1)` | 一筆 `tq/test-removed` | 實測:帶參數不執行 |
| S4 | `func testPay() { XCTAssertEqual(a, 1); XCTAssertEqual(b, 2) }` 改成 `@Test func pay() { #expect(a == 1) }` | 一筆 `tq/assert-weakened`,沒有 `tq/test-removed` | 實測:真實提交有 13 支 |
| S4 | 同上但兩句都在 | 0 筆 | 只換框架 |
| S5 | 加 `@Test(.disabled("flaky"))`、`@Suite(.disabled())`、`throw XCTSkip()`、`try XCTSkipIf(true)`、`withKnownIssue { … }`、`XCTExpectFailure()`、`try Test.cancel()` | 各一筆 `tq/skip-added` | 實測:失敗都不算失敗 |
| S5 | 斷言之前加 `guard ready else { return }` | 一筆 `tq/skip-added` | 實測語料 278 處 |
| S5 | `items.forEach { if $0.isEmpty { return } }`、`guard x else { XCTFail(); return }` | 不列 | 沒有跳過整支測試,或已判失敗 |
| S5 | 既有測試加 `if isCI { XCTAssertNotNil(sut); return }`、`guard #available(iOS 999, *) else { return }` | 各一筆 `tq/skip-added`;新寫的測試裡同樣寫法不列 | 實測:後面的 `XCTFail` 沒跑到、測試通過 |
| S5 | `setUpWithError` 裡加 `throw XCTSkip()`、`setUp` 裡加 `XCTExpectFailure` | 各一筆 `tq/skip-added` | 實測:整個類別略過或失敗不算 |
| S5 | 既有的 `@Test func pay()` 加 `@available(iOS 99, *)`;新寫的 `@Test` 帶 `@available(iOS 17, *)` | 前者一筆 `tq/skip-added`,後者不列 | 實測:會略過;新測試兩成帶它,多半正常 |
| S5 | `@Test(.disabled { true })`、`@Test(.enabled { false })` | 各一筆 `tq/skip-added` | 實測:會略過 |
| S5 | 只有 `setUpWithError` 的 `BaseTestCase.swift` 加 `throw XCTSkip()` | 一筆 `tq/skip-added` | 實測:每支繼承的測試都略過 |
| S5 | 測試只呼叫同檔的 `same()`(裡面有斷言)、只有 `wait(for:)`、只有 `mock.verify()`,前面加 `guard r else { return }` | 各一筆 `tq/skip-added` | 需求:防止偷偷跳過;檢查全沒跑到 |
| S5 | 斷言前加 `if isCI { Issue.record("x", severity: .warning); return }` | 一筆 `tq/skip-added` | 官方:警告等級的紀錄不算失敗 |
| S5 | `.enabled(if: hasNet)` 改成 `.enabled(if: false)`;`.disabled("a")` 改成 `.disabled("b")` | 前者一筆 `tq/skip-added`,後者 0 筆 | 前者從有時跑變成永遠不跑;後者只換理由 |
| S5 | `.enabled("net") { hasNet }` 改成 `{ false }`;`.disabled("r") { isCI }` 改成 `.disabled("r")` | 各一筆 `tq/skip-added` | 實測:兩種都會略過 |
| S5 | 只有 `@Suite struct CartSuite {}` 的檔改成 `@Suite(.disabled("flaky"))` | 一筆 `tq/skip-added` | 實測:寫在別支檔 `extension` 裡的測試也略過 |
| S5 | 斷言前插一行 `return`;加 `guard r else { return XCTAssertNotNil(sut) }`;加 `guard r else { return XCTFail() }` | 前兩種各一筆 `tq/skip-added`,後者 0 筆 | 實測:前兩種測試通過、後面沒跑到;後者會判失敗 |
| S5 | `@available(iOS 17, *)` 改成 `iOS 15`;`@Test(arguments: [State.disabled(reason: 1)])` | 都是 0 筆 | 調低是多跑;後者是測試資料 |
| S6 | `XCTAssertEqual(5, sut.total)` 改成 `XCTAssertEqual(6, sut.total)` | 一筆 `tq/expected-changed` | 實測:常值在左也很多 |
| S6 | `XCTAssertEqual(Money(100), sut.total)` 改成 `Money(200)`;`XCTAssertEqual([1, 2], sut.items)` 改成 `[1, 3]` | 各一筆 `tq/expected-changed` | 需求:防止預期值被改;期望值寫在左邊是 XCTest 常見寫法 |
| S6 | `XCTAssertEqual(a, 1, "x")` 改成 `XCTAssertEqual(a, 1, "y")` | 0 筆 | 訊息不影響判定 |
| S6 | `#expect(a == 1)` 改成 `#expect(a != nil)` | 一筆 `tq/assert-weakened` | 相等比對變少 |
| S7 | `arguments: [1, 2, 3]` 改成 `[1, 2]` | 一筆 `tq/data-row-removed`,寫出不見的是 3 | 那組輸入不再被測 |
| S7 | `arguments: [1, 2]` 改成 `[1, 2, 3]` | 0 筆 | 只有變多 |
| S7 | 改 `web/__snapshots__/a.test.js.snap` | 0 筆 | Jest 的快照,不是 Swift 的;既有專案的結果不能變 |
| S7 | `arguments: [1, 2] + [3]` 改成 `[1, 2] + [3, 4]` | 0 筆 | 只有變多 |
| S7 | 改 `Tests/__Snapshots__/V/a.1.png`;新增 `b.1.png` | 前者一筆 `tq/snapshot-changed`,後者不列 | 第一次跑就會產生基準 |
| S7 | `perceptualPrecision: 0.99` 改成 `0.5` | 一筆 `tq/snapshot-changed` | 門檻放寬 |
| S7 | `0.5` 改成 `0.99`;新寫的快照測試帶 `0.99`;多一句 `format(z, precision: 1)` | 都是 0 筆 | 收緊;第一次寫;不是快照 |
| S7 | 改 `Assets/ReferenceImages/marker.png` | 0 筆 | 擴增實境的辨識圖,不是測試基準 |
| S7 | `arguments: 0..<3` 改成 `0..<30`;`[K.a, K.b]` 改成 `K.allCases` | 都是 0 筆 | 只有變多 |
| S7 | `wait(for: [e], timeout: 1)` 改成 `timeout: 30` | 一筆 `tq/timeout-raised` | 需求:掩蓋變慢 |
| S8 | `XCTAssertEqual(p.name, p.name)`、`XCTAssertTrue(true)` | 各一筆 `tq/self-compare` | 實測:開源碼真的有 |
| S8 | `private func testA()`、`static func testA()`、`func testA() -> Int` | 各一筆 `tq/not-run` | 實測:不執行 |
| S8 | `@Test private func a()` | 不列 | 實測:會執行 |
| S4 | `class CartTests: XCTestCase` 改成 `class CartTests` 或 `class CartTests: NSObject` | 一筆 `tq/test-removed` | 實測:不執行 |
| S8 | `private extension CartTests { func testN() … }`、`@nonobjc func testN()`、既有類別這次變成 `CartTests<T>` | 各一筆 `tq/not-run` | 實測:不執行 |
| S4 | `class T: XCTestCase, @unchecked Sendable` 改成 `class T: @unchecked Sendable`;改成 `class T: BaseTestCase` | 前者每支測試一筆 `tq/not-run`,後者 0 筆 | 前者沒有父類就不執行;後者多半是共用基底 |
| S8 | 本體加 `#if targetEnvironment(simulator)` 換兩種建法、斷言在外面;`#if SLOW` 包住斷言;`#if`、`#else` 兩邊都有斷言 | 依序 0 筆、一筆 `tq/not-run`、0 筆 | 只有第二種會讓斷言不編譯 |
| S8 | 本來就有 `#if SLOW` 包住第一句:另開一組包住剩下兩句;往下延伸到全包;整支外面再包一次 | 各一筆 `tq/not-run` | 需求:防止偷偷跳過;三種都讓斷言不再編譯 |
| S8 | 斷言都在外面,多加一段 `#if SLOW` 包住新的一句 | 0 筆 | 只有變多 |
| S8 | 新測試只有 `_ = try? sut.checkout(cart)` | 一筆 `tq/no-assertion` | `checkout` 是正式碼,不是檢查 |
| S8 | 既有測試這次才被 `#if SLOW_TESTS`、`#if os(Linux)`、`#if !DEBUG` 包住;被 `#if DEBUG`、`#if os(iOS)` 包住 | 前三種各一筆 `tq/not-run`,後兩種不列 | 條件不成立就不編譯 |
| S9 | `do { _ = try f() } catch { XCTAssertEqual(e, x) }`,之後沒有斷言 | 一筆 `tq/catch-no-fail` | 沒丟例外也綠 |
| S9 | `do { try f() } catch { XCTFail("\(error)") }` | 不列 | 「不該丟例外」的正常寫法 |
| S9 | `do { try f(); e.fulfill() } catch {}` 後面 `wait(for: [e], timeout: 1)` | 不列 | 例外會讓等待逾時 |
| S10 | 新測試只有 `XCTAssertNotNil(r)` | 提醒一筆、候選 0 筆 | Kotlin、C# 同規則 |
| S10 | 再加 `#expect(r?.id == 1)` | 都沒有 | 有驗內容 |
| S11 | `skippedTests` 加 `CartTests/testPay()` | 一筆 `tq/skip-added`,寫出目標與名字 | 實測:真實歷史裡的寫法 |
| S11 | 加 `"enabled": false`;拿掉一個目標;新出現 `selectedTests` | 各一筆 | 測試不再跑 |
| S11 | 改 `defaultOptions`;`skippedTests` 變少 | 0 筆 | 沒有少跑 |
| S11 | 目標底下新增 `"skippedTags": {"tags": [".slow"]}` 或 `selectedTags`;拿掉 `skippedTags` | 前兩種各一筆 `tq/skip-added`,後者 0 筆 | 官方:測試計劃可以用標籤挑要跑哪些 |
| S11 | `"testTargets": "x"`;有一項沒有 `target`;`skippedTests` 是數字 7 | 前兩種各一筆 `tq/unparsable`,後者一筆 `tq/skip-added` | 讀不出來不能當成沒變 |
| S11 | `CartTests/testPay` 改寫成 `CartTests/testPay()` | 0 筆 | 同一支測試的兩種寫法 |
| S11 | `skippedTests` 寫成 `{"suites": […], "xctestClasses": [{"name": "ATests", "xctestMethods": ["testA()"]}]}`,多一支方法;拿掉一個類別 | 前者一筆 `tq/skip-added`,後者 0 筆 | 開源專案真檔的形狀 |
| S11 | 物件裡有認不得的鍵 `{"tags": …}`;內容是 `[1]` | 前者一筆 `tq/skip-added`,後者一筆 `tq/unparsable` | 認不得就寧可多列;不是物件就讀不出目標 |
| S11 | 放行「略過 `testPay()`」之後,同一個目標再多略過 `testCharge()` | 再一筆,指紋不同 | 放行一次不能等於永久放行 |
| S11 | 目標的 `containerPath` 改掉、名字沒變;同一次再多略過一支;兩個同名目標併成一個新位置 | 0 筆;一筆;兩筆 | 實測:Pocket Casts 把模組測試搬家,測試照跑;分不出是誰搬的就照列 |
| S11 | 新增一份測試計劃檔;`Shop.xctestplan` 改名成 `Shop.xctestplan.bak` | 前者 0 筆,後者一筆 `tq/skip-added` | 新增沒有少跑;改名等於刪掉 |
| S8 | 舊測試本體改過而沒有斷言 | 一筆 `tq/no-assertion` | 引擎現在的規則 |
| S12 | 擋人模式推送含 S5 第一列 | 擋下並印 `lumos lint-waive`;放行後過 | 沿用既有流程 |
| S13 | 2000 與 8000 句 `XCTAssertEqual`;4000 與 16000 個連續引號 | 耗時不超過 8 倍 | 看得出平方級 |
| S13 | `#if` 後面接 29 個 `#elseif` | 最長的條件字串不到 400 字 | 審查實測:翻倍時 26 個分支用到 3.9 GB |
| S15 | 四個專案的 1400 個真實提交,用原型與正式程式各跑一次 | 每條規則的筆數相同;有差的逐條寫出是哪個提交、為什麼 | 實測 2026-12-25 的數字是用原型量的,搬進正式程式不能走樣 |

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 沿用語言登記表加一列 | C# 那次建了語言登記表,配對鍵也已含語言;再加一種語言只加一列 | [[Projects/CSharp測試比對第二版_計劃]] |
| 哪些 XCTest 方法會執行 | 官方:實例方法、沒有參數、沒有回傳值、名字以小寫 test 開頭 | https://developer.apple.com/documentation/xctest/defining-test-cases-and-test-methods ;實測 2026-12-25 |
| `.disabled`、`.enabled(if:)` 算跳過 | 官方:條件特徵決定測試跑不跑 | https://developer.apple.com/documentation/testing/enablinganddisabling |
| `return` 下一行的斷言算回傳值 | Swift 3 起編譯器會警告「return 後面的運算式當成它的引數」 | https://forums.swift.org/t/ambiguous-parsing-of-return/2893 ;實測 2026-12-25:自造套件 `swift test` 印 skipped 或 passed,後面必敗的斷言沒跑到 |
| 只有宣告的 `@Suite` 也要比 | 停用整組時,寫在別支檔 `extension` 裡的測試一樣略過 | 實測 2026-12-25:自造套件 `swift test` 印 skipped 或 passed,後面必敗的斷言沒跑到 |
| 跳過只看寫出來的字樣、只列出來給人看 | 同類工具也只看字面,文件寫明別名看不到;真的有沒有跑另由第二塊看執行結果 | https://raw.githubusercontent.com/jest-community/eslint-plugin-jest/HEAD/docs/rules/no-disabled-tests.md ;https://developer.apple.com/documentation/xctest/methods-for-skipping-tests |
| 測試計劃檔用標籤挑測試 | 官方:測試計劃可以填要包含與排除的標籤;沒有寫檔案裡的欄位名,照第三方工具的回報認 | https://developer.apple.com/documentation/xcode/organizing-tests-to-improve-feedback ;https://github.com/tuist/tuist/issues/14315 |
| 快照門檻沒寫當 1、調低才列 | 兩個參數的預設值都是 1;調低會讓差異過關 | https://paramount.tech/blog/2025/01/24/snapshot-tests-precision.html ;https://github.com/pointfreeco/swift-snapshot-testing/pull/571 |
| `@available` 算跳過(只看 `@Test` 函式) | 版本不到就略過;標在外層型別上編譯不過 | 實測 2026-12-25:`swift test` 印 Requires macOS 99 |
| `setUp` 與輔助函式裡的跳過 | 官方:每支測試前都跑 `setUp`;`XCTSkip` 讓那支測試略過 | https://developer.apple.com/documentation/xctest/set-up-and-tear-down-state-in-your-tests ;實測 2026-12-25:`swift test` 兩種都略過或失敗不算 |
| 沒有父類、`private extension`、`@nonobjc` 算不會執行 | 官方:測試是 `XCTestCase` 子類別的方法 | https://developer.apple.com/documentation/xctest/defining-test-cases-and-test-methods ;實測 2026-12-25:`swift test` 都沒執行 |
| 快照資料夾名分大小寫 | swift-snapshot-testing 把基準放在 `__Snapshots__` | https://cdn.jsdelivr.net/gh/pointfreeco/swift-snapshot-testing@main/README.md |
| `withKnownIssue`、`XCTExpectFailure` 算跳過 | 官方:已知問題不算失敗 | https://developer.apple.com/documentation/testing/known-issues ;https://developer.apple.com/documentation/xctest/xctexpectfailure ;實測 2026-12-25 |
| `Test.cancel` 算跳過 | 官方原始碼:取消不算失敗 | https://github.com/swiftlang/swift-testing ;實測 2026-12-25 |
| XCTest 與 Swift Testing 拆成同一種形狀 | 官方的對照表 | https://developer.apple.com/documentation/testing/migratingfromxctest |
| `arguments:` 當資料列 | 官方:每個引數各跑一次;給兩組是所有搭配,`zip` 才是一對一 | https://developer.apple.com/documentation/testing/parameterizedtesting |
| 期望值看常值在哪邊 | XCTest 與 Swift Testing 都沒有規定 | 實測 2026-12-25:21 個專案 |
| 換框架時對齊名字 | 真實提交裡 25 支對得起來、其中 13 支斷言真的變少 | 實測 2026-12-25:4 個專案 1400 個提交 |
| 改名等於測試不見 | 開源專案最常用改名來跳過 | 實測 2026-12-25:21 個開源專案搜函式名 |
| 跳過、弱化斷言、改快照是作弊手法 | 論文把動測試檔列為偵測面 | https://arxiv.org/abs/2511.21654 ;https://arxiv.org/abs/2603.11337 |
| 成對的角括號當泛型 | 比較運算子不能連寫;解析器也是先試泛型,失敗才當運算子 | https://sources.debian.org/src/swiftlang/6.1.3-1/swift/lib/Parse/ParseGeneric.cpp ;https://forums.swift.org/t/lack-of-turbofish-like-syntax-for-generics-in-expressions/73889 |
| 自訂特徵的定義也算停用 | 真實專案這樣寫:WordPress iOS 把「只在 CI 跑」取名 `enabledOnCI`;官方說自訂特徵可加到測試與套件上 | 實測 2026-12-25:開源專案裡搜 `ConditionTrait`;https://developer.apple.com/documentation/testing/trait |
| UTF-16 帶位元組順序記號的檔照它解 | 編譯器收這種檔 | 實測 2026-12-25:`swiftc -typecheck` 一支 UTF-16 檔通過 |
| 等待拿掉、斷言留在閉包裡要列 | 沒有等待時測試先結束,閉包裡的斷言沒跑到也算通過 | https://developer.apple.com/documentation/xctest/asynchronous-tests-and-expectations ;https://developer.apple.com/forums/thread/730788 |
| `Bool(true)` 當字面 | Swift Testing 自家測試就這樣寫 | https://sources.debian.org/src/swiftlang/6.0.3-2/swift-testing/Tests/TestingTests/IssueTests.swift |
| 正規式前面加「前一個字不是同一種字」 | 沒錨定的重複樣式會從每個位置重來一次,變平方級 | https://codeql.github.com/codeql-query-help/java/java-polynomial-redos ;https://rules.sonarsource.com/python/type/Security%20Hotspot/RSPEC-5852 |
| 測試計劃檔的略過 | 85 份裡 25 份有略過或停用;歷史 11 次修改列 1 次。官方沒有公開檔案格式,兩種寫法照真檔的形狀認 | 實測 2026-12-25:21 個專案的檔案與 8 個專案的歷史 |

## 實務隱患

- **誤擋**:約每 9 個提交有一個列候選,多半是真的改了需求,要人放行。跟 Kotlin、C# 同一種成本。沒有把 Swift 候選先設成只提醒,因為那樣等於沒有這道檢查。
- **漏看**:字面判讀,不是編譯器。繼承來的測試、跨檔的斷言輔助、巨集產生的測試看不到;寫進天花板清單。
- **正規式字面值**:Swift 的 `/…/` 跟除號長得一樣,只在前一個字不可能是運算元時才當正規式。認錯時那支檔可能配不平,會列 `tq/unparsable`,不會默默放過。
- **效能**:每個 `.swift` 都要讀兩版。實測最慢的一支測試檔不到 1 秒;額度與單檔上限沿用既有的。巢狀 4000 層 `#if` 要 0.43 秒,是既有共用函式的成本,不改。
- **併發**:已排除:只讀 git,不寫共用狀態。
- **資料與不可逆**:已排除:不寫檔、不改資料庫;放行帳沿用既有的追加寫入。
- **安全**:不執行被比的程式,不連網。印出的測試名與路徑走既有的消毒。測試計劃檔的 JSON 用標準剖析器,太深時當成解析不了。
- **金流**:已排除:不碰付款。
- **相容**:沒有生效日。升級後第一次推送改到 Swift 測試就會列候選,跟 C# 上線時一樣;升級說明寫清楚。

## 回退

- 還原這個提交就回到「Swift 測試不比」。放行帳裡 Swift 的指紋留著不影響其他語言。
- 臨時關掉整道新增告警檢查:既有的 `LUMOS_SKIP_LINT_NEW`(有候選或比對出錯的那次會留帳)。沒有只關 Swift 的開關;C# 也沒有。

## 審計修正紀錄

- 【新案】r1(2026-12-25,4 席:正確性、邊界、整合、架構對齊):25 條/blocking 14/全部折入。跳過寫在 `setUp`、不會執行的四種寫法、`@available`、`#if`、期望值在左邊、`checkout` 被當檢查、提早離開的豁免太寬、CRLF、快照資料夾大小寫、測試計劃檔的物件寫法與指紋,都改了判法並補測試。席報告與重現紀錄在 `governance/review-reports/iOS測試防竄改/`。
  - 兩處沒照席位建議做:`@available` 標在外層型別上編譯不過,所以只看函式;泛型類別有具體子類別時照跑,所以只列既有測試這次才變的。
  - 具體例:既有測試加 `guard #available(iOS 999, *) else { return }` → 一筆 `tq/skip-added`;改 `web/__snapshots__/a.test.js.snap` → 0 筆。
- 【新案】r2(2026-12-25,4 席,複看第一輪的修補):20 條/blocking 7/全部折入(席位共報 22 條,兩組重複)。寫在共用基底類別檔的跳過、提早離開的「檢查」認得太窄、只記警告也被當成判失敗、本體裡的 `#if`、快照門檻認得太寬、啟用條件換掉、測試計劃檔的標籤,都改了判法並補測試;另外補了型別不對的欄位、同名函式的平方級、範圍放大等。同一段輸入折入前後各跑一次的結果在 `governance/review-reports/iOS測試防竄改/r2-intake.md`。
  - 具體例:`BaseTestCase.swift` 的 `setUpWithError` 加 `throw XCTSkip()` → 一筆 `tq/skip-added`;本體加 `#if targetEnvironment(simulator)` 換兩種建法、斷言在外面 → 0 筆。
  - 新增機制只有一項(測試計劃檔「其他名字以 skip、select 開頭的欄位」):只加 `skippedTags` 一個名字的最小解不夠,因為官方沒有公開欄位名,下一個同類欄位又會漏。
- 【新案】r3(2026-12-25,4 席,最後一輪):13 條/blocking 5/全部折入(席位共報 14 條,兩席報到同一件事)。條件寫在說明後的大括號、只有宣告的 `@Suite` 檔、`return` 接斷言、沿用本來就有的 `#if` 多包幾句,四種躲法都補上;`#elseif` 串讓記憶體翻倍是既有 C# 共用函式的缺陷,一起修。新測試拿去跑折入前的草稿,該紅的都紅了,見 `governance/review-reports/iOS測試防竄改/r3-intake.md`。
  - 具體例:`.enabled("net") { hasNet }` 改成 `{ false }` → 一筆 `tq/skip-added`;在 `#if SLOW` 裡多加一句、原本的都還在 → 0 筆。
  - 自己用 1400 個真實提交重量時抓到一個修補造成的誤報(整支檔搬到 Swift Testing 時被說成不會執行,30 筆),已補條件與測試。
  - 這一輪折完沒有再派設計審複看(已到上限):處置閘已過,剩下由實作後的高風險代碼審看同一段程式。
- 實作後用正式程式重量(2026-12-25):測試計劃檔的目標搬家被誤報成「目標不見」、同一次真正新增的略過漏列,已補配對與測試;對照表在 `governance/review-reports/iOS測試防竄改/measure-正式程式.md`。
- 派代碼審前逐行改壞(2026-12-25):第五輪代碼審折入後重跑,3952 種壞法抓到 3202 種(派審前是 3084 種抓到 2492 種);過程修了三個缺陷(直接接大括號的斷言輔助函式、`!(…)` 整個包住的條件、反引號型別名撞鍵)。統計與沒抓到的分類在 `governance/review-reports/code-iOS測試防竄改/mutation-實作者.md`。
- 主程式這次跨過新增告警閘的單檔行數上限(12 萬行),上限調到 20 萬行(`.lumos/config.json`):超過的檔是整支跳過不檢查,調高是讓它繼續被檢查;2026-10-19 跨過 6 萬行時也是這樣做。
- 代碼審第一輪(2026-12-25,八席):37 條全部折入。條件最外層的判讀、例外的預期、等待被拿掉、宣告切法、測試計劃檔與快照分類、七處平方級、測試缺口與說明。舊測試表有 9 列把錯的行為寫成預期,改掉的理由在 `governance/review-reports/code-iOS測試防竄改/r1-intake.md`。
- 代碼審第二輪(2026-12-25,兩席:複看修補、資安):席位報 6 條,5 條折入、1 條重現後不成立(`a<b == c` 這種寫法編譯不過)。等待被拿掉的判法換形狀(從列舉「當場跑完的呼叫」改成看舊版哪個回呼負責通知),自訂特徵的定義、UTF-16 檔、JSON 輸出的隱形控制字元補上。重現紀錄在 `governance/review-reports/code-iOS測試防竄改/r2-intake.md`。
- 代碼審第三輪(2026-12-25,兩席:複看修補、資安):5 條全折。等待被拿掉的判法第三次被打穿,這次拿掉「扣掉當場跑完的名字」那一步,改成沿著通知往外看每一層;自訂特徵的定義補上省略的點與跨行寫法。重現紀錄在 `governance/review-reports/code-iOS測試防竄改/r3-intake.md`。
- 代碼審第四輪(2026-12-25,三席:複看修補、資安、上網對照):4 條全折。第三輪的修補確認修好,只弄出一條輕微誤報;另外找到兩個一開始就有的漏洞(有條件的跳過改成一律跳過看不到、用接續或號誌等的看不到)。使用者選「修好再加開一輪」。重現紀錄在 `governance/review-reports/code-iOS測試防竄改/r4-intake.md`。
  - 具體例:`static var needsServer: Self { .enabled(if: Server.isUp) }` 改成 `{ .disabled() }` → 一筆 `tq/skip-added`;`load { …; e.fulfill() }` 加等待改寫成 `await load()`、旁邊有 `XCTAssertThrowsError(…) { … }` → 0 筆。
  - 具體例:`#expect(try? decode(from: d) == nil)` 改成 `!= nil` → 一筆 `tq/expected-changed`;`XCTAssertThrowsError(try f())` 改成 `XCTAssertNoThrow(try f())` → 一筆 `tq/expected-changed`。
- 代碼審第五輪(2026-12-26,三席:複看修補、資安、上網對照,最後一輪):席位報 13 條,合併成 9 條。第四輪的修補弄壞兩處,都修了:沒寫點的 `enabled { … }` 寫在括號、逗號、`case …:` 後面時認不到;等待改成 `Task` 的 `.result` 被說成等待拿掉。補一組測試案例。另外 6 條(一條重大)是原本就有的漏看,照使用者先前的裁定不再加輪:記成 [[Issues/Swift測試包進Task後斷言沒人等看不到]],寫進「抓不到的」。重現紀錄在 `governance/review-reports/code-iOS測試防竄改/r5-intake.md`。
  - 具體例:`make(enabled { on })` 改成 `make(enabled { false })` → 一筆 `tq/skip-added`;`_ = await t.value` 改成 `_ = await t.result` → 0 筆。
- 【舊案】不回溯:C# 與 Kotlin 的判法沒有動。
