severity: major

我只讀了 spec 和 `scripts/lumos` 裡對應的函式,沒有打開六個固定席節點的全文。下面「固定席」那節是依程式現況和 spec 範圍推的,不是逐條對過節點宣稱。

## 逐節
- 〈白話〉、〈需求原話〉、〈為什麼〉、〈用詞〉、〈範圍〉第 4 到 6 項、〈不做〉、〈回退〉、〈天花板〉:已讀,無 finding。
- 交叉引用:`related` 的四篇 Projects 筆記都存在。`lands_in` 的六個節點在固定席附錄裡都標「已存在」。`CSharp測試比對第二版_計劃` 在這個 worktree 找不到,我無法核對它的第 3 項和 S24。
- 預期值表我逐列照設計推了一次。S2、S3、S5、S6 到 S9、S11 到 S14 推得出預期。S4、S10 的幾列和程式現況對不上,見下面各條。

## Findings

**F1. 「只看新寫的測試」和 `_TG_SINGLE_VERSION_RULES` 的接法互相矛盾,S10 的「既有測試改弱」那列照設計推會列出來**
severity: major
blocking: 是(預期值表有一列照設計推不出預期)
引句:「規則只看新寫的測試(改動前沒有這支),跟 C# 那份同一個範圍:既有測試把相等比對換成有值」
引句:「單一測試判讀加 `tq/presence-only`(收進 `_TG_SINGLE_VERSION_RULES`、`_TG_WHY`、`_TG_LIMITS`)」
- file: `scripts/lumos:70355-70366`。`_tg_fn_cands` 在 `prev is not None` 但本體有改時照樣呼叫 `_tg_fn_findings`,所以單一版本規則對「新寫或本體改過」的測試都會跑。
- file: `scripts/lumos:70324`。`_tg_fn_findings(path,k,f,kt,spans)` 沒有 prev 參數,看不出這支是新寫還是改過。
- 輸入:既有測試 `assertEquals(1, r.v)` 改成 `assertNotNull(r)`。走到 `_tg_fn_cands` 的 single 那段,`_tg_fn_findings` 回傳 `tq/presence-only`,後面另有 `tq/assert-weakened`。S10 那列預期「不列 `tq/presence-only`」,結果相反。
- 預期值表那列的來源欄寫「單一測試規則只看新寫或本體改過」,和 spec 自己第 14 點互相矛盾。
- 實作得改 `_tg_fn_findings` 的簽名,或在 `_tg_fn_cands` 另開判斷。spec 兩者都沒寫,而且規則名單要按「是否看 prev」分開。

**F2. 新增告警閘的「放行檢查」排在「只報不擋」分流之前,放行檔讀不了時只有提醒候選也會擋**
severity: major
blocking: 是(違反 S11「只有這條就不擋」)
引句:「新增告警閘在扣掉已放行之後(`_lint_new_guard_new`),把這類候選另放、不算進要擋的新增告警」
- file: `scripts/lumos:55942-55944`。`if g["cands"] and werr:` 在 `kept = …` 之前,`g["cands"]` 含全部候選。放行檔讀不了,而候選只有一條 `tq/presence-only`,這一段就設 `out["waiver_err"]`。
- file: `scripts/lumos:55905-55908`。`waiver_err` 會讓 `guard_hard` 成立、`autopass=False`,擋下推送。
- spec 只說在「扣掉已放行之後」分流,沒說放行檔讀不了那條早退也要先剔掉只報不擋的候選。S11 沒有這個輸入。

