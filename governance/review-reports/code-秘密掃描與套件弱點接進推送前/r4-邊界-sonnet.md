severity: major

審查範圍:修補差異(程式、測試與合約兩份)和完整改動裡被修補碰到的函式。我用 gitleaks 8.30.1 真跑了邊界輸入,也對修補做了變異檢查。找到一條 major(新測試吃掉自己 98% 的超時餘裕)和一條 minor(`budget` 鍵打錯不出聲)。

### C1 新測試 `t_secret_scan_untooled_refs_free` 跑 175.3 秒,逼近 180 秒上限
severity: major
blocking: 是
引句:「rc, out = _ss_run(root, *_ss_push(root, ref=f"refs/tags/t{i}", tip="main", state=st), helper=helper)」
重現:在修後版本的複本裡跑 `env -u FORCE_COLOR python3.14 scripts/test_lumos.py -k t_secret_scan_untooled_refs_free`。
- 4 條斷言全過,但執行器印出 `175.3s t_secret_scan_untooled_refs_free (餘裕 1x) ⚠ 餘裕不足 3 倍`。
- 它在迴圈裡逐一開 100 個真的 lumos 程序,每個約 1.75 秒。
- 我另一次跑變異檢查時,同一條路徑超過 180 秒被判 `✗ TIMEOUT t_secret_scan_untooled_refs_free: 超過 180s 未結束`。那次變異只改了 `_ss_scan` 裡 `ctx["t_tool"]` 那兩行,而這個測試的 ref 走不到那兩行,所以每個 ref 的成本沒變。
- 測試總檔預設切 4 片並行,比我單跑更慢,因此 CI 上可能因逾時紅掉。這會擋住推送前的閘和 PR 的 CI。

⚠ 機器當時還有別的席在跑,慢多少我量不出。所以我把「會紅」記成有一次逾時為證,不是穩定重現。
歸因:有證據的修復回歸。這支測試是這一輪修補才新增的。修前版本沒有它,沒法跑修前對照。

### C2 `secret_scan` 段裡寫 `budget` 完全不出聲
severity: minor
blocking: 否
引句:「                  if k != want and (k.lower() == want or _levenshtein_le1(k.lower(), want)))」
重現:`.lumos/config.json` 寫 `{"secret_scan":{"gate":"block","budget":30}}`,手動跑 `lumos secret-scan --diff A..B`。
- 輸出沒有任何提醒,時間上限照預設 60 秒。
- 對照:`budgetSec` 和 `gates` 會被抓到。
- 第 3 輪改用只差一個字的判準後,「少了 `_sec`」這種自然的寫法掉出範圍。
- 後果只是逾時訊息會叫人調 `budget_sec`,出路還在,所以只算 minor。
歸因:未判定。兩個版本的行為都有跑,但修前的判準是 `difflib` 比值 0.75。我沒實測修前對 `budget` 是否出聲,所以不判回歸或原有漏查。

### 三問的答覆

①原問題的修復效果有什麼行為證據?
- G1(補掃預篩):
  - 真 gitleaks 跑 `t_secret_scan_multiline_real_generic_key`、`_k8s_secret`、`_pem_body`、`_body_swapped`,結果是 12 條斷言全過(`t_secret_scan_multiline_body_swapped` 單獨量)。
  - 我另外造了 3000 個提交、50 支檔、每個檔有 30 行亂數內容。修前 4.1 秒,修後 8.4 秒,大約兩倍。這是拿掉預篩的預期代價,隨檔案數線性成長,沒看到平方級。
- G2/G3(叫工具前不吃預算):
  - 我自己造的設定是 `budget_sec` 5、30 個 tag 指向遠端已有的提交、共用同一支狀態檔。每個都是「沒有要掃的」,已用秒數為 0.0。
  - 之後真有秘密的 ref 照擋,已用秒數 0.23。
  - 變異檢查:
    - `_ss_spent` 改成永遠回 0,`tool_refs_share_budget` 紅 6 條。
    - `_ss_git_gone` 的判斷改成永遠真,`too_long_not_timeout` 紅 2 條。
    - 改成永遠假,同一支測試也紅 2 條。
- G4(區間索引):`_ss_overlaps` 拿掉空索引判斷後,`([], [])` 這種空索引走 `bisect` 仍回否,結果正確。
- G5(設定鍵提醒):
  - 7 種設定手跑,`secretScan`、`SECRET_SCAN`、`Gate`、`budgetSec`、`gates` 都有提醒。
  - 變異檢查:拿掉 `.lower()`,`config_key_hint` 紅 2 條。
  - 例外是 C2。
- G6(遠端名含萬用字元):
  - `t_secret_scan_remote_name_glob` 6 條斷言過,涵蓋 `o*`、`o?`、`o[x]`、`o\x`。
  - 我沒有獨立變異檢查拿掉萬用字元判斷。
- G7(合併命中判重改用集合):
  - 我的變異只做了一半,把集合換成清單、`.add` 沒改,測試因 `AttributeError` 紅,不是有效的行為變異。
  - 所以沒有獨立證明該測試抓得到平方級回退。

②修補處的正常、錯誤與相鄰呼叫路徑是否仍成立?
- 預選的保持行為案例 `push_excludes_remote_commits`、`key_stable_and_content_bound`、`never_prints_secret`、`multiline_body_swapped`,在修後版本全過(6、13、6、12 條)。
- 邊界輸入全跑過,修前修後結果相同:
  - 檔名含換行、反斜線、`-` 開頭、中文、200 字元、`[x]/f*.txt`、`node_modules/`,以及非 UTF-8 的檔名(在 macOS 上走 `k/blob` 備援,Linux 沒試)。
  - 範圍 `A..0000…`:掛鉤在刪除 ref 時已跳過,直接呼叫會得到「沒掃」。
- 沒碰到:Linux 非 UTF-8 檔名、單次 `git` 查詢真的超過 20 秒、百萬級提交數。

③新發現在修前、修後各是什麼結果?
- C1:修前版本沒有這支測試,所以沒有修前對照,歸因寫「有證據的修復回歸」。
- C2:修前沒實測,見 C2 的歸因。

未驗範圍:
- Linux 行為。
- 工具輸出的時間前綴、色碼和 `StartLine`/`EndLine` 為 0 的命中:這輪修補沒碰,我沒再獨立造輸入。
- 圖譜鏡頭:「這次新增的殘留」段在派工詞裡寫「算不出來」,我也沒去翻 `governance/residual-index.json` 與 `docs/.governance-log.jsonl`,所以殘留的逐條問答沒答。
- 固定席的節點筆記沒有逐篇對照。
- pitfalls:7 條 `pitfalls-builtin` 都是「檔案 handle 有沒有 with 或確定 close」,命中的 `open` 全在 `with` 裡或是 `with open(...)` 的建檔寫法,判誤報。5 條 ruff 複雜度告警是既有的放行項。

我已按編排者給的字面指令刪掉自己的暫存層。

severity: major
