severity: major

審查範圍:逐節讀完快照全文,並對照 `scripts/hooks/pre-push`、`scripts/lumos` 的 `cmd_push_summary` 與 argparse 錯誤處理、`scripts/test_lumos.py` 的相關測試。我實跑了 `push-summary --count 0`,以及幾個故意帶錯旗標的 lumos 指令。

## finding

### F1
severity: major
blocking: 是(照字面實作後,新掛鉤配到停在現行主線的 lumos,每次沒被擋的推送都會印出假彙總)

- 段落:〈範圍〉2 的「沒有擋下時」與〈範圍〉6,加上〈實務隱患〉第三點。
- 問題:〈實務隱患〉只分析「舊掛鉤配新 lumos」。快照〈為什麼〉第三點說最常見的是反方向:新掛鉤配舊 lumos。
- 輸入:lumos 是現行主線版,旗標都認得,所以九道閘一道都不會判成「版本對不上」。
- 走到的段落:新掛鉤在判斷點不論擋不擋都叫 `push-summary`,不擋時帶 `--count 0`,擋下檔裡是四欄的 `pass`、`skip` 行。
  - 舊 `push-summary` 只收三欄,四欄行全被丟掉。
  - 沒被擋的推送:舊版印「這次推送共有 0 筆擋下(0 道閘)」和「全套測試這次沒跑(便宜的閘先擋下了)」,然後掛鉤照跑全套。
  - 有被擋的推送:四欄的 `block` 行也全被丟掉,逐筆原因消失,只剩「N 筆沒寫進暫存檔」。
  - 舊版還會落一筆 `prepush-summary` 的 `blocked` 帳。我沒在真實 repo 實跑帳面,⚠ 帳面部分未驗。
- 快照沒有任何偵測或提示:`push-summary` 不在〈範圍〉5 的判法裡,舊版對新旗標也不回錯。
- 實跑證據:我用 `--count 0` 配兩行四欄的 `pass` 資料呼叫現行 lumos,輸出正是上面那兩句,rc=0。
- file: `scripts/lumos:86990` 是 `cmd_push_summary`,其中 `len(parts) != 3` 丟行、`n = max(count, len(rows))`、無條件印「全套測試這次沒跑」並記帳。

### F2
severity: minor
blocking: 否(顯示不準,不影響擋不擋)

- 段落:〈範圍〉1「每道閘跑完都記一筆」,以及〈驗收條款〉S2。
- 問題:`anchor-baseline` 那一道不是「跑完回碼」,而是 `[[ -f 簽名檔 ]] && ! git diff --quiet` 的條件式。快照沒規定「簽名檔不存在」或「存在且乾淨」該記什麼。
- 輸入:沒有 `governance/anchor-baseline.json` 的專案。`anchor verify` 在這種情況回 0,屬於漸進採用。
- 走到的段落:條件為假、沒有任何記錄 → 彙總對 `anchor-baseline` 寫「沒留下結果」。依快照的用詞,這個標籤代表異常;S2 預期的「沒擋 12」也不成立。
- file: `scripts/hooks/pre-push:439` 是條件式。
- file: `scripts/lumos:48736` 的 `cmd_anchor_verify`,baseline 不存在時 rc=0。

### F3
severity: minor
blocking: 否

- 段落:〈範圍〉5 推送範圍起點「只設一個變數 `_PP_BR_ARGERR=1`」。
- 問題:快照沒說函式開頭要把這個變數歸零,而 `pp_block_range_for` 有兩條提早 `return 0` 的路。
  - 一條是 `$3` 不是 `refs/heads/*`。
  - 一條是遠端舊值本機找不到。
- 輸入:一次推 `refs/heads/a`(push-range 判到參數錯)再推 `refs/tags/v1`。
- 走到的段落:tag 這輪沒呼叫 push-range 就返回,變數還是 1。迴圈照字面「叫完看這個變數」,替 tag 補記一筆 `push-range` 擋下,違反「每個 ref 最多記一筆、且只記真的判到的那個 ref」。
- file: `scripts/hooks/pre-push:72` 到 `scripts/hooks/pre-push:85` 是函式本體,有兩處提早 return。

### F4
severity: minor
blocking: 否

- 段落:〈範圍〉5。
- 引句:「擋下:沒有「」(子指令不存在,巢狀子指令同一句)」
- 問題:這串字面含空的「」。照字面做字串比對,永遠比不到 lumos 實際印的「擋下:沒有「secret-scan」這個指令。」。
- 輸入:舊 lumos 沒有 `secret-scan` 或 `contract-diff` 子指令,回 2。
- 走到的段落:字面比對失敗 → 落回「這次沒檢查」放行,正是這份設計要消滅的靜默放行。
- S5 預期值表用的是真實訊息,所以測試能過,但條文本身歧義。判法要明寫成比對前綴「擋下:沒有「」,不含右括號。
- file: `scripts/lumos:108474` 是實際印出的句式。

### F5
severity: minor
blocking: 否

- 段落:〈範圍〉6,對上〈不做〉與〈合約候選〉第一條。
- 引句:「不讓 `push-summary` 決定擋不擋;它回什麼掛鉤都照原本的純量決定。」
- 內部矛盾:〈範圍〉6 又規定 `push-summary` 回 128 以上時照 `pp_stop_if_signaled` 整支停下。
- 輸入:沒有任何閘擋下,`push-summary` 被 OOM 或 SIGKILL 殺掉(137)。
- 走到的段落:掛鉤以 137 結束,整次推送被擋,實際上沒有任何閘擋下。這跟「回什麼都不改變擋不擋」的合約候選相衝突。
- 要嘛改寫那兩句,要嘛只對 130、143、129 這幾個真正的使用者中斷訊號停。

