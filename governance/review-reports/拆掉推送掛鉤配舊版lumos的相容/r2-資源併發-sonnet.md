severity: minor

## 總評
握手改成回傳碼加固定格式後，中斷方向是穩的，我沒找到把擋下變成放行的路徑。我只抓到 4 條小問題。

- **握手期間 Ctrl-C。** 我用 Python 的 `Popen` 送 SIGINT，時間點在啟動後 0.1 秒到 1.05 秒之間，結果每次都是被訊號殺掉，bash 會讀到 130。`lumos nosuchcmd` 本身要約 1.1 秒（`time` 實測，`lumos` 是 7MB 單檔，每次都重新編譯）。所以握手加上不擋時的彙總，每次推送多約 2.2 秒，這個數字可以接受。
- **握手過了之後被中斷。** `pre-push` 的 INT 與 TERM 陷阱、EXIT 清暫存都在握手之前裝好，握手後 `exit 1` 或 `exit 130` 都會清暫存。
- **暫存資料夾中途被清。** 握手不用暫存檔。`pp_record_gate` 照 `pp_record_block` 包成一組重導向就不會印雜訊。暫存檔丟了只會讓彙總多印「沒留下結果」，不會放行。
- **推送有很多 ref。** `pp_record_gate` 只是追加一行 printf，相對每個 ref 每道閘都要叫一次約 1 秒的 lumos，可以忽略。
- **標準錯誤很大。** 握手的標準錯誤被丟掉，不是問題。代碼審那道用 `2>&1` 收，是既有行為，spec 沒改它。

## 逐條 finding

### 1. 第二套假 lumos 不認 `hook-api`，會讓一批未列入的測試全紅，而且〈範圍〉9 的基準子集抓不到
severity: minor
blocking: 否（實作時會被測試擋住，只是簽名說明會漏列、要補簽一次）
- spec 段落：〈範圍〉9「假 lumos `_PPC_FAKE`:認 `hook-api`…」與最後一條「實作前先跑一次 `-k prepush`、`-k push_summary`、`-k contract_diff`、`-k secret_scan` 子集」。
- 引句：「實作前先跑一次 `-k prepush`、`-k push_summary`、`-k contract_diff`、`-k secret_scan` 子集,把實際紅的清單跟上面對一次,多出來的補進實作紀錄。」
- 問題：測試總檔裡還有另一支獨立的假 lumos `_dr_hook_fakes`，由 `_dr_hook_run` 使用。
  - 它沒有 `hook-api` 分支，走到最後 `sys.exit(0)`，標準輸出是空的。
  - 套上握手規則後（回 0 但格式不對），掛鉤會擋下並 `exit 1`，所有靠它的測試都拿到 rc 1。
  - 用到它的測試有 6 支：`t_doctor_drift_ci_template_start_fallback`、`t_note_audit_reread_check_wired`、`t_prepush_and_ci_wire_drift_check`、`t_prepush_drift_range_ref_shapes`、`t_prepush_drift_start_mainline_shapes`、`t_reread_block_hook_and_ci_wiring`。
  - 〈範圍〉9 只提 `_PPC_FAKE`，改測試清單裡一支都沒列。
  - 四個 `-k` 關鍵字只抓得到名字含 `prepush` 的那三支。
  - 另外三支不含這四個關鍵字，所以步驟 84 的紅清單對不齊：`t_doctor_drift_ci_template_start_fallback`、`t_note_audit_reread_check_wired`、`t_reread_block_hook_and_ci_wiring`。
  - 「先說明、等回『簽』才簽名」的清單會因此漏列，簽完後還得再簽一次。
- file: `scripts/test_lumos.py:97695`（`_dr_hook_fakes` 的假 lumos，只認 `python-path`、`drift`、`impact`、`pitfalls`，其餘 `sys.exit(0)`）
- file: `scripts/test_lumos.py:97731`（`_dr_hook_run`）
- file: `scripts/test_lumos.py:107735`（`t_reread_block_hook_and_ci_wiring` 呼叫它）
- 建議的改法：〈範圍〉9 的假 lumos 改成「所有假 lumos（`_PPC_FAKE`、`_dr_hook_fakes`）都認 `hook-api`」，基準子集加 `-k drift`、`-k reread`、`-k secev`。

