severity: major

固定席節點判定:
- `Systems/bound-tests-gate`(★INVARIANT★ code-loop check 對綁定測試逐支真跑,紅或證不出就 blocked=True rc1):不影響。這份設計不動 `code-loop check` 的判定,只改掛鉤怎麼記帳和彙總。`--keep-going` 與 `LUMOS-BLOCKS:` 照舊,rc1 仍然擋。
- `Systems/pitfalls-code-loop`:不影響。`_CL_KIND_SAY` 只是表達句子的位置,不改 `reason_kind` 的產生。

## 逐條 finding

**F1 暫存檔寫不進去時,七道閘會被誤擋**
severity: major
blocking: 是(原本會放行的情形變成擋下,而且整支掛鉤不再跑那道閘)
- 段落:〈範圍〉5 拿錯誤輸出,與〈實務隱患〉標準錯誤改寫進暫存檔。
- 引句:「其他七道今天把標準錯誤直接印到終端,改成執行時寫進這次推送暫存資料夾」
- 問題:指令後面接 `2>"$_PP_TMP/…"`,檔案開不起來時 bash 不會執行那條指令,直接回 1。我在 /bin/bash 3.2.57 實測:目錄被刪後 `bash -c '…' 2>"$T/e.err" || rc=$?` 給 `rc=1`,而且指令根本沒跑。
- 會壞的輸入:`$_PP_TMP` 在推送中途被清掉。例如別的會談清暫存,或 TMPDIR 清理。掛鉤自己的註解把這個情形當成真實存在(`tee 寫不進留底檔(暫存目錄被刪)`、`清單檔寫不進去(暫存目錄被刪)`)。
- 走到哪一段會壞:`home`、`note-shape`、`drift`、`room-guard`、`secret-scan`、`contract-diff`、`reread` 這七道都把 rc1 當擋下,所以全部被誤擋。使用者看到的是「有程式檔沒有家」之類的擋下訊息,但 lumos 根本沒跑。
- 今天這七道直接印到終端,不依賴暫存目錄。
- spec 只寫「EXIT 陷阱會清」,沒有要求重導向包成 `{ …; } 2>/dev/null` 這類容錯,也沒有要求檔開不起來時退回直接印到終端。
- file: `scripts/hooks/pre-push:134` `pp_record_block` 為了這件事把重導向包成一組。
- file: `scripts/hooks/pre-push:570` `home check` 現況是 `|| nh_rc=$?`,rc1 即擋。

**F2 `_PP_BR_ARGERR` 沒有初始化也沒有每次重設**
severity: major
blocking: 是
- 段落:〈範圍〉5 推送範圍起點。
- 引句:「判到參數錯誤時只設一個變數 `_PP_BR_ARGERR=1`、不在函式裡記擋下」
- 問題:spec 只說「設成 1」,沒說進函式先清成 0。
- 會壞的輸入 A:一次推 `refs/heads/a`(push-range 回參數錯,變數設 1)再推 `refs/tags/v1`。`pp_block_range_for` 在標籤時於第 74 行 `return 0` 直接離開,不會重算,變數仍是 1。逐 ref 迴圈叫完後讀到殘值,替標籤誤記一筆 `push-range` 擋下。
- 會壞的輸入 B:任何一次 push-range 都成功的推送。掛鉤第 19 行是 `set -u`,變數從沒被設過,迴圈讀它會直接 `unbound variable` 而中止掛鉤。我實測 3.2 的 `[[ "$_NOPE" == 1 ]]` 結果是 `unbound variable`、exit 1。
- 影響:照 spec 字面實作,正常的健康推送也會被打死。
- file: `scripts/hooks/pre-push:72` 函式開頭只做 `_PP_BR="$(pp_range_for …)"`,沒有任何重設。

**F3 純刪除推送被擋時,彙總與治理帳整個消失**
severity: minor
blocking: 否(擋下本身不受影響,只掉彙總)
- 段落:〈範圍〉6 與〈範圍〉2,spec 內部矛盾。
- 引句:「掛鉤在判斷點不論擋不擋都叫 `push-summary`(不擋時帶 `--count 0`)」
- 引句:「推送行全是刪除遠端分支時(非刪除的推送行數是 0)不叫。」
- 會壞的輸入:`git push origin :refs/heads/x`,同時裁判檔沒簽名。
- 走到哪一段:掛鉤第 389 行註解寫明「只推刪除也擋」,`anchor`、`doctor` 照跑並可擋下。這時 `_PP_NREFS=0`,spec 規定不叫 `push-summary`,而 `pp_plain_summary` 已被刪。
- 結果:什麼彙總都不印,「裁判檔沒簽名」提示不見,治理帳也少一筆 `prepush-summary`。今天 `pp_plain_summary` 或 `push-summary` 在這個情形都會印。
- spec 沒說被擋、`--refs 0` 時要印什麼。
- file: `scripts/hooks/pre-push:897` 現況是 `_PP_BLOCKED -eq 1` 就叫,不看 `_PP_NREFS`。

