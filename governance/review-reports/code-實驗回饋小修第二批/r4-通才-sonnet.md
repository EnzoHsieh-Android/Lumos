severity: minor

我照八個角度讀了 r4 修補差異(`r4-repair-review.patch`)和 `cmd_seat_check` 全函式,沒有找到 blocking 級的問題。固定席節點(`design-loop`、`bound-tests-gate`、`guard-kill` 等)的鏡頭檔我也逐條對過,理由在文末。

我跑了 `-k seat_check`(223 過 0 敗)和 `-k roster`(89 過 0 敗)。另外手動驗了兩件事:

- 把 `lens` 巢狀 50 到 3000 層,`--json` 與文字輸出都是 rc0,`json.dumps` 沒有遞迴崩潰。
- seat-check 的 11 個寫出點(stderr 3、文字 5、`--json` 2、`--ledger` 1)都有測試個別覆蓋。

## G1 `--json` 與 `--ledger` 改成 ASCII 跳脫後,中文路徑與引句全成 `\uXXXX`,而且被測試釘死
severity: minor
blocking: 否
file: `scripts/lumos:40021`(`--ledger` 寫入)、`scripts/lumos:40026`(`--json` 輸出);`scripts/test_lumos.py` 的 `t_seat_check_lone_surrogate` 用 `so.isascii()` 和 `text.isascii()` 釘住這個行為。

**失敗情境:** 這個 repo 的材料路徑和引句幾乎都是中文(例如 `governance/review-reports/code-實驗回饋小修第二批/...`)。我用材料 `材料.md` 跑 `seat-check ... --json --ledger led.jsonl`,實際輸出是:
- `--json`:`"unreported": ["\u6750\u6599.md"]`、`"out_of_scope": ["\u9019\u53e5\u8a71..."]`
- 帳檔:`{"round": "r1", "seat": "x", "quote": "\u9019...", "reason": "\u5f15\u53e5\u9328\u4e0d\u9032\u4efb\u4f55\u6d3e\u5de5 material"}`

**代價:** 編排者收貨時,用眼睛或 grep 看 `--json` 輸出和越界帳,會得到一整排看不懂的跳脫碼,連固定的 `reason` 欄也是。程式解析不受影響。repo 其他帳本都用 `ensure_ascii=False` 讓人讀得懂。

**更簡單的做法:** 保留中文,只多一步後處理,把 `[\ud800-\udfff\u2028\u2029]` 換成 `\uXXXX`。例如 `json.dumps(obj, ensure_ascii=False)` 後接一次 `re.sub`。控制字元本來就會被 `json.dumps` 跳脫,所以目標(不崩、帳檔一行一筆、讀回不失真)全部保留,輸出仍可讀。

引句:「ensure_ascii 的合法 JSON、讀回來不失真、帳檔用 splitlines 讀也是一行一筆,文字輸出(含 stderr) 應 沒有原始控制字元」

## G2 `_seat_check_materials` 裡的註解還寫著舊做法
severity: minor
blocking: 否
file: `scripts/lumos:39875`

**失敗情境:** 註解說「組進輸出前由 cmd_seat_check 用 _kill_esc 跳脫」。r4 把這個做法整個拿掉了,`cmd_seat_check` 現在不再逐欄位跳脫,改在三個寫出點統一編碼。下一個改 `_seat_check_materials` 或 `out` 的人照註解理解,會以為「輸出前已逐欄位跳脫」,可能在 `out` 又補一層 `_kill_esc`,造成重複跳脫,或把寫出點的責任當成已經有人做了。

引句:「os.fsencode(mp)     # 能由 surrogateescape 編回位元組的路徑照收(Projects/異常派工單回報輸入錯誤_計劃);組進輸出前由 cmd_seat_check 用 _kill_esc 跳脫」

## 其他角度與固定席
- **刪掉的行為:**
  - 拿掉 `esc()` 後,`seat_used[:80]` 改成先截再整行跳脫,沒有失去守衛。
  - 拿掉共用函式裡的頂層 `auditor` 特例,roster 那側已用 `elems is None or (kind == "seats" and not elems)` 補回。對照主線 `a6074273` 的條件,等價。
  - 刪掉的舊測試判準都已搬進 `t_seat_check_lone_surrogate`。
- **呼叫者與同族:**
  - `_dispatch_seat_elems` 有兩個呼叫端(roster 和 seat-check),形狀回傳 `(None, None, err)` 時兩邊都有處理。
  - `numstat` 解析全 repo 只有 `_sc_changed_files` 一處,TAB 修法不需要同族掃描。
  - `anchors` 是字串時會逐字元迭代,得到單字元集合,不會命中任何路徑,無害。
  - roster 印席名的四行都已跳脫。`orch` 的值受 argparse `choices` 限制,沒有外來字串問題。
- **固定席節點(逐條判):**
  - `design-loop` 的 INVARIANT(處置閘需要 `.md` 計劃)、`bound-tests-gate`、`guard-kill`、`lumos-cli-lifecycle`、`測試假綠形態`、`lumos-cli-read`:這份差異只動 seat-check、roster、小改動閘與測試,不碰這些合約的行為,判不影響。
  - `測試假綠形態` 要求翻紅釘要有前置斷言證明現場成立。`t_seat_check_lone_surrogate` 每個寫出點都先斷言 rc 和欄位存在,這條沒被破壞。
  - `pitfalls-code-loop`、`loop-convergence-recording`(RISK 類)與這次的改動無關。
- **慣例:** 沒有能逐字引出並指出違反行的規則。`03-寫回圖譜.md` 把第 6 條改成 7 條,我搜遍 `docs`、`skills`、`scripts/lumos`,沒有別處引用舊編號。
- **清理:** 實驗暫存已用字面絕對路徑刪除。

最嚴重 severity:minor;blocking 共 0 條
