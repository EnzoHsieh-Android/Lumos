severity: major

審查範圍是測試包。S14 讀端、S7 部分沒檢查這兩塊有守衛沒被測到,守衛被改壞測試照綠。其餘守衛類(S4、S8、S10、S11、S13、S16、S19)各改壞一處,測試都會紅。

實驗在 `/tmp` 的臨時 clone 做。因為機器負載高,「改壞一處同時跑」的批次一度沒收到輸出,我改成逐一在 clone 裡改壞再還原。實驗目錄已用指令字面刪除。

## findings

### F1 S14 讀端沒測 base 單邊、`..` 與 `.git` 路徑段、剛好 1 MB、JSON 非物件
severity: major
blocking: 是
引句:「cases.append(("r1 證據包配 r2 範圍", _evp_write_pack(root, r1, "governance/review-reports/s14/r1.json"), "range_mismatch"))」

- 位置在 `scripts/lumos:78894-78955`(`_lens_evidence_read`、`_lens_evidence_load`)。S14 的九個案例只有一個 `range_mismatch`,而且是 `_evidence_pack_build(base, h1, ...)` 配 `base..h2`。這個案例 base 相同、只有 head 不同。
- 同時還有三個缺口:
  - 沒有 `outside` 案例帶 `..` 或 `.git` 路徑段。
  - 沒有剛好 1 MB(1048576)的檔,大小案例只有 2 MB 一個。
  - 沒有「合法 JSON 但不是物件」的檔(例如 `[]`)。
- 重現:四處同時改壞後跑 `-k t_lens_evidence_pack_missing_note`,結果 `25 passed, 0 failed`。四個改壞點:
  - 刪掉 `doc.get("base") != b or`,base 不核對。
  - `any(sg in ("", ".", "..") or sg.lower()==".git" or "\\" in sg or "\0" in sg ...)` 改成只擋 `""`、`.`、NUL,`..`、`.git`、反斜線都放行。
  - `st.st_size > MAX` 改成 `>=`。
  - 拿掉 `isinstance(doc, dict)`。
- 具體走法:
  - 帶 `governance/review-reports/../../docs/x.json#<sha>`,改壞後 `segs[:2]` 前綴仍符合,檔就從 review-reports 以外被讀進派工詞。
  - 產生端 `len(data) > cap` 允許寫出剛好 1 MB 的檔,讀端 `>=` 會把它拒成 `too_large`。
  - `[]` 本應回 `bad_json`,拿掉判斷後會掉到 `except Exception` 變成 `internal`。
- 計劃 S14 與預期值表寫明「檔頭 base 與 head」「在 `governance/review-reports/` 以外」,這幾處是驗收條款本身。

