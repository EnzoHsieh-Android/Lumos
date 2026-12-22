severity: major

這一席的立場是上線後收拾殘局。先列「擋下變放行」的路徑,再列退回與只上一半的缺口。

## 擋下變放行的路徑

這份設計保住了擋不擋只看 `_PP_BLOCKED`、`_PP_NBLK`。放行風險全集中在〈範圍〉5 的判法,也就是「rc 非 0、1、128 以上,而且標準錯誤有兩種中文開頭」。逐一核過,放行路徑有三條。

1. 錯誤不是那兩個中文開頭。這是 finding 1。
2. 圖譜健檢的 `doctor --capped`。它任何非零都擋,所以是現成的兜底,但只在有知識庫時跑。
3. 暫存檔寫不進去時的判法。核過後它變成誤擋而不是放行,見 finding 5。

## Findings

1. 〈範圍〉5、〈實務隱患〉2:判法是唯一防線,但只認現行措辭,而且指示的補救方式會製造放行。
引句:「所以措辭改動要跟著改判法」
severity: major
blocking: 是(不認得參數的放行出口,唯一擋它的是字樣比對,而比對只認一個版本的字)
   - 情境 A:日後有人改 lumos 的中文措辭。掛鉤在主目錄、全工作樹共用,各工作樹的 lumos 卻停在舊版。照這句「改判法」把判法換成新措辭,守衛測試只拿現行 lumos 的輸出當輸入、照樣綠。舊工作樹的 lumos 印舊措辭,rc 2,新判法不認得,九道閘全落到「這次沒檢查」放行。判法應該是「新舊措辭取聯集、只增不減」,spec 沒這樣寫。
   - 情境 B:在 2026-09-07 把 argparse 英文錯誤改寫成中文之前的 lumos。`unrecognized arguments` 是原生英文,不符合那兩個開頭,同樣放行。
     - 這類 lumos 下 `doctor --capped` 還會擋,所以只有沒知識庫的專案(`have_vault=0` 時 doctor 不跑)會整串放行。
     - 會不會有這種專案配上這麼舊的 lumos,我判不準,標 ⚠。
   - 情境 C:argparse 還有第三種中文輸出會漏掉,就是 `擋下:{which} 不接受「{bad}」這個值` 與 `擋下:少了必須要給的 …`。〈範圍〉5 只認前兩個開頭。
   - file: `scripts/lumos:108448` 的 `_LumosParser.error` 分出「不接受…這個值」「少了必須要給的」「不認得這幾個參數」「沒有「X」這個指令」與原樣轉述五種輸出,判法只涵蓋其中兩種。
   - file: `git log -S'不認得這幾個參數'` 顯示該措辭最早在 `5aac4da92`(2026-09-07)。

2. 〈範圍〉2「沒有擋下時」、〈範圍〉6、〈實務隱患〉3:漏考「新掛鉤配改動前的 lumos」,這正是上線後最先出現的狀態。
引句:「掛鉤在判斷點不論擋不擋都叫 `push-summary`(不擋時帶 `--count 0`)」
severity: major
blocking: 是(不擋也呼叫,對舊 lumos 的後果沒寫)
   - 情境:主目錄先拉到新掛鉤,某工作樹的 lumos 還是改動前的版本,或對 lumos 單獨回退。
     - 改動前的 lumos 已經有 `push-summary`,也認得所有旗標,所以不會被判成版本對不上。
     - 它在 `--count 0` 時照樣印「══ 這次推送共有 0 筆擋下(0 道閘)══」與「全套測試這次沒跑(便宜的閘先擋下了)」,而這次推送其實沒被擋、會往下跑全套。
     - 它還對治理帳 `docs/.governance-log.jsonl` 寫一筆 `prepush-summary` / `blocked` / `hard=True`、blocks=0。這本帳是版控的,所以每次成功推送都弄髒工作樹,也灌進假的擋下事件。
   - 預期值表的 S2 寫「治理帳沒有新的 prepush-summary 事件」。這條只在 lumos 也是新版時成立。
   - 〈實務隱患〉只講了「舊掛鉤配新 lumos」,沒講這個方向。
   - file: `scripts/lumos:86990` 的 `cmd_push_summary` 對 `count=0` 沒有早退,一路走到 `_gate_event_or_warn(... "prepush-summary", "blocked", ..., hard=True)`(約 `scripts/lumos:87035`)。
   - file: `scripts/lumos:2260` 附近,`GOV_LOG_NAME` 的版控帳會被寫入(`git ls-files docs/.governance-log.jsonl` 有追蹤)。
   - 同一個混用還讓〈RETIRE-IF〉的「skipped 全是空」被舊版事件或空閘名清單污染,判不準何時該撤。

