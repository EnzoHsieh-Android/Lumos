severity: major

先講結論:這份 spec 的接線大多接得上。我逐一查過 `_report_severity_lines`、`_visible_lines`、`_SEV_SUMMARY_LINE_RE`、`_fix_dispatch_base`、`_clause_rows_noindex`、`_GOV_FIELD_TYPES`、凍結閉包、`_review_yield_round`、`cmd_gov` 的 canary mapper、`_STACK_QUESTION_SPECS` 與 `_PITFALL_QUESTIONS`、`_loop_ts_key` 與 `_roster_kind`。壞的地方是處理提示的文字、幾處語意缺口,以及一個回退節與範圍 8 對不上的地方。

**F1 沒依據 minor 的提示寫的做法,會讓載體帳記成後處置閘永遠判不過**
severity: major
blocking: 是——實作者照字面印提示,編排者照做就把帳寫進只進不出的審查帳,整輪要換編號重記。
1. 位置:範圍 4「印處理提示」與 S9。
2. 輸入:代碼審迴圈,一輪內有 major 席(S9 的情境就是),另有一條沒依據的 minor。編排者照提示「可附理由放行」,載體帶 `--accepted-set`,不帶 `--finding-source`。
3. 走到的程式:
   - 寫側的 `_minor_release_check` 先進 `_mr_applicable`,因載體沒帶 finding_sources 回 skip,所以記帳 rc0、帳寫進去。
   - 問處置閘走到 `_loop_status_disposal` 的處置集合步驟,代碼審輪內只要有 major 以上的席,accepted 必須為空,除非載體帶了型別正確的逐條來源。判不過。
   - 現行規則的條件是「輪內有 major 以上的席」,不是 spec 寫的「有原報 major 被排除」。
4. 提示漏講的條件:major 輪要放行任何 minor,都必須走 `--finding-source` 指回原報 minor,而且每條原報 major 都要有折入的 id 指到。S9 的情境剛好要先把 major 排進 refuted-set,這兩者互斥。
引句:「可附理由放行,理由寫『沒依據,依 d1 降成建議』;有 blocker 席或有原報 major 被排除的輪,照既有規則要全折」
佐證:
- file: `scripts/lumos:41881` accepted 必須為空的條件寫的是 `any(r.get("severity") in ("major","blocker") ...)`。
- file: `scripts/lumos:41537` 本輪沒有 major 席時才「原本就能附理由放行」。
- file: `scripts/lumos:41589` 原報 major 沒有折入的 id 指到會 fail。
- file: `scripts/lumos:21490` 寫側只在載體帶了來源時才核對。

**F2 `repro:` 讀「下一個圍欄」的描述不夠實作,而且沒限定在本條區塊內**
severity: minor
blocking: 否——實作者仍能照既有 `_fence_regions` 做出來,最多是邊界沒定。
1. 位置:範圍 1。
2. `_visible_lines(keep_fenced=True)` 只把圍欄標記行去掉,回的行表沒有「這行在圍欄內」的記號(`scripts/lumos:5501` 起的實作)。光靠它認不出「下一個圍欄」,要拿兩種結果的行號相減,或改用 `_fence_regions`。
3. spec 沒說「下一個圍欄」要不要受區塊邊界限制。
   - 場景:第 1 條 `依據: repro: pytest -k x`,後面沒圍欄;第 2 條的 `severity:` 行之後有一段引程式碼的圍欄。
   - 不限定區塊的實作會把第 2 條的圍欄算成第 1 條的輸出,第 1 條記成有依據。
   - S5 只測單條報告,抓不到。
引句:例外是 `repro:` 要讀它下一個圍欄的內容(`_visible_lines(keep_fenced=True)` 那一份)
佐證:file: `scripts/lumos:5544` `_fence_regions` 才是切圍欄區段的單一實作。

