severity: major

## 逐節結果

「白話」「需求原話」「為什麼」「PRIOR-ART/RETIRE-IF」「範圍」「驗收條款」「預期值表」「不做」「依據來源」「回退」逐節讀過。下列各條之外,這些節對得上程式碼。

我已用程式碼核對過、沒問題的假設:
- 略過清單的九個讀者:實數正好九個,與 spec 一致。
- 猜技術棧的另一張略過表本來就有 `.build` 與 `DerivedData`。
- 找測試的走訪走的就是共用清單。

「實務隱患」那節只剩下面幾條沒交代到。

---

### F1 純套件預設給 `swift test`,但 iOS 專用套件在主機上編不過
severity: major
blocking: 是。不改的話,實作者會把 iOS 專用套件的預設指令做成一律紅,而且沒有任何提示。
引句:「實測 2026-12-18:純套件不開模擬器可跑,同一模組約 15 秒對 27 到 33 秒」

- **spec 位置:** 範圍 3、S6、預期值表 S6 那列。
- **問題:** 實測只有一個自造的純 Swift 套件。總路線 `iOS平移總路線_計劃.md` 的〈實務隱患〉明寫「套件用到 iOS 專屬的介面時跑不了(這句是推論,沒實測);第 0 層要實測並寫清楚怎麼判」。這份計劃沒做這一步,〈不做〉也沒列。
- **我實測:** 在 Xcode 27.3 / Swift 6.4.4 建了 `platforms: [.iOS(.v17)]`、原始碼 `import UIKit` 的套件。`swift test --filter 'CoreTests.fIsOne\(\)$'` 回 `error: ... unable to resolve module dependency: 'UIKit'`、`Build failed`,結束碼非 0。
- **後果:** 閘看到的是結束碼非 0,而 `_run_no_result` 對 swift 回 False,這種情況當「紅」處理。使用者看到的是「綁定測試紅」,不是「指令選錯」。
- **補救方向:** S6 的判斷至少要在「不判」與「看 Package.swift 的 platforms 或 import」之間選一個,寫進條款。
- file: `docs/lumos-toolchain-knowledge/Projects/iOS平移總路線_計劃.md:118`
- file: `scripts/lumos:91100`

### F2 總路線第 0 層的「重驗 2026-09 補棧」沒有交代
severity: minor
blocking: 否。不會做出壞系統,但第 0 層標完成時會少三分之一。
引句:「[[Projects/iOS平移總路線_計劃]] 的第 0 層。」

- **spec 位置:** 開頭「第 0 層」與〈範圍〉。
- **問題:** 總路線第 0 層是三件事:兩種輸出、兩種初始化指令,以及「拿兩個場地重驗 2026-09 那次補棧(回頭條件 2026-11-08 已到期)」。這份計劃的「三件事」是另外三件:Swift Testing 總結行、略過目錄、純套件指令。重驗補棧既不在〈範圍〉,也不在〈不做〉。
- **補救方向:** 要嘛寫「重驗另開」,要嘛納入。
- file: `docs/lumos-toolchain-knowledge/Projects/iOS平移總路線_計劃.md:73`
- file: `docs/lumos-toolchain-knowledge/Projects/iOS與Node後端補棧_計劃.md`

### F3 落地後會變成說謊的註解與筆記,〈範圍〉沒列
severity: minor
blocking: 否。筆記只是線索,而且推送前掛鉤會擋「改 code 沒動圖譜」,但寫回的清單不完整。
引句:「找測試與掃程式碼共用的略過目錄清單加 Swift 套件的編譯資料夾與 Xcode 的衍生資料夾」

- **程式註解 1:** `_SKELETON_RUN_CMD` 上方寫「那行是這道閘唯一能證明『真的跑了東西』的證據」,落地後不成立。
  - file: `scripts/lumos:44411`
- **程式註解 2:** `_RAN_EVIDENCE["swift-xctest"]` 的 `measured` 寫 Xcode 26.6 且只提 Executed;`fix_hint` 只講 `-quiet`。
  - file: `scripts/lumos:90970`
  - 測試 ⑪ 已要求改 `fix_hint`。`measured` 沒人要求,會留成舊說法。
- **筆記 1:** `測試假綠形態.md` 的「怎麼接住」只列 `Executed 1 test`,且說「沒實測過的不准憑想像寫樣式」。它不在 `lands_in`。
  - file: `docs/lumos-toolchain-knowledge/Systems/測試假綠形態.md:528`
- **筆記 2:** `Issues/多平台設定下測試指令被默默略過.md` 寫「iOS 那道閘會檢查每支的輸出有沒有『Executed N tests』」。
  - file: `docs/lumos-toolchain-knowledge/Issues/多平台設定下測試指令被默默略過.md:41`
