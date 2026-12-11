severity: major

三問都答在下面;發現一條 major(A1),其餘是 minor。

## 第 1 問 分層與依賴方向

已讀。結構對得上鄰居:
- 讀法收在 `_prov_read`(`scripts/lumos:41308`),資安席一步改用它已讀到的位元組(`scripts/lumos:41384`)。
- 路徑片段從 `_spec_freeze_out_path`(`scripts/lumos:79329`)抽出小輔助,沒有各寫一份。
- `_replay_git_blob`(`scripts/lumos:1312`)加旗標,沒有新開一支。
- 層次沒有跨層直呼。

唯一缺口是回放端怎麼取用共用讀法,見 A6。

## 第 2 問 命名、狀態值與離開碼

- 狀態值沒有新增(ok、missing、unreadable、mismatch)。
- `_prov_read` 回傳形狀不變。
- 訊息過 `_out_clean`(`scripts/lumos:22924`)。
- 離開碼 0、1、2 的語意跟 `cmd_loop_replay` 的 docstring 一致(0 無異狀、1 紅、2 用法或形狀錯)。
- 這一問的 minor 發現是 A3 與 A4。

## 第 3 問 第二種做法

- 原子寫入、路徑限制、指紋雜湊都沿用既有,沒有另寫第二套。
- 有兩處在既有做法旁另起一條:判定檔讀法(A1)和整本帳的讀法(A2)。

### A1 判定檔讀法另寫一份,跟既有那份的合法定義不同
severity: major
blocking: 是

引句:「不直接呼叫 `_codeloop_pass_read_verdict`,因為它的擋下訊息是給 code-loop pass 印的、不檢查 rows。」

- 既有的 `_codeloop_pass_read_verdict`(`scripts/lumos:79818`)已經做完 fail-closed 讀 `governance/replay/<編號>/verdict.json`。
- 它的步驟是 `_repo_path_unsafe`、`lexists`、`_retro_read_bytes`、`json.loads`、驗形狀。
- 計劃明文選擇不重用,另寫一套同樣的步驟,但「判定檔合法」的定義改成要求 `rows`。
- 計劃對 `_spec_freeze_out_path` 就選擇抽小輔助;這裡只為了訊息文字就複製整段,是同一份計劃裡兩套標準。
- 兩套定義會分岔,例子:
  - 一份 verdict.json 有合法的 `round` 與 `rows`,但缺 `all_row_shas`。
  - `code-loop pass` 判 bad-verdict 擋下(它檢查 `all_row_shas`,見 `scripts/lumos:79818` 附近)。
  - `evidence-xz` 卻判得出判定輪、放行壓縮。
- 凍結端寫出的檔固定有兩者(`scripts/lumos:1445`、`scripts/lumos:1446`),所以正常情形不分岔。手改過或舊版的檔才會分岔,而 fail-closed 就是為這種檔設的。
- 依專案慣例,該抽一支只管「讀並驗形狀、回判定或原因」的純讀取輔助,讓 `code-loop pass` 與壓縮指令各自包自己的訊息。

### A2 整本帳的讀法沒指到現成的共用讀法,指到的是不能重用的內部函式
severity: minor
blocking: 否

引句:「讀帳照凍結端 `cmd_loop_replay` 的讀法,每一列先過 `_loop_review_row(列, 編號)`」

- 凍結端的讀法是 `cmd_loop_replay` 裡的巢狀 `_load_rows`,只管單一編號,外面叫不到。
- 壓縮指令要找「所有引用這條路徑的迴圈」,必須讀整本帳並按迴圈分組。照字面實作只能再手寫第四份讀帳迴圈。
- 現成的共用讀法在 `_canary_ledger_scan`(`scripts/lumos:23993`):
  - 它回 `by_loop`,已濾掉規格閘留痕與結局帳。
  - 它同時回 `bad_by_loop`,抓「輪次不是字串」。
  - 這正是計劃另外要求的「輪次欄不是字串的列在分輪前拒絕」。
- ⚠ 一個小差異請編排者定:
  - `_canary_ledger_scan` 把「有 `round` 鍵但值是 null」判成壞列。
  - 計劃沒說缺 `round` 鍵與 `round: null` 算不算「不是字串」。
  - `_disposal_round_groups`(`scripts/lumos:41362`)把 null 當無輪次合法處理。
- 建議計劃點名要用 `_canary_ledger_scan`,並寫明 null 與缺鍵怎麼算。

