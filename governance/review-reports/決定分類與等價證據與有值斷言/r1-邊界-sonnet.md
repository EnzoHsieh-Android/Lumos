severity: major

## 檔級說明
- 我讀完了整份 spec,並在程式碼裡逐一查證。
- 固定席(細節出處檢查、規格閘、test-guard、test-quality-cli、kotlin規則包、每輪修補差異派工)我判「不影響」。理由是這份設計只加欄位、加一條只報不擋的規則,擋放語意不變。
- 唯一例外是 test-guard 的現有契約:「單一版本規則」的定義與 spec 的「只看新寫」互相牴觸,見 F1。

## 〈白話〉〈需求原話〉
已讀,無 finding。

## 〈AI 補的決定〉1–6(決定分類)

**F1 決定 14 的「只看新寫的測試」與範圍 3 的「收進 `_TG_SINGLE_VERSION_RULES`」不能同時成立**
severity: major
blocking: 是——實作者照字面做,S10 倒數第二列的預期值必然做錯。
引句:「規則只看新寫的測試(改動前沒有這支),跟 C# 那份同一個範圍」
引句:「單一測試判讀加 `tq/presence-only`(收進 `_TG_SINGLE_VERSION_RULES`、`_TG_WHY`、`_TG_LIMITS`)」
file: `scripts/lumos:70355-70366` `_tg_fn_cands` 先判 `prev is not None and sig 相同` 才跳過。
- 本體有改的既有測試仍會走 `_tg_fn_findings`,那裡就是單一版本規則的產出處。
- 所以既有測試把 `assertEquals` 改成 `assertNotNull` 時,`tq/presence-only` 與 `tq/assert-weakened` 會同時列出。這正是 S10 預期「不列」的那一列。
- 要做到「只看新寫」,實作者得在 `_tg_fn_findings` 之外為這條規則另開 `prev is None` 的判斷,spec 沒講。
- 另外,「改動前就有的本體改過、改前也是只有有值斷言」的測試(例如只改了註解)spec 沒表態。現在是 `sig` 不同就重判,會報。

**F2 `none` 取交集的規則對「只有一份材料、重交」的情況會讓 `none` 永遠只能變少**
severity: major
blocking: 是
引句:「同一張清單的每次交件取交集;工具分不出這次交的是第幾份,同一份重交兩次也一起取交集」
file: `scripts/lumos:21510-21540` `_sd_record` 的 `keep` 只在 `len(lst["parts"]) > 1` 時保留舊列。單份材料重交時列是整份換掉。
- 如果 `none` 照 spec 對單份材料重交也取交集,列被換成新的、`none` 卻被舊的黏住,兩者不同步。
- 具體場景:第一次交 `none=[權限]`,AI 補掃後重交 `none=[權限,惡意輸入]`,結果仍是 `[權限]`。
- 先交舊格式陣列(沒有 `none`),再交新格式,交集永遠是空,所有類都是「沒掃」。使用者要重列只能重出材料換編號。
- spec 沒說舊清單檔(沒有 `none` 欄位)與「空 `none`」要不要區分,也沒說交集的基準是否限於同一個 `list` 編號。

**F3 `same_as` 併成一題後,「這一題屬於哪一類」沒定義**
severity: major
blocking: 是
引句:「一題是一個決定(AI 列的一筆,`same_as` 指同一題的併在一起)或一個測試寫死的值」
file: `scripts/lumos:21565-21575` `_sd_by_item` 把 `same_as` 相同的列併成一組。
- 決定 3 的類別佔位、「每題前面標類別」、「有 N 題」都以題為單位,但每一列各有 `category`。
- 一組裡的列可以是 `權限` 和 `惡意輸入`。題用哪個類別算?「有 N 題」是數列還是數組?
- 例:組頭是 `其他`、組員是 `權限`,「權限有題」成立嗎?該題會佔「權限」的名額還是被當作「其他」?
- 每一種答案都會讓先問五題的結果不同,S4 的預期值表沒涵蓋。