**F4 參數錯誤字樣的比對沒說對哪段輸出、在哪裡比,合併輸出可能被筆記內容誤觸發 ⚠**
severity: minor
blocking: 否
- 段落:〈範圍〉5。
- 引句:「有 lumos 的參數錯誤開頭」
- 引句:「規格閘(今天 `2>&1 | tee`)與代碼審判定(今天 `2>&1` 進變數)直接用手上那份」
- 問題:這兩道的檔案或變數是 stdout 與 stderr 合併。spec 只說「標準錯誤裡有」,沒說要不要錨在行首,也沒說比對的是整份輸出還是某一行。
- 會壞的輸入:這份計劃本身(第 64、130 行)和相關筆記逐字引了「擋下:不認得這幾個參數」。規格閘或代碼審在 rc 非 0、1 且輸出裡印出筆記或條款原文時,會被誤判成版本不合。
- 結果:把本來放行的工具錯誤變成擋下,並印「版本對不上」。
- ⚠ 沒找到實際會印出筆記原文的非零路徑,所以只定 minor。

**F5 doctor 不判版本對不上,與開頭承諾的「那一道擋下並講版本對不上」不一致**
severity: minor
blocking: 否
- 段落:白話段與〈範圍〉5 末段。
- 引句:「掛鉤一律帶新旗標,lumos 不認得參數時那一道擋下並講」
- 引句:「裁判簽名、圖譜健檢今天任何非零都擋,不加這個判法。」
- 會壞的輸入:舊 lumos 不認得 `--capped`。
- 走到哪一段:`doctor` 是掛鉤最早帶新旗標的一道,探針拿掉後 rc2,被擋。
- 結果:使用者看到固定句「擋下:知識庫健康檢查發現問題(細節在上面)」與三條路,沒有一句「版本對不上」,還會被導去修筆記或 `--no-verify`。
- 同樣的情形也出現在 `anchor` 這一道。
- file: `scripts/hooks/pre-push:474` 現況用探針決定要不要帶 `--capped`。
- file: `scripts/hooks/pre-push:481` 到 `493` 是固定訊息。

**F6 錯誤輸出改成跑完才印,被訊號中斷時整段輸出會丟掉**
severity: minor
blocking: 否
- 段落:〈範圍〉5。
- 引句:「所以那一道的標準錯誤改成跑完才一次印出,跟標準輸出的先後可能變」
- 問題:spec 沒說「原樣印回」跟 `pp_stop_if_signaled` 誰先。
- 會壞的輸入:`secret-scan` 或 `reread` 跑到一半按 Ctrl-C(rc≥128,或 INT 陷阱 `exit 130`)。
- 結果:若停下排在印回之前,已累積的進度與錯誤全進不了終端,使用者只看到「被中斷」。
- 另外,最壞約 60 秒的 `drift` 現在整段期間沒有任何輸出,看起來像卡住。
- file: `scripts/hooks/pre-push:779` 與 `797`,現況是跑完立刻 `pp_stop_if_signaled`。

**F7 〈實務隱患〉漏了「新掛鉤配舊 lumos」時 `push-summary` 的退化**
severity: minor
blocking: 否
- 段落:〈實務隱患〉擋下檔格式改了。
- 引句:「`push-summary` 只收四欄,舊掛鉤配新 lumos 時舊掛鉤寫三欄、新 lumos 一行都不收」
- 問題:〈為什麼〉第 3 點說今天真的會發生的是新掛鉤配舊 lumos,但這一段只寫了反方向。
- 會壞的輸入:停在舊主線的分支(舊 lumos),共用新掛鉤。
- 走到哪一段:舊 `cmd_push_summary` 對每行檢查 `len(parts) != 3`,四欄的 `block` 與 `pass` 行全部被丟。`push-summary` 的參數沒變,所以不會回參數錯誤。
- 結果:使用者只看到「共 N 筆擋下,其中有 N 筆的原因沒寫進暫存檔」,沒有逐筆一行,也沒有閘數。因為不是參數錯誤,「版本對不上」也不出現。
- 擋不擋仍由純量決定,不放行。
- file: `scripts/lumos:87013` 的 `if len(parts) != 3: continue`。

