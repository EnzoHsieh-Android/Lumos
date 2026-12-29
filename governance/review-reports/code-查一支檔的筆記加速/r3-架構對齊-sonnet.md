severity: clean

**1. 分層與依賴方向:對齊**

- **`cmd_impact_files`**:放在 `cmd_impact_diff` 旁,照 `cmd_impact_*` 的命名與分派方式接在 `main()` 的 `impact` 分支。兩者都透過新抽出的 `_impact_one` 呼叫 `cmd_impact(preloaded=…)` 並接住它印出的 JSON,原本 `--diff` 就是這個做法(`scripts/lumos:97831`、`scripts/lumos:98608`)。
- **掛鉤端**:`impact-hook.py` 仍只用子程序叫 `lumos`,沒有載入主程式,沒有跨層直呼。
- **設計審鏡頭**:`cmd_dispatch_lens_spec` 仍開子程序跑自己,只是改成一次查多支檔。
- **反查**:`_impact_reverse_lookup` 改呼叫抽出來的 `_refcheck_extract`,跟 `_refcheck_scan` 共用同一段抽取,沒有另寫一套。

**2. 命名與錯誤處理:對齊**

- **訊息與離開碼**:輸入錯誤印「擋下:…」到標準錯誤、回 2;沒有圖譜走既有的 `_no_vault_msg()`(`scripts/lumos:31115`)、回 3。跟 `cmd_impact` 一致(`scripts/lumos:97831` 起)。
- **例外類型**:解 JSON 接 `(ValueError, RecursionError)`,跟 `_drift_jsonl_iter` 一致(`scripts/lumos:87424` 起)。
- **找 repo 根**:`cmd_impact_files` 往上找 `.git` 是內嵌寫法,專案原本就在多處內嵌同一個迴圈(`scripts/lumos:97848`、`:97059`、`:51953`),沒有現成的共用函式可用。
- **掛鉤的失敗代碼**:`timeout`、`spawn`、`rc`、`bad_output`、`no_vault` 沿用 `_run_impact` 的同一組(`scripts/hooks/claude/impact-hook.py` 的 `_run_impact`)。

**3. 第二種做法:沒有引入**

- **讀逐行 JSON**
  - 主程式端直接重用 `_drift_jsonl_parse`(`scripts/lumos:87416`)。
  - 掛鉤端那份自己讀是必要的。掛鉤是獨立檔、載不到 `lumos`;它還要逐行對上送出去的檔、分辨每行的 `rc`,並丟掉逾時時的半行。
  - 其他掛鉤也是各自解析子程序輸出(`scripts/hooks/claude/dispatch-lens-hook.py:359`、`scripts/hooks/claude/check-graph-sync.py:414`)。
- **快取**:`_raw_notes`、`_rank_docs` 跟既有的 `_code_refs` 一樣掛在 `Env` 上,`__init__` 與 `from_texts` 兩處都有初始化。`_raw_notes` 與 `env_text` 讀法不同(容錯解碼),這是反查原本就有的讀法,這次只是加了快取。
- **假時鐘**:`_ib_clock` 用 `patch.object(time, "monotonic", …)`,跟 `scripts/lumos_tests/test_025_impact_diff.py:916` 是同一個機制。差別只在它是「真時間加偏移」,既有的是固定值;`scripts/lumos_tests/test_041_probe_boundary.py:1894` 也有按需要自訂時鐘函式的寫法。不算另一套做法。
- **`_ib_hook`**:沿用既有的 `patch.object` 與 `_load_hook_mod` 載入掛鉤的方式。

我只做了靜態對照,沒有跑測試,也沒有建立任何臨時目錄或改任何檔。

不對齊共 0 條
