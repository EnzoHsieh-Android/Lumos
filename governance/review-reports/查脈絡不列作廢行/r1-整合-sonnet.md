severity: major

我讀完整份 spec,也對照了 `scripts/lumos` 與測試。這份 spec 只能算部分可照做:要用的判斷函式查得到,但輸出端缺一座橋,還有一句宣稱跟現況相反。我在臨時 vault 實跑了現行輸出,假設不憑空推。

**LUMOS-LENS**:派工沒附固定席節點,這部分無法逐條判。下面「對 `lumos-cli-read` 節點的影響」一節是我自己讀 `Systems/lumos-cli-read.md` 得到的對照,不是固定席結論。

1. 範圍第 1 項要求用續行判定整條作廢,但 `cmd_context` 印的摘要字串已經丟掉判定所需的資訊,spec 沒交代怎麼接。
severity: major
   blocking: 是。不接橋照字面做,S1 的續行會被漏掉或誤印,實作者得自己發明對應法。
   引句:「照 `_ns_summary_logical` 的續行對照判;作廢照 `_ns_superseded` 判接回續行後的整條。沒藏的行照原樣逐行印,不重組。」
   - 我用兩種寫法的 vault 實跑:摘要含一個空行、一條帶縮排續行的作廢條目。
   - `cmd_context` 印的是 `n.fields["summary"]`。該字串已刪掉空行,也剝掉每行縮排。
   - 實測 `n.fields['summary']` 為 `'WHY:甲…\nWHY:乙 [status:superseded]…\n乙續\nKEY:★INVARIANT★ 舊規則\n[status:superseded]\nRULE:丙'`。
   - `_ns_summary_logical` 靠「縮排更深」判續行,對這個字串重跑,`乙續` 會變成無法歸屬的獨立行。
   - `_note_summary_entries` 回傳的鍵是 frontmatter 行號。實測是 7、9、11、13,而印出的行是從 0 起算、且已刪空行的序號。
   - spec 沒寫兩套編號怎麼對應,也沒寫要改走 `n.fm_lines` 重算。
   - file: `scripts/lumos:35066-35071` 以 `summ.split("\n")` 逐行印。
   - file: `scripts/lumos:4936-4948` 回傳 frontmatter 行號。
   - file: `scripts/lumos:60695-60712` 靠縮排判續行。

2. 合約段的「標記寫在續行也算」缺實作路徑。`extract_contracts` 只回第一個實體行的字。
severity: major
   blocking: 是。S2 的續行情境靠現有函式判不出來,實作者要另找資料來源。
   引句:「當一條 `★INVARIANT★` 或 `★DEBT★` 合約標了作廢(標記寫在續行也算),「動了會壞」段應不列它」
   - 實測 `KEY:★INVARIANT★ 舊規則` 加續行 `[status:superseded]` 時,`extract_contracts` 回傳的只有「舊規則」。
   - 續行上的標記看不到。照 `_ns_superseded(x)` 對 `x` 判(徽章那條路就是這樣做的),判出來是「有效」。
   - spec 同時又說「不改 `extract_contracts` 本身」,所以合約段必須另做「從合約文字回找摘要條目」的對應。spec 沒寫如何對應,重複同文合約行時也沒說用位置還是用文字比對。
   - file: `scripts/lumos:6491-6503`。
   - file: `scripts/lumos:80554` 徽章對 `x` 判作廢,不含續行。

3. spec 宣稱「預告中的合約沒有作廢狀態」,與程式不符,照做會讓同一條出現在兩處、互相矛盾。
severity: major
   blocking: 是。照字面做,摘要段與預告段會對同一行給出相反訊號。
   引句:「不改預告中的合約那一段:它列的是還沒生效的合約,沒有作廢這個狀態。」
   - 預告行是摘要裡的 `KEY:★INVARIANT-PLANNED★ …` 前綴條目,`_ns_superseded` 對任何前綴行都成立。
   - 一條預告行帶 `[status:superseded]`,會被新的摘要過濾藏掉,並算進「藏了 N 條」。
   - 預告段用 `extract_planned`,不過濾作廢,同一行仍會印出,且附「到期會擋推送」的語氣。
   - spec 沒寫這種行該怎麼辦,也沒說這是已知取捨。
   - file: `scripts/lumos:6475-6488` 的 `extract_planned` 沒有作廢判斷。
   - file: `scripts/lumos:35040-35051` 預告段照印。

