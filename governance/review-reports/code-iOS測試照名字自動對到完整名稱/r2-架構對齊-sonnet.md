severity: minor

**第一問(分層與依賴方向):對齊。**
- `_profile_copy`(`scripts/lumos:8132`)緊接在對照表後面,只呼叫 `_lazy_re`(`scripts/lumos:8972`)。
- 三個需要 `method_re` 的取法都經它:`load_test_profile`(8159)、`load_platforms`(8585)、`_ns_tr_profile`(69402)。
- 其他直接讀 `TEST_PROFILES` 的地方(46175、46192、46338、65292、101615、106323)只拿 `exts` 或 `dirs`,不會拿到還沒編的字串。
- 跳脫方式仍在 `_run_cmd_expand`(35547)裡決定,由呼叫端傳 profile 的 `name_filter`,跟 Dart、Playwright、Jest 的宣告方式同一條路。
- 這份修補沒有改動轉接指令的分層。`_xct_read_json`、`_xct_summary` 補的函式內 `import json`,跟鄰居 `_xcb_read_results`(`scripts/lumos:89886`)一樣。

**第二問(命名與錯誤處理):大致對齊,有兩處小不一致(F1、F2)。** 編譯錯誤比法與暫存資料夾失敗的處理,回傳方式沒有另起一套。手冊把 `xcodebuild-test` 寫在 `swift-xctest` 那一段,位置與寫法跟同段其他 profile 一致。

**第三問(第二種做法):沒有引入。**
- 延後編譯沿用既有的 `_lazy_re`,沒有另寫快取,也沒有保留版本判斷去改寫樣式。
- `_profile_copy` 是把原本散在三處的「取副本」收成一支,鄰居裡沒有同功能的函式。
- 測試沿用既有的 `_re_has_new_syntax` 做守衛。

### F1 改成延後編譯的字串後仍沿用 _RE 名稱

severity: minor
blocking: 否

引句:「# 整支是 pattern 字串、不在載入時編,理由見 _lazy_re;載入 profile 時才編(_profile_copy)。」

依據: file: `scripts/lumos:8980`

說明:同檔裡因為 3.11 寫法而延後編譯的樣式字串都叫 `*_PAT`,例如 `_C_STRIP_PAT`、`_SO_TOK_PAT`(19980)、`_RAW_TITLE_PAT`(99572)。`SWIFT_TEST_RE` 現在也是字串,名字卻和旁邊已編好的 `*_TEST_RE` 一樣,接手的人容易直接拿它呼叫 `.finditer`。檔內另有一些字串常數用 `_RE` 結尾(如 `_KT_ID_RE`),所以這只是命名上的小不一致。

歸因:有證據的修復回歸

### F2 name_filter 新增的 swift 值沒寫進既有的值清單說明

severity: minor
blocking: 否

引句:「"comment_strip": "c-style", "name_filter": "swift",   # 名稱要不要照正規式跳脫看指令」

依據: file: `scripts/lumos:35499`

說明:
- 原有的值(`ident`、`regex`、`regex_tail`、`plain`)都直接代表一種跳脫方式。`_name_filter_escape` 的說明逐一列出,`_REGEX_FILTERS` 與 `_TITLED_FILTERS`(99568–99569)也按這些值分類。
- `swift` 是另一種值:要先在 `_run_cmd_expand` 看指令內容,換算成 `regex` 或 `ident`。
- 這層意思目前只寫在對照表那一行的行尾註解;`_name_filter_escape` 與 `_run_cmd_expand` 的說明都沒提到有這個值。
- 之後若有人把 profile 的 `name_filter` 直接交給 `_name_filter_escape`,會被當成不跳脫。
- 結構沒有問題,補一句說明即可。

歸因:有證據的修復回歸

我沒有跑任何實驗,也沒建立暫存目錄,所以沒有要清的東西;repo 內沒有改任何檔。

不對齊共 2 條,其中 major 0 條
