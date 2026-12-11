severity: major

## 總覽

- 圖譜固定席:尾端沒有附到合約或事故節點,只附到兩篇計劃連結的落點(`Systems/loop-convergence-recording`、`Systems/pitfalls-code-loop`),它們都不帶合約,所以沒有可逐條判的固定席。
- 風險類:資料完整性守衛、解壓炸彈與資源、不可逆刪檔、相容(新舊工具與每週回放)、對外送出(無)。

### C1 讀側入口漏了處置閘第一步的 G3 雜湊鏈:程式碼審的 `--spec` 就是凍結 patch

severity: major
blocking: 是

引句:「讀卷證並驗指紋的入口:`_prov_read`(`_prov_check`、`_report_reader`、`_nogo_snapshot_rows` 都經過它)」

- 誰、從哪、送什麼:照平常操作壓完快照、刪原檔,接著照技能文件敲 `lumos loop status <編號> --disposal --spec <rN-snapshot.patch> --repo <根>`。
- 技能文件第 80 行與記帳範本都把 `--spec` 指到「那一輪凍結 patch」,也就是被壓掉的那份檔。
- 處置閘第一步 G3 在 `scripts/lumos:41814` 呼叫 `_hash_chain_check`。直接問閘時 `spec_sha_override` 與 `g3_sha_override` 都是 None,於是走 `scripts/lumos:22168` 的 `_sha256_file(spec_path)`。這一行直接 `read_bytes`,不經 `_prov_read`。
- 原檔不在時它丟 OSError,`scripts/lumos:41815` 印「--spec 指的文件讀不到」並回 rc2。
- 這份計劃的 S5 預期「兩次 `[disposal]` 各行與離開碼逐字相同」,照字面實作辦不到,因為閘在讀卷證之前就先擋下。
- 如果改傳 `.xz` 路徑,`_sha256_file` 雜湊的是壓縮位元組,對不上帳上的 `result_sha256`,G3 會判「spec 於審計後被改動」。
- 同一類讀取還出現在:
  - `scripts/lumos:1412`:凍結端的 `_sha256_file(spec)`。
  - `scripts/lumos:21760`、`scripts/lumos:23768`、`scripts/lumos:22201`:其他 `_hash_chain_check` 呼叫端。
  - `scripts/lumos:26476` 到 `scripts/lumos:26500`:`loop next` 的 `reviewed_spec.exists`,原檔刪掉後會顯示「這個檔案現在不在了」。
- 〈現況〉、範圍 2 和 S5 都沒列這條「`--spec` 即快照」的路徑。
- 修法二選一:
  - 把 `_hash_chain_check` 讀 spec 的那一步也納入共用讀法,並在 S5 的預期值表補一列「`--spec` 指原檔路徑、只剩 `.xz`」。
  - 或明文規定壓縮後要改傳 `--spec` 的哪個值,並讓 G3 用解壓後的雜湊。

### C2 壓縮指令的「驗過才換上位」與沿用既有原子寫入函式互相矛盾

severity: minor
blocking: 否

引句:「壓縮寫進同資料夾的暫存檔(檔名帶行程編號與亂數、獨佔建),解壓暫存檔、比對 sha256,一致才用 `os.replace` 換成 `<p>.xz`,最後刪原檔。」
引句:「原子寫入沿用 scripts/lumos 既有的位元組原子寫入函式。」

- `_write_bytes_atomic`(`scripts/lumos:35041`)自己取暫存檔名,寫完立刻 `os.replace`,中間沒有「解壓暫存檔驗指紋」的掛鉤。
- 照字面實作只有兩條路:
  - 驗記憶體裡的壓縮位元組:這驗不到落地後的檔。
  - 換上位之後再驗:驗證失敗時 `<p>.xz` 已經在位,而 S11 要求「不留壓縮檔」,得另寫刪除。
- 兩條路都不傷原檔,因為刪原檔排在驗證之後;但 spec 要明寫選哪條,並說明 S11 注入「指紋算錯」時壞 `.xz` 怎麼清掉。
- 被 SIGKILL 殺掉時,`.tmp-wlf` 殘檔會留在卷證資料夾,容易被一般的 `git add` 帶進提交。spec 沒有說明。

### C3 前掃(一)成立:提醒門檻「大於等於 50 MiB」差一位元組

severity: minor
blocking: 否

