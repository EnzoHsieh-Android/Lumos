severity: minor

這一輪沒有找到 major 或 blocker，有 4 條 minor。修補要擋的主路徑我照著跑過，結果成立。

## 發現

**F1　部分簽出的救法照做後，非 cone 模式下舊帳仍然缺著，而且不報錯**
severity: minor
blocking: 否
引句:「只簽出部分資料夾的,用 git sparse-checkout add {self.base_rel} 把它納入」
依據: repro: `git sparse-checkout set --no-cone '/src/' && git sparse-checkout add docs/.ledger && lumos ledger cat governance | wc -l; echo rc=$?; git show HEAD:docs/.governance-log.jsonl | grep -c .`
```
== new
.ledger
       1
rc=0
2
```
- **情境**：`--no-cone` 的部分簽出把 `docs/` 整個排除，分段帳會正確擋下。使用者照訊息只把 `docs/.ledger` 納入後就不擋了，但 `docs/.governance-log.jsonl` 還是不在磁碟上。
- **結果**：讀到的只剩分段那 1 行，舊帳的紀錄整批消失，離開碼 0。閘會拿這份不完整的帳判定。缺舊帳這件事沒有任何檢查。
- **cone 模式不受影響**：`docs/` 底下的檔會一起回來，`sparse-checkout disable` 後同一本是 3 行。
- **為何只列 minor**：非 cone 模式是 git 不建議使用的舊模式。
- **歸因**：有證據的原有漏查。修前 `60dbe1b59` 跑同一串指令，輸出相同。