**F3 迴圈第一筆記帳時「首筆帳」沒定義**
severity: minor
blocking: 否——誤讀會讓每個迴圈第一席漏判,但帳不壞、閘不受影響。
1. 位置:範圍 8、S13。
2. 代碼審手冊要求先記非載體席。迴圈第一筆記帳時 `_lrows` 是空的,沒有「首筆帳」可讀 `ts`。
3. spec 寫「首筆帳讀不出時間時當生效前(不判)」。若實作取 `_lrows[0]`,空帳會被當成讀不出,於是生效後每個迴圈的第一席都不判。
4. 既有的 `_finding_seat_required_block` 明講「帳上沒有任何一筆才看本筆」,而且「首筆」取最早一筆而非第一列。spec 說「寫法同 `_FINDING_SEAT_SINCE`」,但沒帶這兩條。
5. S13 的測試只造「首筆 ts 是壞字串」,測不到空帳。
引句:首筆帳讀不出時間時當生效前(不判)
佐證:file: `scripts/lumos:20878` 取首筆的寫法 `first = min(good) if good else (rec_k if not keys else None)`。

**F4 證據包的 `base` 在記帳端沒有可對照的來源;git 失敗的路徑也沒定**
severity: minor
blocking: 否——實際上 head 對不上就已經擋住舊輪證據包,影響只在 S6 預期值表的第四列怎麼造測試。
1. 位置:範圍 2 與 S6。
2. 範圍 2 只拿 `head` 對 `_fix_dispatch_base`(只回 `base_commit`,它是 HEAD),`base` 只驗是 40 碼十六進位。
3. S6 與預期值表卻寫「base 是上一輪範圍的合法證據包」要判不了,記帳端沒有任何 base 的來源可比。派工單只有 `base_commit`,沒有 merge-base。
4. 同一輪的 base 都是 merge-base,只有 head 會隨輪次變。要造「只有 base 不對」的測試,實作者無從判。
5. `file:` 判法要跑 `git diff base head`。證據包的 base 或 head 在本機 repo 查無此物件(例如淺層 clone)時,git 失敗。這時記「沒依據」還是「判不了」沒寫。
引句:證據包檔頭的 base 或 head 不是這個迴圈本輪凍結 patch 的範圍兩端時也一樣
佐證:file: `scripts/lumos:24551` `_fix_dispatch_base` 只讀 `base_commit`。

**F5 `false_positives` 兩欄不在生效日、開關、設計審的範圍內,跟回退節矛盾**
severity: minor
blocking: 否——只影響統計口徑與回退行為。
1. 位置:範圍 3 與範圍 5、範圍 8、〈回退〉、S13。
2. 範圍 8 與 S13 只管「五個新欄位」(basis_items、basis_total、basis_rev、evidence_path、evidence_sha256)。範圍 5 的 `false_positives`、`false_positives_total` 是另外兩欄。
3. 規格沒說這兩欄在 off、生效日前、設計審迴圈時寫不寫。〈回退〉卻寫「`review_basis.gate` 設 off:記帳不判、不寫新欄位」。
4. 照字面讀,off 後仍會寫 `誤報:` 紀錄,跟回退節對不上。S13 也不會抓到。
引句:`review_basis.gate` 設 off:記帳不判、不寫新欄位、不印提示(S13)

**F6 帳欄只限筆數,沒限每筆長度,逆不回去**
severity: minor
blocking: 否——帳讀得進來,只是變慢、變大,不影響判定。
1. 位置:範圍 3、範圍 5、〈實務隱患〉。
2. `false_positives[].why` 取自報告裡 `誤報: … 理由:` 後的任意文字,`basis_items[].why` 也可能帶席位給的字串。上限只有筆數(200 與 500),沒有每筆長度。
3. 既有的 `refuted_reasons`、`accept_reasons` 是靠命令列參數長度擋著。報告內文沒有這種上限。
4. 場景:一份報告的 `誤報:` 理由寫 5 MB,審查帳多一列 5 MB。帳只能追加,之後 `_canary_ledger_scan`、`cmd_gov` 每次整列解析。
5. 〈實務隱患〉卻寫「帳欄有上限」。
引句:`why` 理由、`seat` 那筆帳的 `--auditor`;最多 500 筆
佐證:file: `scripts/lumos:23963` `_canary_ledger_rows` 逐列整行 `json.loads`,沒有單列長度上限。