4. 「藏了幾條」的計數與空輸出邊界沒定義,兩個實作者會做出不同輸出。
severity: minor
   blocking: 否。不同做法都能過 S1 到 S4,只有輸出細節不一致,不會做出壞系統。
   引句:「摘要段之後在標準輸出印一行藏了幾條與 `--include-superseded`。數的是摘要條目;合約本來就是摘要條目,不重複數。」
   - `--brief` 只取前兩行,第 5 行才有作廢條目。計數是印 0(不印)還是印 1,spec 沒說。
   - 只有 `--brief` 時,被藏的合約出現在「動了會壞」段頭部、不在摘要視窗內。這條要不要算進計數,同樣沒說。
   - 整篇摘要全是作廢條目時,spec 只處理了鄰居提示,沒處理本篇:會印出空的 `summary:` 標頭,後面接計數行。

5. 「已濾掉作廢合約行」的對照物,判法跟新機制不同,會出現單邊不一致。
severity: minor
   blocking: 否。新機制本身沒壞,只是跟舊濾網並存時結論會分歧,spec 已把其他讀取入口劃為另案。
   引句:「派工鏡頭、規格閘與改檔推播的合約徽章在 2026-10-30 已經濾掉作廢合約行,查脈絡是還沒濾的讀取入口。」
   - 那三處都只看第一個實體行的 `[status:superseded]`,不接續行。
   - 新機制按「接回續行的整條」判。標記只寫在續行的合約,在 `lumos context` 隱藏,在派工鏡頭、徽章、規格閘仍當有效。
   - spec 沒說這個不對稱是已知的,也沒登記待辦。
   - file: `scripts/lumos:82795-82808` 的 `_contract_key_matches`,逐行只看 `s.partition(":")[2]`。
   - file: `scripts/lumos:80554` 同樣只判第一個實體行。

**逐節狀態**
- 為什麼:15 條、12 篇、0 條合約,我用 `_note_summary_entries` 與 `_ns_superseded` 掃全圖譜,數字吻合。論文 4.9 節標題「A stale standard is worse than no standard」存在。「10 次全照錯」我只確認了章節相關,沒逐字核對。
- 依據來源表五列都查過。`search` 的隱藏數印在 stderr(`scripts/lumos:6365`)與 `_ns_summary_logical` 的存在,表內宣稱成立。
- 實務隱患的「相容」:spec 把「搜呼叫端」留給實作。我先搜了,結果如下,不需要為相容加旗標。
  - 測試:`scripts/test_lumos.py` 的 `context` 呼叫(行 1861、7810、9770、12636、14384、37446、38426)附近沒有作廢條目夾具。
  - 程式碼:`scripts/lumos` 內沒有任何地方用子程序解析 `lumos context` 的輸出。
  - `--recommend --json` 的測試取輸出最後一行解析(`scripts/test_lumos.py:38429`)。新計數行在摘要段後、推薦段前,不影響。
  - 審計流程那一條,我在 repo 內找不到派乾淨代理跑 `lumos context` 的程式碼或提示文字。這一條無法證實,spec 也沒提。
- 手冊「補一句」:spec 沒指名檔案。目前有兩份指令參考(`docs/指令參考.md:23`、`docs/command-reference.md:23`)、技能的 `skills/lumos-project-notes/commands/01-進場查脈絡.md:9`、`scripts/templates/graph-discipline.md:16`。四處都只寫 `[--brief]`,沒有 `--include-superseded`。`--brief` 一句「合約放最上面」也會變得不精確。這屬措辭精度,不計 finding。
- 對 `lumos-cli-read` 節點的影響:`Systems/lumos-cli-read.md:72` 寫「真遺忘只做 search 這一刀」,`:185` 寫 `--brief` 給「summary 首兩行」。兩句在實作後都變成說謊,spec 的 lands_in 有列該節點,但範圍沒有列「改寫這兩句」這個工作。這是脈絡漂移,不是 spec 自身矛盾。
- 範圍 3、不做、驗收條款、預期值表、回退:已讀,無獨立 finding。S1 到 S4 都有綁測試名,表內數字與條款一致。
- 實務隱患各類:
  - 併發:無。純讀輸出,沒有共享寫入。
  - 效能:無新增讀檔,每篇多掃一次摘要行。
  - 資源釋放:無。
  - 回滾:無,單一提交可還原。
  - 守衛面(藏錯漏看有效規則):已列在 spec 內,對應風險由上面 finding 1、2 的對應法決定。
- 審計修正紀錄:「還沒審」,不是 finding。

最嚴重等級:major,blocking 共 3 條(第 1、2、3 條)。
