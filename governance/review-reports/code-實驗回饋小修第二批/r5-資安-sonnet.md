severity: minor

## 逐類結論

①提示注入:只有一條 minor 推論,見 S1。
- 全形冒號和像指令的中文句子是普通可見字元。`_kill_esc` 和 `_json_text_escaped` 都不會動它們,也沒有機制能分辨。這是內容本身,不是跳脫漏洞,我不報。
- 越界帳(`--ledger`)在本 repo 沒有程式讀它。`grep` 只找到 `skills/lumos-project-notes/commands/05-設計審查迴圈.md` 的說明列,所以帳檔不會被自動接進派工詞。
- 只有 `seat-check --json` 的輸出會被編排者 AI 直接讀到。

②讀寫與執行越界:已看,無。
- 新增的 git 呼叫都沒有 shell 插值。範圍起點走 `_lens_full_sha`,它用 `--end-of-options`。
- 空樹縮寫只在字串等於 `_EMPTY_TREE_SHA` 前綴時才回固定常數,不會把外來字串送進 git。
- 沒有新的下載來源、環境變數覆蓋、密鑰或信箱。我 `grep` 了新增行,只有計劃筆記裡的公開文件網址。
- `seat-check` 讀材料前先用 `is_file()` 排除 FIFO、裝置檔和目錄。材料路徑來自派工單,是使用者自己的輸入。讀進來的內容只用來比對引句,不會輸出。

③非刻意、一步繞過的守衛:已看,無。
- 改動清單改讀位元組後,檔名能不能讓裁判檔在判斷中消失,我逐項想過。
  - `-z` 模式下 `split("\t", 2)` 處理含 TAB 的路徑是對的。
  - 路徑不再 `strip()`,所以 `scripts/hooks/pre-push `(尾端空白)不會被當成工具副本名,也不會從裁判判斷消失。它仍落在 `startswith("scripts/hooks/")`,照舊被點名。
  - 非 UTF-8 檔名經 `errors="replace"` 變成 U+FFFD。工具檔名和錨點檔名全是 ASCII,而且 `scripts/hooks/` 前綴比對不受影響,所以裁判檔不會因此漏掉。
  - 改名的舊路徑和新路徑都進 `judge`。
- `_sc_judge` 的豁免條件是「終點原封不動」且「起點那一版沒有這支檔」。我找不到使用者照常操作會一步走過去的路徑。
- 自填工具副本指紋清單(`.lumos/vendored.json`)屬刻意偽造,依規定是範圍外,不報。
- `@Config(sdk=…)` 不再算跳過候選。Robolectric 對不支援的 sdk 是讓測試失敗而不是跳過。`minSdk`/`maxSdk` 仍算候選。同一行的 `@Ignore` 仍由 `_TG_SKIP_ANN_RE` 抓到。我找不到照常寫法會意外繞過。

## S1 `--json` 與越界帳漏跳脫的字元,比文字出口少一大類
severity: minor
blocking: 否
- file: `scripts/lumos:24273`(`_json_text_escaped`)與 `scripts/lumos:27093`(`_kill_esc`)。
- 這是推論(沒有直接利用),所以封頂在 minor。
- 攻擊路徑四件:
  - 誰:被外來內容(repo 裡的筆記或程式)影響的審查席。
  - 從哪:席報告的 `引句:「…」`。
  - 送什麼:引句裡夾 U+FE0F、變體選擇符補充區(U+E0100 起)、Hangul 填充字 U+3164、點字空白 U+2800、私用區字元。
  - 拿到什麼:這段引句錨不進材料,進了 `out_of_scope`,原樣出現在 `seat-check --json` 的標準輸出和越界帳。編排者 AI 會讀 `--json`。文字出口在同樣輸入下會跳脫成 `\uXXXX`,所以這是隱形載荷的出口不一致。
- 重現(本機實測輸出):
  - 輸入含上述字元的字串,`_json_text_escaped(…, indent=None)` 得到 `{"quote": "a\u202eb\u200bc️󠄁ㅤ⠀：\u0085\u2028x\udb40\udc41"}`。
  - `\u202e`、`\u200b`、`\u0085`、`\u2028`、Tag 字元都被跳脫了。U+FE0F、U+E0101、U+3164、U+2800、U+E000 沒有。
  - 同一字串走 `_kill_esc(t, hidden=True, wide=True)` 時,以上全部成為 `\u…` 或 `\U…`。
- 限縮:
  - 編排者本來就會直接讀席報告原文,所以 `--json` 沒有開出新的資訊通道,只是同一份內容在 `--json` 少了一道標示。
  - 若要與文字出口一致,可讓 `_json_text_escaped` 另接 `_lens_hidden_char` 判定。但那函式同時給 `--template` 和 security list 用,動它要全部一起看,所以我不標為必修。
- 引句:「`_json_text_escaped(out, indent=None)`」

## 其他
- 臨時目錄 `/tmp/lumos-seat-work/code-實驗回饋小修第二批/r5-資安-sonnet` 我沒建立,沒有東西要刪。
- 材料路徑讀取的來源已看過:`materials` 可寫絕對路徑,但派工單是使用者自己的輸入,輸出只有 `resolved` 路徑和未錨定引句,沒有檔案內容。

最嚴重 severity:minor;blocking 共 0 條
