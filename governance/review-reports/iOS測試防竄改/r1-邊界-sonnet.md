severity: major

## F1 測試計劃檔的物件寫法不是標籤篩選,照字面做會把拿掉略過列成新增略過
severity: major
blocking: 是,正常操作會被誤擋,違反 S11 的「拿掉略過不列」
引句:「`skippedTests`、`selectedTests` 寫成物件(用標籤篩選)時,內容有變就算一項」
- 實際輸入:語料裡 woo 的 `RequestAuthenticatorPressureTests.xctestplan`。85 份裡只有 1 份是物件寫法。
  - 它的 `skippedTests` 是 `{"suites":[{"name":…}], "xctestClasses":[{"name":…,"xctestMethods":[…]}]}`,跟標籤無關。
  - `suites` 有 5 項,`xctestClasses` 有 211 項。這是照 Swift Testing 與 XCTest 分開列的清單。
- 照計劃字面「內容有變就算一項」會出這些錯:
  - 從 `xctestClasses` 拿掉一個類別(重新打開測試),會列 `tq/skip-added`。
  - 物件寫法的 `selectedTests` 多加測試,也會列。
  - 「整個類別原本就略過時,底下多列一支方法不算」對物件寫法不生效。
  - 訊息寫不出是哪支測試。
- 建議:
  - 物件寫法要攤平成 (類別或 suite, 方法) 的集合,跟陣列寫法走同一套「只看變多或變少」。
  - 清單寫法與物件寫法互換時,也要能對得起來。
  - 認不得的鍵才退回「內容有變就算」。
  - 預期值表的 `{"tags": …}` 那列旁,補一列 `suites`/`xctestClasses` 的真實形狀。

## F2 把快照資料夾名加進共用判法,會讓 JS 與 C# 專案的快照改動開始被擋
severity: major
blocking: 是,改到了不相干語言的行為,違反範圍 5 的「Kotlin 與 C# 的結果不變」
引句:「現在 `_tg_kind` 只認圖片與固定幾個資料夾名,要加這兩個名字、連文字快照一起收」
- 資料夾比對 `_TG_IMG_DIR` 不分大小寫,而且沒有語言限制。file: `scripts/lumos:73309`
- 實跑現況,下列路徑的 `_tg_kind` 都回 `None`:
  - `src/components/__snapshots__/App.test.js.snap`
  - `web/__snapshots__/button.spec.ts.snap`
  - `app/src/test/__snapshots__/x.txt`
- 加上 `__Snapshots__` 之後,三條全部命中。
- 後果:
  - Jest、Vitest 專案每次更新 `.snap` 都多一條擋推送的 `tq/snapshot-changed`。
  - C# 的 Snapshooter 也用 `__snapshots__` 這個資料夾名,同樣受影響。
  - 這個資料夾名還會被 `_tg_snapshot_dir_ok` 拿去放寬 `.verified.` 的判定。file: `scripts/lumos:73345`
- 建議:
  - 另開一條 Swift 專用判法,大小寫敏感比 `__Snapshots__`。
  - 再限定基準檔屬於 Swift,例如同層的上一層有 `.swift` 測試檔,或副檔名限 SnapshotTesting 會產生的那幾種。
  - 不要併進 `_TG_IMG_DIR`。
  - 補一列「`__snapshots__/x.js.snap` 改了不列」。

## F3 有三種真的會略過測試的寫法,改上去什麼都不列
severity: major
blocking: 是,漏掉的是這道檢查的主要目標,而且沒有任何提示
引句:「`.disabled`、`.enabled(if:)`(`@Test` 與 `@Suite` 都看)」
- 我用 `swift test` 實跑,三支都顯示 skipped,整體 passed:
  - `@Test(.disabled { true })`
  - `@Test(.enabled { false })`
  - `@Test @available(macOS 99, *)`(訊息是 Requires macOS 99)
- 原型對「既有測試改成這三種寫法」的結果都是 0 筆;同一支測試改成 `.disabled("x")` 才有 1 筆。
- 原因:
  - `_TG_SW_OFF_TRAIT` 要求後面接 `(`,尾隨閉包形式漏掉(原型 `sw_front.py:569`)。
  - 計劃只寫了 `.enabled(if:)`,沒寫 `.enabled { }`。
  - `@available` 在計劃、實測表、天花板清單都沒提。
- 建議:
  - 特徵同時認 `(` 與 `{`。
  - `@Test`、`@Suite` 上新增或收緊 `@available`(含 `unavailable`、未來版本號)列 `tq/skip-added`。若不做,要寫進天花板清單。

