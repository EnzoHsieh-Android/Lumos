severity: major

固定席(判「這份設計會不會破壞該節點宣稱的行為或合約」):這次沒附節點。計劃檔在會談專案 `/Users/enzo` 讀不到,所以這一項只能寫成「無節點可對」。能判的部分:本案只改 `cmd_context` 的輸出,不改 `extract_contracts`,也不改 `show`、`contracts`、`search`。就我讀到的程式,它不破壞這幾支的合約。唯一會被破壞的是「查脈絡會把摘要整段印出來」這個行為,而那正是本案要改的。

我已讀 spec 全文並對照 `scripts/lumos` 實測:`_ns_summary_logical`、`_ns_superseded`、`extract_contracts`、`parse_frontmatter`、`_note_summary_entries`。全圖譜 15 條作廢條目、12 篇,跟 spec 寫的數字相符,而且 15 條的作廢標記都在條目第一個實體行上。

1. 單行寫法的 summary 會漏印作廢行
   - 輸入:`summary: "WHY:舊 [status:superseded]"`(summary 寫在同一行)。
   - 壞在哪:範圍第 1 項指定「照 `_ns_summary_logical` 的續行對照判」。我實測它對這種筆記回傳 `{}`,所以過濾不會藏掉任何東西,作廢行照印。
   - 對照:`_note_summary_entries` 會特別補這種寫法,實測回 `{2: 'WHY:舊 [status:superseded]'}`。PRIOR-ART 寫的是「接續行沿用 `_note_summary_entries`」,跟範圍第 1 項互相矛盾。照範圍第 1 項實作就漏印。
   - 引句:「照 `_ns_summary_logical` 的續行對照判;作廢照 `_ns_superseded` 判接回續行後的整條。」
   - file: `scripts/lumos:4936-4948` `_note_summary_entries` 有單行補丁。
severity: major
   - blocking: 是,照字面實作會做出漏印作廢行的壞行為。

2. 沒說過濾用哪份資料,照現行輸出路徑做會讓過濾失效
   - 現況:`cmd_context` 印的是 `n.fields["summary"]`。`parse_frontmatter` 對 block scalar 每行都做 `strip()`,空行也丟掉(`scripts/lumos:564-570`)。這份資料裡已經沒有縮排,續行判斷(縮排更深)做不出來。
   - 壞在哪:把這個欄位值丟給 `_ns_summary_logical`,實測它會因沒有 `---` 開頭欄位而整篇被當 body,回 `{}`,什麼都不藏。要用 `fm_lines` 重組(像 `_note_summary_entries` 那樣)。
   - 還缺:spec 沒講怎麼把 `fm_lines` 的行號對回「已去空行、已去縮排」的印出行。
   - 引句:「沒藏的行照原樣逐行印,不重組。」
   - file: `scripts/lumos:35058-35064` 現行印法,`scripts/lumos:60695-60697` `_ns_summary_logical` 靠 `_notelines_regions(text)`。
severity: minor
   - blocking: 否,實作者跑 S1 測試就會發現,但規格該寫明資料來源與行號對應。

3. 合約段的過濾沒說怎麼對回條目
   - 現況:`extract_contracts` 回傳的是 `(inv, debt)` 兩份清單,只有正規式擷取的文字。它逐個實體行掃,不接續行,也不帶行號。實測:標記在續行時,回傳只有 `'規則甲'`,看不到 `[status:superseded]`。
   - 缺口:S2 要求「標記寫在續行也算」。實作必須自己另掃邏輯條目,再把結果對回兩份獨立清單(INVARIANT 與 DEBT)。對應方式(依序、依文字)spec 沒寫。
   - 引句:「標記寫在續行也算」
   - file: `scripts/lumos:6491-6505` `extract_contracts`。
severity: minor
   - blocking: 否,S2 已有測試綁,方向清楚,只是做法留白。

4. 「藏了幾條」在 `--brief` 下的數法沒定
   - 輸入:`--brief` 只印前兩個實體行,但作廢條目有 3 條落在第 3 行之後。
   - 壞在哪:「數的是摘要條目」沒說 `--brief` 下算全部還是只算被擋掉、本來會印的。照字面算全部,會印「藏了 3 條」,但這 3 條 brief 本來就不印。另外 S3 沒寫 brief 要不要印這一行。
   - 引句:「數的是摘要條目;合約本來就是摘要條目,不重複數。」
severity: minor
   - blocking: 否,只影響提示句的數字精度,不會藏掉有效規則或漏印作廢行。

已讀,無 finding 的節:為什麼、不做(只含 `extract_contracts` 不改、`show`/`contracts` 不改,與現況相符)、回退、依據來源、預期值表 S1 到 S4(照條款算都是那個值)。

實務隱患逐類:
- 併發與寫入:無。唯讀,不寫檔。
- 效能:無。每篇多掃一次 `fm_lines`,不讀檔。鄰居提示每個鄰居多一次重組,量級同現行。
- 資源釋放:無。
- 回退:無。單一提交可還原。
- 呼叫端相容:不是 spec 之外的隱患。我在 `scripts/` 與 `hooks` 搜 `cmd_context` 與 `lumos context` 呼叫端,找到的都是 `argparse` 入口、模板與測試,沒有解析輸出的程式。spec 把這件事丟給實作時再查,結論暫時是沒有。

最嚴重等級:major,blocking 共 1 條。