**F4 `category` / `none` 的邊界值沒有一一定義**
severity: minor
blocking: 否——先問五題不受影響,不過整份被退回的代價高(上限 200 筆,一筆全形空白就整份不收)。
引句:「新格式的 `category` 寫錯整份不收、沒寫當「其他」;`none` 寫錯整份不收」
- 下列輸入 spec 都沒說:`"category": null`、`""`、數字、`"權限 "`(尾空白)、全形/半形空白、`"其它"`、NFC 差異。
- `"category": null` 算沒寫還是寫錯?
- `none` 裡有重複項、`none: ["其他"]`、`none` 不是清單、整個物件缺 `items`、多了不認得的頂層鍵,這幾種也沒定。
- `_sd_row` 會 `nfc(...)`,所以 NFC 差異有人處理,但 spec 沒講類別是否也正規化。
- 實作者各做各的,測試 `t_sd_category_record` 只覆蓋 `權線` 一種。

**F5 `_sd_row` 的列 id 不含 `category`,同一決定換類別重交會被靜默吞掉**
severity: minor
blocking: 否
file: `scripts/lumos:21497` `_sd_row` 的 id 是 `[situation, now, at, quote]` 的雜湊。
- 兩筆只差 `category` 的決定在同一次交件裡算一筆,`rows.setdefault` 留第一筆。
- 分份交時,後交的會覆蓋 `keep` 裡同 id 的舊列(`{r["id"]: r ...}`)。
- spec 沒說這時哪個類別算數。

## 〈AI 補的決定〉7–11(`tried`、`tool_mark`)

**F6 `tried` 每項「4 個實字」的下限會退掉合法的短輸入**
severity: major
blocking: 是——實作者照字面做,典型邊界輸入會被退。
引句:「每項 4 到 200 個實字」
file: `scripts/lumos:15399` `_real_chars` 只數字母、數字、漢字,標點和 `→` 不算。
- `0 → 0 → 1`、`1→1→2` 都只有 3 個實字,合法卻被退。
- 反過來,`aaaa`、`xxxx` 這種四個字母卻過關。
- 同一項重複 8 次也算「試過 8 組輸入」。
- spec 自稱要驗「寫得像不像一組輸入」,但可驗的只有實字長度,沒有 `→` 結構檢查,也沒有去重。
- 8 項上限只擋多,不擋重複。
- 在決定 7 裡,「像」沒有定義,測試者無從寫紅燈。

**F7 `tried` 的空值與型別邊界、含換行或控制字元,spec 沒寫**
severity: minor
blocking: 否
引句:「`tried` 只准第 4 層有,其他層有就退那一筆;第 4 層的 `tried` 形狀不對退那一筆」
- 第 4 層以外帶 `tried: []`、`tried: null` 算「有」嗎?
- 第 4 層 `tried: []` 是「沒附」(未決)還是「形狀不對」(退那一筆)?決定 8 只說「沒附照收」。
- 項內含換行或控制字元沒有規定。現有 `_choice_layer_str_errs` 只擋代理對字元(`_SECINV_SURROGATE_RE`),不擋換行。
- 原始字元長度沒有上限。`_CHOICE_LAYER_RAW_MAX` 只套在既有四欄上,`tried` 沒套。
- 一項裡塞一大堆空白或標點,會被單份 64KB 的判讀檔上限擋掉,但該筆的退回訊息會說成「判讀檔超過單份上限」,不是 `tried` 的錯。

**F8 人看不到 `tried` 的內容,只看得到「試過 N 組」**
severity: major
blocking: 是——這是第 2 件的核心目的,卻沒有任何顯示面。
引句:「那一行印「建議等價」與「試過 2 組輸入」」
- 〈範圍〉2 的顯示只列了組數,沒有任何一處把 `tried` 內容印給人看。
- 人在 `lint-waive choice: … --note "等價:…"` 時,也看不到它要確認的輸入。
- 結果:`tried` 只是把「說得出理由」改成「填滿 N 項字串」,人覆核的依據仍然看不見。
- F6 的重複、亂填也不會被人看到。

