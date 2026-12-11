severity: major

整份快照已逐節讀完。內部交叉引用(〈回退〉〈要人裁〉〈依據來源〉〈範圍取捨〉〈收尾順序〉第 3、4、6 步、「節尾只要再壓提交」那句、`Projects/改制回測_計劃`、`代碼審收尾順序_計劃`、`代碼審資安席_計劃`、commands/06、templates.md §3.1 第 2、5 步)都對得上。「〈依據來源〉的 r1 收貨〈發現與處置〉甲組」「〈先查世界〉甲組」兩處指向 r1 檔,我依規定沒讀,標 ⚠ 未核。

引用的函式與常數都在,包括 `_prov_read`、`_prov_check`、`_replay_git_blob`、`cmd_loop_replay`、`_disposal_security_step`、`_gated_seat_rows`、`_loop_review_row`、`_disposal_round_groups`、`_spec_freeze_out_path`、`_repo_walk_lstat`、`_ledger_rel_path`、`_vault_repo_root`、`_codeloop_pass_read_verdict`、`_repo_path_unsafe`、`_retro_read_bytes`、`_write_refusal_reason`、`_out_clean`、`_write_bytes_atomic`、`_BOOKKEEPING_DIRS`、`_LOOP_ID_PATH_CHARS`、`_SPEC_FREEZE_OUT_DIR`。

排除寫法 `-- ':/' ':(top,exclude)governance/review-reports/'` 我在臨時 repo 的子資料夾實跑過,排得對。S13 的數字我重量一次:排除前 2627 支、排除後 384 支,跟計劃的 2653 與 392 同量級(HEAD 已前進)。

## 發現