3. 〈回退〉:只寫 revert 與重新簽名,沒講版本錯開時的收拾。
引句:「都在 `scripts/hooks/pre-push`、`scripts/lumos` 與測試總檔,revert 對應提交、重新簽名即可」
severity: minor
blocking: 否(退得掉,但缺步驟與順序)
   - 我確認過 revert 本身不會被自己卡死:回退後的 lumos 是改動前版本,現行 lumos 已有〈範圍〉4 那八個旗標,新掛鉤配它不會觸發版本對不上。
   - 但退回後有一段時間處在「新掛鉤(主目錄)+改動前 lumos」或「舊掛鉤+新 lumos」。前者就是 finding 2。後者會讓所有擋下彙總顯示「沒留下結果」、閘名清單是空的,而且裁判檔沒簽名的提示句消失,因為那句靠閘名 `anchor` 觸發。
   - 提示句消失的後果是使用者不知道綠燈不算數。這比單純退化重,〈實務隱患〉3 的「可接受」沒把這句算進去。
   - 引句:「這是可接受的退化(使用者裁不顧舊版)」
   - 回退節要補上這兩個中間狀態與主目錄何時更新的順序。

4. 〈範圍〉5 擋下的那一句與「下一步」:給的指令重跑一次會得到同樣的錯。
引句:「先合最新主線或 lumos update」
severity: minor
blocking: 否
   - 情境 1:`pp_record_block` 第 4 欄(重查指令)沒指定。以現行寫法,第一筆擋下的重查指令會變成最後一行「下一步:lumos secret-scan --diff …」之類。那條指令在舊 lumos 上必定再報同一個錯。
   - 情境 2:本 repo 的 `GRAPHCTL` 是各工作樹自己的 `scripts/lumos`(tracked 檔)。`lumos update` 更新的是安裝版,救不了這個工作樹,只有合最新主線才有效。
   - file: `scripts/hooks/pre-push:217` 的 `GRAPHCTL="$REPO_ROOT/scripts/lumos"`。
   - 與此相關的另一點:圖譜健檢任何非零都擋,版本對不上時它的擋下句還是「知識庫健康檢查發現問題」。lumos 自己印的「擋下:不認得這幾個參數:--capped」雖然在上面,但彙總那一句會誤導。
   - 引句:「裁判簽名、圖譜健檢今天任何非零都擋,不加這個判法」
   - 〈範圍〉5 與預期值表沒有涵蓋 doctor 這一道的版本對不上。目前任何早於 2026-12-15(`--capped` 上線日)的工作樹 lumos,第一道就卡在 doctor,這是目前最常見的版本對不上形狀。
   - 推標籤那條路(`--security-only`)也是同樣的誤導理由。

5. 〈範圍〉5「拿錯誤輸出」:把標準錯誤改寫進暫存檔,有三個副作用沒處理。
引句:「改成執行時寫進這次推送暫存資料夾(`$_PP_TMP`)的檔、跑完原樣印回標準錯誤」
severity: minor
blocking: 否
   - 情境 1(誤擋):`$_PP_TMP` 被清掉或磁碟滿時,bash 的 `2>檔` 開檔失敗,指令根本不執行,rc 是 1。七道閘裡 rc 1 都等於擋,所以會誤擋成「某閘有缺口」,不是放行。
   - 情境 2(輸出消失):secret-scan、drift 最長數十秒,期間使用者什麼都看不到。
     - 現行 spec-gate 那段的註解明說過先存檔再印會讓人以為卡住而 Ctrl-C。
     - 這時 `pp_stop_if_signaled` 在檔印回之前就 `exit`,已經寫進檔的輸出也不見。
   - file: `scripts/hooks/pre-push:621` 起的註解是這個教訓。
   - 這類輸出可改成邊寫檔邊印到標準錯誤的寫法,spec 沒選。

