severity: major

**1. 分層與依賴方向:對齊**

- `cmd_xcodebuild_test` 接在 `cmd_xcodebuild_sarif` 後面(`scripts/lumos:89954`),不載知識圖譜。解析器註冊、`HELP_WHEN`、`main` 分派的擺法跟其他轉接指令一樣(`scripts/lumos:117003-117019`、`117567-117575`)。
- 子程序環境沿用 `_git_foreign_env`。暫存資料夾用 `mkdtemp`、`_isolated_worktree_sweep` 加 `finally` 裡的 `rmtree`,跟 C# 結果夾同一套。
- `_XCT_ENV_MISSING` 的欄位形狀跟 `_AGP_DEVICE_MISSING` 一致,並掛進同一張 `_ENV_MISSING_EVIDENCE`。`_run_no_result` 也是在既有判讀裡加一支。
- `{LUMOS}` 抽成 `_lumos_token_value` 和 `_token_quoted_alone`,整專案檢查與測試指令共用,沒有另寫第二份。
- S25 的寫法(`section`、`不適用`、`warn_soft`、例外接法)跟 S23、S24 一致。

**2. 命名與錯誤處理:大致對齊**

- `_xct_*`、`_XCT_*` 的命名比照 `_xcb_*`、`_XCB_*`。
- 失敗訊息沿用「擋下:」開頭、寫到標準錯誤、rc 2。外來文字過 `_kill_esc`。
- `TEST_PROFILES` 的欄位沒有增減。
- 不一致的地方是 JSON 的引入方式(F2)。

**3. 第二種做法:不對齊**

有一條主要的(F1),另有三條較輕的(F2 到 F4)。

### F1 舊版 Python 載入的問題另用了一套「依版本改寫 pattern」的寫法
severity: major
blocking: 是
引句:「SWIFT_TEST_RE = re.compile((lambda p: p if sys.version_info >= (3, 11) else re.sub(r"(?<=[+*])\+", "", p))(」
依據: file: `scripts/lumos:8957`

- 專案已有明寫的慣例(`scripts/lumos:8954-8965`):佔有式量詞的正規式不在模組載入時編,一律寫成 pattern 字串,經 `_lazy_re` 第一次用到才編。`_C_STRIP_PAT`、`_SO_ZH_NUM_PAT`、`_TG_CONST_PAT` 都照這樣寫。
- 這份 diff 改成在模組層直接編譯,舊版則用另一支正規式把 `+` 剝掉。結果舊版與新版跑的是兩支不同的 pattern。
- 守衛 `t_lumos_module_level_regex_loads_on_old_python`(`scripts/test_lumos.py:101650`)的第 ② 項會掃載入後的模組層 `re.Pattern`。
- ⚠ 交編排者確認:我沒有跑這支測試,但用同樣的剖析邏輯載入現在的 `scripts/lumos`,違規清單是 `['SWIFT_TEST_RE']`,所以它應該是紅的。

### F2 新函式靠檔案後段的模組層 `import json`,鄰居是函式內自己引入
severity: minor
blocking: 否
引句:「doc = json.loads(Path(path).read_text(encoding="utf-8"))」
依據: file: `scripts/lumos:89875`

`_xcb_read_results`、`_xcb_write`、`_dotnet_sarif_known` 都在函式內寫 `import json`。`_xct_read_json` 和 `_xct_summary` 直接用 `json`,靠的是約 90632 行、testmap 段落的模組層引入。執行得到,但那一段一搬走就會壞。

### F3 「這台有沒有 Xcode」出現兩種判法
severity: minor
blocking: 否
引句:「for argv in (["xcodebuild", "-version"], ["xcrun", "--find", "xcresulttool"]):」
依據: file: `scripts/lumos:89911`

- 鄰居 `_xcb_refuse` 用 `shutil.which` 判,新的 `_xct_xcode_missing` 改成實際叫一次。
- 新做法有實測理由(只裝命令列工具時 `which` 會誤判為有),但 `xcodebuild-sarif` 那邊沒跟著改。
- ⚠ 交編排者決定:要不要讓兩支共用這一支。若照「第二種做法」嚴格算,可升為主要等級。

### F4 名稱跳脫方式改由指令字串推斷,蓋過平台設定的 `name_filter`
severity: minor
blocking: 否
引句:「if name_filter == "ident" and _SWIFT_TEST_CMD_RE.search(cmd):」
依據: file: `scripts/lumos:8115`

- 既有做法是由 `TEST_PROFILES` 的 `name_filter` 欄位決定跳脫方式,呼叫端傳進 `_run_cmd_expand`。
- 這裡在展開函式內看指令字面,把 `ident` 改成 `regex`,所以讀 profile 欄位的其他地方看到的仍是 `ident`。
- ⚠ 同一個 `swift-xctest` profile 要涵蓋 `xcodebuild` 和 `swift test`,單靠欄位分不開,可能是刻意取捨。

附註:`.warming` 鎖檔現在已經不存在,我沒有動它。我沒有建立實驗目錄,所以沒有東西要刪,repo 內容也沒改。

不對齊共 4 條,其中 major 1 條