### 2. 握手把「lumos 壞掉或崩潰」也講成「版本對不上」，而且標準錯誤被丟掉、錯誤訊息裡沒有回傳碼
severity: minor
blocking: 否（仍然擋下，只是診斷與建議的修法是錯的）
- spec 段落：〈範圍〉5。
- 引句：「其他情形(不認得這支子指令回 2、印出的不是那個格式、數字比最低版本小)→ 掛鉤自己印兩行就 `exit 1`」
- 引句：「標準錯誤丟掉(`2>/dev/null`),判法只看回傳碼與標準輸出那一行,不比錯誤字樣。」
- 情境：在改 `scripts/lumos` 的工作樹裡，這個檔剛好有語法錯誤，或被 git 切換到一半，或 Python 起不來。
  - `lumos hook-api` 會 rc 1，traceback 只出現在被丟掉的標準錯誤，標準輸出是空的。
  - 掛鉤印「lumos 回:」後面是空的，第二行叫人「先把這個分支合上最新主線」或「`--no-verify`」。
  - 在這之前，同樣的壞 lumos 只會讓各道閘各自回非零（多數變成「這次沒檢查」或擋下），使用者看得到 traceback。
  - 現在整個推送一開始就擋下，而且看不到原因，還被引去用 `--no-verify`。
- 補法：訊息裡帶上回傳碼，標準輸出為空時註明「lumos 沒有輸出」，或把標準錯誤的末行也放進去。
- file: `scripts/lumos:110679`（`_cli()` 只接 `WriteBlocked`，其他例外直接成 traceback、回傳碼 1）

### 3. 「沒留下結果」在兩種情形下是假的
severity: minor
blocking: 否
- spec 段落：〈範圍〉1、2。
- 引句：「表上有但擋下檔沒有任何一筆的寫「? <中文名>:沒留下結果」」
- 引句：「逐 ref 的閘遇到刪除遠端分支的推送行照舊跳過、不記(那不是一次檢查)」
- 情境一（舊掛鉤配新 lumos）：舊掛鉤只寫三欄的 block 行，從不寫 `pass`／`skip`。
  - 舊掛鉤只在有擋下時才叫 `push-summary`。
  - 新 lumos 的「其他閘」那段在這種檔案裡會把其餘 11 道全印成「? 沒留下結果」。
  - 其實沒有任何東西「留不下」，是舊掛鉤根本不記。這會讓人以為暫存檔壞了。
  - 〈實務隱患〉只寫了「新 lumos 照收成擋下」，沒講要不要省略這一段。
- 情境二（只推刪除遠端分支，而 `anchor`、`doctor` 或 `anchor-baseline` 擋下）：
  - 掛鉤在迴圈頭 `continue`，9 道逐 ref 的閘一筆都沒記。
  - S1 第 136 列預期照樣印彙總，結果會多 9 行「? 沒留下結果」。
- 補法：在新 lumos 判斷「全部是三欄」時省略「沒留下結果」，或把刪除推送記成 `skip`「沒有程式推送」。
- file: `scripts/hooks/pre-push:538`（刪除 ref 的 `continue`）
- file: `scripts/lumos:87014`（目前 `push-summary` 只收三欄、其餘行被丟）

### 4. 「逐 ref 的八道」數目錯了，應該是九道
severity: minor
blocking: 否
- spec 段落：〈範圍〉1，空樹算不出來的那一條。
- 引句：「空樹編號算不出來(`_EMPTY_TREE` 是空的)時逐 ref 的八道各記一筆(一句「算不出空樹」)」
- 現況：逐 ref 迴圈裡的閘有 9 道：`home`、`note-shape`、`spec-gate`、`code-loop`、`drift`、`room-guard`、`secret-scan`、`contract-diff`、`reread`。
- 加上迴圈外的 `anchor`、`anchor-baseline`、`doctor`，正好湊成 12 道。
- 照字面做「八道」，會漏一道，該道在彙總裡變成「沒留下結果」。
- 同一句還有歧義：「各記一筆」沒講是每個 ref 一筆，還是整次推送一筆。
- file: `scripts/hooks/pre-push:542`（`[[ -z "$_EMPTY_TREE" ]] && continue`，連 `home`、`note-shape` 都被一起跳過）

