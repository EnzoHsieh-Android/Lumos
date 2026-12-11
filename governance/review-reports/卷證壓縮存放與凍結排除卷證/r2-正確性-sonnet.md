severity: major

附到的固定席節點:尾端附了 `Systems/loop-convergence-recording`、`Systems/pitfalls-code-loop` 兩篇計劃連結節點和一篇 Issue,但我沒有逐篇開檔核對合約。以下這句不是逐條判斷的結果。從派工詞的落點現況看,這兩篇的合約數是 0 條,所以沒有可破壞的 ★INVARIANT★ 行。Issue 那篇只在凍結提交裡,會談目錄沒有,我沒讀到。

### C1 S3 的記憶體條件照字面寫,用工具自己產的 preset 6 壓縮檔做不到
severity: major
blocking: 是
引句:「用 tracemalloc 量的配置尖峰應低於上限加兩塊再加 1 MiB」
- S3 條款與預期值表要求:上限調成 4 MiB、用 64 MiB 全零的 `.xz` 量,尖峰要低於 4+2+1=7 MiB。
- 我照〈做法〉的讀法實作了一份,上限 4 MiB、每次最多吐 1 MiB、輸入每次讀 64 KiB、累積到單一 bytearray。
  - 用 preset 6(指令自己產檔用的等級)壓的 64 MiB 全零,`tracemalloc.get_traced_memory()` 的尖峰是 14.0 MiB(另一次量到 15.0 MiB)。
  - 只建立解壓器、吐出第一塊 1 MiB,就已經是 9.48 MiB 在用、10.5 MiB 尖峰。
  - 原因是 liblzma 的解碼字典(preset 6 是 8 MiB)走 Python 的原始配置器,tracemalloc 看得到。字典大小由 xz 檔頭決定,跟「輸出上限」無關。
- preset 0 壓的同一份檔尖峰 6.3 MiB,勉強低於 7 MiB。preset 9 壓的尖峰是 70 MiB。
- 結果:用 preset 6 造測試檔,S3 的斷言必紅,而且不是實作的錯。用 preset 0 造才會綠,但這證明不了生產檔的行為。
- 同一件事也讓〈資源〉那句「上限 512 MiB 只擋炸彈」不夠完整:檔頭宣告大字典的壞檔,會在輸出上限生效之前先吃掉記憶體,上限管不到。
- 反例:輸入 preset 6 的 64 MiB 全零 `.xz`、上限 4 MiB,預期尖峰 <7 MiB,實測 14 MiB。

### C2 `_prov_read` 在「原檔不在、`.xz` 也不在」時第二欄放誰,兩處寫法不同
severity: minor
blocking: 否
引句:「只有「原檔不在、壓縮檔讀不到」那種讀不到,第二欄改放 `<p>.xz` 的路徑」
- 〈範圍〉1 只在「原檔不存在、`<p>.xz` 在」才改走後援。照字面,`.xz` 不在是「原檔不存在」的單純讀不到,沒壓過的卷證應該完全照舊。
- 〈做法〉這句沒排除 `.xz` 也不在的情形。照字面實作,所有普通的快照遺失都會印「讀不到(x.patch.xz)」,而不是 `x.patch`。
- 這會動到「沒壓過的行為一個位元組不變」和 S5「逐字相同」,也可能讓既有比對路徑文字的測試變紅。
- 現有程式 `_prov_read` 的 try 區塊也包住 NUL 路徑的 ValueError(`scripts/lumos:41315`)。
  - NUL 路徑讓 `os.path.lexists` 回 False,新分支會被誤導去試 `.xz`,第二欄也會被改成 `.xz`。
  - 規格沒說 `lexists` 要放進同一個 try。
- 例:帳上快照原檔與 `.xz` 都不存在。
  - 預期:`("unreadable", 帳上路徑, None)`。
  - 照 〈做法〉字面:第二欄是 `<p>.xz`。

### C3 壓縮指令的耐久性:沒有 fsync,「寫完從磁碟讀回」讀到的是頁面快取,而且刪原檔後的失敗沒有離開碼
severity: minor
blocking: 否
引句:「從磁碟用共用解壓再讀一次 `<p>.xz`、指紋要等於帳上,不符就刪掉剛寫的 `<p>.xz`、原檔不動、rc1 → 兩次都過才刪原檔」
- `_write_bytes_atomic` 只做 `os.replace`,沒有 `fsync`(`scripts/lumos:35041`)。
- 讀回驗證讀到的是頁面快取,不能證明資料已落盤。在規格自己列出的斷電情境下,`.xz` 可能是空檔或殘缺,但原檔已刪。
- 保護只剩「原檔若已提交過也能從版控歷史取回」,而規格也提到本機暫時提交之後會被壓掉。
- 刪原檔那一步自己失敗(權限、unlink 的 OSError)時,〈離開碼〉只列了三種 rc1 情形,沒列這一種。
- 最大值合併離開碼的取捨:同一批裡一個 rc1、另一個 rc2,最後回 2,會把「已動手但失敗」蓋成「拒絕沒動手」。

