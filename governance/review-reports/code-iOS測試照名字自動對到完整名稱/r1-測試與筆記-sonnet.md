severity: major

派工列的子集在未改動的複本上全綠:`t_xcodebuild_test_` 105 過、`t_run_cmd_lumos_token` 10 過、`t_swift_test_` 51 過;另外兩組的尾端輸出沒有完整保留,但改壞實驗裡 `t_swift_init_run_cmd` 是 16 過、0 敗。`FORCE_COLOR=1` 下 `t_xcodebuild_test_not_run` 與 `t_run_cmd_lumos_token` 也綠。假的 xcodebuild 靠 PATH 蓋過真的,讀下來不需要裝 Xcode;我沒有在 Linux 上實跑。改到的兩支舊測試(初始化指令的預期)是跟著設計改,沒有放寬掉原本守得住的東西。

### F1 多行或超過一千字的原始字串引數,以前認得、現在認不得,沒有測試抓到

severity: major
blocking: 是
引句:「('@Test(#"a "b" ("#) func j() {}', "j")」
依據: repro: 在複本載入主程式,拿舊樣式與新樣式比同兩段輸入

```
'@Test(arguments: [#"""\n{"a":1}\n"""#]) func multiRaw(s: Strin' new= [] old= ['multiRaw']
'@Test(arguments: [#"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa' new= [] old= ['longRaw']   (原始字串 1100 字)
```

- **原因**:`_SWIFT_STR`(`scripts/lumos:7864`)的原始字串那一支是 `\#++"[^\n]{0,1000}?"\#+`,不跨行、限一千字。
- **失敗場景**:用多行原始字串放 JSON 樣本的 `@Test(arguments:)` 是常見寫法。綁了這種測試的既有合約,升級後會被說成不是真的測試。
- **測試缺口**:S8 的測試只有單行、很短的原始字串。
- **文件不一致**:計劃〈不做〉列的認不得寫法沒有這兩種。問題單寫「原本認得的一個沒少」只在那批語料上成立。

### F2 驗證紀錄說〈測試棧 profile〉已講到轉接指令,實際那一段沒改

severity: major
blocking: 是
引句:「手冊的 iOS 設定例(用 JSON 解析過)、〈測試棧 profile〉、子命令全覽、安裝維運那張表、架構說明的命令數(116)與轉接指令名單,都講到轉接指令。」
依據: file: `skills/lumos-project-notes/reference.md:717`

- **實查**:`sed -n 717p skills/lumos-project-notes/reference.md | grep -c 'xcodebuild'` 印 `0`。`git diff -U0 ea74fa07e HEAD` 對這支檔的改動段落在 85、121、553、555、560、1362 行附近,沒有 717。
- **失敗場景**:條款 S9 明列這一段要講到轉接指令。它是人工驗收,只靠這篇紀錄背書;紀錄說做了,之後不會有人再核。讀者查 `swift-xctest` 的 profile 說明時看不到轉接指令。

### F3 初始化給的預設指令從沒真的餵給轉接指令,指令寫壞測試照綠

