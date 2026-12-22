severity: clean

我逐 hunk 讀完「程式包」(`scripts/hooks/pre-push` 與 `scripts/lumos`),沒找到會做出錯行為的邊界問題。我只讀程式與測試,沒有另外建 clone 去實跑兩個版本,所以每條判斷的依據都是讀碼。

**1. 掛鉤的 `have_vault` 補上根目錄型知識庫**
- 掛鉤的判法是 `[[ -d MOC && ( -d Verification || -d Systems ) ]]`。我拿它跟 `scripts/lumos` 在 47285af 的 `_vault_in` 逐條對照,規則一致。
- 唯一的小差異是 `docs/.xxx-knowledge` 這類以點開頭的目錄:`_vault_in` 認,bash 的 `docs/*-knowledge` glob 不認。這種目錄名不實際,不算 finding。
- 掛鉤先 `cd "$REPO_ROOT"` 才判,所以相對路徑的 `-d` 成立。
- 這個變數在 spec-gate 那段(約 L648、L679)會連動。根目錄型知識庫現在會真的叫規格閘,不再記「沒有知識庫」,這是預期行為。
- 測試 `t_prepush_standalone_vault_runs_gates` 涵蓋四個邊界:MOC 加 Systems、MOC 加 Verification、只有 MOC、完全沒有。邊界覆蓋足夠。

**2. `cmd_push_summary` 的 N=0 且沒有四欄行**
- 輸入走查:檔不存在,`OSError` 讓 `raw=""`;空檔;只有無 tab 的雜訊行;只有空行。這四種都得到 `any4=False`、`n=0`,印「沒有閘留下結果」並回 0,不記帳。
- 三欄舊檔一定會算進 blocked,所以 n 至少是 1,不會掉進這個分支。
- 狀態欄寫錯(例如大寫 `BLOCKED`)的行會被丟掉,但掛鉤自己不會寫出這種行。
- 這條路徑不會錯放。掛鉤只看自己記憶體裡的 `_PP_BLOCKED`,彙總回什麼都不改變擋不擋。
- 只推刪除時,`pp_record_ref_gates_skipped ""` 寫入九行 skipped 四欄,所以也不會誤入這個分支。
- 測試 `t_push_summary_no_rows_says_no_result` 涵蓋空檔、雜訊行、空行、檔不存在、四欄全 passed,而且斷言沒有記帳。

**3. 握手**
- 我把正規式 `^LUMOS-HOOK-API:\ ([0-9]{1,9})$` 逐個輸入走了一遍。
  - 00:`10#00` 得 0,小於最低版本,被擋。
  - 08 與前導零:用 `10#` 十進位解讀,不會當八進位。
  - 十位數以上:不符合,被擋。
  - 帶 `\r`:`tr -d '\r'` 先去掉。
  - 帶 BOM 或多行:只取第一行,BOM 讓格式不符而被擋,方向是安全的。
  - 輸出空:顯示「沒有輸出」。
- rc 分類也對:0 或 2 講版本對不上,其他非零講 lumos 跑不起來,被訊號中斷就停下。

**4. 這輪修補的其餘 hunk**
- 新增的探針註解與 `_HOOK_API_VERSION` 註解都只是註解,行為不變。
- `HELP_WHEN` 的字串只是文字,我沒找到會讓字串錯誤使用的呼叫端。

**5. 圖譜鏡頭**
- 這次沒附固定席節點,也沒有「新增殘留」段,所以沒有逐條必答的項目。
- 從 diff 看,沒有東西會破壞宣稱的合約:`_PUSH_GATES` 與 `_CL_KIND_SAY` 都沒動,hook-api 版本沒變,四欄格式沒變。

歸因:沒有 finding,所以不需要判歸因。配對案例我只做了讀碼核對,沒有在修前版本重跑,「修前新測試紅」那部分維持未判定。

severity: clean