### C4 `.gitignore` 的 `*.tmp-wlf` 只補了本 repo,工具裝到的專案沒有
severity: minor
blocking: 否
引句:「`.gitignore` 補 `*.tmp-wlf`(這個副檔名只有 `_write_bytes_atomic` 會產,筆記寫入中斷留下的也一併忽略)」
- 壓縮指令跑在消費專案裡(`_vault_repo_root`、`--repo`)。消費專案的忽略行是 lumos 自己管的:`_LOCAL_LOG_IGNORE_LINES` 與 `_ensure_docs_gitignore`(`scripts/lumos:39442`)。
- 規格只改本 repo 的 `.gitignore`。S16 只測本 repo。
- 消費專案被強制中斷後,留下的 `<p>.xz.<pid>-<8 位>.tmp-wlf` 會被 `git add governance` 帶進提交。這個檔最大可到原檔大小(上百 MB),正好是這份規格要避免的單檔超限。
- 例:消費專案裡壓縮被 SIGKILL。預期被忽略,實際沒有忽略行。

### C5 〈資安〉②「秘密掃描本來就排除卷證資料夾」在這個 repo 查不到依據
severity: minor
blocking: 否
引句:「秘密掃描本來就排除卷證資料夾,卷證快照裡的程式差異也在分支的程式碼裡被掃過」
- 我在 `scripts/lumos`、`scripts/hooks`、`.github/workflows/ci.yml` 找 `secret-scan`、`gitleaks`、`review-reports` 加秘密掃描的組合,沒有找到對應實作。
- `scripts/lumos` 裡只有資安護欄的種類登記表(`_SECINV_*`),沒有針對卷證資料夾的排除。
- 「已排除」的宣稱沒有可驗的出處,只能算編排者轉述。
- 結論(壓縮檔只是同一份內容的副本、不另加掃描)可能還成立,但前提句該標明出處,或改成「這個 repo 沒有秘密掃描」。

### C6 資安席一步重用位元組的記憶體與測試造檔成本沒寫清楚
severity: minor
blocking: 否
引句:「快照那一鍵用 `_prov_read`、留下位元組,取檔名用這一份,不再直接讀檔」
- 現有 `_disposal_security_step` 把每筆通過的帳列放進 `good` 清單,最後才掃一次快照。
- 若實作把位元組跟著 `good` 存著,多筆資安席帳列會同時駐留多份 124 MB 以上的 bytearray。
- 規格沒要求「讀到就立刻抽出檔名集合、丟掉位元組」。
- 另外,同一份共用快照被多筆資安席帳列引用時會重複解壓,〈資源〉的「解壓一次」只有在各帳列快照不同時成立。
- S3 預期值要造「1 GiB 全零壓成的 .xz」。
  - 一次 `lzma.compress(b"\0"*(1<<30))` 需要 1 GiB 記憶體。
  - 你自己的全套測試記憶體問題已經發生過,應該寫明用 `LZMACompressor` 分塊餵。

### 各節檢視結果
- 〈名詞〉、〈範圍〉、〈不做〉、〈做法〉的共用讀法、讀側入口、凍結判定、檢查順序、離開碼、記帳提醒、技能文件、條款 S1–S17、預期值表、〈回退〉、〈要人裁〉、〈審計修正紀錄〉、〈依據來源〉:已讀。除上面 C1–C6,我沒找到內部矛盾或壞交叉引用。
- 交叉引用:〈做法〉技能文件第四點指的是壓縮那一段,確實是第四個項目。收尾順序的第 3、4、6 步與 `SKILL.md` 的編號一致。引用的函式與常數都存在(`_prov_read`、`_prov_check`、`_replay_git_blob`、`_gated_seat_rows`、`_disposal_round_groups`、`_loop_review_row`、`_spec_freeze_out_path`、`_repo_walk_lstat`、`_write_refusal_reason`、`_codeloop_pass_read_verdict`、`_LOOP_ID_PATH_CHARS`、`_BOOKKEEPING_DIRS` 等),標「(新增)」的除外。
- 預期值表矩陣(原檔在 / 只有 `.xz` / 兩個都在 / 兩個都不在 / `.xz` 壞 / 指紋不符)在讀側與壓縮指令的每個入口,規格都有明寫結果,沒有漏格。我用實測確認:xz 後接四個零位元組、第二個串流、垃圾,都讓 `unused_data` 非空,規格「一律回讀不到」的判法可實作。
- 凍結記的 blob 與回放重算的指紋:帳上 sha 是解壓後內容的,對得上。S8 邏輯成立,因為判定輪快照已被壓縮指令拒絕。
- 排除寫法 `-- ':/' ':(top,exclude)governance/review-reports/'`:我在子資料夾實測,卷證檔被排除,`--name-only --diff-filter=d` 與 `--summary` 能看到被排除檔的模式。
- 風險類逐條:
  - 效能:見 C1、C6,已寫的 1 秒內估計沒發現矛盾。
  - 資源:暫存檔由 `_write_bytes_atomic` 的 except BaseException 刪掉(`scripts/lumos:35041`),我沒找到洩漏。控制代碼用 with。
  - 回退:被中斷殘檔的處理、解回腳本的做法,我讀不出問題。
  - 不可逆:見 C3。
  - 相容:舊版讀新卷證判讀不到、升級順序已寫明。CI 與每週回放用 repo 內 `scripts/lumos`。每週回放會對所有已存在的 `verdict.json` 重跑,不影響本設計。
  - 併發:單人工具,不適用。

最高等級 major,blocking 1 條(C1)。
