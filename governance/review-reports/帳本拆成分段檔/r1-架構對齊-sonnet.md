severity: major

範圍:只讀了快照、`scripts/lumos` 與 `scripts/test_lumos.py` 的相關片段、圖譜三篇,沒有改任何檔,也沒有跑實驗。

## 一、分層與依賴方向

**大方向對齊。** 寫入點先問「寫哪個檔」,再照原寫法寫;依據是既有的 `_docs_ledger_path` → `_ledger_write_once` 這條路(`scripts/lumos:2014`、`scripts/lumos:2060`)。讀取收成一支函式,也跟 `_gov_vc_gate_events`、`_canary_ledger_rows` 的單一核心做法一致(`scripts/lumos:29678`)。沒有看到跨層直呼。

F1
severity: minor
blocking: 否
引句:「**帳本區**:`scripts/lumos` 裡放四本帳讀寫函式的那一段,前後各有一行固定的起訖註解,測試靠它認範圍。」
- 既有的帳本函式分散在各處:`_ledger_write_once`(`scripts/lumos:2060`)、`_jsonl_append_verified`(`scripts/lumos:26007`)、`_ledger_lines`(`scripts/lumos:28292`)、`_drift_ledger_append`(`scripts/lumos:81545`)。
- 程式裡已經有「帳檔這一區」的說法(`scripts/lumos:2189`)。spec 沒說帳本區是不是這一區,也沒說上述既有函式要不要搬進去。
- 掃原始碼的守衛,既有做法是語法樹加函式名單(`scripts/test_lumos.py:120034`),沒有看到用起訖註解認範圍的先例。
- 改法:寫明帳本區就是現有帳檔區,並寫明哪些函式搬、哪些只列名放行。

## 二、命名與錯誤處理

**指令名大致對齊。** `ledger <子指令>`、`check --diff A..B`、`--repo` 跟 `drift check`、`home check` 同型(`scripts/lumos:115404`、`scripts/lumos:115503`)。處置閘擋下回 2,也跟既有一致。

F2
severity: minor
blocking: 否
引句:「帳壞用 OSError 的子類別丟出,並在標準錯誤講一次是哪個檔、怎麼辦。」
- 既有帳壞慣例是讀取端回「(資料, 原因)」,由呼叫端決定印什麼、擋不擋(`scripts/lumos:29678`、`scripts/lumos:29666`)。
- 往上丟 `OSError` 有先例(`_canary_ledger_scan`,`scripts/lumos:28392`);在底層讀取函式裡直接印,跟上述做法不同。既有呼叫端接到 `OSError` 會再印一次自己的訊息。
- spec 只說「路徑守衛」,沒點名沿用 `_drift_ledger_path_err` 與它底下的 `_repo_path_unsafe`(`scripts/lumos:81524`)。
- 改法:讀取函式只帶原因,由入口印;路徑檢查點名沿用這兩支。

F3
severity: minor
blocking: 否
引句:「`lumos ledger check --diff <A..B>`(新增)同一套判法,有發現回 1。」
- 既有 check 類指令把「git 失敗、比不了」另回 2(`scripts/lumos:115395`)。
- spec 只定了「有發現回 1」,沒定起點讀不到時回什麼,也沒定 `cat`、`pack`、`enable`、`disable` 失敗回什麼。
- 改法:補一句「比不了或帳壞回 2」。

## 三、第二種做法

F4
severity: major
blocking: 是
引句:「`lumos init` 與 `lumos update` 會順手做;沒做過的專案新版照舊寫舊帳。」
- init 與 update 對既有專案的設定走 `_init_additive_setup`,它的明文約定是「檔案不存在才寫,不會覆寫任何東西」(`scripts/lumos:44477`)。
- 同一路上改既有檔的 `_ensure_docs_gitignore` 定為「只加不改、追加不替換」。理由是替換會拆開捷徑或硬連結、蓋掉使用者剛存的編輯、被砍時留下暫存檔(`scripts/lumos:44720`)。
- 啟用要在舊帳最前面插一行,做法是寫暫存檔再換名。這等於讓 init、update 第一次去覆寫使用者已進版控的資料檔,跟上述做法相反。
- spec 沒說這步掛在哪支函式,也沒說為什麼可以打破「只加不覆寫」。
- 改法二選一:啟用只走明確的 `ledger enable`,init、update 只提示;或寫明另開一支不屬於「只加不覆寫」的步驟,並套上同樣的捷徑與硬連結拒絕。