**F3. 分份交件時,只交了其中一份就會印「這類沒有」**
severity: major
blocking: 是(對人給了假的「已掃過」保證)
引句:「材料分好幾份交時,「這類沒有」要每一次交件都這樣講才算(同一張清單的每次交件取交集;工具分不出這次交的是第幾份」
- file: `scripts/lumos:21531-21534`。存檔格式 `doc` 沒有記已收幾份。`keep` 只在 `len(lst["parts"])>1` 時併舊列。
- 輸入:材料共 3 份,先交第 1 份,答案是 `none:["權限"]`、沒有權限題。這時 doc 的 `none` 就是 `["權限"]`,`_sd_view` 會印「權限 這類沒有」。第 2、3 份還沒交,取交集沒東西可取。
- spec 的 S5 只測「兩份都交了」,沒有測「還缺份」。spec 承認分不出第幾份,卻沒補「交齊了才算沒有」的判法,沒交齊時也沒有標示。
- 取交集的結果也依賴交件順序。同一份交兩次會把 `none` 收窄,只交一次的反而最寬。

**F4. `tried` 的形狀只寫了「最多 8 項、每項 4 到 200 實字」,空清單和「像一組輸入」都沒有定義**
severity: major
blocking: 是(證據要求可被空殼滿足,S7 的拒收條件不完整)
引句:「工具驗不了 AI 是不是真的試過(盲判代理不跑程式),只驗有沒有寫、寫得像不像一組輸入」
- `"tried": []` 是合法的字串清單、沒超過 8 項,怎麼判沒定義:算「有附」就會印「建議等價,試過 0 組輸入」;算「沒附」就和 S6 的「沒附」只靠欄位缺席來判不一致。
- 「像不像一組輸入」沒有可執行的判法。唯一寫出的規則是實字 ≥ 4,`["無無無無"]` 就過關,表上的 S7 退件案例(字串型別錯、不到 4 實字)也擋不到它。
- 「輸入 → 改壞前 → 改壞後」的箭頭格式沒有被要求,所以「像」不是任何檢查。
- 另外 file: `scripts/lumos:102595` 現行用 `set(it) - set(_CHOICE_LAYER_KEYS)` 拒絕未知欄位。`tried` 要加進 `_CHOICE_LAYER_KEYS`,「只准第 4 層有」是另寫的規則。

**F5. 先問五題的「類別」以哪一列為準沒定義(`same_as` 群組、跨份重複列)**
severity: minor
blocking: 否(實作者可自行補,但測試會各寫各的)
引句:「有題的類別各先佔一題(那一類 AI 寫在最前面的那題)」
- file: `scripts/lumos:21486-21490`、`scripts/lumos:21784`。題的單位是 `_sd_by_item`,依 `same_as or id` 分組,一組可含多列。
- 輸入:第 1 列 `權限`,第 3 列 `same_as` 指第 1 列但標 `失敗路徑`。這一組算哪一類?`失敗路徑` 算不算「有題」?spec 沒說。
- 列的 `id` 不含 `category`(`_sd_row` 的雜湊只含 situation、now、at、quote)。同一決定在同一次答案裡用不同類別重複寫,`setdefault` 留第一次的類別。跨份交件時 `{r["id"]: r …}` 後蓋前,留的是後一份。同一個決定的類別因此隨交件方式而變。

**F6. 「其餘」的順序,正文和預期值表互相矛盾**
severity: minor
blocking: 否
引句:「第六個類別這時沒有題進前五,它的題排在其餘的最前面」
- S4 第二列寫「最前面那題「其他」落到其餘」,沒說它和第六類題誰在前。依「照 AI 原順序」,其他(第 1 位)在第六類(第 7 位)前面,和正文那句相反。
- 前五題有人回答、要遞補時,誰先補進來由這個順序決定。

**F7. `_sd_unanswered` 改用同一套挑法,但挑法會依 `said`(已回答)變動,動工前那一刻的 `said` 已不可知**
severity: minor
blocking: 否 ⚠
引句:「「動工前問過、寫完後沒再列出」那一段(`_sd_unanswered`)判「問過」也改用同一套挑法,不然兩邊對不上。」
- file: `scripts/lumos:21601-21605`。現行是取 before 清單前五個(不排除已答的),之後才用 `said` 過濾。
- spec 的挑法「人答過的不占類別名額」要先扣掉已答的。後來才答的題,以現在的 `said` 重算,前五的組成會變。原本第六位以後的題遞補進來,被誤判成「動工前問過但沒人回答」。
- 判不準:spec 沒說這裡該先扣還是後扣已答,我標 ⚠。

**F8. 整條放行寫出的逐行放行沒有 `tool_mark`,`--list` 會誤印「這筆放行比這個欄位早」**
severity: minor
blocking: 否
引句:「`--list` 印「工具標記:沒記(這筆放行比這個欄位早)」」
- file: `scripts/lumos:105121-105124`。`choice-clause:` 整條放行走 `_lint_waivers_add_many`,產出的是逐行 `choice:` 鍵。spec 只改 `_lint_waivers_add`,第 10 點又說整條放行不記這一欄。
- 功能上線之後新做的整條放行,`--list` 會說「比這個欄位早」,事實是錯的。

**F9. `tool_mark` 的取值少了待複核和讀不到的情況**
severity: minor
blocking: 否
引句:「第 1 層、第 2 層、第 3 層、還沒判讀」
- file: `scripts/lumos:101397`、`scripts/lumos:104817-104819`。判讀有「待複核」狀態,`_choice_waive_target` 目前不讀判讀,spec 也沒說讀取失敗怎麼記。
- 待複核的第 4 層、或讀不到判讀時,記成「還沒判讀」就會讓人用「等價」放行時多印一句不實的提醒。
- spec 對這兩種情況沒有取值規則。

**F10. 未決的第 4 層沒有重判的出路**
severity: minor
blocking: 否
- file: `scripts/lumos:102343`。要出判讀材料的存活是「判讀狀態不是有效」或指定 `--redo` 的。
- 舊的、沒有 `tried` 的第 4 層判讀仍是「有效」,`choice-layer --template` 不會自己再派它。spec 只規定處理建議要講「不建議放行」,沒有要求講怎麼補證據(例如 `--redo`)。
- 結果是 repo 和消費專案帳上的舊第 4 層全變「未決」,卻看不出下一步。

**F11. 有值斷言的邊界,spec 沒定義**
severity: minor
blocking: 否 ⚠
- 引句:「Kotest 中綴那一行裡每個 `should…` 字樣都要是有值那幾種才算。」中綴斷言是整行一句(`_tg_statement_spans`)。`x shouldNotBe 5` 和 `x shouldNotBe null` 在字樣上相同,判法要看參數,spec 沒說。
- `assertTrue(x != null && x.v > 3)` 這種含 `&&` 的條件算不算「多於一個判斷」,spec 沒說。
- 候選身分(`ident`、`nth`)沒定義。`_tg_cand` 的 key 靠它算,放行指紋穩不穩取決於此。其他 `tq/` 規則都有明寫身分,這條沒有。
- 同一支測試若全在 `if` 裡,`tq/conditional-assert` 和 `tq/presence-only` 會同時列,spec 沒說要不要去重。

## 實務隱患鏡頭
- 金流、對外送出、不可逆:無。spec 已排除,我也沒找到反例;存檔只多欄位。
- 並行:`_sd_record` 已有 `_vault_write_lock`,取交集在鎖內做,沒問題。放行檔讀改寫由 `_lint_waivers_add_many` 負責,spec 沒新增寫入路徑。
- 效能:S12 的 1999 句案例,切句有上限 2000,沒看到新的平方級路徑。這條我沒實跑。
- 舊資料相容:`_sd_row_ok` 對 `category` 欄位若改成必填會讓舊清單變「讀不懂」,spec 已把它列為 S3。放行檔讀取端對未知欄位寬容(`_lint_waivers_parse`),判讀檔讀取端 `_choice_layer_doc_read` 也不查多餘欄位,所以回退節的「舊程式照讀」成立。

## 固定席逐條
- 細節出處檢查:程式現況和 spec 的新舊格式相容做法一致,只受 F3、F5、F6、F7 影響。新舊格式本身不破壞既有行為。
- 規格閘:第 4 層「存活·第4層」的擋放不變,我沒看到破壞;F10 是顯示和處置建議的缺口。
- test-guard:受 F1、F2 影響,這兩條會破壞「新寫才看」和「只報不擋」兩個宣稱。
- Kotlin 規則包與測試品質標準:型錄和 `_TG_LIMITS` 的同步機制本身可行,沒看到破壞。
- 每輪修補差異派工:只改措辭,不影響。

最嚴重 severity 是 major,blocking 共 4 條(F1、F2、F3、F4);非 blocking 共 7 條(F5 到 F11)。
