severity: minor

**1. 分層與依賴方向:對齊。**
- 新的「碰到下一個 `@Test` 就放棄」寫在既有的 `_swift_paren_pat` 裡面(`scripts/lumos:7870`)。沒有新增函式,也沒有新的呼叫關係。
- `SWIFT_TEST_RE` 仍存成字串,由 `_profile_copy` 經 `_lazy_re` 編譯(`scripts/lumos:8133-8137`、`scripts/lumos:8973`),呼叫路徑沒變。
- 「配對不准越過某個邊界」跟鄰居是同一種做法:`JAVA_TEST_RE` 不准跨過 `;{}`(`scripts/lumos:7822`),`KOTLIN_TEST_RE` 不准跨過 `{`(`scripts/lumos:7808`)。
- 排除用的 `@(?!(?:Testing\.)?Test\b)`,同一個樣式的屬性段原本就在用(`scripts/lumos:7881` 起)。

**2. 命名與錯誤處理:大致對齊,有一處說明沒跟上(F1)。**
- 函式說明與區塊註解用 `★…★` 標重點,寫法跟 `scripts/lumos:7860-7868` 一致。
- `_name_filter_escape` 補的那句說明,跟 `_run_cmd_expand` 實際先把 `swift` 換成 `regex` 或 `ident` 的行為一致(`scripts/lumos:35535` 起)。
- 手冊把指令改成 `{LUMOS} xcodebuild-test --scheme <方案> --destination '<目的地>' --test {method}`,跟同檔的設定例一致(`skills/lumos-project-notes/reference.md:553`)。
- 沒有新增錯誤回傳或日誌路徑。

**3. 第二種做法:對齊。**
沒有引入新做法,也沒有自創工具函式。退路沿用原本的「到第一個右括號為止」那一支。新測試案例併在既有的 `t_swift_test_re_forms` 裡,用同一套 `names()` 與 `check`(`scripts/test_lumos.py:128651` 起)。

### F1 新增了放棄配對的守衛與測試,測試函式說明的翻紅清單沒有跟著補
severity: minor
blocking: 否
引句:「S8 正規式字面值有單邊括號時不會把後面的測試吞掉:」
依據: file: `scripts/test_lumos.py:128653`

這支測試的說明用「翻紅:……→ 各自紅」逐項列出哪種改壞會讓它紅。鄰居 `t_test_regex_scan_bounded` 也是這個寫法(`scripts/test_lumos.py:46133` 起)。

這次修補加了兩組斷言,守的是「拿掉 `@Test` 排除,後面的測試會被吞掉」,但清單沒有這一項。接手的人只看說明,會不知道那個排除有測試守著。在清單裡補一項即可。

歸因:有證據的修復回歸

不對齊共 1 條,其中 major 0 條