6. 〈範圍〉5 推送範圍起點:`_PP_BR_ARGERR` 沒寫初始化與重置。
引句:「判到參數錯誤時只設一個變數 `_PP_BR_ARGERR=1`、不在函式裡記擋下」
severity: minor
blocking: 否
   - 情境:`pp_block_range_for` 在標籤或遠端舊值本機找不到時會提前 `return 0`,不會碰到該變數。
     - 第一個 ref 設成 1 之後,第二個 ref 若不重置就沿用 1,多記一筆誤擋。
     - 沒初始化的話,檔頭 `set -u` 下逐 ref 迴圈一讀就中止,整支掛鉤退出。
   - 預期值表 S5 第 116 行「push-range 回 1」那列大概會抓到沒初始化,但抓不到跨 ref 殘留。
   - file: `scripts/hooks/pre-push:72`。

7. 〈範圍〉3、〈範圍〉6:現有守衛這幾支要改或刪,spec 只點名一支。
引句:「漂移守衛 `t_prepush_cl_reason_table_matches_lumos` 刪掉」
severity: minor
blocking: 否
   - 其他會紅的現有測試:`t_prepush_mixed_versions` 斷言「新掛鉤配舊 lumos → 簡版彙總、回 1」。這支是舊計劃 S7「新舊混用不能變成放行」的唯一守衛,spec 沒說要由 S5 測試取代。
   - 還有帶「簡版彙總」字樣的幾支,以及釘 `_SG_PR` 探針與讀掛鉤原文的測試。
   - file: `scripts/test_lumos.py:98304`、`:98382`、`:98716`、`:168883`、`:208803`。
   - 動測試總檔要先簽名,所以應該先列出這份清單。

## 其他各節

- 〈用詞〉、〈為什麼〉、〈需求原話〉:已讀,無 finding。
- 〈不做〉:已讀,無 finding。不讓 `push-summary` 決定擋不擋,與程式現況一致。
- 〈依據來源〉、〈合約候選〉:已讀,無 finding。
- 現況宣稱已逐項對照程式:
  - 八處探針、12 道閘、九個非零放行出口、「裁判簽名與圖譜健檢任何非零都擋」都與程式相符。
  - `LUMOS-BLOCKS:` 缺種類時補 `?` 也相符。
  - `core.hooksPath` 的實測是 `/Users/enzo/harness/lumos-toolchain/scripts/hooks`(主目錄),相符。
- 交叉引用:四個 `[[...]]` 目標在會談目錄都存在,`Issues/多模組實跑看到的手冊缺口與推送輸出` 也在,不影響。

## 圖譜鏡頭(固定席)

- [[Systems/bound-tests-gate]] 的 ★INVARIANT★:「code-loop check 對 impact 固定席上合約綁的測試逐支真跑,任一紅…→ blocked=True rc1」。
  - 這份設計不影響它。
  - code-loop check 本身不改,只改掛鉤怎麼記擋下、怎麼彙總。rc 1 仍記 block。
  - 唯一牽扯的是 rc 2 版本對不上,finding 1 的措辭漏判會讓那一道降成「沒檢查」,但那是 rc 2 路徑,不碰 rc 1 合約。
- [[Systems/pitfalls-code-loop]]:設計寫 `_CL_KIND_SAY` 取代掛鉤句子表,不影響該節點的 KEY。
  - 但設計要新增的守衛(lumos 產生的每個 `reason_kind` 都在表內、表內每個種類都有程式會產生)應該與 `scripts/lumos:105969` 那段說明同步,否則該行「句子只有掛鉤那一份」會變成過期的矛盾說法。

## 實務隱患逐類

- 回退:有缺口,見 finding 3。
- 版本錯開:有缺口,見 finding 1、2、4。
- 資料格式:舊掛鉤寫三欄、新 lumos 只收四欄。已核對 `scripts/lumos:87004` 附近的讀法,是整行跳過,不是錯讀。見 finding 3。
- 帳上舊資料:`skipped` 是附加欄,舊讀者不讀,這點成立。
- 併發:`$_PP_TMP` 每次推送自己一份,無共用寫入。無新增風險。
- 資安、金流、對外送出:無,spec 已排除,只改印出與帳上的字。

最嚴重 severity 是 major,blocking 共 2 條(finding 1、finding 2)。
