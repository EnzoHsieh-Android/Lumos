severity: minor

兩條 minor。我沒找到「筆記原文沒檔名就跳過」會漏掉改前查得到的筆記的情況：抽出的 token 都是原文的子字串，命中要求 token 與 `rps` 完全相等或與 basename 相等，測試分檔入口名也在 `bases` 裡；`_refcheck_scan` 只改狀態欄，不增減 token。

### F1 派工附筆記把「查失敗」印成「超預算沒算」
severity: minor
blocking: 否
引句:「impacts = _impact_files_rows(raw, code_files)」
file: `scripts/lumos:102770`
依據: repro: 臨時副本讓 `cmd_impact` 查到 `b.py` 時丟 `RuntimeError`，再跑 `dispatch-lens --spec P_計劃.md`
```
計劃提到並找得到的程式檔:‹src/a.py›, ‹src/b.py›;超預算沒算:‹src/b.py›
- ‹docs/x-knowledge/Systems/A.md› [直接相依]
```
失敗場景：`b.py` 是立刻丟例外，跟預算無關。`rc` 非 0、`result` 為 null、程式開不起來、整批沒圖譜，現在都進 `skipped_files`，印出來一律是「超預算沒算」。子程序的 stderr 又被 `capture_output` 丟掉，看的人會以為只是時間不夠。改前單支回非 0 是靜默當成沒節點，現在列出來已經比較好，錯的只是標籤。

建議：標籤改成「沒算到（逾時或查詢失敗）」，或把兩種原因分開列。

### F2 不帶 `--ranked` 時，`incidents_only` 那一項仍回排序版
severity: minor
blocking: 否
引句:「rc, data = _impact_one(it["file"], repo, preloaded, ranked=ranked, depth=depth, top=top, min_score=min_score,」
file: `scripts/lumos:98021`
依據: repro: `impact --files-stdin --json`（不帶 `--ranked`），同一批放 `{"file":"src/a.py"}` 與 `{"file":"src/a.py","incidents_only":true}`
```
{"file": "src/a.py", "rc": 0, "result": {"file": "src/a.py", "direct": [...], "indirect": [], "incidents": []}}
{"file": "src/a.py", "rc": 0, "result": {"file": "src/a.py", "results": [], "meta": {...}}}
```
失敗場景：同一批回兩種格式，跟計劃末輪「帶 `--ranked` 回排序版，不帶回一般版」不一致。原因是 `cmd_impact` 的條件是 `ranked or incidents_only`。這跟單支 `--file --incidents-only` 的行為相同；現有兩個呼叫端（掛鉤帶 `--ranked`、派工不送 `incidents_only`）都不受影響。

建議：在計劃與 `--files-stdin` 的 help 補一句「`incidents_only` 的項一律回排序版」。

## 計劃末輪修改逐條結論

| 項目 | 設計本身 | 程式有沒有照做 |
|---|---|---|
| 斷詞快取存全部詞，加沒加權的總詞數 | 對。欄位權重都能用二進位精確表示，先數次數再乘跟逐次累加相等 | 照做 |
| 回哪種格式照命令列旗標 | 大致對，漏寫 `incidents_only` 例外 | `ranked`、`top`、`min_score`、`depth` 都有傳；例外見 F2 |
| 輸入檢查 | 對 | 照做。清單空、缺 `file`、非 JSON、型別錯、沒帶 `--json`、與 `--file`／`--diff`／`--node` 併用都回 2；另外多擋了幾個旗標 |
| 例外只在 `--files-stdin` 那層接 | 對 | 照做。`_impact_one` 不接 `cmd_impact` 的例外，`--diff` 照舊整個失敗 |
| 先切行再轉文字 | 對 | 照做。掛鉤丟掉最後一段；派工逐行解析，半行解析不過，效果相同。新 lumos 輸出是 `ensure_ascii`，實際上不會切到中文字中間 |
| 六種沒跑成對到原因 | 對 | 讀碼逐條對過：逾時→`timeout`、開不起來→`spawn`、離開碼 3→`no_vault`、其他非 0→`rc`、0 卻少行或讀不懂→`bad_output`、單項 `rc` 非 0→`rc`。舊版退路（離開碼 2 且零行）不算失敗 |
| 派工把沒收到、`rc` 非 0、null 列為略過 | 對 | 照做，標籤問題見 F1 |
| `--file` 與 `--diff` 用法與輸出不動 | 對 | 讀碼沒看到輸出差異 |
| 新舊比對做法 | 對 | 讀 `compare-old-new.py.txt`：帶查詢詞、0 筆有分即判無效、5 個範圍、每邊一份環境。我沒有執行 |
| 量測做法 | 對 | 讀 `measure-time.py.txt`：第一父去重取 20、三個同時、42 秒、逾時收程序群組並以 42 秒計、最近 10 份計劃。我沒有執行 |

## 其他查證

- **新掛鉤配舊 lumos**：用起點提交 `c8a49eb8f` 的 `scripts/lumos` 實跑 `--files-stdin`，離開碼 2、stdout 0 位元組，會走逐支退路。舊掛鉤配新 lumos 走 `--file`，不受影響。
- **冷卻標記**：沒輪到的組不會認領；沒收到、失敗、空結果的項用自己的憑證撤掉，token 不符不刪。同批先全部認領，內層逾時仍低於外層天花板，我沒找到會把檔鎖住的正常路徑。
- **快取變舊**：`_raw_notes` 與 `_rank_docs` 掛在單次指令的 `Env` 上，我沒找到會改筆記又重用同一份 `Env` 的路徑。快取內容與查詢詞無關，鍵夠用。
- **移掉的「只有多檔清單就不輸出」判斷**：框過的段落不會以「(多檔」開頭，原本就是死碼，行為不變。
- **機械掃描的 `cmd_impact_files` 讀標準輸入**：判為誤報。下一行 `_impact_files_problem` 驗了頂層、清單與各欄型別。`payload` 內層型別錯會在單項丟例外並被接住，實跑 `query: 5` 回 `rc` 1。
- **圖譜鏡頭**：證據包雜湊相符，裡面沒有固定席節點。我自己跑了 `impact --diff` 列固定席，抽看合約行：
  - `lumos-cli-read`（search 排除 superseded）：過濾邏輯沒動，只共用斷詞快取。
  - `design-loop`、`lumos-refcheck`（G1 與 refcheck）：`_refcheck_scan` 只是抽出抽取段。
  - `節點範圍與索引守衛`（重用既有抽取）：仍是同一套抽取。
  - `bound-tests-gate`：靠反查結果算固定席，反查的命中集合不變。
  - `guard-kill`、`canary-audit`、`lumos-cli-lifecycle`、`授權與歸屬`：相關輸出、帳本、注入與授權檔頭都沒碰。
  - `測試假綠形態`：是測試寫法的合約，歸測試那一包。

我沒有跑測試檔裡的測試。臨時目錄已刪除自己那一層；repo 沒有改動，`git status` 裡的未追蹤檔在我動手前就在。
