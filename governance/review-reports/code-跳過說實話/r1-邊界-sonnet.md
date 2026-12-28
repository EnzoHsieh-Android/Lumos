severity: minor

### F1 README 說明「哪些跳過記不到」時漏了合併收尾
severity: minor
blocking: 否
引句:「沒被擋過、一開始就跳過，而且提交帶筆記或沒有程式的，記不到；跳過推送也不記」
依據: repro: 拋棄式 repo 造出合併衝突,解完後直接 `git commit -qm merge-skip --no-verify`(之前沒被擋過),比跳過帳前後的行數
```
before=       2 after=       2 parents=       3
```
敘述:
1. 輸入是一筆合併收尾提交。它有程式檔、沒帶筆記、沒有記號,用 `--no-verify` 提交。
2. `scripts/hooks/post-commit` 走到 `if [[ -n "$_merge" && -z "$_reason" ]]; then exit 0; fi`,不記帳。
3. README 列的記不到情況只有「帶筆記、沒有程式、推送」。讀的人會以為這筆有記,實際沒有。
4. `README.en.md` 同一句(`has notes or no code, and any skipped push`)漏了同一項。
5. 計劃〈已知限制〉與 `commands/08-自動跑的.md` 都寫了「合併收尾」,只有兩份 README 沒寫。

除此之外沒有發現。

### 我實際跑過什麼
用 `/bin/bash` 3.2.57 跑兩支掛鉤的副本(只把第一行改成 `#!/bin/bash`)。以下情況的行為都符合預期:

- **提交標題**:空的、只有空白、約三萬字含引號、反斜線、反引號與錢字號(0.28 秒)、壞位元組加定位字元與 CRLF。
- **檔案數**:0 支(有記號,bash 3.2 在 `set -u` 下切空陣列不會炸)、1 支、11 支、3000 支(0.67 秒)。
- **提交情境**:第一個提交、合併收尾(有記號)、斷頭狀態(分支欄是空字串)、子資料夾提交、路徑含空白與中文的另一個工作樹。
- **帳檔**:空的、最後一行沒換行、唯讀、是資料夾、是斷掉的捷徑。寫不進去時都有說「沒有留下紀錄」。
- **記號檔**:空的、半截、是資料夾、有多餘換行、是指向正確內容的捷徑(會被採用,無害)。記號是資料夾或唯讀時,提交前掛鉤會說「記號寫不進去」。
- **語系與設定**:C、POSIX、沒設語系;`core.logAllRefUpdates=false`;`i18n.logOutputEncoding=big5`。

**沒有實跑的部分:**
- **Windows 換行**:只讀程式判斷。記號由提交前掛鉤用 `printf '%s\n'` 寫出;若被別的東西改成 CRLF,會被當成沒有記號。
- **`_print_skip_over`**(0、20、21 支與怪字元):只讀程式。支數與截斷寫法沒看到問題。
- **測試**:沒有跑任何測試。

**順帶看到的舊行為(不是這次改的,不列發現):** 檔名含雙引號或換行的 `.py`,git 會印成帶引號的字串。副檔名比對因此落空,提交前與提交後兩支掛鉤都不把它算成程式檔。

### 固定席筆記
| 筆記 | 會不會破壞它宣稱的行為或合約 |
|---|---|
| `Issues/code-loop守衛main-direct盲區` | 不影響。推送掛鉤在這次只改擋下訊息與註解,守衛判定沒動。 |
| `Systems/測試執行器` | 不影響。判紅條件與跳過上限沒動,只換訊息,筆記已補一條 WHY。 |
| `Systems/reversibility-governance-ledger` | 帳的欄位相容,只多 `reason`。讀取端用 `errors=replace` 逐行解碼,壞位元組不會讓整本讀不出。 |
| `Systems/測試假綠形態` | 它的合約是「還原翻紅釘要配前置斷言」。我沒有審新測試有沒有做到,這一項不下判斷。 |
| `Systems/lumos-cli-read` | 不影響。合約講 search 排除 superseded,這次只改 `cmd_gov` 的說明欄。 |
| `Systems/bound-tests-gate` | 不影響。`code-loop check` 跑綁定測試的路徑沒動。 |
| `Systems/pitfalls-code-loop`、`Systems/loop-convergence-recording` | 不影響。分級與記帳寫入端沒改。 |
| `Systems/提交檢查併跑` | 併跑結果之後仍走到後面的放行或擋下出口,放行出口都經過 `_lumos_pass`。 |
| 只列名的其餘節點(guard-kill、design-loop、各計劃等) | 只看了清單,沒有逐篇開檔。從改動內容看(兩支掛鉤的記號與帳、一段訊息、時間軸說明欄),沒看到會碰到它們的地方。 |

我的實驗資料夾 `/private/tmp/lumos-seat-work/code-跳過說實話/邊界-sonnet` 已用指定的那行指令刪掉,repo 裡沒有改任何檔。
