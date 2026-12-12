severity: minor

審材:`r2-pkg-src.patch` 全部讀完,另讀修補差異與案例檔。我在臨時 clone 實際跑了產包、讀包、掛鉤旗標、截斷邊界,也對幾個關鍵守衛做了變異測試。`-k evidence_pack` 181 案全綠。

## Finding

### F1 截斷估算偏小,超限很多時會把整組條目全刪,留不到 1 MB 容得下的量(題:邊界/資源)
severity: minor
blocking: 否
引句:「acc += len(_evidence_pack_dump(items[n])) + 4」
`scripts/lumos:82053`(`_evidence_cut_tail`)
- **失敗場景**:輸入是 100000 筆 lint 告警(每筆 source、rule、file、line)。
- **走法**:`_evidence_cut_tail` 用「單筆獨立序列化的長度加 4」估每筆能抵多少位元組。條目實際嵌在 `items` 陣列裡,縮排比獨立序列化多約 17 位元組,所以估值偏小。
- **結果**:要累積到 `over + 32` 得刪比實際需要更多的筆數。當原始大小超過上限約 12 倍時,估算要刪的筆數超過總筆數,整組 `lint:*` 被刪光(留 0 筆、檔只剩 453 位元組),實際上 1 MB 還容得下約 7700 筆。
- **後果**:不是壞資料,狀態列有誠實記「另有 100000 筆沒寫進來」。但審查席拿不到本來放得下的證據。計劃寫的是「各來源從自己的尾端刪」「寧可少列」,這是刪過頭。
- **重現**:對 `_evidence_pack_build` 餵 N 筆 `{"source":"lint:a","rule":"R%d"%(i%50),"file":"dir/f%d.py"%(i%900),"line":i}`,三列正常來源狀態列。
  | N | 輸出位元組 | 留下筆數 |
  |---|---|---|
  | 8000 | 940749 | 8000 |
  | 20000 | 913582 | 7731 |
  | 60000 | 428203 | 3612 |
  | 100000 | 453 | 0 |
  | 150000 | 453 | 0 |
- 60000 筆時只用了 428 KB,已經多刪;100000 筆時全刪。
- **歸因:有證據的原有漏查。** 修前 `51f9d242d` 同一腳本、同一組輸入,結果逐列相同(`scripts/lumos:80544` 同一行)。修補沒碰這段,不是回歸。
- 同一案例證據:
  - claim:超限時只刪到剛好夠。
  - input:如上。
  - expected:留下約 7700 筆。
  - case_source:計劃 [S5] 的 20000 筆案例只驗「檔 ≤ 1 MB、有被刪、狀態列寫另有幾筆」,沒驗還留幾筆。
  - before 與 after:同上表。

## 修補鏡頭三問

1. **原問題的修復效果,各有行為證據。**
   - G8:2000 筆中文 200 字檔名的密鑰命中加 100 筆 lint。修前丟 `ValueError 證據包刪完可刪的來源還是超過 1048576 位元組`。修後輸出 1040426 位元組、留 1397 筆、lint 記另有 100、密鑰記另有 603,中文照原樣。
   - G12:`abc` 現在回 rc2 與 `pack_fail: bad_range`,修前是 `git_failed`。
   - G1:`_lens_evidence_load` 改叫 `_repo_file_lstat_why` 與 `_read_nofollow_capped`。變異拿掉 strict 的 `..` 檢查,`t_lens_evidence_shared_read_guard` 轉紅。
   - G9:維持有測試(`t_evidence_pack_lint_not_checked` 綠),我沒另外造情境。
2. **修補處的正常、錯誤與相鄰路徑仍成立。**
   - 實跑:真實範圍連跑兩次與從子目錄用相對 `--out` 跑,sha256 相同。
   - 實跑:`--out` 指到檔案底下回 `out_outside_repo`。
   - 實跑:`abc` 回 `bad_range`。
   - 實跑:範圍只改 README 時寫出 0 筆、狀態照列。
   - 實跑:`dispatch-lens --evidence` 證據包段排在圖譜段前,JSON 有 `evidence_text`。
   - spec-freeze 拆函式:`_spec_freeze_lstat` 改為包 `_repo_file_lstat_why`,`--out` 路徑檢查改叫 `_review_reports_segs_ok`,行為等價。修前逐案原始輸出沒另存,「修前也成功」只能引用測試紀錄。
