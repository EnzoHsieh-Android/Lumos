severity: major

固定席節點:尾端沒有附到合約與事故節點,只列了兩篇計劃連結(Systems/loop-convergence-recording、Systems/pitfalls-code-loop)。無法逐條判是否破壞合約,以下發現都來自程式碼對照。

### E1 讀側入口漏掉跑滿回顧檢查,壓縮後回顧檔會被判不合格
severity: major
blocking: 是

引句:「`_retro_has_dossier`(原檔或壓縮檔在都算有卷證)」

- 〈現況〉和〈範圍 2〉只列了 `_retro_has_dossier`,漏掉 `_cap_retro_check`。
- `_cap_retro_check` 在 `scripts/lumos:25610` 對回顧檔 evidence 引用的帳上報告做 `_under_root(root, nx).is_file()`。檔不在就報「是帳上的報告,但檔案現在不存在」。
- 這支檢查有兩個呼叫端(`scripts/lumos:25699`、`scripts/lumos:26109`),後者是處置閘第八步的合格回顧判定。
- 重現:某個跑滿的迴圈,其 `cap-retro.json` 的 evidence 引了 `governance/review-reports/<編號>/r2-xxx.md`。用 `lumos loop evidence-xz` 壓掉這份報告後,`.xz` 在、原檔不在,`_cap_retro_check` 判不合格。預期應維持合格。
- 〈範圍 4〉允許壓 report,S5 的「回顧卷證判斷」只涵蓋 `_retro_has_dossier`,測不到這條。
- 照 spec 字面實作,壓縮指令會讓已通過的回顧失效。要補進讀入口清單、S5 和預期值表。

### E2 壓縮指令沒有套用讀側的 512 MiB 上限,超過上限的檔會被壓掉後永遠讀不到
severity: major
blocking: 是

引句:「解回來算 sha256 等於原檔才換上位成 `<p>.xz`,再刪原檔」

- 〈範圍 4〉的驗證只比 sha256,沒說解回來要走〈範圍 1〉的共用讀法(有 512 MiB 上限)。
- 輸入:帳上記過、指紋對得上的 600 MiB 原檔。
- 照字面做:壓縮成功,用不限量的 `lzma` 解回來 sha256 相同,換上位,刪原檔。
- 之後:讀側解壓超過 512 MiB,判「讀不到」。處置閘永遠紅,只能靠〈回退〉那行 `python3 -c` 手動解回。
- 這是不可逆的刪原檔步驟,而且正好踩在上限加一的邊界。
- 解法:壓縮前先檢查原檔大小不超過上限,解回驗證也走同一支有上限的共用讀法。
- 另外,〈範圍 1〉寫「超過 512 MiB 就停」,剛好 512 MiB 與 512 MiB 加 1 都沒有對應測試條款。我用縮小版實測:剛好等於上限能讀完,`eof` 在 `max_length` 剛好用盡時就是真;上限加 1 會被判超限。實作者容易寫成 `>=`。

### E3 壓縮指令要重用 `_write_bytes_atomic`,但它做不到「先寫暫存、驗過才換上位」
severity: minor
blocking: 否

引句:「原子寫入沿用 scripts/lumos 既有的位元組原子寫入函式。」

- `_write_bytes_atomic`(`scripts/lumos:35041`)在函式內一氣呵成:建暫存檔、寫、`os.replace`。呼叫端沒有機會插入「解壓暫存檔、比 sha256」。
- 只能先在記憶體裡解壓驗證再呼叫它。這樣驗的是記憶體裡的位元組,不是實際落盤的檔,與〈範圍 4〉寫的流程不同。
- S11「換上位丟 OSError」的注入點也要重新定義。
- 暫存檔名是 `*.tmp-wlf`,不在 `.gitignore`。我查過 `.gitignore`,只忽略 `.err`、`.raw` 等。被 SIGKILL 時殘檔會留在 `governance/review-reports/` 底下,被 `git add governance` 一併提交。
- 「任何例外(含中斷)都刪」只涵蓋 Python 例外。

### E4 理由「其他讀卷證的程式照檔名找」不完整,intake 檔壓縮後會讓觀測噪音出現
severity: minor
blocking: 否

引句:「只收帳上記過的檔,是因為其他讀卷證的程式是」