**F9 `tool_mark` 的來源與讀不到時的行為沒定義**
severity: major
blocking: 是
引句:「放行時把當下工具的標記(等價、未決、第 1 到 3 層、還沒判讀)另存一欄 `tool_mark`」
file: `scripts/lumos:104588` `_choice_waive_target` 不讀判讀帳。要記 `tool_mark` 得另外讀治理帳與判讀檔。
- 讀不到(`_gov_vc_gate_events` 回 err、判讀檔雜湊對不上)時,`tool_mark` 寫什麼?放行照放嗎?
- 值域只有六個。實際狀態還有「待複核」(`pending`,計劃在判讀之後改過)與「判讀已撤回」(`layer 0`)。
- 同一行帳上有多筆 `layer` 事件時取哪一筆?現有 `_choice_layer_state` 取最後一筆,但 `new_sha` 對不上就回 None。
- 這些都會讓 `tool_mark` 與 S8 的提醒判定(「工具標記不是等價而人寫等價」)結果不同。

**F10 整條放行與舊筆的 `--list` 字樣會誤導**
severity: minor
blocking: 否
引句:「`--list` 印「工具標記:沒記(這筆放行比這個欄位早)」」
file: `scripts/lumos:105150-105160` `_lint_waive_clause_write` 的 items 沒有 `tool_mark`。
- 決定 10 說整條放行「不記這一欄」。
- 新寫的整條放行也會被印成「比這個欄位早」,與事實不符。
- 讀取端不能要求該欄位(實務隱患第 4 條有講),但字樣沒分「沒記是因為舊」或「不適用」。

## 〈AI 補的決定〉12–16(有值斷言、只報不擋)

**F11 「有值斷言」的判法只有名單,沒有判定單位,寫法變體會各做各的**
severity: major
blocking: 是
引句:「斷言敘述照 test-guard 既有切法(`_tg_statement_spans`):帶鏈的(`assertThat(x).isNotNull().isEqualTo(y)`)、多於一個判斷的,不算有值斷言」
file: `scripts/lumos:69146-69181`。我實跑了 `_tg_statement_spans`,結果如下。
- `assertAll(() -> assertNotNull(a), () -> assertEquals(1,b))` 被切成一個敘述,內層斷言不單獨切(`pos = max(k, m.end())`)。用字面比對的實作會把它當成有值斷言(誤報)。天花板寫「`assertAll` 裡包的不判」,卻沒說是用呼叫名判、還是字串搜尋。
- Kotest 中綴的敘述是整行。`r shouldNotBe 5` 的 `shouldNotBe` 與 `shouldNotBe null` 在 `should…` 字樣層級無法分開。spec 說「每個 `should…` 字樣都要是有值那幾種」,但判斷要看後面的引數,spec 沒給判法。
- `assertTrue(a != null && a.v == 1)`、`assertFalse(a == null || b)` 是「多於一個判斷」,但 spec 沒說布林式內的 `&&`、`||` 怎麼算。
- JUnit4 是 `assertTrue(msg, cond)`,JUnit5 與 Kotlin 是 `assertTrue(cond, msg)`。照第一個引數判的實作,在 JUnit4 的有訊息寫法會漏掉。spec 沒提訊息引數。
- 訊息字串裡寫了 `!= null` 的寫法也沒提。
- `assertNotNull(msg, x)`(JUnit4)與具名引數(Kotlin)沒提。
- 鏈只有一個 `isNotNull()` 與兩個都是有值(`isNotNull().isNotEmpty()`)的鏈,文字上都是「帶鏈的」。S10 要求前者列出,後者沒表態。
- `shouldNotBeNull { … }` 的區塊寫法沒提。
- 結論:規則要用「呼叫名加引數的結構」判,不是名單;spec 只給了名單。

**F12 2000 句上限的判法是 `>=`,但 spec 沒寫**
severity: minor
blocking: 否
引句:「新測試 2000 句 `assertNotNull(x)`(切到上限)」
file: `scripts/lumos:70308` 既有做法是 `len(spans) >= _TG_MAX_STMTS`。
- 我實測:恰好 2000 句與 2001 句都回 2000 筆,分不出是不是被截。
- 所以「恰好 2000 句、全是有值斷言、沒被截」的測試被當成「切到上限」而不判,是設計上的取捨。
- spec 的 S10 與 S12 只列了 2000 與 1999,沒說 `>=`,也沒說 2000 句剛好算不算。
- 1999 句 + 一句相等比對在第 2000 位:實測回傳 2000 筆,最後一筆是 `assertEquals`。這時不判,雖然這支測試已被相等比對救了。結果合理,但 spec 沒寫。
- 效能我也量了:切 1999 句 8ms、逐句 `_tg_call_parts` 約 9ms。S12 的一秒門檻很鬆,守不住退化。

