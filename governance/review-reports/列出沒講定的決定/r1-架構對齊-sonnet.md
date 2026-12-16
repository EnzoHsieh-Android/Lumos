severity: major

## 1. 分層與依賴方向

規格閘的負責範圍已經包含選擇點判讀的出材料、收件、題目整理與併題。計劃把出材料、收件和清單存檔放在細節出處檢查。

**不對齊 1(⚠ 判不準)**
severity: major
blocking: 是
引句:「排序沿用選擇點那一套:規格沒寫的在前 → 碰到金流、對外送出、不可逆 → 涵蓋的處數多 → 檔多。」
- 目前有兩套各自獨立的排序:
  - 測試寫死的值用 `_so_items` 自己的 `_key`,即 (種類, -測試數, 位置, 題號),見 `scripts/lumos:20070`。
  - 存活題用 `_choice_ask_groups` 的鍵,見 `scripts/lumos:100270`。
- 計劃要「合起來排」,還要把「處數」改成決定和寫死的值各算一處。
- 計劃沒寫改哪個函式,也沒寫由誰呼叫誰。
  - 如果在 `_so_report`(`scripts/lumos:20173`,在檔案約 2 萬行處)另寫第三套比較函式,就是第二種做法。
  - 如果讓它呼叫約 10 萬行處的選擇點排序,是新的呼叫方向。目前 spec-origin 這一帶只共用 `_CHOICE_ASK_TOP`、`_CHOICE_OPEN` 兩個常數(`scripts/lumos:20182`、`20271`)。反方向只有 `scripts/lumos:100344` 一處,呼叫 `_so_confirmed_clauses`。
- `_choice_ask_groups` 的每一組都假設 `rows` 非空(`a["rows"][0][0]`)。「沒有存活的決定也列」要放進這個函式,得改它的資料形狀。計劃沒講是改這支,還是另開一份清單。

**不對齊 2**
severity: minor
blocking: 否
引句:「對帳照舊只算存活。人回答過「照這樣」的決定併到存活時」
- `_choice_human_lines` 的對帳靠各類 `rows` 的存活數相加(`scripts/lumos:100461`)。
- 只有決定、沒有存活的題,沒有 rows 可算。計劃沒說對帳那一行怎麼處理這種題。
- 結構方向沒錯,但接法沒寫清楚。

## 2. 命名、錯誤處理、離開碼、輸出

**不對齊 3**
severity: minor
blocking: 否
引句:「`lumos spec-origin <計劃> --record <結果.json> --list <編號>`」
- 選擇點判讀是 `lumos choice-layer --template`,收件是 `<結果.json> --list <編號>`,份材料用 `--part <n> --list`(`scripts/lumos:98118`、`98375`)。計劃的 `--decisions` 與 `--record` 是另一套旗標名。
- 計劃已說明為什麼掛在 spec-origin 下(一個入口),這點成立。
- 離開碼對齊:0 全收、1 部分、2 全退。這個說法在 `_choice_layer_reject`(`scripts/lumos:98378`)有對應。
- 材料印第 1 份、其餘走 `--part`,stderr 印份數與取法,也對齊。

**不對齊 4**
severity: minor
blocking: 否
引句:「超過 14 天的由下一次出材料時清掉,照選擇點判讀那支的寫法」
- `_choice_layer_prune` 寫死了 `choice-layer` 子資料夾(`scripts/lumos:97423`)。「照那支的寫法」很容易變成複製一份。
- `scripts/lumos:69488` 的註解寫過,這個專案曾因為「各寫一套」被架構席點名。
- 工作目錄與符號連結防護應該重用 `_note_audit_safe_dir`,清檔函式應該參數化。計劃沒寫。

**不對齊 5**
severity: minor
blocking: 否
引句:「收進來的清單存成進版控的檔」
- 計劃沒說寫檔用哪個既有函式。
- 鄰居的寫法有兩種:
  - 判讀檔用 `_note_audit_write_verdict`。它含符號連結檢查、暫存加原子換名,並檢查讀端上限(`scripts/lumos:69488`)。
  - 寫回計劃用 `_situation_rule_write`,並明言「不另寫一套原子寫入」(`scripts/lumos:92564`)。
- 若自寫 `open().write()` 就偏離了。這點是計劃缺漏,不是已偏離。

## 3. 第二種做法

**不對齊 6**
severity: major
blocking: 是
引句:「收進來的清單存成進版控的檔 `governance/spec-decisions/<計劃名>.before.json` 與 `.after.json`,重新出一次材料再收,就整份換掉」
- 專案裡記錄 AI 判讀結果的做法,是一筆一份、檔名是內容雜湊(`governance/choice-layers/<雜湊>.json`),再加治理帳事件,收件時整批驗過才寫(`scripts/lumos:97107`、`98375`)。
- 計劃改成「以計劃名為檔名、會被整份覆蓋的單檔」,不寫治理帳事件。這是第二種存檔方式。
- 計劃講了合併分份交件與換新材料會整份換掉,這是不沿用內容雜湊檔的部分理由。但它沒說為什麼不在鄰居的做法上加一層「清單編號合併」,也沒說為什麼不寫治理帳。
- 「簿記檔」這一點是計劃明講的刻意偏離:「這個資料夾不列進簿記檔」,理由是列進去會讓審查後再改也免重審。
  - 所有同類的紀錄資料夾都列在 `_BOOKKEEPING_DIRS`(`scripts/lumos:48882` 起),例如 `governance/choice-layers/`、`reread-verdicts/`、`note-verdicts/`。
  - 計劃的理由說得通,但這會讓這個資料夾成為專案裡唯一不列進去的 governance 紀錄資料夾。
  - 後果是提交這個檔會被當成「改了程式」,影響代碼審留痕與 pitfalls 的判斷。計劃沒寫這個後果。
- 關於主要風險,計劃有講理由,但沒有比較沿用鄰居做法的代價。

**不對齊 7**
severity: minor
blocking: 否
引句:「材料寫進既有工作目錄底下自己的資料夾 `spec-decisions`(不進版控」
- 這點對齊 `_choice_layer_work`(`scripts/lumos:97415`):工作目錄放材料、不進版控,份清單用編號。
- 這條沒有問題,列出來是因為存檔分兩處(工作目錄和 governance),而選擇點只有工作目錄加內容雜湊檔。這兩處的分工計劃有寫(不進版控的是材料,進版控的是收進來的清單)。

## 4. 落點

**不對齊 8**
severity: minor
blocking: 否
引句:「落點:材料、收件與合併在 [[Systems/細節出處檢查]];選擇點那份清單的排序與印法在 [[Systems/規格閘]]。」
- 細節出處檢查的 responsibility 目前是「挑最多五題問人並把回答寫回計劃」,沒有出材料給乾淨 AI、收件核對這一類。
  - 這一類現在寫在規格閘的 responsibility:「存活判讀(choice-layer 的判讀材料、判讀記錄與驗證…要人處理的整理與合併題目」。
  - 照鄰居慣例,出材料與收件的家是規格閘。把它放進細節出處檢查,責任會分兩處。
- 規格閘已經很胖,這個理由不足以把出材料收件也塞進去。比較合理的做法是:
  - 出材料、收件、決定清單留在細節出處檢查,並把它的 responsibility 改寫成包含這幾項。
  - 規格閘只寫併題與排序的改動。
- 計劃兩篇都列為落點,方向可行,但要同步改細節出處檢查的 responsibility,否則這篇的負責範圍會和內容對不上。

不對齊共 8 條,其中最重的 2 條
