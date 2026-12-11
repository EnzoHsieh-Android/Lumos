severity: major

我逐節讀完,並對照 repo(`/Users/enzo/harness/lumos-toolchain-tier-mismatch/scripts/lumos`)走了每條判定路徑。機械引用與前掃(P1 到 P7)我覆核過,屬實,沒有推翻。交叉引用(〈做法〉第 2、3、4 點、〈不做〉、〈依據來源〉、S1 到 S14)目標都存在。Issue 與留痕驗過審查計劃的 REVISIT 行(2026-12-15 那條問帳上分級)也都在。

## Findings

**1. 回退說「最快」的那條路擋不掉記通過時的拒絕(第 3 點)**

spec 段落:〈回退〉對照〈做法〉第 3 點與第 4 點。

引句:「最快:把生效日的環境變數設成遠期日期,新規則立刻不生效,不用改程式。」

問題:
- 生效日只被寫進第 4 點,用來比紀錄的 `ts`。
- 第 3 點「`code-loop pass` 在分級 high 而定錨不是 high 時拒絕記通過」沒有任何日期條件,也不看 `ts`。
- 輸入:分級 high 的改動,`--loop` 指向 standard 或 light 的迴圈,生效日環境變數設成遠期。
  - 推送閘(第 4 點)照舊規則放行,但 `code-loop pass` 照樣拒絕。
  - 線上出事需要退回時,使用者只能改走 `skip`,或者改程式。
- 測試總開關同理:既有的 `code-loop pass` 測試若用輕量迴圈記高風險範圍,在總開關推到遠期之後仍會被第 3 點打紅。第 4 點對此沒有說明。

佐證:
- file: `scripts/lumos:80610-80626`:`_codeloop_pass_gate` 現況沒有任何日期判斷。
- file: `scripts/lumos:92863-92871`:`pass` 的寫入路徑也沒有日期判斷。

severity: major
blocking: 是。照字面實作會做出無法一鍵回退的拒絕,而回退是這份高風險守衛的主要安全閥。

**2. 生效日環境變數的格式與讀不動時的行為沒定,遠期日期可能不生效(第 4 點)**

spec 段落:〈做法〉第 4 點。

引句:「測試總開關預設到遠期,既有測試停在生效前語意」這句的原文是「測試總檔開頭另設一個總開關把這個環境變數預設到遠期,既有測試停在生效前語意,新測試自己把日期調回來。」

問題:
- spec 只寫「帶時區、用 `_loop_ts_key` 比」,對環境變數值沒有解析規則。
- 本 repo 的總開關慣例是純日期:`scripts/test_lumos.py:159-163` 全寫 `"9999-12-31"`。
- 這種值不帶時區,`_loop_ts_key`(`scripts/lumos:22719-22735`)會回 None。
- spec 沒說生效日自己解析失敗時怎麼辦:退回常數、往擋判,或丟例外。三種做法的結果不同:
  - 退回常數:〈回退〉與測試總開關都等於沒設,全部既有測試和回退都不生效。
  - 往擋判:同樣不生效。
  - 丟例外:`check` 當掉。
- `_SECURITY_SEAT_SINCE`(`scripts/lumos:16947`)沒有環境變數覆寫,不是可抄的範本。
- 真正有環境變數的是 `_finding_seat_since_key`(`scripts/lumos:21218-21225`):它對純日期補 `T00:00:00+08:00`,解析失敗退回常數。spec 沒指它。
- 輸入:`LUMOS_CODELOOP_TIER_MATCH_SINCE=2027-01-01`,也就是〈回退〉說的「遠期日期」。

severity: major
blocking: 是。回退與測試隔離都建在這個值上,解析規則不寫,實作者會各走一種,有一種等於回退失效。

**3. 擋下訊息的開迴圈指令照抄同一個迴圈編號,照做會再被拒(第 2 點)**

spec 段落:〈做法〉第 2 點第三個子項。

引句:「指令寫法參照 `_codeloop_pass_rows` 找不到帳列時印的那一條」

問題:
- 該指令在 `scripts/lumos:80436-80437`,印的是 `lumos loop next {同一個編號} --tier <分級> ...`。
- 這裡被擋的情境是迴圈已存在且定錨為 light 或 standard。
- `loop next` 在 `scripts/lumos:26690-26693` 對已定錨的編號改 `--tier` 直接擋下:「分級第一筆定下就不能中途換——要換請開新的審查編號」。
- 所以照印出的指令跑,得到的是另一個死路。
- 現成的正確寫法是換新編號,如 `_codeloop_pass_shape` 的 `f"{loop}-std"`(`scripts/lumos:80451-80454`)。
- spec 沒要求新編號,也沒說 S1 的測試要驗指令可執行。
- S8 的情況(定錨為 None)倒是可以沿用同一個編號。

