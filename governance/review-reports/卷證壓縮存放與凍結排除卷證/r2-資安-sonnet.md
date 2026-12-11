severity: major

審的是凍結快照 `r2-snapshot.md`,對照 `/Users/enzo/harness/lumos-evidence-xz` 的 `scripts/lumos`。整份逐節讀完,函式與常數也都查過。其中 `_prov_read`、`_prov_check`、`_replay_git_blob`、`cmd_loop_replay`、`_disposal_security_step`、`_gated_seat_rows`、`_severity_check_row`、`_report_reader`、`_write_bytes_atomic`、`_spec_freeze_out_path`、`_repo_walk_lstat`、`_loop_review_row`、`_disposal_round_groups`、`_codeloop_pass_read_verdict`、`_repo_path_unsafe`、`_retro_read_bytes`、`_ledger_rel_path`、`_vault_repo_root`、`_out_clean`、`_LOOP_ID_PATH_CHARS`、`_BOOKKEEPING_DIRS`、`_SPEC_FREEZE_OUT_DIR` 都存在。標「(新增)」的除外。

### C1 解壓上限只管輸出,不管 xz 標頭宣告的字典大小,幾十位元組的檔就能要出數 GiB 記憶體
severity: major
blocking: 是
引句:「累積到單一個 bytearray,總長一超過上限常數(512 MiB)就停、丟掉已累積的、回讀不到」

- **誰、從哪、送什麼:**
  - 能改分支的人,在卷證資料夾放一支 `<p>.xz`,只有幾十位元組,xz 標頭宣告字典 256 MiB 以上。
  - 同一個 PR 補一筆帳列,把 `<p>` 記成快照、原檔不放。
  - 帳檔 `docs/.canary-log.jsonl` 是追蹤檔(`git ls-files` 有),所以兩樣都送得進來。
- **拿到什麼:**
  - `LZMADecompressor` 一開始就照標頭配置字典緩衝,跟輸出多少無關。
  - 實測 `python3.14`:60 位元組的 `.xz`(宣告字典 256 MiB),`decompress(max_length=1<<20)` 的 tracemalloc 尖峰是 256 MiB,行程 `ru_maxrss` 約 497 MiB。
  - xz 容器的字典可到 GiB 級,處置閘或凍結讀到它時就能把 CI 或本機記憶體撐爆。
  - 規格要求「回讀不到、不丟例外」,但記憶體在判斷之前就已經配出去了。
- **規格只有一個防線:**
  - 〈資安〉①只講「解壓炸彈 512 MiB 上限而且串流判斷」。
  - 規格全篇沒有 `memlimit`,實測 `LZMADecompressor(format=FORMAT_XZ, memlimit=64<<20)` 對同一個檔會丟 `LZMAError: Memory usage limit exceeded`,可以補上。
  - 補了之後,自己壓出來的 preset 6 檔字典 8 MiB,要確認 memlimit 設在它之上。

### C2 S3 的 tracemalloc 門檻在規格自己選的壓縮等級下做不到,條款與預期值表照字面寫不出會綠的測試
severity: major
blocking: 是
引句:「用 tracemalloc 量的配置尖峰應低於上限加兩塊再加 1 MiB」

- **輸入:** 預期值表的做法照抄:上限調成 4 MiB,拿 preset 6、64 MiB 全零的 `.xz`,以 1 MiB 為塊、64 KiB 輸入,累積超過上限就停。
- **預期:** 尖峰低於 4+2+1 = 7 MiB。
- **實測:** 尖峰 14.04 MiB。
  - 多出來的是 preset 6 的 8 MiB 字典緩衝,它在輸出累積之前就配好了。
  - 補上 memlimit 也無法讓尖峰低於 7 MiB。
- **後果:** 實作者照字面寫會得到永遠紅的測試,只能偷偷放寬門檻,S3 就失去原本想守的「炸彈不吃光記憶體」。門檻要改成把字典大小算進去(上限加兩塊加字典加餘裕),或改量 bytearray 本身長度。