## F4 換行是 CRLF 時,提早 return 的跳過完全看不到(原型)
severity: major
blocking: 是,同一段改動 LF 會列、CRLF 不列,而且沒有任何提示
引句:「以及排在最後一句斷言之前的 `return`。閉包裡的 `return`」
- 輸入:XCTest 方法在斷言前加下面這段,整支檔用 CRLF。
  ```
  if x == 0 {
    return
  }
  ```
- 實跑結果:LF 版有 `tq/skip-added`(`跳過:return ifx==0`),CRLF 版是 0 筆,兩版的 `ok` 都是 True。
- 原因:`_TG_SW_RETURN` 的前看只收 `[ \t]*`,接著要 `;`、換行或 `}`,遇到 `\r` 就不匹配(原型 `sw_front.py:568`)。`_tg_read` 只做解碼,不正規化換行。file: `scripts/lumos:74113`
- 這是原型的錯。S15 拿原型的數字當基準,語料又多是 LF,照搬不會被抓到。
- 建議:前看改收 `[ \t\r]*`,或在 `_tg_sw_prep` 先把 `\r` 換成空白。S5 或 S13 加一個 CRLF 案例。

## F5 資料列在兩種情況會誤報(原型)
severity: minor
blocking: 否,會多出要人放行的候選,情境較少見
引句:「`arguments:` 的陣列元素、`zip` 的每一欄、範圍的字面,少掉或換掉就列。」
- 串接:`arguments: [1,2] + [3]` 改成 `[1,2] + [3,4]`,只有新增,卻列 `tq/data-row-removed`。整個運算式被當成一列。S7 說新增應不列。
- 同名多載:鍵只含參數標籤。兩支 `a(_ x: Int)` 與 `a(_ x: String)` 對調順序,會列兩條 `tq/data-row-removed`。
- 建議:頂層是 `+` 串接時逐段拆列。鍵撞名時用參數型別區分(C# 的鍵就帶型別)。

## F6 計劃沒講 `#if` 兩個分支各開一個大括號時怎麼辦
severity: minor
blocking: 否,照原型會大聲列出解析不了,不會默默放過
引句:「測試函式:標了 `@Test` 的;或直接寫在 `class`、`extension` 本體裡」
- 輸入:`#if os(iOS)` 開一個 `func testA() {`,`#else` 再開一個,`#endif` 後共用本體。
- 實跑:`ok=False`;傳 `first_branch=True` 才是 True。
- C# 在 `_tg_cs_parse_pair` 會自動退回只留第一個分支。file: `scripts/lumos:76345`
- 建議:做法裡寫明 Swift 比照這個退回,並寫明 `#else` 分支沒比。

## F7 測試計劃檔只照目標名字比,同名目標會互相蓋掉
severity: minor
blocking: 否,語料裡只看到內容完全相同的重複項
引句:「`.xctestplan` 兩版都當 JSON 讀,照測試目標的名字比」
- 語料:WordPress 的 `WordPressUnitTests.xctestplan` 裡,`WordPressReaderTests` 出現兩次。
- 工作區裡兩個 `.xcodeproj` 各有一個 `UnitTests` 時,照名字建表會後蓋前,第一個目標新增的略過看不到。
- 檔首有 BOM 時,`_tg_read` 用 utf-8(不是 utf-8-sig)解碼,`json.loads` 會失敗。
- 建議:鍵用 `containerPath` 加 `identifier`,同鍵多項時取聯集;剖析前去掉 BOM。

## F8 大量沒收尾的 `#/` 會讓耗時按平方成長(原型)
severity: minor
blocking: 否,屬病態輸入,不是正常寫法
引句:「耗時 應 不超過 8 倍,而且不丟例外」
- 輸入:4000 行與 16000 行的 `#/`。耗時 0.11 秒與 1.67 秒,放大 4 倍、耗時 15 倍。
- 原因:每個開頭都 `find` 到檔尾。
- 其他我量的都在 4 倍左右:斷言、`return`、`do/catch`、if 鏈、巢狀大括號、巢狀插值、連續引號、大量函式、資料列、屬性、巢狀型別。
- 建議:找過一次找不到收尾,就記下來,同樣數量 `#` 的開頭不再找。

## 其他
- 附帶的圖譜連結〈停用的Swift測試會被當成跑過〉:這份設計不碰合約綁定判定,不改變它描述的行為。F3 的三種寫法可能也適合補進那篇的清單。
- lands_in 三篇:指示末端只給了存在與否和 KEY 行數,沒有附可逐條比對的合約,我沒有另外開檔核對。
- 重現方式:實驗都是拿原型 `sw_front.py` 直接呼叫,F3 另外用 `swift test` 驗過。臨時目錄已刪。

最嚴重等級:major;blocking 4 條(F1、F2、F3、F4)。