severity: major
blocking: 是。不改的話實作者會印出必定失敗的救援指令,使用者只剩 `skip` 一條路,正好繞過這份計劃要補的洞。

**4. 兩種紀錄形狀只講了迴圈編號,其餘欄位沒對(第 2 點)**

spec 段落:〈做法〉第 2 點。

引句:「它要吃兩種形狀:本機紀錄(含從治理帳還原的)與合併那一側拿到的原始治理帳事件(迴圈編號在 nodes 第一項)。」

問題:
- 本機紀錄(`scripts/lumos:80247-80250`)與 marker 的欄位是 `status`、`note`。
- 原始治理帳事件(`scripts/lumos:80349-80354`)的對應欄位是 `kind`、`detail`。
- spec 只對了「loop 與 nodes[0]」。
- S4 規定 skipped 照舊放行,但 S4 的測試只覆蓋本機紀錄。
- 輸入:合併提交,合進來那一側記的是 `skip` 事件(kind=skipped、nodes 空)。
  - 若判定函式讀 `status`,事件拿到 None,會被當成沒帶迴圈編號的通過紀錄,在有審查帳的專案被擋。
  - 這條路徑 S4 與 S11 都沒測。
- 注意:`_codeloop_merge_side_pass` 現成就用 `ev['kind']`(`scripts/lumos:82659`)。

severity: minor
blocking: 否。欄位對照寫明即可,實作者看事件結構多半能自己對,但這是這份設計點名的風險面。

**5. 合併那一側「最新一筆」與「過得了分級比對」可能不是同一筆(第 2 點)**

spec 段落:〈做法〉第 2 點第一段。

引句:「`_codeloop_guard_verdict` 認紀錄的三個地方都呼叫它:同一版的紀錄、追尾豁免、合併提交認合進來那一側的紀錄(`_codeloop_merge_side_pass`)。」

問題:
- 挑紀錄在 `_codeloop_merge_side_record`(`scripts/lumos:82618-82631`):候選由新到舊,回傳第一筆祖先與簿記判定都過的事件。
- spec 只把新判定掛在 `_codeloop_merge_side_pass`,也就是選完之後。
- 輸入:同一側有兩筆都對祖先有效的紀錄,較舊的是 high 迴圈通過,較新的是 skipped 或其他迴圈的通過。
  - 先選到較新的那筆,分級比對判不過,就整側判不認。
  - 較舊那筆合格卻沒被試到。
- 反方向不會有問題,所以這是少放行,不是漏洞。
- 注意:該函式與表態共用,篩選不能下在共用函式裡。

severity: minor
blocking: 否。實務上要兩筆紀錄都有效才會發生,spec 補一句「在候選迭代內套用,不影響表態」即可。

**6. 落入 `_codeloop_review_block` 前,原因句的組法與現有 fall-through 不合(第 2 點)**

spec 段落:〈做法〉第 2 點第一個子項。

引句:「前兩處判成不算數時不是當場擋下,而是照現有流程落到 `_codeloop_review_block`」

問題:
- 同一版紀錄那一支與追尾豁免那一支現況在判有效時直接 return(`scripts/lumos:92280-92296`)。
- 改成「判有效但分級不算數就落下去」後,會走到 `scripts/lumos:92298-92304` 的現成原因句:
  - 同 sha:`tier=high 且留痕狀態無效('passed')`。
  - 追尾豁免:`tier=high 且留痕過時:祖先+簿記豁免…`。
- 兩句都不是分級錯配,會誤導使用者。
- spec 只說「原因句寫進擋下訊息的那一行」,沒說要重組這段。

severity: minor
blocking: 否。錯的是訊息文字,不是判定結果。

**7. 生效日的實際日期值沒寫(第 4 點)**

spec 段落:〈做法〉第 4 點。

引句:「新增生效日常數 `_CODELOOP_TIER_MATCH_SINCE` 與環境變數 `LUMOS_CODELOOP_TIER_MATCH_SINCE`」

問題:
- 常數名稱有,值沒給。
- 其他 `_SINCE` 常數都在註解裡寫了定值與依據(例:`scripts/lumos:21218`)。
- 〈實務隱患〉說「上線當週才有這種紀錄」,這句話對生效日是什麼沒有約束。
- 若實作者取合併當天,在途分支的 `ts` 早於生效日者會整批吃舊規則,這個窗口大小取決於值。

severity: minor
blocking: 否。

**8. 回傳形狀改了,既有測試的呼叫端沒列入影響(第 1、3 點)**

spec 段落:〈做法〉第 1 點。