### F2 S7「部分沒檢查」只測逾時一類,條款點名的「檔太大沒掃」改壞照綠
severity: major
blocking: 是
引句:「check("S7 兩條命令一條報告警、一條逾時 → 部分沒檢查、列 1 條", row["state"] == "partial" and "1 條" in row["detail"]」

- 位置在 `scripts/lumos:80577-80593`(`_evidence_lint_partial_bits`)。S7 條款明寫「命令逾時或檔太大沒掃」。
- 測試只造逾時(env 類)一種。`budget`、`too-long`、`report_only`、`sep_emptied`、`oversize`、`uncovered` 六類沒有任何案例。
- 重現:把 `len(v.get("oversize") or [])` 改成 `0` 後跑 `-k t_evidence_pack_lint_not_checked`,結果 `7 passed, 0 failed`。
- 後果:oversize 沒掃的檔會被證據包記成「有檢查」,也就是把沒掃寫成乾淨。
- 「列 1 條」的斷言偏弱:`"1 條" in row["detail"]` 本來就會命中 `跑了 1 條命令`。分到哪一類(env 還是其他)沒被驗到。

### F3 S7 末行是恆真斷言
severity: minor
blocking: 否
引句:「check("S7 五種情況都沒有寫成有檢查", True, "")」

- 第二個參數是字面 `True`,什麼都沒驗。前面各案例各自斷言,但這一行在輸出裡看起來像多一道守衛。
- 另外 `_evidence_lint_unran_status` 被防竄改候選改寫後的 `env-unavailable` 與 `no-files` 兩支沒被測到。我把兩者互換後跑 S7,結果 `7 passed, 0 failed`。
- 第 4 個案例(只有防竄改候選)只走 `no-config` 那一支。

### F4 S5 的截斷順序沒涵蓋 `pitfalls-stack`
severity: minor
blocking: 否
引句:「rows = [{"source": "lint:*", "state": "checked", "detail": ""}, {"source": "pitfalls", "state": "checked", "detail": ""},」

- 輸入裡 `pitfalls-stack` 有狀態列,但 `items` 沒有任何 `pitfalls-stack` 條目。
- 我把 `_EVIDENCE_CUT_ORDER` 整個反轉,S5 確實紅(`lint:Fake` 剩 7464 筆)。可是 `("pitfalls", "pitfalls-stack")` 這兩者的相對順序沒被守住。
- 邊界也沒測:剛好 2000 與 2001 筆密鑰、剛好等於 `cap` 的檔。S15 的 50 與 51 筆必答也沒測。我把 `len(sec) > MAX` 改成 `>=` 後跑 S15,結果 `8 passed`。

### F5 pitfalls 失敗分支與設定檔壞值沒走到
severity: minor
blocking: 否
引句:「check("S9 棧別題只收適用的那題(kt-a),不適用的 kt-b 不收",」

- `_evidence_pitfalls_source` 在 `cmd_pitfalls` 非零、JSON 壞或丟例外時,會把兩列記成 `not_checked`。這條沒有案例。
- 我把 `pitfalls` 那列改成 `checked` 後跑 S9,結果 `4 passed`。也就是 pitfalls 失敗被寫成乾淨不會有人發現。
- S19 只造 `gate: maybe` 與 `{}`。`_evidence_pack_config` 的另外四條警告分支沒測:捷徑檔、JSON 壞、整份不是物件、`evidence_pack` 不是物件。

### F6 S14 與 S8 的測試成本偏高
severity: minor
blocking: 否
引句:「_evp_write_pack(root, b" " * (2 * 1048576), "governance/review-reports/s14/big.json")」

- 我實測 `t_lens_evidence_pack_missing_note` 要 92.3 秒,執行器自己標了「餘裕 2x、不足 3 倍」(上限 180 秒)。機器忙的時候會碰到超時上限。
- S8 每次開一個 repo、睡 60 秒的命令,跑兩輪。

## 守衛類各改壞一次的結果(測試會紅,無 finding)

| 改壞處 | 測試 | 結果 |
|---|---|---|
| 不借子程序登記表(拿掉 `_lint_wt_begin`) | S8 | 紅:程序群組還在,兩處斷言 |
| 第二個訊號強制結束時不收群組(`_evidence_pack_on_force` 改成 return) | S8 | 紅:送 2 次的程序群組還在 |
| `evidence_pack.gate=off` 的短路拿掉 | S19 | 紅:4 條斷言 |
| 名字出口 `_lens_evidence_name` 改成不消毒 | S16 | 紅:2 條斷言 |
| 掛鉤重叫時不拿掉 `--evidence=` 那個元素 | S11 | 紅:2 條斷言 |
| 掛鉤失敗分支不讀 `evidence_text` | S13 | 紅:3 條斷言 |
| 截斷順序反轉 | S5 | 紅:1 條斷言 |

另外我寫了一個探針,在規則代號與檔名裡塞 `\n`、`\r\n` 加偽造的框尾和偽造的「逐條必答」。實作把換行轉成看得見的 `\u000a`,框外沒有多出行,S16 沒漏洞。

## manifest 判定

- `scripts/lumos:78947`,`open(` 命中的是 `os.open(...)` 後面接 `with os.fdopen(fd, "rb") as fh`:誤報。fd 立刻交給 `with` 管理,離開區塊就關閉;`os.fdopen` 本身失敗幾乎不會發生,而且是短命的 CLI 程序。

## 圖譜固定席

派工詞附的是「這次沒附固定席節點(鏡頭計算超時)」,沒有固定席筆記可逐條答。我只看了計劃筆記與實作,範圍是測試包,測試包本身不改任何節點宣稱的行為,所以沒有破壞合約的項目。

最高嚴重度:major