### C3 「壓縮檔對秘密掃描不透明」的前提沒查到依據,而且壓縮正好讓平台端推送前掃描看不到快照
severity: minor
blocking: 否
引句:「秘密掃描本來就排除卷證資料夾,卷證快照裡的程式差異也在分支的程式碼裡被掃過」

- 我在 `scripts/lumos` 與 `.github` 找不到任何「秘密掃描排除 `governance/review-reports/`」的程式或設定。
  - `_BOOKKEEPING_DIRS` 只管代碼審留痕豁免與 `pitfalls --diff`。
  - 這句要嘛查證補出處,要嘛改成不下斷言。
- 平台端的推送前密鑰偵測看的是 blob 文字。原本 `.patch` 裡的明文,壓成 `.xz` 後它看不到。
  - 程式碼本身仍會被掃,所以不是 major。
  - 但是舊輪快照多半含已被改掉的差異,例如曾經寫進又拿掉的秘密。這些只存在於快照,不在現行程式碼裡。
- 規格已把這點列在〈要人裁〉,但理由段的「本來就排除」要更正。

### C4 技能文件的凍結前停下規則漏了符號連結與子模組,凍結排除之後這兩種檔不會被任何人審
severity: minor
blocking: 否
引句:「有帶執行位元的檔、或副檔名不是紀錄類(.md、.json、.jsonl、.patch、.xz、.txt、.log)的檔,它就是碼不是紀錄——停下」

- **輸入:** 分支在卷證資料夾加 `x/r3-report.md`,mode 是 120000(符號連結,指到 repo 內外任意路徑)。
- **預期:** 停下。
- **實際:** 照字面不停。這個檔沒有執行位元,副檔名是 `.md`,而且排除之後快照裡完全沒有它。
- 讀側 `_prov_read` 用 `read_bytes` 會跟著連結走。內容仍要過帳上指紋,所以是讀取面不是完整性破口,評為 minor。
- 規則應再加「mode 不是 100644」(涵蓋 120000、160000)。`git diff --summary` 已經在那一步會印出 mode。

### C5 資安席一步改成「每筆資安席帳列都留住位元組」,尖峰記憶體從一份變成全部加總
severity: minor
blocking: 否
引句:「改成快照那一鍵用 `_prov_read`、留下位元組,取檔名用這一份,不再直接讀檔」

- 現行程式碼(`_disposal_security_step` 的取檔名那段)是逐筆讀、逐筆解碼、用完即丟。
- 規格的做法是 `good` 清單把每筆的位元組都留到後面。巢狀快照每輪約一倍,加總約最大那份的兩倍(124 MB 那條分支約 250 MB 位元組)。
- 〈資源〉只算了單份的 620 MB 解碼最壞值,沒算這個加總。改成「取完檔名就釋放位元組」即可,不需要為每筆都留。

### C6 壓縮後先 unlink 原檔、寫入沒有 fsync,斷電時 `.xz` 可能是空的而原檔已沒了
severity: minor
blocking: 否
引句:「兩次都過才刪原檔。不另寫第二套原子寫入」

- `_write_bytes_atomic` 在 `scripts/lumos` 裡沒有 `fsync`。
- 「寫完從磁碟讀回」讀的是頁面快取,不證明已落盤。
- 斷電在 `os.replace` 之後、資料落盤之前,原檔已刪、`.xz` 內容是空的。
- 〈不可逆〉的退路是「原檔若已提交過也能從版控歷史取回」。技能文件的順序是先壓縮、再壓提交,被壓掉的那個提交若已經是壓縮後的新提交,歷史就沒有原 blob。
- 判斷是 minor:斷電窗口很小,單人工具。補一個 `fsync` 的成本也很小。

### C7 回退段落的暫存檔 `.restore-tmp` 沒被 `.gitignore` 涵蓋
severity: minor
blocking: 否
引句:「tmp = dst + ".restore-tmp"」