**F8 專案沒開的閘也因版本對不上被擋,且建議的出路對維護分支走不通**
severity: minor
blocking: 否(使用者已裁不顧舊版)
- 段落:〈範圍〉5 與〈為什麼〉第 3 點。
- 引句:「掛鉤帶的參數這版 lumos 不認得(掛鉤跟這個分支的 lumos 版本對不上),先合最新主線或 lumos update」
- 會壞的輸入:在舊 release 分支的工作樹(`scripts/lumos` 沒有 `secret-scan`、`contract-diff`、`room-guard`)推送。
- 走到哪一段:今天探針把這三道略過,設定檔沒開就連提醒都不印。拿掉探針後 rc2 加子指令不存在,每次推送都被擋,連根本沒開這些閘的專案也一樣。
- 結果:維護分支不可能「合最新主線」,唯一出路是 `--no-verify`。
- 這是 spec 明知的取捨,但訊息應有第三個出口,或要把「維護分支只能 `--no-verify`」寫進風險段。

**F9 spec 宣稱 lumos 的參數錯誤「看不到英文」「一定擋」,實跑不成立**
severity: minor
blocking: 否
- 段落:〈為什麼〉第 35 行引句,與〈合約候選〉。
- 引句:「(argparse 原生的英文錯誤 lumos 已改寫成中文,實跑看不到英文)」
- 引句:「lumos 回參數錯誤時那一道一定擋」
- 問題:實跑 `lumos code-loop check --diff` 印「擋下:argument --diff: expected one argument」,rc2,是英文,落在 `else` 的 `擋下:{_msg}` 那條,兩個被比對的開頭都不是。
- 其他同類:`擋下:少了必須要給的…`、`擋下:X 不接受「…」這個值`。
- 結果:這些 rc2 走「這次沒檢查」放行,所以合約候選的「一定擋」不成立。〈實務隱患〉第二點只承認措辭會改,沒承認現在就有三種漏網形狀。
- file: `scripts/lumos:108476` 到 `108498`。

**F10 版本對不上時,多 ref 推送會逐 ref 逐閘各記一筆,彙總被淹沒**
severity: minor
blocking: 否
- 段落:〈範圍〉1 與〈範圍〉5。
- 引句:「逐 ref 跑的閘每個 ref 各記一筆。」
- 會壞的輸入:`git push --tags` 推 300 個標籤,配到不認得參數的 lumos。
- 走到哪一段:`home`、`note-shape`、`drift`、`room-guard`、`secret-scan`、`contract-diff`、`reread` 與規格閘每個 ref 都會判成「版本對不上」。
- 結果:彙總逐筆一行,約 2,400 行同一句話,且 `pass` 行也是每 ref 每道一筆。spec 只對 `push-range` 限制每 ref 最多一筆,其他閘沒有「同一原因已記過就不重記」的規則。

## 逐節

- 白話與用詞:12 道閘數量核對正確。F5 與 F9 關聯。
- 為什麼:第 33 行的「混用」前提(`GRAPHCTL` 在各自工作樹、`hooksPath` 共用)已讀,與現況相符。F9 關聯第 35 行。
- 需求原話:已讀,無 finding。
- 範圍 1:`pp_record_gate` 設計本身沒問題,「今天靜默放行的四道」與「有印的五道」逐一核對無誤。邊界在 F3、F10。
- 範圍 2:已讀,無 finding。空一句欄位在 Python 端 `split("\t")` 保留空尾欄,不會被丟。四欄解析需在 F7 的版本錯開下注意。
- 範圍 3:已讀,無 finding。`reason_kind` 六種與句子表一一對上。
- 範圍 4:已讀,無 finding。
- 範圍 5:F1、F2、F4、F5、F6、F8、F9。
- 範圍 6:F3。
- 範圍 7、8:已讀,無 finding。
- 不做、驗收條款、預期值表、依據來源:已讀,無 finding。預期值表缺「純刪除且被擋」與「刪除加標籤混推」兩列(F3、F2)。
- 合約候選、回退:F9。

## 實務隱患逐類

- 併發或多會談:有,F1。暫存目錄被別的會談清掉時,新寫法會誤擋。
- 外來文字:有,F4。合併輸出比對沒錨定。
- 跨版本或相容:有,F5、F7、F8、F9。
- 效能或資料量:有,F10。多 ref 推送的輸出量。
- 中斷或訊號:有,F6。
- bash 3.2:有,F2。`set -u` 加未設變數。
- 金流:無,不碰付款。
- 對外送出:無,只改印出與治理帳。
- 不可逆:無,revert 即回復。

最嚴重 severity 是 major,blocking 共 2 條(F1、F2)。