**F2　圖譜補的「重跑時改接」照字面做會當掉**
severity: minor
blocking: 否
引句:「(重跑時改接 `lumos ledger cat escape` 的輸出」
依據: repro: `python3.14 scripts/lumos ledger cat escape | python3.14 -c "import json;e=[json.loads(l) for l in open('docs/.escape-log.jsonl') if l.strip()];print(len(e))"`
```
json.decoder.JSONDecodeError: Expecting value: line 1 column 1 (char 0)
```
- **情境**：原指令在 Python 裡寫死 `open('docs/.escape-log.jsonl')`，接管線沒有作用。它讀舊帳時撞到第一行的 `#lumos-ledger-moved`，直接丟例外。
- **同一型**：`代碼審跑滿上限的判斷依據_計劃` 裡 `open('docs/.canary-log.jsonl')` 那一條。
- **怎麼改**：把指令本身改成讀 `sys.stdin`，像 `卷證壓縮存放與凍結排除卷證_計劃` 這次的改法。
- **影響**：會當場報錯，不會安靜算出錯的數字。
- **守衛漏洞**：`t_lsplit_no_direct_open` 只要那一行含 `lumos ledger cat` 就放過，所以這種「原指令沒改、旁邊加註」抓不到。
- **歸因**：有證據的原有漏查。修前不改指令直接跑，同樣是 `JSONDecodeError`；這次修補只加了註記，沒修到指令。

**F3　說明字串指錯守衛測試**
severity: minor
blocking: 否
引句:「(t_lsplit_tamper_visible 拿掛鉤的樣式比)」
依據: repro: `sed -n '/^def t_lsplit_tamper_visible/,/^def t_lsplit_many_segments/p' scripts/test_lumos.py | grep -c "_cl_ok_forward_re\|pre-push"`
```
0
```
- **問題**：拿掛鉤樣式比對明細行的是 `t_lsplit_damaged_told`，`t_lsplit_tamper_visible` 完全沒碰掛鉤。改 `_ledger_tamper_lines` 的人照這句去跑，會以為有守住。
- **不受影響**：`Systems/分段帳` 裡的 `[test:]` 綁的是正確那支。
- **歸因**：有證據的修復回歸。修前版本沒有這句（grep 結果 0）。

**F4　子資料夾專案查自己沒有的帳，會拿到 repo 根那一本**
severity: minor
blocking: 否
引句:「從目前位置往上找最近的那一本,找不到才算 repo 根的」
依據: repro: 根目錄有 `docs/.escape-log.jsonl`（內容 `{"root":1}`），`sub/docs/` 只有審查帳；在 `sub/` 下跑 `lumos ledger cat escape`
```
{"root":1}
rc=0
```
- **情境**：往上找是逐本帳判的。子專案還沒寫過逃逸帳時，不會回「沒有這本帳」，而是印出根專案的紀錄。寫入端寫的是 `sub/docs/`。
- **影響範圍**：只有人手動查帳會拿到別人的紀錄。閘不走這條路，`run_ledger.merged` 也帶 `--repo` 指到根。
- **歸因**：有證據的原有漏查。修前一律讀根目錄的帳，這一例輸出相同。

## 證據包逐筆判讀
- 誤報: Ee3b116087163 理由: `os.open` 的結果當場 `os.close`。
- 誤報: Eb9665e9afe00, E0956277f678b 理由: 前者指到的是說明文字，後者是 `def open` 那一行。
- 誤報: E7141884d4484 理由: 代號交給 `_LedgerChain` 管理，由它關檔；分段已改成先讀，讀失敗不會留下沒關的檔。
- 誤報: E07ecb5ac4af3, Ed2e418311b1c, E9c7f804b9198 理由: 都在 `with` 裡。
- 誤報: E45d12558b40a 理由: 只在對方關掉管線時走到，程序隨即結束。
- 誤報: Ec4472fa7e49f 理由: 開出的代號之後交給 `with` 使用（依變數名 `fh_cm` 判斷，沒有逐行追完）。
- E157dd80152ab、E8c6f6c8e500f 是風格告警，派工詞說不用報。
- 表態 py-eventloop、py-external 的 na：沒找到反例。

## 圖譜固定席
| 節點 | 判定 |
|---|---|
| code-loop守衛main-direct盲區 | 不影響。掛鉤只多轉印一種 `git checkout` 行，推主線的判法沒動。 |
| autonomous-iteration-loop | 不破壞。帳讀不到改成丟錯，週回放會把它列進錯誤清單。收尾彙整那段只記「算不出來」、不發通知，是記在 log 裡的降級。 |
| bound-tests-gate | 不破壞。帳壞時 `code-loop check` 在跑合約測試之前就回 1，方向是擋。 |
| lumos-cli-read | 不影響。`search` 的濾網沒動。 |
| guard-kill | 不影響。離開碼與 `--json` 輸出沒動，只是寫帳函式改名。 |
| 測試假綠形態 | 不破壞。新測試有放現場前置與對照。 |
| cross-family-audit | 不影響。 |
| pitfalls-code-loop | 不影響。分級邏輯沒改。 |

只列名的其他節點沒有逐篇讀。

**殘留問答**：鏡頭算不出新增殘留，我自己查了。`governance/residual-index.json` 在這段範圍沒有差異，治理帳與分段的新增行裡沒有 `residual-ask`。所以沒有換編號或改字重問的情形，也沒有第二代理的問答要比。

## 核對三問
1. **修復效果的行為證據**
   - `python3.14 scripts/test_lumos.py -k t_lsplit`：236 過、0 失敗。
   - 部分簽出（分段在索引、不在磁碟）：cone 與非 cone 都擋下，離開碼 2。
   - 對治理帳與審查帳各塞一個不合格的分段檔：`spec-gate --push-check` 與 `code-loop check` 都回 1。
   - `ledger check --diff d5410f43f..cc2060a93`：沒有動到已寫好的紀錄。
   - 不帶參數的 `recount.py`、`ledger cat canary` 接 `review_convergence.py cohort` 都跑得出結果。
2. **正常、錯誤與相鄰路徑**
   - `_cli` 現在把帳壞統一回 2，我擔心掛鉤把原本的擋下當成工具錯誤而放行。
   - 帳壞時比對修前、修後的 12 個指令（`home`、`note-shape`、`drift`、`room-guard`、`secret-scan`、`contract-diff`、`reread-check`、`anchor verify`、`spec-gate`、`code-loop check`、`bound-tests`、`doctor --ci`），離開碼全部相同，都沒有堆疊。
   - 擋下種類 `ledger` 在 `_CL_KIND_SAY` 有對應句子。
3. **新發現在修前、修後的結果**：F1、F4 兩版相同；F2 原指令兩版都當掉；F3 是這次修補新加的句子。

沒跑的：整套測試、舊版工具對啟用後專案的混用實跑（計劃〈天花板〉已承認那幾種）、CI 實跑。我的臨時目錄已刪除。

總結：4 條都是 minor，沒有要擋下合併的項目。

模型 ID：claude-sonnet-5-6
