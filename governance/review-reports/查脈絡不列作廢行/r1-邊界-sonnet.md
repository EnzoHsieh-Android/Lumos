severity: major

以下是完整報告,內容照原樣,沒有重審。唯一動到的是格式:finding 2 的引句原本內含「」,現在截短到不含;每條補上 file 行與 blocking 判準。審查範圍:全份 spec 逐節讀完,對照 `scripts/lumos` 開檔查證,並用臨時圖譜實跑 `Env` 與 `cmd_context`。

**1. 範圍第 1 項的過濾單位和 `cmd_context` 實際印的資料對不上**

severity: major
blocking: 是。照字面實作要嘛過濾不到,要嘛自己重造資料流,做出的輸出會和「原樣逐行印」不同。
引句:「照 `_ns_summary_logical` 的續行對照判;作廢照 `_ns_superseded` 判接回續行後的整條。沒藏的行照原樣逐行印,不重組。」

- spec 要求用 `_ns_summary_logical` 的續行對照判條目。這支函式吃整份前言文字,回傳的鍵是前言行號。
- `cmd_context` 印的卻是 `n.fields["summary"]`。實測縮排整個被剝掉,空行也消失,續行與下一條的界線沒了。
- 實測字串:`'WHY:甲\nWHY:乙 [status:superseded] [被取代:無 x]\n乙續\n散行沒前綴\nKEY:★INVARIANT★ 規則\n續行 [status:superseded]\nWHY:丙\nWHY:縮排深但有前綴'`。
- 同一篇用 `_note_summary_entries` 得到的鍵是 5、6、9、12、13,對不到印出來的行。spec 沒交代怎麼從前言行號換算成印出行。
- 實作者只剩兩條路。一是用 `fm_lines` 重組,那就得印前言原文,縮排與空行與現況不同,S4 的「無作廢條目時逐字相同」會破。二是在剝過縮排的字串上重判續行,這是另一套判法。spec 沒選。
- file: `scripts/lumos:35006` 的 `cmd_context` 印的是 `summ.split("\n")`。
- file: `scripts/lumos:60695` 的 `_ns_summary_logical` 以前言行號為鍵。
- file: `scripts/lumos:4936` 的 `_note_summary_entries` 同樣回傳前言行號。

**2. S2 合約段「標記寫在續行也算」做不到:`extract_contracts` 看不到續行**

severity: major
blocking: 是。S2 條款在這個設計下做不出來,照預期值表寫的測試會假綠。
引句:「當一條 `★INVARIANT★` 或 `★DEBT★` 合約標了作廢(標記寫在續行也算)」

- `extract_contracts` 逐物理行比對,只回傳 `KEY:★INVARIANT★` 那一行的文字。
- 實測:`KEY:★INVARIANT★ 規則` 加縮排續行 `續行 [status:superseded]`,回傳 `(['規則'], [])`,續行的作廢標記不在裡面。
- spec 又寫不改 `extract_contracts`,只在輸出處濾。這只對標記寫在第一行成立,那時文字尾巴帶著 `[status:superseded]`。標記在續行時,輸出處拿到的字串沒有標記,濾不掉。
- 要做到就得改走 `_ns_summary_logical` 的整條再回頭比對,或改介面。spec 沒寫比對方式,也沒寫同一條合約文字在摘要出現兩次、只有一次作廢時怎麼對應。
- 預期值表 S2 只放第一行有標記的案例(`舊規則 [status:superseded]`),不覆蓋續行變體。
- file: `scripts/lumos:6491` 的 `extract_contracts` 只回傳 `group(1)` 單行文字。
- file: `scripts/lumos:80554` 的 `invs = [x for x in invs if not _ns_superseded(x)]` 是既有先例,同樣只看第一行。

**3. 單行與引號摘要:整份就是一條,整篇作廢時輸出形狀沒寫**

severity: major
blocking: 是。實作者會各自決定,可能印出空的 `summary:` 標頭,各處行為不一。
引句:「摘要段之後在標準輸出印一行藏了幾條與 `--include-superseded`。」