引句:「為了把值帶到寫入的地方,`_codeloop_pass_verify` 與包住它的 `_codeloop_pass_gate` 的回傳要多帶定錨分級。」

問題:
- 既有測試 `scripts/test_lumos.py:158702-158714` 把 `_codeloop_pass_mech` 換成回傳布林的 lambda。
- 它們也用兩元組解包 `_codeloop_pass_gate`。
- spec 要求 `_codeloop_pass_mech` 與 `_codeloop_pass_gate` 的回傳都改形狀,這幾處會全數失敗。
- 〈實務隱患〉只寫了「改到測試總檔要簽核」,沒預告這批改動。

severity: minor
blocking: 否。

## 判定路徑逐條走過(輸入與結果)

- **同一版紀錄(本機 marker)**
  - 通過、迴圈定錨 high、`ts` 在生效日後:放行。
  - 通過、迴圈定錨 light 或 standard:落入 `_codeloop_review_block`,試合併側後擋下。
  - 通過、有編號卻沒定錨分級:擋下(S8)。
  - skipped:放行(S4)。
  - 沒找到會壞的輸入。
  - 注意:本機 marker 在時,`_codeloop_read`(`scripts/lumos:80187-80197`)不讀治理帳,所以不會同時出現兩筆。
- **追尾豁免**:`_codeloop_record_valid` 只看祖先與簿記檔,與分級無關,走同一支判定沒有問題(受 finding 6 影響訊息)。
- **合併那一側**:見 finding 4 與 5。
- **從治理帳還原**:`_codeloop_mark_from_event` 補 `loop`(`nodes[0]`)與 `anchor_tier` 的做法可行。
  - 事件的 `ts` 與 marker 的 `ts` 同一個值。
  - 舊事件沒有 `anchor_tier`:`ts` 早於生效日走舊規則(S6),晚於生效日擋下(S8)。這是設計預期,不是 bug。
- **記通過當下**:除 finding 1 外,`kg.fin` 帶的 `tier` 在 `mech_only` 放行時一定存在(`scripts/lumos:92273`),不用另算。算不出時是 unknown 或「分岔點等於 HEAD」的 standard,spec 已列(P2),不擋。
- **生效日前後**:`ts` 是 HEAD 的 committer date(`scripts/lumos:80174-80179`)。
  - 輸入:生效日前的提交、生效日後記通過。紀錄 `ts` 早於生效日,走舊規則。
  - 這在 spec 〈實務隱患〉已承認,我沒另標。新工具寫的紀錄仍帶 `anchor_tier`,在第 3 點會先被擋,所以窗口只對舊工具或手寫的紀錄成立。
- **`ts` 空白或讀不動**:`_loop_ts_key` 對沒帶時區也回 None(`scripts/lumos:22719-22735`)。spec 說「當成生效日之後」,方向是往擋,與 `_gated_seats_for` 的 fail 一致(`scripts/lumos:41964-41967`),沒找到會壞的輸入。
- **沒有審查帳**:`os.path.lexists` 判法與 `_codeloop_pass_verify` 一致(`scripts/lumos:80526`),本機與 CI 可能判得不同。spec 自己已在第 2 點最後一個子項與 REVISIT 承認,不另標。
- **定錨在記通過當下抄下,之後同一迴圈加輪**:`_loop_anchor_tier` 取帳上第一筆帶 tier 的值(`scripts/lumos:41630-41635`),`loop next` 不允許改定錨(`scripts/lumos:26690-26693`)。加輪不會改變定錨,這條成立。
- **同一分支兩筆紀錄**:本機讀 marker 最後一次寫入,CI 讀治理帳該分支最後一筆。分級比對只吃這一筆,沒有新的歧義。

## 實務隱患鏡頭

- 守衛面:判錯方向兩種都走過。
  - 該擋沒擋:僅限舊工具紀錄的窗口,spec 已承認。
  - 照規矩被擋:finding 3 的救援指令死路,與 finding 1、2 的回退失效。
- 回滾路徑:見 finding 1、2。
- 金流、對外送出、不可逆:無。spec 的排除理由成立,新增的紀錄欄位與生效日確實可 revert。
- 並行或原子性:`pass` 的 marker 檔與治理帳寫入不是原子操作(`scripts/lumos:92870-92871`),這是既有行為,新欄位不新增風險。
- 版本差:舊版工具寫的紀錄沒有 `loop` 與 `anchor_tier`,CI 用新版時會被 S8 擋下,這是預期效果。

## 總結

最嚴重是 major:生效日環境變數擋不掉第 3 點的記通過拒絕、解析規則不明,加上救援指令死路,共 3 條 major,blocking 都是「是」;另有 5 條 minor,blocking 都是「否」。