### 5. 新增的守衛與新測試沒有清單，也沒綁驗收條款
severity: minor
blocking: 否
- spec 段落：〈範圍〉3 與〈範圍〉9。
- 引句：「改成同一支檔內的守衛:lumos 產生的每個 `reason_kind` 字面值都在 `_CL_KIND_SAY` 裡」
- 引句：「刪:`t_prepush_cl_reason_table_matches_lumos`(由 S3 的新守衛取代)」
- 問題：被刪的雙向守衛，由「S3 的新守衛」取代，但 S3 的條款只綁 `t_push_summary_cl_kind_sentence`（驗句子），沒有一條綁「lumos 產生的 `reason_kind` 都在表上、表上每個種類都有程式會產生」這個守衛。
  - 這支守衛沒有測試名，也沒有 `[test:]`。
  - 〈範圍〉9 標題寫「增刪改」，卻沒有「增」的清單。
  - 新增測試名只散見於 S1 到 S8：`t_prepush_summary_lists_every_gate`、`t_prepush_summary_no_block_one_line`、`t_prepush_no_lumos_probes`、`t_prepush_summary_failure_one_line`、`t_push_gates_table_matches_hook`。
  - 還要補一個名字，或明說併進 `t_push_summary_cl_kind_sentence`，否則舊守衛刪掉後這個方向沒有測試守。
- file: `scripts/lumos:106255`（`reason_kind` 目前由 `hit(..., reason_kind=…)` 與少數字面值產生）

## 逐節
- 用詞、為什麼、需求原話：已讀，無 finding。
- 範圍 1：見 finding 3、4。
- 範圍 2：見 finding 3。
- 範圍 3：見 finding 5。
- 範圍 4：已讀，無 finding。
- 範圍 5：見 finding 2。
- 範圍 6：已讀，無 finding。
  - 把 `push-summary` 從「中斷不停」移到「中斷就停」符合現況，`pre-push` 第 111 行確實列它為「中斷不停」。
- 範圍 7：已讀，無 finding。
- 範圍 8：已讀，無 finding。
  - 引用的 10 篇節點與計劃檔我逐一核對都存在。
- 範圍 9：見 finding 1、5。
- 不做、驗收條款、預期值表、依據來源：已讀，無 finding。
- 實務隱患、合約候選、回退、審計修正紀錄：已讀，無 finding。

## 實務隱患逐類
- **中斷把擋下變放行**：無。握手的 128 以上走 `pp_stop_if_signaled`，擋不擋仍只看純量，Ctrl-C 與 SIGTERM 實測都是非零。
- **殘檔**：無。握手不建檔，其他暫存檔都在 `$_PP_TMP`，由 EXIT 陷阱整個清。
- **握手卡住**：同既有各道閘（沒有逾時），會多一個停留點，但只擋不放。
- **成本**：每次推送約 +2.2 秒，可接受。
- **大型輸入**：推送很多 ref 時，額外記錄的成本遠小於逐 ref 呼叫 lumos 的成本。
- **金流、對外送出、不可逆**：無，spec 的排除理由成立。

## 固定席節點判斷
- `Systems/bound-tests-gate` 的 ★INVARIANT★（code-loop 對綁定測試逐支真跑、任一紅或懸空即擋、rc1）：不影響。spec 只動掛鉤的記錄與彙總，擋不擋仍只看 `_PP_BLOCKED`。
- `Systems/pitfalls-code-loop` 與 `Systems/secret-scan`、`Systems/contract-diff`：不影響合約行為。這兩條 WHY 要作廢的處理已列在〈範圍〉8。

最嚴重 severity：minor。blocking 共 0 條。