### C1 壓縮前的「重凍」那一步照字面做會被凍結前置擋下
severity: major
blocking: 是
引句:「中間多一步——先用 `lumos loop replay <編號> --freeze --spec <新一輪快照> --repo <根>」
- `_replay_git_blob` 要求閉包裡每份檔 `HEAD:<p>` 存在且等於工作樹,不然 rc2「先把卷證 commit 進版控再凍」(`scripts/lumos:1312`)。
- 閉包包含剛記完帳的新一輪(判定輪)全席的報告與快照,也包含第 5 輪那份大原檔(`_gated_seat_rows`)。
- 計劃的順序是「最後一輪記完帳 → 重凍 → 壓縮 → 壓提交」,沒寫「重凍前先把新一輪卷證與大原檔暫時提交」。SKILL.md 第 83 行還寫卷證是併進功能提交之後才凍。
- 例:第 5 輪大原檔從沒進過 HEAD,新一輪卷證也未提交。重凍被擋;不重凍,壓縮指令又因 verdict.json 判定輪就是第 5 輪而拒壓。兩邊互等,只能先把 123MB 檔提交進本機歷史。
- 這正是這份計劃要解的那個案例,而這條路徑在步驟與測試(S7、S8、S9 都不涵蓋「判定輪是要壓的那輪」)裡都沒走過。
- ⚠ 交編排者:要補「先暫時提交」一步與對應條款,還是接受這個前提。

### C2 為了壓一個檔而得多開一輪審查,計劃沒說那一輪是什麼
severity: minor
blocking: 否
引句:「開新一輪讓第 5 輪變成舊輪,再把第 5 輪的快照壓掉」
- 最小解有沒有比新增指令更小的,計劃只對「只改凍結指令」那條解釋過不夠。
- 沒寫新一輪允許是空轉輪(程式沒變、只為讓舊輪變舊),也沒寫它要不要全席留痕與處置集合。
- 例:第 5 輪就是收尾輪,為了壓檔得再記一整輪帳。沒有規定,就可能出現只為搬檔而存在的「審過」紀錄。
- ⚠ 要不要允許「收尾後的僅儲存輪」,屬〈要人裁〉該收的事。

### C3 驗判定檔時沒寫 `limit=None`,大判定檔會讓整個迴圈永遠壓不了
severity: minor
blocking: 否
引句:「存在就用 `_retro_read_bytes` 讀、UTF-8 解碼後 `json.loads`」
- `_retro_read_bytes` 的預設上限是 256KB(`scripts/lumos:25322`、`_RETRO_MAX_BYTES` 在 25149)。
- 被它當範本的 `_codeloop_pass_read_verdict` 明確傳了 `limit=None`(`scripts/lumos:79835`)。
- verdict.json 含全部帳列原文,目前最大約 108KB(551 份),席多輪多的迴圈會超過。
- 超過就走「讀不到→拒絕 rc2」,該迴圈從此壓不了任何檔。方向是安全的,但計劃沒寫。

### C4 離開碼表漏列幾種動手後的失敗,與「每一種情形只有一個值」衝突
severity: minor
blocking: 否
引句:「動手之後出錯的一律 rc1——記憶體內驗證失敗、寫檔時 OSError、寫完從磁碟讀回驗不過」
- 沒列到的有三種:讀原檔的 OSError(權限、讀到一半檔被換)、`lzma.compress` 丟 MemoryError 或別的例外、最後 `unlink` 原檔失敗。
- 第三種最麻煩:此時 `.xz` 已驗過,原檔還在,應該是可重跑的「兩份都在」狀態。

### C5 驗證通過後就刪原檔,中間沒有落盤保證,而原檔不一定在版控裡
severity: minor
blocking: 否
引句:「兩次都過才刪原檔」
- `_write_bytes_atomic` 寫完直接 `os.replace`,沒有 fsync(`scripts/lumos:35041`)。「從磁碟讀回」讀到的是頁面快取,不證明已落盤。
- 〈實務隱患〉的不可逆那條寫「原檔若已提交過也能從版控歷史取回」。刪原檔前並不要求原檔已提交。
- 例:舊輪快照只在工作樹、尚未暫時提交;斷電後 `.xz` 是零長度而原檔已刪。帳上指紋是 append-only,這份卷證就永遠對不上。

### C6 〈資安席一步〉改用已讀位元組,計劃沒規定何時取出檔名,資源章還說成本不新增
severity: minor
blocking: 否
引句:「取檔名用這一份,不再直接讀檔」
- 現在是 `_prov_check` 讀完就丟,檔名走另一條路逐筆再讀,記憶體同一時間只有一份。
- 計劃只說「留下位元組」,沒說每筆讀完就轉成檔名字典並丟位元組。若照字面把每筆資安席帳列的位元組留到迴圈後面,同時持有 N 份快照(第 5 輪的 124MB 加前幾輪一路遞減)。
- 〈資源〉卻寫「跟現在讀原檔一樣,不是新增的」。

### C7 〈`_prov_read` 回傳第二欄〉的條件前後說法不同
severity: minor
blocking: 否
引句:「只有「原檔不在、壓縮檔讀不到」那種讀不到,第二欄改放 `<p>.xz` 的路徑」
- 〈範圍〉1 的條件是「原檔不存在、`<p>.xz` 在時改讀」。
- 若「壓縮檔讀不到」包含 `.xz` 根本不存在,所有「原檔被人刪掉」的舊情形,訊息都會從原路徑變成 `.xz` 路徑。「record 完刪檔照樣擋」那句就會印出一個從沒存在過的 `.xz`。
- 這與「沒壓過的卷證行為一個位元組都不變」衝突。要寫明「`.xz` 不存在時第二欄維持原路徑」。

### C8 回放完整性檢查要先知道哪些路徑是快照,但現行流程在 ② 時還沒解析 golden 帳列
severity: minor
blocking: 否
引句:「回放的完整性檢查從 golden 帳列取出哪些路徑是快照」
- 現行 `cmd_loop_replay` 在 ② 逐檔驗指紋,到 ③ 才 `json.loads` golden 的 rows(`scripts/lumos:1508` 起)。
- golden 的 `files` 只有路徑,沒有種類。
- 計劃沒寫:rows 在 ② 時解不出來怎麼辦(視為全是報告、走舊路?還是紅?),也沒寫 `files` 有路徑卻不在任何列的 snapshot_path 時怎麼歸類。

### C9 「凍結前多一步」的指令與副檔名白名單跟本 repo 現況對不上
severity: minor
blocking: 否
引句:「有帶執行位元的檔、或副檔名不是紀錄類(.md、.json、.jsonl、.patch、.xz、.txt、.log)的檔」
- 前面寫的 `git diff --summary` 沒有範圍也沒有路徑規格,字面跑只看到工作樹差異。要寫成 `<merge-base>..HEAD -- ':(top)governance/review-reports/'` 才看得到卷證資料夾。
- 目前追蹤的卷證裡有 `.stdout`(約 87 份)、`.trx`(約 90 份)、`.tsv`(約 54 份)這類副檔名。新迴圈帶這些就會被「停下」誤擋。
- 另外有 100755 的 `*.sh.txt` 證據檔,「紀錄類」副檔名卻有執行位元。人工步驟會頻繁誤報或被習慣性略過。

### C10 RETIRE-IF ② 與 REVISIT 的看得到、做得到都有問題
severity: minor
blocking: 否
引句:「連續 6 個月沒有任何一份卷證被壓(`git ls-files 'governance/review-reports/**/*.xz'` 沒有新增)」
- `git ls-files` 只列現況,看不出「新增」,要用 `git log` 加 `--diff-filter=A` 才查得到。
- REVISIT 訂 2027-01-31(約 7 週後),卻寫「到期還沒有任何迴圈壓過,就照 RETIRE-IF ② 評估」。② 要滿 6 個月,那天根本到不了門檻,兩條條件對不上。

### C11 程式裡一句擋下訊息會變成過時說法,計劃沒列
severity: minor
blocking: 否
引句:「代碼審的凍結材料應該是整條分支的 diff(git diff <merge-base>..HEAD)」(此為 `scripts/lumos:41443` 的訊息;快照內相近說法見〈做法〉技能文件第一點「排除整個 `governance/review-reports/`」)
- 改成排除卷證後,凍結材料不再是「整條分支的 diff」。這句訊息在 `_disposal_security_step` 抓不到檔名時會印出,照它重凍會把人帶回舊指令。
- 〈範圍〉6 只列技能文件,沒列這句程式訊息。

## 已讀無發現的節與固定席判定
- 〈名詞〉〈不做〉〈條款〉S1–S17 與預期值表的對應,已讀無發現(S3 的 1 GiB 全零測試材料建構成本只是實作注意,不列)。
- 〈回退〉的解回腳本與讀側同判法,已讀無發現。
- 〈併發〉〈資安〉③④,已讀無發現。
- 固定席三個節點的判定:
  - `Systems/loop-convergence-recording`:不影響。它的 RULE 管引句判準的蓋章版本,這份設計沒碰判準。處置閘讀帳與分輪走同一支 `_disposal_round_groups`,壓縮指令只重用它。
  - `Systems/pitfalls-code-loop`:不影響。節點內「卷證目錄不列進帳本提交指令」的坑是提交清單問題,與壓縮存放無關。
  - `Issues/審查快照層層包進前幾輪卷證會超過推送單檔上限`:這份設計就是它的對策,沒有衝突。該 Issue 的防回歸指向 S13 與 S12,條款存在。

## 實務隱患逐類
- **效能與記憶體**:解壓上限 512 MiB 只擋炸彈,最壞約 576 MiB 加解碼文字,計劃自己已寫。見 C6 的同時持有問題。
- **資源**:`with` 開檔、`_write_bytes_atomic` 例外時刪暫存檔都成立。SIGKILL 殘檔有 `.gitignore` 與人工清法。
- **回退與中斷**:壓到一半中斷,兩份都在或只剩 `.xz` 兩種狀態都有重跑路徑,成立。唯一缺口是 C4 的 `unlink` 失敗。
- **不可逆**:見 C5。
- **相容**:舊版安裝版讀新卷證判讀不到,已寫升級順序。CI 與推送前的閘用 repo 內的 `scripts/lumos`。每週回放只重放現行 verdict.json,不重放歸檔的 `verdict-<時間>.json`,所以壓縮不影響回放。
- **併發、金流、對外送出**:不適用,理由與計劃相同。

最高等級 major,blocking 1 條(C1)。