- 帳上 `--intake` 記過的檔也被 `_intake_dir_status`(`scripts/lumos:20097`)用 `glob("*intake*.md")` 找。
- 壓成 `x-intake.md.xz` 後 glob 不到,狀態變 `missing`。
- 設計審迴圈的處置閘會多印「intake(觀測)… 無帶 preflight-4 宣告行」。`scripts/lumos:2738` 的前掃漂移觀測也會少算一個「ok」。
- 兩處都是 advisory、不改離開碼。但這與〈範圍 4〉自己的篩選理由矛盾,而且 S5「`[disposal]` 各行逐字相同」只用代碼審迴圈,抓不到。
- 解法二選一:壓縮指令排除 intake,或讓 `_intake_dir_status` 認 `.xz`。

### E5 S9 的「重跑」與〈範圍 4〉的「是一般檔」衝突
severity: minor
blocking: 否

引句:「重跑同一指令應成功而且不改壓縮檔」

- 第一次成功後原檔已刪。〈範圍 4〉要求輸入路徑「是一般檔」且被帳記過、指紋等於帳上。
- 重跑時原檔不存在,字面實作會 rc2 拒絕,與 S9 的 rc0 矛盾。
- 〈做法〉的「`<p>.xz` 已存在時…只刪原檔」只在原檔被還原(例如 git checkout)時成立。
- 要決定:原檔不在、`.xz` 在、解壓指紋對得上時,回 rc0 並印「已壓過」,還是拒絕。
- 順帶:輸入路徑本身以 `.xz` 結尾時(有人先壓再記帳,帳上路徑就是 `.xz`),指令會產出 `.xz.xz`。讀側碰巧能讀回,但同一資料夾若另有原名檔的帳列,後援會找不到。建議明文拒絕。

### E6 解壓格式沒指定,舊式 `.lzma` 檔改名 `.xz` 也會被收
severity: minor
blocking: 否

引句:「解壓用串流解壓器、每次最多吐一段,累計超過 512 MiB 就停」

- 〈做法〉引用「xz 格式預設自帶 CRC64」,但讀側沒要求 `format=lzma.FORMAT_XZ`。
- 我實測:預設 `FORMAT_AUTO` 會接受舊式 `FORMAT_ALONE`(`.lzma`)。改名成 `.xz` 也解得開,指定 `FORMAT_XZ` 才報 `Input format not supported`。這種格式沒有 CRC 檢查。
- `CHECK_NONE` 的 xz 也會被收。兩者最後都由帳上 sha256 把關,所以只是精度問題,但「不是 xz 卻叫 .xz」的行為沒定義。
- 其他實測結果:
  - 0 位元組的 `.xz` 回「截斷」,符合預期。
  - 空內容壓出的合法 `.xz` 解出 0 位元組。
  - 合法串流後接 4 個 0 位元組(xz 規格允許的 stream padding)被判「多出資料」,但 `xz -dk` 會收。
  - 兩串流串接被判多出資料。
- 〈回退〉的 `lzma.open(...).read()` 行為與讀側不一致:它對尾端垃圾靜默忽略,對串接串流會全部接起來,對 4 位元組 padding 則丟 `EOFError`。讀側全部判讀不到。
- 回退時要靠 sha256 比對把關,不能靠解壓成功。〈回退〉已要求確認指紋,但沒說明這個差異。

### E7 S3 的 600 MiB 記憶體預期與 512 MiB 上限和「2 到 3 倍」不一致
severity: minor
blocking: 否

引句:「第一份尖峰記憶體低於 600 MiB」

- 我用縮小版(上限 128 MiB、輸入是全 a 的 256 MiB 炸彈)實測。解壓端 `list+join` 峰值約 305 MiB,`bytearray` 後轉 `bytes` 約 329 MiB,都約 2.4 倍上限。
- 放大到 512 MiB 上限會是約 1.2 到 1.3 GiB,遠高於 600 MiB。
- 要達到 600 MiB 以內,必須用單一 `bytearray` 且不複製、並直接把它交給呼叫端。〈範圍 1〉沒要求,〈實務隱患〉自己寫的「2 到 3 倍」也推出同樣結論。
- 另外,合法的 512 MiB 內容再 `decode` 成文字會再多 0.5 到 2 GiB(中日韓字元的 UTF-8 到 `str` 是 2 到 4 倍)。
- 兩者要擇一:調降上限,或改成 S3 的預期值寫實測可達值並規定實作法。
- 附帶:〈實務隱患〉資源的「多花 1 到 2 秒」低估了。同一份快照在一次處置閘裡,每席各驗一次(留痕重驗每個 `latest` 帳列都讀)、資安席讀 2 到 3 次、引句核對讀一次,約 9 次解壓。凍結還會跑兩趟處置閘,所以 124 MB 那份約 3 到 4 秒起跳,凍結約 7 到 8 秒。

