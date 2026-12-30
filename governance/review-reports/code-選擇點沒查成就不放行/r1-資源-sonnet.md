severity: major

### F1 指到 repo 外的連結,讀取沒有時限、沒有大小上限,也不看略過目錄
severity: major
blocking: 是
file: `scripts/lumos:113143`
引句:「got = set().union(*(_test_methods_in(x, prof) for x in _walk_test_files(full, prof)))」
依據: repro: 暫存 repo 放一個提交進去的連結 `node_modules -> ../out`(`out` 裡有 20 支小測試檔和一支 300MB 的 `BigTest.kt`),把 `_walk_test_files` 每支放慢 0.2 秒,再跑 `_ChoiceRefTests(d, HEAD, plats, {'app': {'t_gone'}}, time.monotonic()+1.0).run()`
```
預算 1.0 秒,實際 4.7 秒,沒丟例外;outside=['node_modules'] big=[] peakRSS=691MB 單檔上限=4MB
```
- **走到哪一段**:`run()` 對每個指到 repo 外的連結呼叫 `read_outside`。目標是資料夾時,整棵走完、每支測試檔整份讀進記憶體。
- **沒有時限**:這一段完全不看 `self.deadline`。
- **沒有大小上限**:4MB 上限只套在「連結直接指到單一檔」那一支;資料夾裡的 300MB 檔照讀,也不列進 `big`。
- **不看略過目錄**:連結自己叫 `node_modules`、`build`、`vendor` 也照跟。repo 內的路徑由 `usable()` 用 `CODE_SKIP_DIRS` 擋掉,這裡沒有擋。
- **觸發條件比想像寬**:`names` 收的是所有計劃(不論狀態)寫過的測試名。任何一份舊計劃留著一個已經不在的測試名,`missing()` 就一直非空,之後每次走到守的測試這一步都會走這些連結。平台根是 `.` 時,repo 任何位置的對外連結都算在內。
- **後果**:連結指到上層目錄、SDK 或大型建置目錄時,推送卡住或吃光記憶體,沒有「沒查成」訊息可走。規格寫這一步有自己的 30 秒時限,而且每一步都有時限。

### F2 「退回逐檔合計最多 60 秒」實際是每個語言各 60 秒
severity: minor
blocking: 否
file: `scripts/lumos:110863`
引句:「res, bad = _choice_scan_each(exe, cfg, tmp, names, texts, (deadline if each is None else time.monotonic() + _CHOICE_EACH_TOTAL), timeout, lang, each)」
依據: repro: 把 `_CHOICE_EACH_TOTAL` 調成 2、整批掃描換成回 None、單檔掃描換成睡 0.5 秒,三個語言各叫一次 `_choice_scan(..., each=10.0)`,每次 20 支檔
```
EACH_TOTAL=2 秒,三個語言退回逐檔共 6.2 秒
```
`_CHOICE_EACH_TOTAL` 的註解寫「那一段合計最多這麼久」。實際上每次 `_choice_scan` 都重新起算,三個語言都退回逐檔時最久是 180 秒,不是 60 秒。挑壞法那一段的 60 秒才是真的全部語言共用。

### 鏡頭三問的其他結果(沒有另列發現)
- **子程序與暫存**:ast-grep 走 `_lint_wait`,逾時、例外、Ctrl-C 都會收掉整組;掃描暫存用 `TemporaryDirectory`。守的測試那一段不寫暫存。新加的 `run()` 只接 `Exception`,Ctrl-C 照常往上丟。
- **合成輸入實測**(`_ChoicePushRun.run`,Kotlin,沒有計劃,最後因無規格擋下):
  - 300 支小檔 2.2 秒。
  - 3000 支小檔 5.3 秒、117MB。
  - 300 支 × 約 1000 行(15 萬個判斷行)50 秒、806MB,全部查了。
  - 這幾組都沒有因時限誤擋。
- **照訊息分幾次推**:讀 `_push_range_start`,既有分支以遠端舊值為起點,分次推確實會縮小範圍。
- **各預算加總**(照常數推算,沒實測):範圍、要求判定與掃描 30 秒,讀帳 30 秒,三語言對照樣本約 60 秒,逐檔退回 3×60 秒,挑壞法 60 秒,重驗約 70 秒,放行檔與守的測試各 30 秒,最壞約 8 分鐘。F1 那一段不在裡面,沒有上界。

### 固定席筆記與證據包
- **`bound-tests-gate`、`guard-kill`(帶合約)**:我這一包沒改合約測試的挑選與執行,也沒改 `guard kill` 的回傳碼與 JSON 輸出。就資源面看不影響。`pre-push` 本身的改動不在我這包,沒有細審。
- **`lumos-cli-lifecycle`、`lumos-cli-read`**:沒碰 re-inject 與 `search` 的濾網,不影響。
- **`測試假綠形態`**:這條管的是測試怎麼寫,我這包是主程式,不涉及。
- **`測試執行器`、`pitfalls-code-loop`**:我這包只改到「測試用環境變數只有執行器認」這類讀法,資源面沒有影響。
- **`code-loop守衛main-direct盲區`(事故)**:牽連的是掛鉤的範圍判定,不在資源鏡頭內,沒有判。
- **其餘只列名的節點**:沒有逐篇打開。
- **新增殘留**:沒有新增。`f56fbe08d2b7..HEAD` 的 `governance/residual-index.json` 沒有差異,`docs/.governance-log.jsonl` 的差異裡 `residual-ask` 是 0 行。
- **證據 `Ecb762a4d1c3a`(`scripts/lumos:49069`,資源)**:那是 `_confirm_tty_open`。這次只把讀 `LUMOS_TTY` 改成 `_env_test_only`,開檔方式沒變,沒有新的資源洩漏。

最高等級:major