**F13 新增告警閘「只有 presence-only 候選不擋」,但放行檔讀不了時還是會擋**
severity: major
blocking: 是——與 S11 的預期值互相衝突。
引句:「新增告警閘在扣掉已放行之後(`_lint_new_guard_new`),把這類候選另放、不算進要擋的新增告警」
file: `scripts/lumos:55942`。`if g["cands"] and werr: out["waiver_err"] = werr; return []`,然後 `guard_hard` 為真。
- 這段在扣除「已放行」之前,用的是全部候選。放行檔壞了但候選全是只提醒的 `tq/presence-only` 時,仍然擋推送。
- 這與 S11「只有一條 `tq/presence-only` → 不擋」衝突。
- 另外,`_lint_new_off` 與 `no_baseline` 兩條路也用 `g["cands"]` 計數,spec 說照舊,可以。
- 還有一個沒講的出口:`not out["tools_ran"] and not guard_hard` 時直接 `return out`。這條路沒有 `_lint_new_classify`,spec 說的「提醒:」要從哪裡印出來,spec 沒指。
- 印出處是 `_cl_say_lint_...`(`scripts/lumos:107765` 一帶),只有 `status == warn` 或 `no_baseline` 才印。⚠ 我沒實跑確認 `status` 在該分支的值。

**F14 `lumos test-guard` 的 `candidates` 與 `--json` 有第三個讀者沒提:`_lint_new_off` 與雜湊放行**
severity: minor
blocking: 否
引句:「`lumos test-guard` 另列一段、不算進離開碼,`--json` 每筆多 `report_only`」
file: `scripts/lumos:70779-70830` `cmd_test_guard` 的 `rc = 1 if cands else 0`、`candidates` 直接輸出整個 `cands`。
- `--json` 的 `candidates` 若依 spec 加入只提醒候選,既有讀 `candidates` 判擋放的消費者(外部腳本)會把它當擋下。
- spec 只說多一個欄位,沒說 `candidates` 是否仍包含它們。

## 〈用詞〉〈範圍〉〈不做〉〈實務隱患〉〈依據來源〉〈回退〉〈天花板〉
已讀,無獨立 finding。相關邊界已併入上列各條。
- 〈回退〉說多出的欄位舊程式照讀:`_sd_row_ok` 與 `_choice_layer_doc_read` 不檢查額外鍵,屬實。
- 但 `_choice_layer_item_errs` 對「不認得的欄位」是整筆退回(`scripts/lumos:102595`),所以舊程式交帶 `tried` 的結果會被退。這是寫端,不影響讀已存檔。

## 預期值表與驗收條款
**F15 預期值表對邊界值幾乎沒覆蓋**
severity: minor
blocking: 否
引句:「| S2 | `"none":["不存在的類"]` | 整份不收 | AI 補的決定第 5 點 |」
- 表裡沒有空 `items`、空 `none`、重複 `none`、`category` 為 null 或數字、200 筆上限、`tried` 空清單、超長、8 項上限的列。
- S10 沒有 Kotlin 安全呼叫、帶訊息引數、`assertAll`、一行多個中綴、靜態匯入或 `Assertions.` 前綴的列。
- 這些正是 F4、F7、F11 的場景。

## 總結
最嚴重 severity:major。blocking 共 6 條:F1、F2、F3、F6、F8、F9、F11、F13 當中的 major 為 F1、F2、F3、F6、F8、F9、F11、F13,實為 8 條 major(blocking: 是)、其餘 F4、F5、F7、F10、F12、F14、F15 共 7 條 minor(blocking: 否)。

更正:上面「blocking 共 6 條」的數字寫錯,以實際條目為準。blocking: 是共 8 條(F1、F2、F3、F6、F8、F9、F11、F13),blocking: 否共 7 條。