- **筆記 3:** `test-profile-multiplatform.md` 的 KEY 寫「尚無真專案跑過」。它雖在 `lands_in`,但〈範圍〉2 只提略過清單,沒提要順手改這句。
  - file: `docs/lumos-toolchain-knowledge/Systems/test-profile-multiplatform.md:35`
- **筆記 4:** `bound-tests-gate.md` 的 KEY 說證據是「執行了 N 支」並列 swift-xctest。它在 `lands_in`,不算漏列。
  - file: `docs/lumos-toolchain-knowledge/Systems/bound-tests-gate.md:27`

skills 底下我沒找到講 Swift 測試指令或 `-quiet` 的文字。

### F4 `re` 字串要同時給兩個讀者,spec 只驗了一個
severity: minor
blocking: 否。測試 ⑦⑧ 會抓到沒錨行首的寫法,但色碼這一邊沒有測試。
引句:「測試自己在行首印一模一樣的字樣騙得過,這跟既有各家樣式同一個天花板(不防刻意偽造)。」

- **spec 位置:** S1、S3,以及測試 ⑩(帶色碼)。
- **問題:** `_RAN_EVIDENCE[...]["re"]` 有兩個讀者:
  - `_ran_evidence_check` 去色後對整段 `re.search`,沒有多行旗標。
  - `_kill_run` 把 `re` 當 `keep_re` 傳進 `_kill_cap`,逐行 `re.search`、不去色。
- **後果:** 輸出被截斷且帶色碼時,「行首只有符號與空白」的 Swift 分支對保尾巴的行失效,總結行會被砍掉,於是誤判成沒證據。
- **補救方向:** 現有 jest 樣式用 `_RAN_EVIDENCE_PREFIX` 與 `(?:^|(?<=\n))` 處理這件事。spec 沒說 Swift 分支要不要借用,測試也只驗了第一個讀者。
- file: `scripts/lumos:90986`
- file: `scripts/lumos:34326`

### F5 S6 的指令字面與常數名只存在於測試
severity: minor
blocking: 否。〈依據來源〉有說明篩選寫法的規則,實作者能重現,只是靠推。
引句:「系統應給不開模擬器、帶 {method} 佔位的 swift test 指令(單一語言的骨架與多平台骨架裡的 swift 平台都適用)」

- **spec 位置:** S6、依據來源「純套件的單支篩選寫法」。
- **問題:** 條款只說「swift test 加篩選、帶 {method}」。確切字串(`()` 與行尾兩種收尾怎麼合成一條正規式)和常數名 `_SWIFT_PKG_SKELETON_RUN_CMD` 只出現在測試 `scripts/test_lumos.py:192882`。測試只驗開頭是 `swift test `、含 `{method}`、不含 `Simulator`,不驗篩選行為。
- **後果:** 實作者可能寫出對不到 Swift Testing(`()` 結尾)或連到名字更長的測試的字串。這兩種測試都抓不到,而這正是 spec 自己說要避免的。
- **補救方向:** 在 spec 裡寫出確切字串與常數名。

### F6 升級既有專案時,綁定可能從「真的存在」變成「懸空」
severity: minor
blocking: 否。
引句:「已經用新版初始化產出設定的專案,指令留在它自己的設定檔裡照樣能跑,不用回頭改。」

- **spec 位置:** 〈回退〉只講新版初始化產出的設定。
- **問題:** 〈為什麼〉自己說過合約曾綁到 `.build` 底下的假名字、被當成真的。略過清單生效後,這類綁定會從 real 變 dangling,而 dangling 會讓閘擋下推送。spec 沒說這是預期的升級行為,也沒給使用者出口。
- **補充:** 初始化不覆寫既有 `.lumos/config.json`,所以舊 Swift 專案的指令不會被換掉,這一點沒問題。
- **回退句也不精確:** 回退後新設定帶 `swift test`、輸出只有 Swift Testing,又會判沒證據。「照樣能跑」只對指令成立,對閘不成立。
- file: `scripts/lumos:44715`

---

## 固定席節點判斷

- **`Systems/bound-tests-gate` 的 INVARIANT(證不出跑過則擋):** 不影響。新分支要求總結行 N 至少 1 且錨行首,S2 保住 0 支、`-quiet`、對不到三種「沒證據」。偽造行首字樣的天花板與現有 jest 樣式相同。F1 與 F4 是這條不變量的邊緣風險,不是破壞。
- **`Systems/lumos-cli-lifecycle` 的 INVARIANT(reinject 只覆蓋 sentinel 之間):** 不影響。計劃只動 `_init_run_cmd` 和骨架內容,不碰 reinject。
- 既有測試:沒有任何測試釘住 `CODE_SKIP_DIRS` 的內容,這部分不會紅。`scripts/test_lumos.py:192817` 那條多平台 swift 平台的檢查是在沒有 Package.swift 時比對舊指令,S7 照舊,不受影響。

最嚴重 severity 是 major,blocking 共 1 條(F1)。
