severity: major

整體判斷:這輪新折入的機制大多接得上主線,我開檔核對過的函式、旗標、測試名都存在,`_lint_spawn`、`_lint_wt_begin` 和 `_choice_sg_run` 的行為也和計劃寫的一致。仍有 5 條照字面實作會做錯的地方,另有 3 條文件與測試落點的小缺口。

## 發現

### 1. 錯誤行判讀在整點小時是單位數時會失效,假工具夾具只用 `12:07PM` 抓不到
severity: major
blocking: 是
引句:「是剝完之後以 `ERR` 或 `FTL` 開頭的行」

- 位置:範圍 1〈怎麼判讀〉、預期值表 S4 與 S68。
- 實跑 gitleaks 8.30.1,輸出是 `1:49PM INF 3 commits scanned.`。它用 Go 的 Kitchen 時間格式,小時不補零。
- 計劃只說「時:分加 AM 或 PM」,所有夾具都是兩位數的 `12:07PM`。
- 實作者若寫 `\d\d:\d\d` 或固定切片,1 點到 9 點(每天 18 個小時)剝不掉時間。`ERR` 行比不到,筆數行照樣讀得到,於是「有錯誤行」這一項默默失效,重新開出第二輪才補上的那個洞。
- S4 與 S68 需要補一例單位數小時,例如 `9:05AM ERR …`。

### 2. `.pfx`、`.p12` 這類路徑規則的命中沒有行號,判定規則和放行指紋都接不住
severity: major
blocking: 是
引句:「那一筆照樣算命中,但不給指紋、不能逐筆放行」

- 位置:範圍 1〈怎麼判讀〉的報告驗證,以及〈指紋〉。
- 實跑:新增 `test.pfx` 時 gitleaks 的 `pkcs12-file` 規則回 `StartLine: 0, EndLine: 0`。`.jks`、`.keystore`、`id_rsa`、`.pem` 我試了都沒命中。
- 照字面實作有兩種結果,都錯:
  - 報告驗證若用「有值」判斷,0 被當成缺欄位,整份報告判「沒掃」。
  - 若只判欄位存在,指紋要讀第 0 行,落入「讀不到那幾行,不給指紋」。
- 兩種結果都不能用 `lint-waive` 放行,只剩環境變數略過整道閘。
- .NET 專案把測試用 `.pfx` 憑證提交進版本庫很常見,這是最典型的誤報,卻是唯一不能逐筆放行的一類。
- 計劃的〈照實講的限制〉只寫「只照路徑報一筆」,沒講它不能放行。
- 需要補規則:`StartLine=0` 的指紋改用規則名、路徑和 blob 內容雜湊,並補一條條款。

### 3. 手動模式的範圍語意自相矛盾
severity: major
blocking: 是
引句:「或手動沒給)→ 沒有東西可排除,掃被推的那一筆走得到的整段歷史」

- 位置:範圍 1〈叫法〉說手動模式是「掃終點走得到、起點走不到的提交」,和〈要掃哪些提交〉第二條衝突。
- 後者把「手動沒給遠端名」歸到「沒有東西可排除,掃整段歷史」。手動模式沒有 `--push-remote`,兩段無法同時成立。
- S79 只釘了「起點解不出算用法錯」,沒有條款釘手動模式實際掃哪些提交。實作者只能猜。

### 4. 設定的「三版取最嚴」會讓開閘前切出去的舊分支每次推送都印假的「放寬」訊息,並弄髒追蹤中的治理帳
severity: major
blocking: 是
引句:「記一筆(種類沿用既有的 `relax-deferred`)」

- 位置:範圍 1〈設定〉與〈治理帳〉表。
- 規則是「任何一版比被推那一版嚴就印『設定比遠端上的鬆』並記 `relax-deferred`」。
- 計劃自己的例子:主線開了 block,半年前切出去的分支沒有這個鍵。這個分支每次推送(含乾淨的)都會印「被推那一版是 off,遠端主線是 block」,並寫一筆 `relax-deferred`。
- 沒有人放寬任何設定,訊息是錯的。
- `relax-deferred` 不在 `_GOV_LOCAL_PAIRS`(主線 `scripts/lumos:1638`),寫進版本控制的那本帳。這正是計劃為了「沒裝工具的機器弄髒追蹤中的檔」才把 `skipped` 與 `passed` 改進本機帳的理由,現在被另一個事件重新開出來。
- 這個事件該只在「這次推送的範圍真的把設定改鬆」時才印、才記。主線比較嚴的情形不該算放寬事件。

### 5. 放行分桶漏了第三個呼叫端,AI 放行的 `secret:` 會永遠掛在推送前小結上
severity: major
blocking: 是
引句:「不動代碼審檢查的推送前小結」

- 位置:範圍 3「放行檔分類」。
- 計劃只要求「健檢、放行統計」改叫新函式。
- 實際上 `_lint_waivers_ai_pending` 也呼叫 `_lint_waivers_split`(`scripts/lumos:47046`)。
  - `_codeloop_lint_new_step` 在 `scripts/lumos:91138` 呼叫它,推送前小結在 `scripts/lumos:92340` 讀它的結果。
  - 結果是「新增告警閘有 N 筆 AI 放行還沒人看過;看過標記:`lumos lint-waive --ack --all`」。
- `secret:` 條目留在這個桶裡,小結就把它們算進去。
- 計劃又規定 `--ack --all` 跳過 `secret:`。照小結提示打這個指令不會讓那一行消失。
- 這是會一直出現又清不掉的假提醒。
- 需要明寫 `_lint_waivers_ai_pending` 也排除 `secret:`,並補條款。

