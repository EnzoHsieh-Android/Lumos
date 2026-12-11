severity: major

## 1. 分層與依賴方向

### C1 回顧檔的「席報告還在不在」檢查沒列進入口清單,壓縮後會誤報檔案不存在
severity: major
blocking: 是
引句:「`_retro_has_dossier`(原檔或壓縮檔在都算有卷證)」

- 鄰居的做法:跑滿回顧檢查 `_cap_retro_check` 在驗每條發現的 evidence 時,用 `_under_root(root, nx).is_file()` 判席報告「現在在不在」(`scripts/lumos:25610`),不在就報「是帳上的報告,但檔案現在不存在」。`_retro_has_dossier` 是另一支獨立的存在判斷(`scripts/lumos:25183`)。
- spec 的缺口:〈現況〉與範圍 2 的入口清單只收了 `_retro_has_dossier` 這個存在判斷,沒收 `scripts/lumos:25610` 這一處。S5 卻要求「回顧卷證判斷應跟壓縮前的判定完全一樣」。
- 具體例:一份 `report_path` 已壓成 `<p>.xz`、原檔已刪的跑滿回顧,evidence 列了那份報告。照 spec 字面實作後,`_retro_has_dossier` 改過、`_cap_retro_check` 沒改,回顧檢查就會對壓過的報告報「檔案現在不存在」,跟壓縮前不同。
- 結構問題:spec 沒有把「原檔或 .xz 在不在」收成一支共用判斷,而是只在 `_retro_has_dossier` 內寫「原檔或壓縮檔是檔」。照這個寫法,第二個存在判斷處會各自再拼一份。
- 鄰居慣例:這個 repo 有「一律收進共用的那一支」的做法。`_under_root` 的說明文字記錄了各處原本各拼一份、後來被審查收攏(`scripts/lumos:17752`)。
- 對 spec 的要求:共用讀法旁邊要有一支共用的存在/定位函式,範圍 2 的入口清單要把所有存在判斷處列全。

### C2 其餘讀卷證入口的分層與依賴方向
severity: minor
blocking: 否
引句:「讀卷證的每個入口改走共用讀法:`_prov_read`、資安席一步兩處讀快照文字」

- 其餘入口都從 `_prov_read` 或 `_prov_check` 往下走,包括 `_nogo_snapshot_rows`(`scripts/lumos:17794` 一帶)、處置閘留痕重驗(`scripts/lumos:41886` 一帶)、資安席(`scripts/lumos:41403`、`41448`)。
- 這些入口把「新讀法收在 `_prov_read` 底下的共用函式、各入口改呼叫它」,方向跟鄰居一致。
- 小缺口:共用讀法回傳「實際讀的是哪支檔」,跟 `_prov_read` 現有的 `(狀態, 路徑, 位元組)` 三元組怎麼合併,spec 沒寫。這是文件精度問題,不是結構問題。

## 2. 命名與錯誤處理

### C3 指令名、狀態值、離開碼、提醒印法
severity: minor
blocking: 否
引句:「壓縮指令 `lumos loop evidence-xz <檔> [<檔>…]`」

- 子指令:放在 `lumos loop` 底下(`scripts/lumos:93658`),跟 `replay`、`status` 同層。同層已有結構化壓縮的 `loop compress`(`scripts/lumos:22234`),名字用「evidence-xz」可分辨,沒有衝突。
- 其他 `loop` 子指令都帶 `--repo`(預設向上找 .git,例如 `replay` 在 `scripts/lumos:93778` 一帶)。spec 只說「執行所在 repo」,沒寫是否提供 `--repo`。
- 狀態值:沿用既有 `ok`、`missing`、`unreadable`、`mismatch`,沒有新增。
- 離開碼:拒絕一律 rc2,跟 `cmd_loop_compress` 的「擋下:…」加 `return 2` 一致(`scripts/lumos:22234`)。
- 提醒印法:記帳提醒走 stderr、前綴「提醒:」,跟 `cmd_canary` 的 `scope_lines` 提醒一致(`scripts/lumos:21030` 一帶)。
- 小缺口:提醒與擋下訊息會帶檔名等外來文字,spec 沒寫要過 `_out_clean`(`scripts/lumos:22924`)。鄰居慣例是所有「擋下」輸出都過它。

## 3. 第二種做法

### C4 壓縮指令的原子寫入與路徑限制,寫法有可能長出第二套
severity: minor
blocking: 否
⚠ 判不準,交編排者
引句:「原子寫入沿用 scripts/lumos 既有的位元組原子寫入函式。」

- 原子寫入:既有的 `_write_bytes_atomic` 是「寫暫存、`os.replace` 換上位」一氣呵成,中間沒有驗證的插入點(`scripts/lumos:35041`)。範圍 4 的順序卻是「寫暫存 → 解壓暫存 → 比對 sha256 → 才 `os.replace`」,另一句還說暫存檔名「帶行程編號與亂數、獨佔建」,這已是 `_write_bytes_atomic` 的內部細節。
  - 照字面,實作者有兩個選擇:自己手寫一套暫存、驗證、換上位;或先在記憶體壓縮並解壓比對,通過再呼叫 `_write_bytes_atomic`。
  - 前者就是專案原本沒有的第二套原子寫入,後者才跟鄰居一致。
  - S11 要求「換上位失敗時不留暫存檔」,兩種寫法都能滿足,所以 spec 沒有鎖死。
  - 對 spec 的要求:明寫「先在記憶體驗過再呼叫 `_write_bytes_atomic`」。
- 路徑限制:spec 寫「要在執行所在 repo 的 `governance/review-reports/` 底下、不經符號連結、是一般檔」,沒指名現成函式。專案已有:
  - `_path_resolves_in_root`:判解析後是否在根底下(`scripts/lumos:61934`)。
  - `_write_refusal_reason`:拒絕符號連結、非一般檔、多重硬連結(`scripts/lumos:34974`)。
  - 對 spec 的要求:指名沿用這兩支,避免實作者另寫第三套。

## 已讀、無發現的部分

- 讀入口的「原檔先、不存在才退壓縮檔」順序,沒有改變 `_prov_read` 的三種狀態與既有訊息。已讀,無發現。
- 凍結端的 `_replay_git_blob` 多一層壓縮檔詢問(`scripts/lumos:1312`),結構跟鄰居一致。已讀,無發現。
- 解壓上限、大小上限的命名:沿用 `_VAULT_SAFE_FILE_MAX` 這類「常數全大寫、前綴帶用途」的習慣即可(`scripts/lumos:650`);spec 沒給新常數名,沒有不一致可判。
- 技能文件的排除寫法與 `_BOOKKEEPING_DIRS`(`scripts/lumos:45301`)分類一致。已讀,無發現。

severity 最高為 major,共 4 條發現,blocking 1 條(C1)。
