severity: minor

整份讀完。我造了 YAML 與 JSON 小檔對 oasdiff 1.43.0 跑,也對照 `scripts/lumos` 與 `scripts/hooks/pre-push` 查證了 spec 引用的函式、常數與簽名。「認 OpenAPI 3」的字面判法在我造的樣本上沒有找到誤認成乾淨的洞。下面 4 條都是 spec 精度問題,沒有會讓實作者做出壞系統的。

我跑過的輸入,都落在 spec 預期的結果列:
- 完整文件對只有 `openapi:` 一行的文件,回 level 3(整條路徑被刪)。
- 多文件 YAML 與檔尾 `...`,工具只讀第一份就回 `[]`、離開碼 0。spec 先認文件再叫工具,所以不會判乾淨。
- 帶 BOM 的 YAML、檔頭有空行或註解的 YAML、CRLF、`---` 開頭的 YAML,都照常比。
- `.YAML` 大寫副檔名、YAML 內容放在 `.json` 檔名,都照常比。
- `openapi: 3` 與 `openapi: 3.0` 回 102。spec 的 `3.` 前綴判法會讓 `3.0` 進工具,結果是沒比到,方向安全。
- `openapi: 3.2.0` 照常比,版本號不會誤擋。
- JSON 的 `openapi` 是數字,或有重複鍵,或最外層是陣列,都回 102。
- 路徑項、絕對路徑、`file://`、`../` 的外部參照,在帶 `--allow-external-refs=false` 時都回 123。
- 同端點同規則的兩個欄位,或兩個 securityScheme,`text` 都不同,spec 的指紋分得開。
- 只刪請求欄位(`request-property-removed`)是 level 2、離開碼 0,與 E7 一致。
- `oasdiff --version` 的輸出符合 spec 的讀法。`_semver_parse("1.43")` 得 `(1,43)`,確實小於最低版本 `(1,43,0)`,spec 說兩段版本號判太舊,正確。

## Q1 問版本沒指定工作目錄,照抄秘密掃描會永遠判沒檢查

severity: minor
blocking: 否 實作者照 spec 抄 `_ss_spawn_wait` 的預設工作目錄,第一次跑任何一支假工具測試就會紅,只是 spec 沒講。

範圍 4〈找工具〉說問版本用 `_ss_spawn_wait`,但沒說工作目錄。範圍 1 的暫存資料夾佈局沒有 `src/`。

引句:「用 `_ss_spawn_wait` 開程序、`_ss_read_text` 讀前 4096 位元組」
引句:「底下 `base/`、`rev/`、空的 `cwd/`、0 位元組的 `empty.yaml`」

file: `scripts/lumos:60746` `_ss_spawn_wait` 的工作目錄預設是 `os.path.join(tmp, "src")`,而秘密掃描的暫存資料夾會建 `src/`。
file: `scripts/lumos:48337` `_lint_spawn` 遇到 ENOENT 回 None,`_ss_spawn_wait` 轉成 `"nospawn"`。
我實測 Popen 對不存在的 cwd 丟 FileNotFoundError(errno 2)。

後果:問版本拿到 `"nospawn"` 而不是 None,讀不出版本,丟 `_SsUnchecked`,閘永遠沒檢查。

spec 應該寫明問版本也要帶 `cwd=暫存/cwd`。

## Q2 「別版的清單」的取版判準跟「自己的清單」不一致

severity: minor
blocking: 否 兩種讀法在多數情形結果相同,只在各版 gate 不同時分歧,實作者要自己猜。

引句:「遠端舊值那一版與主線候選那幾版(取 `gate` 的那幾版)列的、不在自己的清單裡的路徑」
引句:「(只收讀得懂、而且那一版 `gate` 不是 `off` 的)」

「取 `gate` 的那幾版」有兩種讀法:
- 提供最嚴 `gate` 值的那幾版。
- 所有 `gate` 不是 `off` 的版本。

分歧例子:主線 M 是 `warn` 並列了 X,被推版是 `block` 並列了 Y。
- 讀法一:X 不進清單。
- 讀法二:X 進清單,在 `block` 模式下擋。

S11 與 S10 都沒有測這個組合。spec 要選一種寫死。

## Q3 `specs` 驗證漏了重複、NUL 與換行等控制字元,聯集也可能超過 50

severity: minor
blocking: 否 都在單人威脅模型之外或只影響訊息,方向是多擋、不會少擋。

引句:「`specs`:`gate` 是 `block` 或 `warn` 時必有,1 到 50 個字串;每個是 repo 相對路徑」
引句:「沒比到的文件全列(最多 50 支,設定上限)」

- **重複**:同一支列兩次,驗證放行。自己的清單是聯集所以去重,但 spec 沒說 `documents` 與 `compared` 怎麼數。
- **控制字元**:含 NUL 的字串通過驗證,`_lens_git` 會把 ValueError 吞成 None。
  - file: `scripts/lumos:78642` `_lens_git` 的 `except (OSError, ValueError, ...)` 回 None。
  - 後果:整批 `_ls_tree_items` 回 None,依 spec 「每一支都沒比到」,同一份設定裡其他正常的文件也被連坐,訊息卻只講 git 失敗,不指向壞掉的那一條設定。
  - 範圍 2 的驗證應加「不含 NUL、換行等控制字元」,讓它落在 S9 的讀不懂。
- **上限**:自己的清單最多 50 加 50,別版的清單再往上加。「最多 50 支,設定上限」對聯集不成立,印出上限的說法要改。

## Q4 別版清單的文件在分支上被刪,無聲放行

severity: minor
blocking: 否 spec 在限制⑦已經照實講了,只是處理得比必要的粗。

引句:「只有主線候選或遠端舊值那一版列的文件(別版的清單),在這條分支被刪或新加都不比、不印」

範圍 2 為了擋掉 Z1(遠端舊值那一版的清單過期),把「刪除」也排除在別版清單的比對之外。

Z1 只來自「遠端舊值那一版」。主線候選那一版若仍列著 A、基準那一版有 A、被推版沒有 A,這是真的刪除。分支切自開閘之前時,它跟自己清單裡的刪除(要擋、可放行)等價,卻是靜默通過。

可行的改法:只對「來源是主線候選」的路徑保留四格裡的被刪判定。S11 的 C2 情形也該補一列被刪的預期值。

## 各節

範圍 1、2、3、4、5、6、7、8、9、連帶守衛清單、重用、結果種類、沒裝沒比到表、限制、自建的機制、不做、實務隱患、舊否決比對、依據來源:已讀,無其他 finding。

我另外核對了以下幾項,都對得上:
- `_ls_tree_items`、`_nodehome_cat_sizes`、`_nodehome_cat_blobs_capped` 的簽名與 spec 的傳法一致。
- `_ss_state_load`、`_ss_state_save`、`_ss_late`、`_ss_git_each` 的行為一致。
- `_push_range_start` 的 a、b、c、d 四種回傳,以及 `_rg_fork_point` 傳全零舊值,一致。
- `_lint_waivers_split` 現為四份,spec 列的讀寫點與實況相符。
- `_slot_retire_err` 收 `度量 contract-diff.skipped-env >= 10 近8週` 的前提是 `_KNOWN_GATES` 已含 `contract-diff`,範圍連帶第 2 項已列。
- `INDEX.md` 現為 4498 字元。

淺層、局部複製、刪除分支、強制覆蓋、tag 推送等推送情境,我逐一對照 `_push_range_start` 的程式,走到的結果列與 spec 一致。

最高等級:minor;blocking 共 0 條