F5
severity: minor
blocking: 否
引句:「改寫舊帳走「寫暫存檔、讀回比對、換名」;換名前再看一次大小,長大了就重來,不蓋掉別人剛寫的行。」
- 既有的位元組原子寫入是 `_write_bytes_atomic`:`O_EXCL` 暫存檔、copymode、`os.replace`、失敗清暫存(`scripts/lumos:40183`)。它的說明寫明「要位元組逐一相同的寫入直接用這支」。
- spec 沒點名沿用。啟用、停用、整併寫包這三處都需要它。
- 「讀回比對」與「換名前看大小」是它沒有的,要寫明是在它上面加參數或前置檢查,不另寫一套。

F6
severity: minor
blocking: 否
引句:「讀某個提交那一版走另一支函式,一次批次讀完,規則相同。」
- 既有批次讀是 `_nodehome_cat_blobs`(`scripts/lumos:64575`)。它回的 `None` 是「沒有這支檔」,git 跑不起來才整批回 `None`。
- 「沒有/讀不出」的三態判定在 `_residual_blob_at`(`scripts/lumos:87338`)。
- S7 要分出這兩種,spec 沒點名沿用哪支。改法:寫明批次走 `_nodehome_cat_blobs`,三態照 `_residual_blob_at` 的分辨法。

F7
severity: minor
blocking: 否
引句:「問暫存區時拿掉繼承來的 `GIT_INDEX_FILE`。」
- 共用的 git 包裝 `_lens_git` 的 `env` 只能合併覆蓋,拿不掉變數(`scripts/lumos:92590`)。
- 拿掉整組 git 變數的 `_git_foreign_env` 是給「別的 repo」用的(`scripts/lumos:88549`)。
- 既有註解明寫不另寫第三個 git 包裝。spec 要寫明是擴充 `_lens_git`。
- 「舊帳被 git 忽略」也已有共用判定 `_gov_ledger_ignored`,回 ignored、not、unknown 三態(`scripts/lumos:2188`)。spec 沒點名,也沒定 unknown 時寫舊帳還是分段。

F8 ⚠
severity: minor
blocking: 否
引句:「**啟用**:`docs/.ledger/FORMAT`(新增)存在,第一行是格式版本 `1`。」
- 專案既有的功能開關放在 `.lumos/config.json`,例如 `note_lint.gate`、`node_home.gate`(`scripts/lumos:2438`、`scripts/lumos:2729`)。
- 這裡另用標記檔當開關。它同時記格式版本、要跟資料一起合併,理由站得住,但 spec 沒寫為什麼不用設定檔。
- 改法:在計劃裡補一句理由。

檔名做法對齊:時刻加亂數、獨佔建檔,跟 `rel_cascade_create` 同型(`scripts/lumos:41688`)。續寫沿用 `_ledger_write_once(heal=True)` 的鎖內帳尾檢查,沒有另起一套上鎖。

## 四、落點

**兩篇落點合理。** 四本帳是跨功能的共用底層。`reversibility-governance-ledger` 混著可逆性標記與治理帳彙整,不適合當四本帳讀寫的家(`docs/lumos-toolchain-knowledge/Systems/reversibility-governance-ledger.md`,about_code 為 `scripts/lumos`、`scripts/hooks/post-commit`)。另開 `Systems/分段帳`、原篇改成指過去,是對的。

F9
severity: minor
blocking: 否
引句:「不搬舊帳、不封存舊帳([[Projects/治理帳封存_計劃]] 另案;它的讀取端統一由這份做掉)。」
- 封存計劃的讀取函式有「給起始日就只讀需要的封存檔」、清單檔驗雜湊、封存檔接在主帳前面這幾項(`docs/lumos-toolchain-knowledge/Projects/治理帳封存_計劃.md`〈設計〉1、3)。
- 本 spec 的讀取函式沒有起始日,順序是「舊帳全文+分段」。「由這份做掉」只成立一部分。
- 本 spec 的範圍沒列要回寫那篇。
- 改法:範圍 9 加一項,更新封存計劃,寫明哪些已由分段帳做掉、封存檔之後接在哪個位置。

不對齊共 9 條,其中 major 1 條