severity: major
blocking: 是
引句:「check("①測試指令是轉接指令、結尾用 {method},沒有要人填的測試模組與類別"」
依據: repro: 在複本改 `scripts/lumos` 的 `_SKELETON_RUN_CMD["swift-xctest"]`,跑 `-k t_swift_init_run_cmd` 與 `-k t_init_writes_config_skeleton`

```
拿掉 --destination 值外面的單引號:  16 passed, 0 failed / 8 passed, 0 failed
多塞不存在的旗標 --sdk iphonesimulator:16 passed, 0 failed / 8 passed, 0 failed
```

- **失敗場景**:新 iOS 專案照 `init` 填好方案與模擬器名,每一次都回「沒跑成」(少了引號時 `iOS Simulator` 會被拆成兩個詞)。
- **測試缺口**:斷言只看子字串與開頭結尾。缺一條:把佔位字填好、切詞後交給參數解析,確認收得下。

### F4 認測試樣式的修飾詞清單刪掉大半,測試照綠

severity: major
blocking: 是
引句:「("@Test static func s() async throws {}", "s"), ("func `testRaw x`() {}", "testRaw x")」
依據: repro: 在複本把 `(?:public|package|open|private|internal|fileprivate|static|class|final|mutating|override|` 換成 `(?:private|static|final|`,跑 `-k t_swift_test_` 與 `-k t_swift_discovery`

```
t_swift_test_: rc=0 51 passed, 0 failed
t_swift_discovery: rc=0 3 passed, 0 failed
```

- **失敗場景**:`@Test mutating func`(結構型測試套件常見)、`@Test public func`、`@Test internal func` 從此認不得。這些舊樣式本來認得,綁它們的合約會被擋。
- **測試缺口**:`public` 只出現在大輸入的計時案例,那裡不比對結果。

### F5 健檢漏看多平台的 run_cmd,測試照綠

severity: minor
blocking: 否
引句:「check("S6 健檢也看模組指令表,而且只點名那一列"」
依據: repro: 在複本讓 `_doctor_lumos_token_lines` 在多平台時不收平台的 `run_cmd`,跑 `-k t_run_cmd_lumos_token`,得 `10 passed, 0 failed`

多平台案例裡的 `run_cmd` 是寫對的,只有模組指令表那一列包了引號。所以多平台設定把 `'{LUMOS}'` 寫在 `run_cmd` 時,沒有任何案例守著健檢會點名。

### F6 支數那一行印「選到幾支」還是「通過幾支」,沒有斷言

severity: minor
blocking: 否
引句:「check("S2 平行跑時 Xcode 不印支數 → 自己印一行,合約測試閘認得"」
依據: repro: 在複本把 `rc, why, res[0]["passedTests"] if res else 0` 換成 `rc, why, len(picked)`,跑 args、exit_codes、not_run、selects 四支,全綠(7、6、59、14 過)

條款與註解都說 N 是結果檔的通過數,但所有案例裡兩個數字相等。缺一個通過數大於選到支數的案例。

### F7 暫存資料夾寫不進去那條路沒有測試

severity: minor
blocking: 否
引句:「check("S13 失敗也不留", left == ["lumos-xctest-new", "other-old"], left)」
依據: repro: 在複本把 `except OSError as e:` 那一支改成接 `ImportError`,跑 `-k t_xcodebuild_test_not_run`(59 過)與 `-k t_xcodebuild_test_tempdir`(3 過)

改壞後,磁碟滿或暫存區不可寫會噴追蹤訊息並回 1,沒有固定開頭。規格閘會把它當成紅燈放行,違反「其餘一律回 2」。

### F8 「真的失敗照舊算抓到」那一例,假輸出跟預期值表不一樣

severity: minor
blocking: 否
引句:「("真的失敗", "swift-xctest", "sys.exit(65)", "killed")」
依據: rule: 預期值表 S11 第二列寫「壞法那次結束碼 65,輸出有 `testPay` 與 `failed`」

這一例實際印的是「testPay skipped」與「1 test skipped and 0 failures」,沒有 `failed`。它斷言的「抓到了」靠的是「0 failures」含 FAIL,正是設計要排除的弱證據形狀。表上那一列等於沒有對應的斷言。

### F9 停用測試問題單說用轉接指令就不受影響,漏了帶參數的例外

severity: minor
blocking: 否
引句:「[不適用:測試指令用 lumos xcodebuild-test,它讀結果檔、同名的每一支都通過才回成功]」
依據: rule: 計劃〈不做〉寫「帶參數的測試只有部分輸入跳過或標成已知問題時,照樣算通過」

讀者照這句會以為改用轉接指令後,跳過一定擋得住。帶參數測試的部分輸入跳過仍會判綠。手冊與驗證紀錄有寫這個例外,問題單沒有。

我的臨時目錄 `/tmp/lumos-seat-work/code-iOS測試照名字自動對到完整名稱/測試與筆記-sonnet` 已照指定指令刪掉,repo 沒有改動。
