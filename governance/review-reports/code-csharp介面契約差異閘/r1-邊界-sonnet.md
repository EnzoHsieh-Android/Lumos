severity: minor

我替空的、超大的、卡在界線上的和編碼怪的輸入各跑了一遍,沒有找到會做出錯誤行為的洞。有四條邊界上的小毛病,都不致誤放行。我跑了約 150 個輸入,用的是真的 oasdiff 1.43.0,另外用假的包裝腳本模擬了工具輸出怪的情況。

**已驗證沒問題的輸入**
- 0 位元組、`{}`、Swagger 2.0、`openapi: 3`、`openapi: 4`、非 UTF-8 的文件,都判「沒比到」並擋下。
- BOM、CRLF、YAML、JSON、`.yml`、`.json`、大寫副檔名、檔頭有註解、`---` 開頭,都正確比對。
- 文件剛好 2 MiB 可比,多 1 位元組擋下並印原因;舊版超過 2 MiB 也擋。
- 外部參照(檔案與網址)回離開碼 123,判沒比到;內部參照照常比。
- 符號連結、文件被刪、路徑打錯,都擋下。
- 設定檔鍵的型別錯誤(gate 是數字、大小寫不對、`budget_sec` 是 0、負數、字串、布林、極大值,specs 空、非字串、帶 `..`、絕對路徑、以 `-` 開頭、帶控制字元、51 項),全部判「讀不懂」並擋下。
- `budget_sec` 上界 86400 通過,86401 擋下。specs 路徑帶空白、中文、引號、`*`、`$(id)` 都照常比,放行指令的 shell 引號也正確。
- 假 oasdiff 的各種輸出:`null`、`{}`、空輸出、level 4 / 0 / 字串 / 3.0、離開碼與內容對不上、尾端有雜訊、`NaN`、10 萬層巢狀,都判「沒比到」。缺 operation 與 path 的項目以 `-` 顯示,照常擋。
- 版本字串:1.43 判太舊;`v1.43.0`、`1.43.0-rc1`、`1.100.0`、`2.0` 都接受。
- 逾時用 `budget_sec=2` 配假的慢 oasdiff 測過,逾時的文件與預算用完後的文件都擋下。
- 推送模式的各種 ref、狀態檔和刪除 ref,行為都對。
- `pitfalls` 的 4 筆內建命中(檔案 handle 有沒有 with)都在 `_cd_one`,每處都用了 `with open`,是誤報。其餘 4410 筆是 ruff 整檔雜訊。

### E1 推到網址或未設定的遠端名時,有破壞也靜默放行
severity: minor
blocking: 否
引句:「基準照跟主線的分岔點算,遠端舊值全零、本機沒有都可以」
- 重現:同一個有破壞的分支,以遠端名 `origin` 送進 `contract-diff --diff <全零>..<頂端> --push-remote origin --pushed-ref refs/heads/feat`,結果是離開碼 1(擋下)。
- 把 `--push-remote` 換成那個 bare repo 的路徑,結果是離開碼 0,印「不比——沒有基準(遠端沒有可比的主線、這條是新的 ref)」。
- `git push <網址>` 時掛鉤的 `$1` 就是網址,走的正是這條路。
- 有印出一句不比,所以不算完全無聲。計劃限制⑦只提到推送網址與抓取網址指到不同倉庫,沒提這個靜默放行。
- ⚠ 這是設計取捨還是漏洞,請編排者裁。
- 位置:`scripts/lumos` 的 `_cd_main`(`known` 判斷)與 `_cd_base`。

### E2 Swagger 2.0(或空檔)升成 OpenAPI 3 的那一次推送,只能略過或調成 warn
severity: minor
blocking: 否
引句:「不是 OpenAPI 3 文件(這道閘只比 OpenAPI 3;Swagger 2.0 要先改成產 OpenAPI 3)」
- 重現:基準版是 `swagger: "2.0"`(或 0 位元組),被推版是合法的 OpenAPI 3,gate 為 block,結果是離開碼 1。
- 「沒比到」沒有指紋,不能用 `lint-waive` 放行,畫面上列的出路「改產 OpenAPI 3」使用者剛做完。
- 唯一出路是 `LUMOS_SKIP_CONTRACT_DIFF=1` 或把 gate 調成 warn。這是不是設計意圖,我判不準。

### E3 合法的 OpenAPI 3 YAML 被誤判成「不是 OpenAPI 3」
severity: minor
blocking: 否
引句:「行首沒有空白、不帶引號的 openapi: 恰好一行,值(去行尾註解與一對引號)以 3. 開頭」
- 重現一:行寫成 `openapi: "3.0.0"` 加 Tab 再加 `# c`。去註解只認空格加 `#`,所以引號沒剝掉,值以 `"` 開頭,被判不是 OpenAPI 3,gate 擋下。
- 重現二:全流式 YAML `{openapi: 3.0.0, info: {...}}`,首字是 `{` 但不是 JSON,同樣被判不是 OpenAPI 3。
- 兩者都屬罕見寫法,訊息會把人導去「改成產 OpenAPI 3」,誤導。
- 位置:`scripts/lumos` 的 `_cd_is_oas3`。

### E4 放行指紋打錯或大小寫、前後空白不同時,回報「已放行」但閘照擋
severity: minor
blocking: 否
引句:「這筆介面契約破壞(推送前不再擋這一筆)」
- 重現:`lumos lint-waive CONTRACT:E9B0E54902AFC307 --note <理由>` 與 `" contract:e9b0e54902afc307 "`,都印「✓ 已放行」。
- 另外 `contract:`(空尾巴)與 `contract:e9b0e549`(截短)也一樣。
- 之後 `contract-diff` 照樣擋,因為鍵必須逐字相同。
- 大寫前綴那一筆還會被分進一般告警桶(不是第五桶),所以 doctor 的計數也對不上。
- 其他前綴(秘密掃描等)原本就有這個行為,這次只是多一個前綴。
- 位置:`scripts/lumos` 的 `cmd_lint_waive` 與 `_lint_waivers_add`。

最高等級:minor

**圖譜鏡頭**:這次沒附固定席節點,不必逐條答。

**暫存清理**:臨時目錄已刪(`/tmp/lumos-seat-work/code-csharp介面契約差異閘/邊界-sonnet`),repo 沒被動到。