### A3 子指令形狀跟同一組鄰居不一樣,登記清單漏一處
severity: minor
blocking: 否

引句:「壓縮指令 `lumos loop evidence-xz <檔> [<檔>…] [--repo <根>]`」

- `loop` 底下的 replay、rewrite、escape 第一個位置參數都是 `loop_id`(`scripts/lumos:93778`)。
- 新指令不收編號,改從帳反查引用它的迴圈,形狀不同。
- `--repo` 與 replay 一致,沒問題。
- 登記除了 add_parser 與分派(`scripts/lumos:95173` 一帶)之外,還有一張一行說明表(`scripts/lumos:93103` 一帶,replay 與 report-normalize 都在裡面)。計劃的「指令登記約 15」沒提這一處。
- 另有一點只是名稱:`loop compress` 已經存在,指的是審查上下文規則式壓縮,跟 `evidence-xz` 語意不同,容易搞混。

### A4 提醒門檻與上限沒有具名常數,提醒印法跟鄰居的位置與格式不同
severity: minor
blocking: 否

引句:「門檻是大於 50 MiB(`> 50 * 1024 * 1024`)」

- 鄰居同類的提醒用具名常數 `_CANARY_SCOPE_SOFT_CAP_LINES`(`scripts/lumos:23812`)。
- 大小上限也有 `_VAULT_SAFE_FILE_MAX` 這一類具名常數。
- 計劃對 512 MiB 只說「上限常數」、不給名字。
- 50 MiB 更直接寫成行內算式。
- 提醒格式與位置:
  - 鄰居(`scripts/lumos:21030` 一帶)寫在寫帳之前、stderr、多行「提醒:… / 不擋你記錄… / 接下來…」。
  - 計劃寫在成功訊息之後。
  - 位置不同不影響行為,但有一個不同點:鄰居超標時會在帳上加欄位 `scope_oversize`,計劃不動帳格式,這點刻意不同、本身合理。

### A5 同一個指令混用兩套卷證資料夾路徑檢查
severity: minor
blocking: 否

引句:「用 `spec-freeze --out` 同一支 `_spec_freeze_out_path` 判位置」

- ⚠ 卷證檔本身走 `_spec_freeze_out_path`,內部用 `_repo_walk_lstat`。
  - 這一支只查最後一段之前的各層,最後一段(檔本身)交給後面的 `_write_refusal_reason`。
- 判定檔走 `_repo_path_unsafe`(連檔本身一起逐層查,`scripts/lumos:61911`)。
- 同領域的鄰居 `_retro_path_unsafe`(`scripts/lumos:25347` 附近)明寫了「卷證資料夾逐層判走共用的 `_repo_path_unsafe`,不另寫」。
- 兩支都是既有共用,不算第二套實作,所以我只列 minor。
- 同一個指令裡卷證檔與判定檔用兩種檢查,請在計劃寫一句為什麼。

### A6 回放端怎麼走共用讀法沒定清楚,「判定輪不壓」的保護只蓋現行判定檔
severity: minor
blocking: 否

引句:「回放的完整性檢查從 golden 帳列取出哪些路徑是快照,只對它們走 `_prov_read` 的同一條讀法」

- ⚠ 兩個疑點:
  1. `_prov_read(r, key, prov_path)` 吃帳列,而 golden 的 `files` 只有路徑與 sha、沒有列。
     - 回放現在逐檔走 `_sha256_file`(`scripts/lumos:1536` 一帶)。
     - 實作者得用「路徑加 meta 的 sha」偽造一列才呼叫得動,或另抽一支只管讀的函式。
     - 計劃沒說選哪個,後者才符合收在共用那一支的方向。
  2. 〈現況〉那條「判定輪的快照已由壓縮指令拒絕」只擋「現行 `verdict.json`」。
     - 計劃自己規定的流程「先重凍再壓第 5 輪」會把舊判定檔歸檔成 `verdict-<時間>.json`(`scripts/lumos:1292`)。
     - 歸檔檔的判定輪就是被壓掉的第 5 輪。
     - 對歸檔檔手動 `--golden` 回放時,重算會直接讀已壓的判定輪快照,例如資安席一步的 `jchg`,報出假的邏輯漂移。
     - 歸檔檔只能手動回放,所以我判 minor。計劃寫一句「歸檔判定檔不保證可回放」或讓壓縮指令也認歸檔檔即可。

最高等級 major,blocking 共 1 條(A1)。
