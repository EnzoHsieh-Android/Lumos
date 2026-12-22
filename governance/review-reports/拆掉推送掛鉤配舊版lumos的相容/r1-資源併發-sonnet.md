severity: major

## 第一輪資源/併發席審查(spec = r1-snapshot.md,對照 `scripts/hooks/pre-push` 與 `scripts/lumos`)

## Findings

1. 〈範圍〉5「拿錯誤輸出」:暫存資料夾在中途被清時,七道閘會變成「沒跑就擋」
severity: major
   blocking: 是(spec 同時宣稱寫檔失敗不影響擋不擋,又新增了一條沒有保護的寫檔路徑,會把放行變成誤擋)
   引句:「改成執行時寫進這次推送暫存資料夾(`$_PP_TMP`)的檔、跑完原樣印回標準錯誤」
   - 情境:Ctrl-C 之外,暫存資料夾在掛鉤跑到一半時消失(TMPDIR 清理、磁碟滿、別的程序誤刪)。其餘各道閘照今天寫法是 `"$PY" "$GRAPHCTL" 某閘 … || x_rc=$?`,改成 `2>"$_PP_TMP/…"` 之後,bash 開檔失敗就不執行那條指令,直接回 1。
   - 我在 /bin/bash 3.2 實測:資料夾已刪時 `cmd 2>"$T/err" || rc=$?` 印出 `No such file or directory`,rc=1,指令沒跑。
   - 對 `home`、`note-shape`、`drift`、`reread` 這類「rc1 就擋」的閘,結果是記一筆擋下,原因寫「有程式檔沒有家」等,實際上檢查根本沒跑。對 `push-range` 則走回退範圍。
   - 今天這些閘直接印到終端,不受暫存資料夾影響。`pp_record_block` 為這件事特地把重導向包成一組,註解寫「開檔失敗的訊息在 stderr 被導走之前就印出來了」。spec 的新重導向沒帶這個保護,也沒寫「開檔失敗要照沒寫到處理」。
   - 寫得進去、但磁碟滿時,lumos 往 stderr 寫會 ENOSPC,離開碼不可預期,也沒交代。
   - file: `scripts/hooks/pre-push:128-135`:`pp_record_block` 的重導向包組寫法。
   - file: `scripts/hooks/pre-push:343-346`:`_PP_TMP` 只在啟動時檢查一次。

2. 〈範圍〉5:標準錯誤改成跑完才一次印出,慢閘與中斷時沒有任何輸出
severity: minor
   blocking: 否(輸出不會改變擋不擋,只傷診斷)
   引句:「所以那一道的標準錯誤改成跑完才一次印出,跟標準輸出的先後可能變」
   - 情境:`reread` 閘「最多約 30 秒」,秘密掃描有整次推送合計的時間上限,機器慢時都會跑很久。這段期間終端什麼都沒有,使用者容易按 Ctrl-C。
   - 這時 stderr 還在檔裡,`pp_stop_if_signaled` 先 `exit 130`,EXIT 陷阱刪掉暫存資料夾,工具已印出的診斷(例如卡在哪個 ref)永遠看不到。
   - spec 沒寫「回放要放在 `pp_stop_if_signaled` 之前」。照現有程式順序(呼叫 → stop → 判 rc),寫成「先 stop 再回放」就會丟掉被 SIGTERM 殺掉那一道的輸出。
   - 掛鉤被 SIGKILL 時 EXIT 陷阱不跑,檔案留在 `$TMPDIR`。這是既有行為,但新檔會帶工具的完整 stderr。
   - 也沒寫回放用什麼:`cat` 多一個行程、tab/控制字元原樣輸出,與 `pp_record_block` 把 tab 換成空白的做法不同,只是原樣印出。

3. 〈範圍〉5 推送範圍起點:`_PP_BR_ARGERR` 沒有每次重設,狀態會跨 ref 殘留
severity: minor
   blocking: 否(誤擋方向是 fail-closed,且前一個 ref 已經記過一筆擋下)
   引句:「判到參數錯誤時只設一個變數 `_PP_BR_ARGERR=1`、不在函式裡記擋下。」
   - 情境:一次推送兩個 ref,第一個是分支,push-range 判到參數錯誤而設 1。第二個是標籤(`pp_block_range_for` 在 `[[ "$3" == refs/heads/* ]] || return 0` 提早離開),或本機找不到遠端舊值而提早 return。
   - 這兩條提早出口都沒碰過那個變數。逐 ref 迴圈叫完後看到殘留的 1,會替第二個 ref 多記一筆 `push-range` 擋下,而那一個 ref 根本沒叫 lumos。
   - spec 只說「每個 ref 最多記一筆」,沒寫函式開頭要先清成 0,也沒提 `set -u` 下要預先宣告。
   - file: `scripts/hooks/pre-push:68-85`:提早 return 在 `$3`、`cat-file` 兩處。