- 實測 `summary: "WHY:單行 [status:superseded] [被取代:無 x]"`,`_note_summary_entries` 給出 `{4: ...}`,整份就是一條。
- 現況 `cmd_context` 會印 `summary:` 加一行。濾掉之後,spec 沒說標頭印不印,也沒說藏了 1 條那行印在哪。
- 同類輸入還有:摘要全是作廢條目、摘要只剩空白、過濾後沒剩任何行。spec 只在鄰居提示那句處理了整篇作廢,摘要段本身沒處理。
- 預期值表沒有這幾種輸入。
- file: `scripts/lumos:4936` 的 `_note_summary_entries` 單行摘要分支,整個值就是一條。
- file: `scripts/lumos:35006` 的 `cmd_context` 目前只要 `summ` 為非空字串就印 `summary:` 標頭。

**4. `--brief` 與計數語意:藏的條數是整篇還是只算前兩行**

severity: minor
blocking: 否。不影響行為正確,只是各人算出的數字不同,一個提示行而已。
引句:「數的是摘要條目;合約本來就是摘要條目,不重複數。」

- `--brief` 先濾再取前兩個實體行。作廢條目落在第 3 條以後、被截掉的,算不算「藏了」,spec 沒說。
- 「藏了幾條」數整份摘要的作廢條目,還是只含這次視窗內被濾掉的,也沒說。
- 單條作廢條目帶續行時,被濾的單位是條,取兩個的單位是實體行,計數沒對應。
- S1、S3 的測試沒有檢查 brief 下的數字。
- file: `scripts/lumos:35006` 的 `cmd_context`,brief 時 `lines = lines[:2]`。

**5. 鄰居提示:「第一個實體行」沒涵蓋散行與前綴行的混合**

severity: minor
blocking: 否。S3 的案例可實作,這裡只是邊界不明確。
引句:「取濾完之後的第一個實體行;整篇都作廢就不印提示。」

- 現況提示是 `first_line(s)`,取原始字串第一行。
- 過濾後的第一個實體行,可能是不屬於任何條目的無前綴散行。也可能是被藏條目之後、縮排和前綴一樣深的行。這種行在 `_ns_summary_logical` 裡不算續行,會當散行保留。
- spec 沒說散行與有效條目同在時取哪一個。
- file: `scripts/lumos:1045` 的 `first_line` 取字串第一行。

**6. 旗標接線與呼叫端範圍:spec 沒列**

severity: minor
blocking: 否。實作者看 `search`、`query` 的寫法就能補上。
引句:「相容:把查脈絡的輸出拿去解析的程式若靠作廢行,會看不到。」

- `context` 子命令在 `scripts/lumos:101625` 定義,目前沒有 `--include-superseded`。`search`、`query` 的旗標在 `102134` 與 `102166`。
- 呼叫點 `scripts/lumos:103301` 也要傳參數。spec 的範圍只寫「加旗標」,沒列這三處。
- 「先搜呼叫端」的檢查範圍沒界定。我只在 repo 內找到 `lumos context` 在文件與測試裡的引用,沒有跨 repo 查證。
- file: `scripts/lumos:101625` 的 `context` 子命令定義。
- file: `scripts/lumos:103301` 的 `cmd_context(...)` 呼叫點。

**實務隱患逐類**

- 併發:無。唯讀指令,只多一次 `_usage_log` 寫入,沿用現況。
- 效能:無。每篇一次線性掃描,鄰居那行是線性乘鄰居數,沒有新讀檔。
- 資源釋放:無。
- 回退:無。回退節寫得足夠,還原一個提交即可。
- 輸出形狀(本案新增):第 1、3 條已列。

**固定席逐條判**

這次派工沒附固定席節點(LENS 寫明計劃節點在會談專案讀不到)。我無法判「不影響」或「破壞」哪個節點宣稱的合約。能確認的只有:finding 2 與 S2 的合約段行為直接相關,finding 1 與 S4 的「逐字相同」直接相關。

**逐節結論**

- 前言、PRIOR-ART、RETIRE-IF:已讀,無 finding。內部連結的存在,機械檢查已跑過。
- 為什麼:已讀,無 finding。「15 條、12 篇」的實測數字我沒有重算。
- 範圍第 1 項:見 finding 1 到 5。
- 範圍第 2 項:見 finding 6。
- 範圍第 3 項:已讀,無 finding。
- 不做:已讀,無 finding。
- 驗收條款與預期值表:S1、S3、S4 無單獨 finding。S2 見 finding 2。S4 的「逐字相同」在 finding 1 的路線二下無法達成。
- 實務隱患、回退、依據來源、審計修正紀錄:除 finding 6 外,已讀,無 finding。

最嚴重等級 major,blocking 共 3 條(finding 1、2、3)。
