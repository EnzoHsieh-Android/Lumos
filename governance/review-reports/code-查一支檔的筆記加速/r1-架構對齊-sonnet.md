severity: major

**第一問 分層與依賴方向:對齊**

- 掛鉤 `impact-hook.py` 仍是開 lumos 子程序、讀標準輸出,沒有直呼 lumos 內部。新的 `_run_impact_files`(`scripts/hooks/claude/impact-hook.py:1070`)和舊的 `_run_impact` 放在同一層,失敗代碼沿用 `timeout`、`spawn`、`rc`、`no_vault`、`bad_output`。
- `cmd_impact_files` 放在 `cmd_impact_diff` 旁,由 `main()` 的 `impact` 分派進來。它和 `--diff` 共用抽出來的 `_impact_one`,再往下呼叫 `cmd_impact`,沒有另寫一條反查路徑。
- 派工附筆記原本就是 lumos 開子程序呼叫自己,現在只是改叫 `--files-stdin`(`scripts/lumos:102710` 一帶),依賴方向沒變。
- `_refcheck_extract` 是從 `_refcheck_scan` 抽出來的共用段,refcheck 和反查走同一支,沒有跨層。

**第二問 命名與錯誤處理:對齊**

- 錯誤訊息照同檔的 `擋下:…` 寫法。輸入不對回 2;沒有圖譜走共用的 `_no_vault_msg()`(`scripts/lumos:31115`)回 3。
- 參數互斥檢查寫在 `main()` 分派處,和 `--node`、`--worktree-nofilter` 的位置一樣。
- 找 repo 根的寫法沿用 `cmd_impact` 的就地判法(`scripts/lumos:97849`),同檔本來就各處自寫,不列。
- 新快取 `_raw_notes`、`_rank_docs` 掛在 `Env` 上,跟既有的 `_code_refs`(`scripts/lumos:992`)同一套,`from_texts` 也一併初始化,不算另一套快取。
- 反查直接讀檔、不走 `env_text`,改動前就是如此,這次只加了記住原文。

**第三問 第二種做法:有一條不對齊(F1)**

掛鉤那份讀逐行結果的程式是必要的:掛鉤是獨立檔,import 不到 lumos,而且它要分出失敗原因。lumos 裡那份 `_impact_files_rows` 就不是必要的,因為同一支檔已經有現成的讀法。

兩份對沒寫完的尾行處理略有不同:掛鉤直接丟掉(`[:-1]`),lumos 端靠解析失敗來略過。協定結果一樣,不另列。

### F1 lumos 裡另寫了一支讀逐行 JSON 的程式
severity: major
blocking: 是
引句:「for i, ln in enumerate((raw or b"").split(b"\n")[:len(files)]):」
file: `scripts/lumos:98612`
依據: file: `scripts/lumos:87416`

⚠ 嚴重度請編排者覆核。

- **既有做法**:`_drift_jsonl_parse` / `_drift_jsonl_iter` 就是「位元組進、只在 `\n` 切行、壞行和非物件略過、回 dict」。名字帶 `_drift_`,但帳檔以外那幾本帳的讀者也走它(見 `scripts/lumos:4213`、`scripts/lumos:25627` 的註解)。
- **新寫的**:`_impact_files_rows` 自己切行、自己 `json.loads`、自己接例外、自己判是不是 dict。
- **能不能直接換**:可以。它用 `errors="replace"` 解碼,停在中文字中間的半行解析失敗、被略過,前面完整的行不受影響,docstring 擔心的整段丟失不會發生。
- **要改的地方**:現成那支會略過壞行,所以不能再按行號對位,要改成按 `row["file"]` 對回 `files`。例如先做 `{r.get("file"): r for r in _drift_jsonl_parse(raw)}`,再逐支取 `rc == 0` 且 `result` 是物件的那筆。
- **判 major 的理由**:派工詞把「另一套讀逐行 JSON 的方式」列為第二種做法。反方理由是這段很短,現成那支又掛著帳檔的名字;若編排者認為它只算帳檔專用,可降為 minor。

不對齊共 1 條。

我沒有改任何檔,也沒有跑測試;自己那層臨時目錄已照指定指令刪除(本次沒有用到它)。