4. 〈為什麼〉與〈範圍〉6:不擋時多一次 python 的成本,spec 已承認,但低估了
severity: minor
   blocking: 否(spec 已列在實務隱患,屬已知成本)
   引句:「每次推送多啟動一次 python(約 1 秒)」
   - 我實測 `push-summary` 一次 1.16 秒:`scripts/lumos` 是 7MB 的單檔,每次叫用都要重新載入。
   - spec 把「約 1 秒」掛在機器正常時。機器慢時(多個工作樹同時推、Spotlight 在掃)這個數會放大。它放在全套測試之前、全綠路徑必經。
   - 同一函式已在逐 ref 迴圈裡對每個 ref 叫多次 lumos,所以這一秒相對全套測試的 8 分鐘很小。
   - 我只是把它列為已量到的實測數字。要不要接受,是取捨題,不是缺口。

## 逐節

- 〈用詞〉「擋下檔」、〈為什麼〉:已讀,無 finding。
- 〈範圍〉1(四欄、`pp_record_gate`):已讀,無 finding。
  - `pp_record_gate` 照 `pp_record_block` 的寫法包組重導向就不會踩 finding 1;spec 寫了「只寫檔」,但沒寫要包組。這不單獨列一條。
- 〈範圍〉2(`push-summary`):已讀,無 finding。
  - `lost`、`n = max(count, len(rows))` 的現有行為在新格式下仍能容忍檔缺失;`cmd_push_summary` 對讀不到檔回空,不會崩。
- 〈範圍〉3、4:已讀,無 finding。
- 〈範圍〉5:見 finding 1、2、3。
- 〈範圍〉6:已讀,無 finding。
  - 把 `push-summary` 移進「中斷就停」清單,方向正確。理由:不擋時它之後會往下跑全套,被 SIGINT 殺掉不能放行。
  - 現行清單有「中斷不停:push-summary」那一行,spec 有點名要搬。
- 〈範圍〉7、8、〈不做〉:已讀,無 finding。
- 交叉引用:已讀,無 finding。
  - 對得到的:〈做法〉6 在 `推送前一次列出全部擋下原因_計劃.md:71`。穩定性錄製計劃存在。`pp_plain_summary` 在 `pre-push:149`。
  - `Issues/多模組實跑看到的手冊缺口與推送輸出.md` 在工作樹存在,但 spec 說「只在那個提交裡」,以快照為準。

## 實務隱患逐類

- 中斷(Ctrl-C/SIGTERM/HUP):
  - 擋不擋仍只看純量,中斷走 `pp_stop_if_signaled` 或 INT/TERM 陷阱,不會變成放行,設計扛得住。
  - 有缺口:回放順序沒定義(finding 2)。
- 殘檔:
  - `$_PP_TMP` 由 EXIT 陷阱整個清,新增的檔放進去不增加漏洞。
  - SIGKILL 才會留(既有行為,不新增類別)。
- 標準錯誤很大:
  - 寫檔不卡管線,沒有 pipe 緩衝死結。
  - 缺口:磁碟滿的錯誤處理(finding 1)。
- 推送一次很多 ref:
  - 每閘每 ref 記一筆,`push-summary` 單趟讀檔,沒有二次方成本。
  - 回放與判斷各多一個 fork,相對每 ref 本來就要的 python 啟動可以忽略。
- 機器很慢:見 finding 4。
- 併發:單人使用,不考慮,依指示略過。
- 金流/對外送出/不可逆:無,spec 已排除,我確認它只改掛鉤與 lumos 的印出與帳上欄位。

## 固定席節點

- `Systems/bound-tests-gate` 的 ★INVARIANT★(code-loop check 對綁定的測試逐支真跑、任一紅就擋)不受影響:這份計劃不動 `code-loop check` 的判定,只改掛鉤怎麼記與彙總怎麼印。
- `Systems/pitfalls-code-loop`:不影響,該節點的合約邏輯不在這次改動範圍。

最嚴重 severity 是 major,blocking 共 1 條(finding 1)。
