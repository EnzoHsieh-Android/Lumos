severity: clean

不對齊共 0 條,其中 major 0 條。

**1. 分層與依賴方向:一致。**
- 改動的程式只在測試分檔和執行器。`git diff --stat 02bab7c23..6446a02f6 -- scripts skills` 只列出四支分檔加 `scripts/test_lumos.py`,沒動 `scripts/lumos`。
- 壞門檻檔測試改走既有的 `run_inproc`(`scripts/test_lumos.py:282`),它再轉到 `_cli_inproc`(`scripts/lumos_tests/test_127_contract_diff.py:179`),沒有自己另寫同程序跑法,也沒有直接呼叫 `_macrobench_*` 內部函式。
- `_cli_inproc` 的說明要求新子指令先查會不會裝訊號處理。我查了 `scripts/lumos` 裡的 `signal.signal` 位置,都不在 macrobench 那幾支函式裡,所以符合它的使用條件。
- 「列出分檔資料夾」的認法加在原有的 `_reads_suite_source`(`scripts/test_lumos.py:74`)裡,跟原本認 `_suite_text()` 一樣是字串比對,挑測試的流程(`scripts/test_lumos.py:91`)沒有另開一類。

**2. 命名與錯誤處理:一致。**
- `_mb_thr_files`、`_mb_bad_thresholds`(`scripts/lumos_tests/test_018_android_memstab.py:1088`、`:1190`)沿用同檔 `_mb_` 開頭的命名。
- `_ts_undefined_names`(`scripts/lumos_tests/test_142_secgap_diff.py:1526`)改成收 `{檔名: 原文}`、回排序過的字串清單,跟鄰居 `_ts_names_twice`(`:1624`)同一個形狀。
- 新測試 `t_tsplit_keys_suite_part_guards`(`:1495`)照鄰居的寫法:`t_tsplit_` 前綴、`[S16]` 標號、docstring 寫翻紅釘、用 `_need_src` 守門。
- 檢查訊息沿用 `S18 …` 和 `★改壞★` 的寫法。

**3. 第二種做法:沒有。**
- `symtable` 在 `scripts/lumos` 裡沒出現過,但它是標準函式庫,用來取代原本拆位元碼(`dis`)那一版,舊做法整段拿掉了,沒有兩套並存。取捨理由已寫進 `Systems/測試執行器` 的 WHY 行。
- 逐檔列分檔用 `_SUITE_DIR.glob`,跟 `t_tsplit_module_names_once`(`:1634`)相同。`test_038_dispatch_lens.py` 原本自己拼路徑,這次反而收斂到同一種。
- 取入口原文用既有的 `_ts_entry()`,沒有直接讀 `__file__`。

**圖譜固定席(只判這次改動會不會破壞宣稱的行為或合約)**
- `測試執行器`:不破壞。子集挑選只多認一種守衛,分類順序與時間上限沒動;RULE 行的改寫和程式一致。
- `測試假綠形態`(★INVARIANT★ 翻紅釘要配前置斷言):不破壞。新的挑測試守衛有查分檔數大於 100、也查確實有測試被略過;沒定義名稱的考題表先實際載入一次再判。
- `arch-alignment-lens`:不破壞,沒動鏡頭或派工的程式。
- `test-quality-handbook`:不破壞,沒動手冊或掃描器。
- `授權與歸屬`(★INVARIANT★):不破壞,沒動授權檔、白名單或主程式檔頭。
- `lumos-cli-read`(★INVARIANT★ search 排除規則):不破壞,search 程式沒動。
- `design-loop`(★INVARIANT★ 處置閘):不破壞,閘的程式沒動。
- `bound-tests-gate`(★INVARIANT★ 合約測試真跑):不破壞。改的是關鍵字子集的挑法,不是 `code-loop check` 跑合約測試那條路。
- 只列名、超出上限的那些節點:我沒有逐篇開來讀。這次沒動 `scripts/lumos`,依此推斷它們描述的產品行為不受影響。

我只讀了程式和審材,沒跑任何測試,也沒建臨時目錄,所以沒有東西要清。證據包四項都是零命中或沒檢查,沒有需要逐筆判讀的發現。
