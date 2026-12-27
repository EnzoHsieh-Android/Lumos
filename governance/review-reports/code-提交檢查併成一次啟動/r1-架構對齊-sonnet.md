severity: minor

### F1 測試讀上線點字樣常數,沒用鄰居的「載入模組取屬性」做法

severity: minor

blocking: 否

引句:「marks = {n: _cb_re.search(rf'^{n} = "(.+?)"', src, _cb_re.M)[1] for n in」

依據: file: `scripts/lumos_tests/test_030_note_wording.py:732`

- 位置:`scripts/lumos_tests/test_commit_batch.py:440` 的 `_cb_table_problems`。
- 既有寫法:要主程式的常數時,用 `_load_lumos_inproc()` 載入模組再讀屬性。例子是 `test_030_note_wording.py:732-733` 和 `test_new_project.py:1217` 的 `m._SLOTS_GOLIVE_MARK`。
- 這次寫法:讀主程式原文,用正規式抓 `^名字 = "…"`。
- 影響:常數哪天換成單引號、拼接或加型別註記,這裡會丟 `TypeError`,其他讀屬性的測試照常。結構沒有錯,改成讀屬性即可。

### F2 掛鉤新增的兩句告知沒有用「提醒:」開頭

severity: minor

blocking: 否

引句:「echo "併跑沒有啟動(離開碼 $_rc),這次改成一道一道跑,檢查一道都不少" >&2; _batch="" ;;」

依據: file: `scripts/hooks/pre-commit:329`

- 位置:`scripts/hooks/pre-commit:317`;同型的還有第 296 行「照 LUMOS_COMMIT_SEQUENTIAL 的設定…」。
- 既有寫法:掛鉤裡不擋人的告知用「提醒:」開頭(`pre-commit:329`、`pre-push:393`、`pre-push:483`),擋下的用「擋下:」。
- 這次寫法:兩句都沒有前綴。這次新增的擋下訊息有照慣例用「擋下:」。
- 補充:計劃和測試逐字比這兩句(`_CB_SEQ`、`_CB_FELL`),要改得一起改。

### 三問

**1. 分層與依賴方向:對齊。**
- 掛鉤只負責呼叫和收結果,各道檢查的判定仍在 `scripts/lumos`;主程式不反過來讀掛鉤,清單由掛鉤經描述子遞進去。
- 啟動 `commit-checks` 沿用 `_lumos_py314` 叫 `python-path` 的同一個寫法(`"$_LUMOS_ANY_EXE" ${_LUMOS_ANY_ARG:+…}`)。版本判斷仍交給主程式。
- 子程序從 `_cli` 往下走平常的 `main()`,沒有繞過指令分派直接呼叫各個 `cmd_*`。

**2. 命名與錯誤處理:大致對齊,有上面兩條 minor。**
- `commit-checks` 的命名跟 `python-path`、`hook-api` 一致,也登記了 `HELP_WHEN` 和 `add_parser`。
- 掛鉤函式沿用 `_lumos_` 前綴,主程式函式用 `_commit_checks_` 前綴。
- 「被訊號 N 結束」沿用既有措辭。
- `_commit_checks_say` 直接寫位元組、不用 `print(file=sys.stderr)`,docstring 有寫理由(檔名可能不是 UTF-8),不列。

**3. 有沒有第二種做法:沒有達到 major 的。**
- **在 `_cli` 開頭分派**:跟 `python-path`、`hook-api` 在 `main()` 分派不同(`scripts/lumos:122728-122734`)。設計審第一輪已提過並裁為「寫理由,生成器一起剝」(`r1-intake.md` 的「分派放在 _cli」列)。diff 照做:`_cli` docstring 寫了理由,`main()` 裡另留擋下分支。不重開。
- **精簡版剝除**:沿用既有的 `_FULL_ONLY` begin/end 記號表(`scripts/slim-gen.py:302-308`),沒有另寫一套。
- **`os.fork` 與管道**:`scripts/` 產品碼沒有先例。要重用已載入的主程式就需要它,屬必要的新機制。
- **訊號處理**:母程序不接手訊號,沒有另寫一套安裝與還原的 helper。
- **檢查清單**:併跑和一道一道跑共用同一份表,沒有兩份清單。
- **測試檔**:不帶編號的 `test_commit_batch.py`、`_cb_` 前綴、用 `_SrcOnly` 跳過 Windows,都有鄰居先例。

**pitfalls 的四條檔案 handle(E8dc08cf51d62、E8bbbfa3a9ce0、Ec9f29fb53050、E20d53cc68137)**:寫法上沒有問題。
- 第 123367 行的空裝置描述子 `dup2` 後立刻關閉。
- 第 123389、123427、123432 行都用 `with open(…)`。

誤報: E8dc08cf51d62, E8bbbfa3a9ce0, Ec9f29fb53050, E20d53cc68137 理由:四處的描述子都有關閉。

本席只讀碼比對,沒有跑測試或實驗。

不對齊共 2 條,其中 major 0 條。