引句:「以最大那份估計多花 1 到 2 秒,不做快取」

### E8 `_prov_read` 回傳多帶一個欄位會讓現有測試的整組比對紅
severity: minor
blocking: 否

引句:「讓印訊息的地方講得出是壓縮檔讀不到」

- 〈做法〉要求回傳值多帶「實際讀的是哪支檔」。
- `scripts/test_lumos.py:83355` 現有斷言 `_prov_read(...) == ("ok", str(f), b"abc")`,整組元組比對,多帶一欄會紅。
- `_prov_check`、`_report_reader`、`_nogo_snapshot_rows` 都是三元組解包。
- 〈範圍〉沒列這支測試要同步改,而改 `test_lumos.py` 要先簽名(記憶規則)。
- 建議改用不動 `_prov_read` 簽名的作法:另外開輔助函式回傳 `(path_used)`,或把訊息資訊放在第三欄的包裝物件裡。

### E9 `lzma` 在少數 Python 編譯版本裡不存在,沒指定延遲匯入
severity: minor
blocking: 否

引句:「工具鏈零依賴,不採 zstd、brotli 這兩種要另裝套件的格式」

- 標準庫 `lzma` 依賴編譯時的 liblzma,在缺 `xz-devel` 的 pyenv 或自編版本裡 `import lzma` 會丟 `ModuleNotFoundError`。
- 單檔 `scripts/lumos` 若在檔頭匯入,整個工具啟動就崩。
- 要寫明在讀側後援與壓縮指令的函式內才匯入,匯入失敗時回「讀不到」並提示環境缺 lzma。

### E10 「不經符號連結」沒說判哪一段
severity: minor
blocking: 否

引句:「要在執行所在 repo 的 `governance/review-reports/` 底下、不經符號連結、是一般檔」

- 在 macOS 上測試 repo 放 `/var/folders/...`,而 `/var` 本身就是符號連結。若實作成「整條絕對路徑上不能有符號連結」,S9 之類的整合測試全部被擋。
- 若先 `resolve()` 再判,符號連結資訊已經消失,S10 的「經過符號連結」測不到。
- 要明寫:只檢查 repo 根以下、`governance/review-reports/` 到目標檔之間每一段,逐段 `lstat`。
- 既有的 `spec-freeze --out` 檢查(`scripts/lumos:79331` 一帶,規則是「每一段上層已存在的都要是資料夾、不能有符號連結」)可以直接重用,依「防護工具先找既有」慣例。
- 另外,帳上路徑是 `_ledger_rel_path` 寫入時 `resolve()` 過的。帳上若是絕對路徑(`../` 之外的工作樹、另一個 worktree),而指令用相對路徑比對,會一律判「沒被帳記過」。這是誤擋方向,但沒寫。

### E11 記帳提醒門檻與平台警告線不一致
severity: minor
blocking: 否

引句:「當記帳的報告、快照或收貨紀錄大於等於 50 MiB 時」

- 前掃(一)確認:平台是超過 50 MiB 才警告,spec 用「大於等於」,S12 預期值表也要求剛好 50 MiB 印提醒。
- 邊界差一位元組,只提醒不擋,影響極小。
- 但〈做法〉寫「用代管平台自己的警告線」,字面不精確,建議改成「大於 50 MiB」,或註明「提早一個位元組也無妨」。

### 各節覆蓋
- 已讀,無發現:名詞、不做、依據來源。依據來源是網頁引用,沒有逐一驗證網址。
- 〈現況〉:E1、E4、E8 是這一節的遺漏。
- 〈回退〉:合併進 E6。
- 〈要人裁〉:已讀,無獨立發現。
- 文件內部交叉引用:`[[Systems/loop-convergence-recording]]`、`[[Systems/pitfalls-code-loop]]` 存在,另外 `[[Issues/…]]`、`[[Projects/改制回測_計劃]]` 屬圖譜節點,我沒有在快照外驗證。
- 〈實務隱患〉風險類逐類(其餘類見上):
  - 效能:E7 附帶的次數低估。
  - 資源:E7 的記憶體與 E3 的暫存檔。
  - 回退:E6。
  - 不可逆:E2。
  - 相容:舊版工具讀新卷證會判「讀不到」,spec 已在〈回退〉交代。新版讀舊卷證不變。
  - CI 與每週回放:E1 與 E4 的漏讀入口會讓每週回放在重算時紅(`_cap_retro_check`)或印噪音。

最高等級 major,blocking 2 條(E1、E2)。