**F7 密鑰去向清單讀他席報告,沒驗帳上 sha256,也沒用現成的讀法**
severity: minor
blocking: 否——只影響只印不擋的清單,真實風險低。
1. 位置:範圍 6。
2. 範圍 6 要重讀「同一輪已記帳的所有席報告」,沒說要不要比對帳上的 `report_sha256`。
3. 席報告記帳後被改過時,清單會讀到改過的文字。依據行或誤報行可能被後補,把密鑰編號變成「已有去向」。
4. 現成的 `_report_reader` / `_prov_read` 就是為此:每列驗 sha、讀位元組、過帳上路徑。minor 解綁寫側核對已經在用,spec 沒提。
引句:讀同一輪已記帳的所有席報告與載體報告
佐證:file: `scripts/lumos:41477` `_report_reader`。

**F8 〈實務隱患〉的自我治理一項沒答「繞過有沒有留痕」**
severity: minor
blocking: 否——新機制只印提示,繞過的實害有限。
1. 位置:〈實務隱患〉自我治理、範圍 8。
2. `_PITFALL_QUESTIONS["self-governance"]` 問的是「誤擋的逃生口?繞過有沒有留痕?」。spec 答了逃生口(off 開關),沒答留痕。
3. `review_basis.gate: off` 或把 `LUMOS_REVIEW_BASIS_SINCE` 推到遠日,都會讓這套判讀靜默消失,帳上也看不出是關閉還是生效前。
4. 先例:`LUMOS_FINDING_SEAT_SINCE` 被推遲時會提醒並寫一筆 canary warned 事件。
引句:自我治理:審查系統量自己。處理:只記錄與提示,不改判準
佐證:file: `scripts/lumos:20889` finding-seat-since-overridden 事件與提醒。

**F9 一條有多行依據、狀態混合時,彙總沒定**
severity: minor
blocking: 否——只是記帳狀態怎麼彙總,不影響閘。
1. 位置:範圍 1、範圍 2、S6。
2. 同一條有 `依據: repro: cmd`(沒輸出圍欄,none)與 `依據: E…`(沒帶證據包,undetermined)兩行,spec 只說「任一行合格就算有」,沒說 none 與 undetermined 並存時的結果。
3. 兩種彙總都合字面:記沒依據會多印不該印的降級提示,記判不了則漏印該印的提示。
引句:一條有好幾行 `依據:` 時任一行合格就算有。

**逐節結果**
- 白話、為什麼、舊否決比對、PRIOR-ART、RETIRE-IF、〈不做〉、〈依據來源〉:已讀,無 finding。
  - 區塊只用 severity 行切、序號取 `decl[1:]`、clean 佔序號,跟 `_report_items_print` 一致。
  - 去重鍵跟 `_review_yield_round` 一致。
  - 凍結閉包只列舉 report 與 snapshot 兩種路徑,`evidence_path` 不會被帶進去。
- `_GOV_FIELD_TYPES`:新欄位名稱沒撞到任何一本既有帳的同名欄位,我掃過本 repo 的帳,沒有衝突。
- 範圍 5、7、S10 至 S12:已讀,除 F5、F6 外無 finding。
- 實務隱患各風險類:
  - 金流:排除成立。
  - 對外送出:排除成立,spec 只驗輸出行存在,不執行 `repro:`。
  - 正式環境不可逆:見 F6。
  - 自我治理:見 F8。
  - 守衛面:見 F1。

**固定席節點(兩篇 lands_in)**
- `Systems/loop-convergence-recording`:不影響。處置閘與回放不讀新欄位,CONVERGED 判準與逐條放行核對都沒動。
- `Systems/reversibility-governance-ledger`:不影響。`_GOV_FIELD_TYPES` 同名異型的 PITFALL 已查過無衝突,新增欄位全是新名稱。實作時仍建議再掃一次各帳。

總結:最嚴重等級 major,blocking 共 1 條