3. **新發現的同一案例修前修後相同**,見 F1。

## 變異測試
每個變異各自讓對應測試轉紅,守衛有效:
- 拿掉 `b == h` 空範圍檢查
- 掛鉤重叫時不拿掉 `--evidence=`
- 拿掉 head 比對(只比 base)
- 密鑰必答小節的 50 筆上限

## 逐項走過、沒找到錯的
- 範圍兩端核對:`range_mismatch` 把 base 與 head 各自分開比對。
- 編號撞號、六欄全同併一筆、鍵排序、連跑兩次逐位元相同。
- 剛好 1048576 位元組:寫端 `len(data) > cap` 才截,讀端 `st_size > cap` 才拒,一致。
- 截斷迴圈每回至少刪一筆,必定終止。
- 資源:`_LINT_WT_REG["work"]` 在 `_lint_new_tools` 的 finally 歸 None。`_lint_wt_end` 與兩段式訊號都收子程序群組和暫存目錄。
- 閘關閉:`_dispatch_lens_evidence` 回 `("","")`,走回原路徑。
- 新舊互讀:新掛鉤配舊 lumos 的 rc2 空輸出會重叫。掛鉤讀到的是安裝版 lumos,這是常態。

## pitfalls manifest(1 條)
- `scripts/lumos:81627` 的 `open(` 資源題:判誤報。那是 `_read_nofollow_capped` 裡的 `os.open`,`fdopen` 失敗會 `os.close(fd)`,成功後由 `with fh` 關閉,讀取出錯也會關。

## 圖譜固定席與殘留
- 這次新增的殘留:`git diff 17c72e58..531d1bb3 -- governance/residual-index.json` 無變動,`docs/.governance-log.jsonl` 新增 39 行,`residual-ask` 列為 0。沒有新增殘留,問答沒有換編號或改字重問,也沒有被當成另一個代理。
- `pitfalls-code-loop`(RISK)與 `loop-convergence-recording`(RISK):本次沒改 `pitfalls` 的判定或帳本,只是在同程序呼叫 `cmd_pitfalls(no_lint=True)`,不影響。
- `guard-kill`(rc 優先序、JSON 純度兩條 INVARIANT):動到的是 `_situation_rule_force_exit` 加選用回呼 `on_force`。沒設回呼的呼叫端行為不變,不影響。
- `lumos-cli-read`(search 排除 superseded):沒碰 search,不影響。
- `bound-tests-gate`:沒碰 code-loop check,不影響。
- `lumos-cli-lifecycle`(re-inject 不動 sentinel 外內容):沒碰 re-inject,不影響。
- `design-loop`(處置閘第五步):`--spec` 路徑只多印一行提醒、不附證據包,不影響。
- `reversibility-governance-ledger`:沒碰,不影響。

## 角色卡
- `be-api-compat`:舊版 lumos 不認 `--evidence`,舊版 lumos 遇到時走掛鉤重叫。新增的 `evidence_text`、`evidence_fail` 是新增欄位,沒有改名、刪欄或改預設值。
- `be-authz`:本次是本機 CLI,沒有網路端點。讀寫路徑限定在 `governance/review-reports/` 底下,有逐段 lstat、`O_NOFOLLOW`、大小上限。

## 沒驗的
- 秘密掃描(範圍 6)這次不做,沒驗。
- 掛鉤端對端:`_trusted_lumos()` 指向安裝版,我只驗了 argv 組法與重叫邏輯,沒用真掛鉤跑一次新 lumos。
- pitfalls 本身的缺陷,不歸本次改動:當同一範圍有兩支路徑含引號與中文的 `.py` 檔時,git 會對路徑做八進位跳脫,pitfalls 把後一支的 claim 記到前一支的檔名上。我在 `mini` 臨時 repo 看到,`cmd_pitfalls` 不在本次 diff 內,不列 finding。

最高嚴重度:minor
