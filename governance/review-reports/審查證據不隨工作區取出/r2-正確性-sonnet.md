severity: major

### F1 `loop status --gate` 與 `--settle` 的引用檢查會讀計劃裡引用的證據,但沒有任何取出規則涵蓋它

severity: major

blocking: 是,指名迴圈的既有指令在稀疏工作樹給出跟完整工作樹不同的結果,違反 S6,有一種版面還會安靜放行。

- **輸入**:稀疏工作樹跑 `lumos loop status <迴圈> --gate --spec docs/…/某_計劃.md`,或帶 `--settle`。計劃內文用反引號引用了別的迴圈的證據,例如 `governance/review-reports/other/r1-intake.md:2`。
- **走到哪一步**:
  - 兩條路都對 `--spec` 那份文件跑 `_refcheck_scan`。
  - 指名迴圈只補同名資料夾、帳列與凍結判定檔提到的資料夾。
  - `--spec` 指的是計劃筆記,不是證據路徑,所以參數規則不觸發。
  - 內文掃描只限三支指令,不含這兩條路。
  - 範圍 3 的「只問在不在」清單也沒有引用檢查。
- **壞在哪**:
  - `_validate_repo_ref` 看到檔不在磁碟就回 `missing`。完整版 G1 打勾,稀疏版 G1 打叉,離開碼跟著不同。
  - 如果 `governance/` 底下只有審查證據(消費專案常見的版面),稀疏版的 `top_dirs` 裡沒有 `governance`,那條引用會整條被濾掉。結果是「0 條全部對得上」,本來該抓的行號越界也放過。
- **實驗**:在小版本庫對同一份計劃直接呼叫 `_refcheck_scan`。完整版回 `[(…/r1-intake.md, '2', 'ok')]`,稀疏版回 `[]`。
- **實際範圍**:我用腳本粗查現有審查帳與計劃,有 121 個迴圈的計劃引用了同名資料夾以外、帳列也沒提到的證據路徑。
- **測試抓不到**:S6 的小專案若計劃裡沒引用別的迴圈證據,照樣是綠的。

file: `scripts/lumos:29451`
file: `scripts/lumos:28597`
file: `scripts/lumos:51183`
file: `scripts/lumos:51346`

引句:「內文只掃三支指令的輸入:引用檢查讀的那份文件、席位收貨檢查讀的席報告與派工單、回放用的凍結判定檔。」

### F2 樣式字元跳脫在目錄模式下一定失敗

severity: minor

blocking: 否,結果是擋下而不是放行,而且要資料夾名含樣式字元才會碰到。

- **輸入**:目錄模式(Orca 內建的那種)的工作樹,要補名為 `x[1]` 的資料夾。
- **實驗**(git 2.54):`git sparse-checkout add` 不論傳跳脫過的 `x\[1\]` 還是原字串 `x[1]`,都回 128,訊息是 `specify directories rather than patterns … pass --skip-checks`。
- **可行做法**:加 `--skip-checks` 並傳原字串,實測補得到。
- **問題**:spec 把「跳脫」寫成兩種模式通用。照字面做,S20 在目錄模式過不了。

file: `scripts/lumos:95134`(git 包裝,補取經由它)

引句:「資料夾名裡的樣式字元(`*`、`?`、中括號、反斜線)要跳脫,照字面比。」

### F3 ⚠ 用現成指令問資料夾在不在取出範圍,寫法不帶結尾斜線會答錯

severity: minor

blocking: 否,spec 沒指定問法,屬於實作陷阱,但值得寫死。

- **輸入**:目錄模式,已經補過任一個迴圈,接著在全新迴圈 `new` 寫快照。
- **實驗**:`git sparse-checkout check-rules` 對 `governance/review-reports/new` 回「在範圍內」,因為它被當成父層底下的直接檔案。沒補過的 `other` 也回在範圍內。
- **壞在哪**:實作者照這個答案就不加範圍,之後 `git add` 失敗,也就是上一輪最大的那一條。帶結尾斜線的 `new/` 答案才對。
- **測試抓不到**:S18 的全新迴圈案例若事前沒補過別的迴圈,會是綠的。
- **建議**:寫明帶結尾斜線或用資料夾內的探針路徑問,S18 加上「先補過別的迴圈」的前置。`check-rules` 要 git 2.41 以上,spec 也沒寫。

file: `scripts/lumos:98536`(spec-freeze 寫入收尾,S18 走的寫端)

引句:「不論有沒有缺檔,都先確認那個迴圈資料夾在取出範圍裡(git 有現成指令可問),不在就加進去。」

### F4 模組缺了一律回 1,跟〈離開碼〉不一致,也撞上 guard kill 的離開碼合約

severity: minor

blocking: 否,只發生在模組缺檔而且工作樹稀疏的時候,仍然是擋下。

- **不一致**:〈離開碼〉寫掛鉤以外的指令用 2,範圍 7 對缺模組卻一律用 1。
- **撞合約**:固定席 `Systems/guard-kill` 的合約是 `survived→rc1`。缺模組時 `guard kill` 回 1,讀離開碼的呼叫端會當成有壞法存活。
- **建議**:這條路沿用同一套「掛鉤叫的用 1、其他用 2」,或明寫這是例外。

file: `scripts/lumos:36718`(`cmd_guard_kill`)

引句:「缺檔、版本不合、載入出錯同樣處理:主程式直接問 git 有沒有證據沒取出,沒有就照跑」

### 固定席節點與前輪修補

- **固定席**:
  - `bound-tests-gate`、`lumos-cli-read`、`lumos-cli-lifecycle` 的合約,照 spec 看不會被破壞。
  - `guard-kill` 見 F4。
  - `loop-convergence-recording` 與 `pitfalls-code-loop` 沒有另外的發現,引用檢查那條歸在 F1。
  - `test-quality-cli` 受「載入抽成共用」影響,spec 沒改它的行為。
- **前輪修補**:
  - 寫端先加範圍、健檢與兩組統計的檔名樣式、離開碼分流,方向都成立。
  - 目錄模式用 `reapply --no-cone` 轉換,實測成立:已取出的檔不動,轉完可以加檔名樣式。
- **沒做的事**:沒有跑完整的端到端指令比對,F1 是讀呼叫路徑加上直接呼叫引用檢查函式得出的。
- **暫存**:實驗目錄已用指定的字面指令刪掉。

最嚴重等級 major,blocking 1 條(F1)。