- 規格只補了 `*.tmp-wlf`,回退腳本中途中斷留下的 `<p>.restore-tmp` 會被一般的 `git add governance` 帶進提交,等於又多一個大檔進歷史。
- 規格對 `*.tmp-wlf` 已寫明這個風險,對這支腳本沒寫。
- 回退腳本的 `d.decompress(f.read())` 也沒有 `max_length` 與 `memlimit`,同 C1,但它是人工、事後使用,只算附帶。

## 逐節記錄

- 現況、範圍、不做:已讀,除上面各條外無發現。引用的函式與程式行為都對得上。
- 做法的共用讀法:除 C1、C2 外,無其他發現。
  - `_prov_read` 的 `lexists` 先判原檔,存在就不後援,這點正確。
  - 一個旁支:`_nogo_snapshot_rows` 傳進去的是 `.resolve()` 之後的路徑,斷掉的符號連結會變成「目標路徑」去查 `.xz`。
  - 內容仍要過帳上指紋,不影響完整性,規格也說輕量審不會遇到壓縮檔,所以不另列一條。
- 讀側入口:已讀,無發現。
  - 逐個核對讀 `snapshot_path` 的地方,`grep` 只有 `1422`、`17772`、`41405`、`41448`、`41900`、`41957`。
  - 其中判定輪的檔都是壓縮指令不收的。
  - 我另外核對過「改用 `bytes.decode`」與「`read_text` 的換行轉換」對 `_patch_file_changes` 指紋的差異,結果相同,不是問題。
- 凍結判定與回放:已讀,無發現。
  - `_replay_git_blob` 對 `.xz` 同樣要求 HEAD 存在且與工作樹一致。
  - 凍結閉包與 `_gated_seat_rows` 對得上。
- 壓縮指令的位置判斷、帳上比對、最新一輪、判定輪:已讀,無 major 以上發現。
  - `_spec_freeze_out_path` 的片段取法與 `--repo` 對 `_vault_repo_root` 的選法已核對。
  - 規格另外要求帳檔「照凍結判定同一份」,這點與 `cmd_loop_replay` 一致。
- 寫入順序、離開碼、中斷殘檔:除 C6 外已讀,無發現。
- 記帳提醒與技能文件:除 C4、C7 外已讀,無發現。
- 〈相容〉:已讀,無發現。
  - 舊版 lumos 讀新卷證會判讀不到而擋下,規格已寫升級順序。
  - 每週回放只用現行 `verdict.json`,而規格已讓壓縮指令拒壓那份判定檔的判定輪。
- 風險類逐類:
  - 資源:C1、C2、C5。
  - 效能:無,規格量過 0.17 秒級,且不在熱路徑。
  - 回退路徑:C7。
  - 不可逆:C6。
  - 相容:無。
  - 守衛面:無新旗標;原檔優先、只後援快照鍵、判定輪拒壓,這幾道讀程式看起來互相扣得住。
- 修訂引入的新矛盾:沒找到「只改一處別處留舊說法」的案例。〈範圍〉、〈做法〉、S1-S17、預期值表、〈要人裁〉、〈審計修正紀錄〉互相對得上;離開碼與檢查順序的字面也一致。唯一對不上的是 S3 的數字(C2)。

## 固定席節點(圖譜)

- `Systems/loop-convergence-recording`:節點內有一條 RULE 是「蓋過章的判準不再改它的判定」,針對引句核對。這份設計不改引句判準,也不改 `_quote_rows_full_span_v1`,判不影響。節點沒有 `★INVARIANT★` 之類的合約行,也沒有與讀卷證直接相關的 PITFALL。
- `Systems/pitfalls-code-loop`:沒有 `★INVARIANT★` / `★IRREVERSIBLE★` / `★CHECKPOINT★`,也沒有 RULE 或 PITFALL。設計只改技能文件裡的凍結指令,判不影響。
- `Issues/審查快照層層包進前幾輪卷證會超過推送單檔上限`:派工訊息註明只在凍結提交裡、會談目錄沒有,沒附到。

最高等級 major,blocking 2 條(C1、C2)。