### 6. 既有測試牽連清單漏了兩支會在實作時紅的測試
severity: minor
blocking: 否
引句:「進本機帳的兩種要登記進 `_GOV_LOCAL_PAIRS`」

- 位置:範圍 1〈治理帳〉與 S82。
- S82 綁的 `t_gov_split_routine_goes_local` 只驗 doctor 之後版控檔沒動。真正管 `_GOV_LOCAL_PAIRS` 的是 `t_gov_split_pairs_drift`(`scripts/test_lumos.py:9900`)。
  - 它的 ③ 要求每個「閘名加種類」在程式裡有字面寫入點,也就是同一行 `_gate_event*(… "secret-scan", "skipped" …)`。
  - 事件若經一支帶變數 kind 的輔助函式寫入,這條會翻紅。
- `t_prepush_next_step_is_the_call_the_gate_ran` 比對重查指令與閘實際收到的呼叫。它的忽略清單 `_PPC_NEXT_DROP` 只有 `--repo`、`--from-json`、`--touched-from`(`scripts/test_lumos.py:88904`),沒有 `--push-state`。新閘一旦被列進該測試,就要同時補這個清單。
- 計劃兩處都沒寫,實作時會被紅燈逼出來。

### 7. 2027-03-31 的回頭條件算法會低估繞過次數
severity: minor
blocking: 否
引句:「前者比後者多出來的就是沒經過這道閘就推上去的次數」

- 位置:摘要下面第二條 REVISIT。
- 治理帳每個 ref 的每次掛鉤執行都記一筆,含被擋下沒推成的、推 tag 的。反射日誌 `refs/remotes/<遠端>/<分支>` 只記分支真的更新。
- 被擋下的嘗試與 tag 推送會墊高帳上筆數,抵銷 `--no-verify` 的繞過。差額可能算出 0,而這條規則寫「0 就結掉」,會誤結。
- 需要改成只數與反射日誌同口徑的事件。

### 8. C# 技能主檔那條同步項目對不到實際文字,S47 對它是空測
severity: minor
blocking: 否
引句:「`skills/csharp-idioms/SKILL.md` 講資安掃描的那一段同樣語氣的句子」

- 位置:範圍 4。
- 主線的 `SKILL.md` 裡沒有「工具鏈不跑秘密掃描」這句,這句只在 `checks-catalog.md:262`。
- 過期的是下面這些:
  - `skills/csharp-idioms/SKILL.md:217` 的「專案自己跑」。
  - `skills/csharp-idioms/SKILL.md:220` 的硬規則。
  - `skills/csharp-idioms/SKILL.md:438` 的「機器只顧一部分(有裝工具時)」。
- S47 檢查「技能主檔搜不到那句」,不改也綠。需要明指上面三處,並讓條款檢查它們有指到 `lumos secret-scan`。

## 對照與其餘各節

- 派工詞的核對重點,已讀、無 finding:
  - 掛鉤的位置:Room 守衛之後、回頭重讀之前,分支與 tag 同一條路。
  - `pp_record_block` 與 `pp_stop_if_signaled` 的對映。
  - 「中斷就停」清單的格式,測試以「清單筆數等於呼叫行數」驗。
  - `_lint_spawn` 的第二個參數確實是工作目錄,新增選用參數不會破壞現有行為。
  - 兩個設定用環境變數:我另試 `GITLEAKS_ENABLE_RULE`、`GITLEAKS_BASELINE_PATH`、`GITLEAKS_MAX_TARGET_MEGABYTES`、`GITLEAKS_EXIT_CODE`,都不影響命中,只清 `GITLEAKS_CONFIG` 與 `GITLEAKS_CONFIG_TOML` 足夠。
  - `gitleaks version` 輸出是乾淨的 `8.30.1\n`,能被 `_semver_parse` 讀。
- A 計劃被改的 RETIRE-IF 一行和 B 一致,「待開」兩處留到落地才改,不矛盾。
- 兩份切出去的草稿帶齊了第二輪的題目。
- 與資安證據閘不會對同一件事給出兩個結論:兩道各判各的,B 的結果不登記成證據。

## 風險類

- **併發**:無。狀態檔只在同一次推送內依序讀寫,暫存資料夾各自獨立。
- **效能**:有。我實測 4.9 MB 的隨機文字單筆提交,gitleaks 掃了 54 秒,記憶體峰值 105 MB。
  - 預設 60 秒預算大約在 5 MB 級文字檔就會用盡,接入的專案常有這種檔(swagger.json、遷移快照)。
  - 計劃已列為限制並附回頭條件,不另列 finding。
  - 抽出的等待迴圈帶 1 GB 的 ast-grep 記憶體上限,對這個量級夠用。
- **資源釋放**:大致沒問題。`_lint_wt_end` 只把 SIGTERM 設回預設,新增的 SIGHUP 處理器不會被還原,只影響同一程序內連續跑多個測試,不列。
- **回滾**:無新洞。
- **守衛面**:
  - 沒開閘的專案不印、不擋,每個 ref 多約 1.1 秒。
  - 開了閘但沒裝工具,或圖形介面推送的 PATH 沒有 `/opt/homebrew/bin`,會印「沒檢查」並放行。
  - 已登記資安護欄的專案兩道各判各的。

最嚴重等級是 major,blocking 共 5 條(1 到 5)。