引句:「`canary record` 的 --report / --snapshot / --intake 檔大於等於 50 MiB 時照記帳,另印一段提醒」

- 計劃自己引的平台文件寫「超過 50 MiB 警告」,所以剛好 50 MiB 的檔推送時不會被警告。
- 照 S12 實作會對 50 MiB 整的檔提早提醒,但這不傷守衛,只是與依據欄的措辭不一致。
- 把判斷改成大於 50 MiB,並同步改 S12 與預期值表的兩個邊界輸入(50 MiB 不印、50 MiB 加 1 印)。

### C4 前掃(二)成立:記憶體預估、512 MiB 上限和 S3 的 600 MiB 對不齊,多次重讀也少算

severity: minor
blocking: 否

引句:「處置閘一次會讀同一份快照好幾次(留痕重驗、資安席、引句),每次各解壓一次;以最大那份估計多花 1 到 2 秒,不做快取。」

- 原檔跟 `.xz` 都走整份讀進記憶體再 `read_text`,碼與 `scripts/lumos:41405` 的 `read_text` 一樣。
- 若累積位元組用 list 再 join,接近 512 MiB 的合法檔會有 2 倍峰值,約 1 GiB。接著解碼成文字再乘 1 到 4 倍:
  - 純 ASCII 但混一個 emoji 的檔,Python 字串會升成 UCS4,是位元組數的 4 倍。
  - 約 124 MB 的檔因此可到約 500 MB。
- S3 只測了「炸彈在上限處中止」,所以 600 MiB 預期成立;「約 2 到 3 倍」只對一般中文快照成立。
- 讀取次數也多於「好幾次」:
  - `scripts/lumos:41448` 對每個 good 帳列各讀一次快照。
  - 同一份快照還有留痕重驗、引句核對,以及每個席一列。
  - 5 席的帳就是十幾次解壓,約 4 到 8 秒,不是 1 到 2 秒。
- 這不影響正確性。建議用 bytearray 累積,並把「讀次數 × 席數」寫進估算。

### C5 壓縮格式與符號連結判法留白

severity: minor
blocking: 否

引句:「路徑先解成絕對路徑,要在執行所在 repo 的 `governance/review-reports/` 底下、不經符號連結、是一般檔」

- 「先解成絕對路徑」若用 `resolve()`,會先跟著符號連結走,之後才檢查「不經符號連結」就檢查不到。spec 要寫明是逐段 `lstat` 或比對解析前後路徑;S10 的符號連結案例要同時涵蓋「資料夾本身是連結」和「檔是連結」。
- 解壓器沒有指定 `FORMAT_XZ`。`lzma` 預設的自動偵測會收下舊式 `.lzma`,它沒有 CRC。指紋仍會擋住內容竄改,所以只是格式上的疏漏。

### 其餘各節

- 〈範圍〉第 1 到 3 項(讀側以原檔優先、`.xz` 後援):已讀,無發現。原檔優先使並存時不會被壓縮檔蓋過。`_prov_read` 的指紋仍對帳上值,繞不過去。`.xz` 是符號連結時內容也要通過同一個指紋,沒有洩漏面。
- 讀入口清單:除了 C1,其餘大致對得上。
  - 逐條放行那一步經 `_report_reader` 進 `_prov_read`,spec 有列。
  - `--intake` 經 `scripts/lumos:41924` 的 `_prov_check`,有涵蓋。
  - `_nogo_snapshot_rows` 傳入的是 `.resolve()` 後的路徑,後援在 `_prov_read` 內做就會跟著走,沒問題。
- 凍結與回放(範圍 3):已讀,無發現。
  - 壓了還沒提交就凍結會被 S7 擋下,屬大聲失敗。
  - `scripts/lumos:1484` 的 golden 本體檢查走原路徑,不受影響。
- 〈技能文件〉排除整個 `governance/review-reports/`:已讀,無發現。秘密掃描在 `scripts/lumos:71591` 本來就排除這個資料夾,所以 spec 說的「`.xz` 掃不到」不是新缺口。
- 〈回退〉、〈不可逆〉:已讀,無發現。刪原檔排在解回比對之後,兩份並存時原檔優先,中斷後重跑冪等。
- 對外送出與金流:無,只讀寫本機檔與 git。

總結:最高等級 major,blocking 1 條(C1),minor 4 條。