### F6
severity: minor
blocking: 否

- 段落:〈範圍〉5 與〈範圍〉4 的結尾。
- 問題:〈範圍〉5 規定九道閘遇到參數錯誤時擋下,但同一份設計在以下幾處,舊 lumos 遇到新旗標仍回 2 並以通用句擋下,擋下原因不是「版本對不上」:
  - 推標籤的 `code-loop check --security-only`(任何非 0 都擋,句子是 `security_evidence`)。
  - `doctor --capped`。
  - `anchor verify`。
- 另一個執行缺口:`pp_lumos_arg_mismatch <錯誤輸出檔>` 吃檔案,但代碼審判定的輸出在變數 `_cl_out` 裡。這個變數已經把 stdout 和 stderr 合併,又濾掉了 `LUMOS-BLOCKS` 行,快照沒說怎麼落檔。
- file: `scripts/hooks/pre-push:732` 是標籤路徑,任何非 0 都擋。
- file: `scripts/hooks/pre-push:671` 是 `_cl_out` 的建立。

### F7
severity: minor
blocking: 否

- 段落:〈不做〉倒數第二條。
- 引句:「不改 `push-preview` 探掛鉤能力標記(`# lumos-hook-cap: push-preview`)」
- 問題:這條把標記寫成現存程式,實際並不存在。`scripts/` 底下 `push-preview` 與 `lumos-hook-cap` 零命中;在凍結提交 5626d02 的 `scripts` 目錄也是零命中。這兩個詞只出現在舊計劃文件裡。
- 影響:這條只是「不做」,不會讓實作出錯。但「舊掛鉤會跑滿八分鐘」這個理由是對著一個尚未存在的功能說的。⚠ 如果它在別的分支已實作,我不知道。

### F8
severity: minor
blocking: 否

- 段落:〈範圍〉3 與〈驗收條款〉S3。
- 問題:新守衛只比對「種類集合」,句子本身只靠 S3 一列抽查。現有的 `t_prepush_cl_reason_sentences_match_plan` 讀舊計劃那一行,與測試內的常數比對,不讀掛鉤也不讀 lumos。拆掉 `pp_cl_reason` 後它仍然綠,但已經不守任何東西。
- 快照只說刪掉 `t_prepush_cl_reason_table_matches_lumos`,沒說這支怎麼處置。
- 另外,現有幾支測試明講「舊 lumos 走簡版彙總」,也都要改寫。
- file: `scripts/test_lumos.py:99290`,即 `t_prepush_cl_reason_sentences_match_plan`。
- file: `scripts/test_lumos.py:98305`、`scripts/test_lumos.py:98391`、`scripts/test_lumos.py:98736` 這些測試斷言「簡版彙總」。
- 快照〈驗收條款〉只列新增的測試。

## 各節結果

- 〈用詞〉:已讀,無 finding。12 道閘清單與掛鉤實際 12 道吻合,「推送範圍起點」確實只有兩處呼叫。
- 〈為什麼〉、PRIOR-ART、RETIRE-IF:已讀,無 finding。
- 〈需求原話〉:已讀,無 finding。
- 〈範圍〉1:見 F2。
- 〈範圍〉2:見 F1。
- 〈範圍〉3:見 F8。
- 〈範圍〉4:已讀,無 finding。八處探針與原始碼吻合,測試執行器那三個探針 `grep` 的是 `test_lumos.py`,不是 `GRAPHCTL`。
- 〈範圍〉5:見 F3、F4、F6。我實跑確認 lumos 對未知旗標印「擋下:不認得這幾個參數:…」、對不存在的子指令印「擋下:沒有「X」這個指令」,rc 都是 2。
- 〈範圍〉6:見 F5。`t_prepush_interrupt_stops_every_gate` 要求清單筆數等於 `pp_stop_if_signaled` 呼叫行數,「中斷不停」要有至少 4 條。拿掉 push-summary 後剛好剩 4 條,不會翻紅。
- 〈範圍〉7、8、〈不做〉:見 F7。
- 〈驗收條款〉、〈預期值表〉:見 F2、F8。其餘列已讀,無 finding。
- 〈依據來源〉、〈合約候選〉、〈回退〉:已讀,無 finding。
- 交叉引用:快照內部引用的「〈範圍〉N」、「〈做法〉N」目標存在,所引計劃檔也存在。

## 固定席節點

- bound-tests-gate 的 ★INVARIANT★(code-loop check 對合約綁定的測試逐支真跑,任一紅或懸空就 `blocked=True`、rc1):不影響。這份設計不碰 `code-loop check` 的判定本體,只改掛鉤怎麼記錄與顯示。唯一牽連是代碼審那一道每種擋下種類的句子來源,見 F8。
- pitfalls-code-loop:不影響。`_CL_KIND_SAY` 只是顯示表,LUMOS-BLOCKS 行格式不變。

## 風險類逐類

- 金流、點數:無,不碰。
- 登入、權限:無,不改任何放行條件。這份設計把「參數錯誤」從放行改成擋下,方向是更嚴。
- 個資、上傳:無。
- 對外呼叫:無。治理帳多一欄 `skipped`,內容只有閘名;但 F1 說明混用時會多記一筆假帳。
- 不可逆:無。
- 外來文字回顯:有一個小口。判法在錯誤輸出裡找固定字串,輸出含 ref 名或筆記內容時,理論上能把「放行」誤翻成「擋下」。方向是 fail-closed,沒有繞過風險,依單人自用的威脅模型放行。
- 效能:不擋時多一次 python 啟動,快照已寫。
- 暫存檔:`$_PP_TMP` 由 `mktemp -d` 建立並驗證,掛鉤中途被刪的情形罕見,放行。

最嚴重 severity 是 major,blocking 共 1 條(F1)。
