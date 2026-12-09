severity: major

我逐 hunk 讀完程式那一包,也實際跑了。五段重算共用、批次切段和退回路徑,找不到會讓輸出改變的輸入。有兩個必要行為沒有斷言守住:我把它們改壞,`t_doctor_scans_do_not_grow_with_note_count` 都照綠。

我試過的輸入,批次都跟逐個問一致:
- 有三個上一版的合併提交(octopus)。
- 改名加修改。
- 檔名含空白、中文與換行。
- 補丁內容行是 40 個十六進位字元(補丁內容行都帶前綴,不會撞上編號行)。
- `vault_rel` 為 `kg` 與 `.`。
- `base=None`。

做法:對同一段歷史,各跑一次批次與強制退回逐個問,結果相同。

### F1 查門表與單筆查詢拿掉 NFC 正規化,測試照綠
severity: major
blocking: 是
引句:「doors[nfc(str(d.get("loop", "")))] = _rec_plan_risk(d)」
file: `scripts/test_lumos.py:65340`(`t_doctor_scans_do_not_grow_with_note_count` 起始處,審查帳與逃逸紀錄的迴圈名全是 ASCII:`loop-a`、`loop-b`)
原本逐筆查的版本是 `nfc(...)==nfc(loop_id)` 比對,這是刻意的(中文迴圈名在 macOS 可能是 NFD)。新版在建表時與查表時都保留了 `nfc`,但測試沒有任何 NFD 與 NFC 不同形的輸入。
重現:
1. 在 `scripts/lumos` 的複本,把 `_door_map` 的 `doors[nfc(str(d.get("loop", "")))]` 改成 `doors[str(d.get("loop", ""))]`。
2. 同一份複本裡,把 `_door_for_loop` 的 `.get(nfc(loop_id), "unknown")` 改成 `.get(loop_id, "unknown")`。
3. 跑 `-k t_doctor_scans_do_not_grow_with_note_count`,輸出 `14 passed, 0 failed`。
後果:審查帳寫 NFD、逃逸紀錄寫 NFC 的迴圈,查不到門就掉到 `unknown`。逃逸分類(風險低、風險高、風險不明)會錯,而撤除條件分子的 `_tw_esc` 只收風險低的,分子也會少算。計劃 S4 要求「每筆應照那條迴圈最後一次帶門的留痕分類」,這個測試是 S4 唯一的驗證。

### F2 檔案清單拿掉跳過資料夾的過濾,測試照綠
severity: major
blocking: 是
引句:「dirs[:] = [d for d in dirs if d not in CODE_SKIP_DIRS]」
file: `scripts/lumos:6228`(`CODE_SKIP_DIRS` 含 `.git`、`node_modules`、`bin`、`obj`、`dist`、`build`、`vendor` 等)
計劃〈做法〉寫「照舊跳過不掃的資料夾」。測試的假專案只有 `src/` 與 `docs/`,沒有放任何會被跳過的資料夾。
重現:
1. 把 `_n_files` 裡那一行刪掉。
2. 跑 `-k t_doctor_scans_do_not_grow_with_note_count`,輸出 `14 passed, 0 failed`。
後果:標記 `in=**/*.cs` 這類 glob 會算進 `node_modules` 或 `build` 底下的檔案。數字重算的「實測」值會變,可能多報漂移,也可能提早撞上 4000 檔的上限。S2 的斷言只數走根目錄的次數與一個固定的 3 與 5。

### F3 合併提交第二個上一版沒有批次的斷言
severity: minor
blocking: 否
引句:「for k in (1, 2):」
file: `scripts/test_lumos.py:65340`(`t_notelines_range_batches_git_calls`)
把 `for k in (1, 2)` 改成 `for k in (1,)` 後,該測試 `9 passed, 0 failed`。結果不變、只是退回逐個問,所以這是效能面的覆蓋缺口。計劃〈做法〉寫了「合併提交對第一個、第二個上一版各問一批」,但「次數不隨提交數增加」的斷言(①)只用線性歷史,沒有合併提交的規模放大。

### 其他確認
- 規格對照:預期值表 S1 到 S6 各列都有對應斷言。S6 的 64 字元編號、分支名、換行注入都在 `odd` 裡。S7 沿用既有測試。
- 合併提交那一步照舊逐個問,屬計劃〈不做〉的已知範圍,沒有報。
- 我也試了把批次輸出的收尾檢查、編號行順序檢查、第一段前的雜訊處理各改壞,測試都照綠。要觸發它們得讓路徑名正好等於這批裡的某個提交編號,實務上不可能,所以不當成 finding。
- 我以 `-U0`、`-M` 的批次與逐個問比對,另做了一個小實驗:`git diff-tree --stdin` 遇到不存在的第一個編號時靜默跳過、離開碼為 0。但編號來自 `rev-list`,不會發生,不報。

臨時目錄 `/tmp/lumos-seat-work/code-體檢變慢/正確性-sonnet` 已用字面指令刪除。測試沒有紅,所以沒有留下 `gctl-run-*` 現場。

總結:共 3 條,最高等級 major。
