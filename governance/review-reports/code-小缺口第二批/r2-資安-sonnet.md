severity: major

## F1 — `.gitattributes` 有一行寫壞,風險高計劃的 keeps 檢查就整個放行
severity: major
blocking: 是
引句:「if g.returncode == 1 and g.stderr.strip():   # 檔案內容讀不到時 git grep 照樣回 1,只在錯誤輸出留一行」
依據: 本席「非刻意、一步就能繞過的守衛」那一類。兩版實跑,修前擋得住,修後放行。
file: `scripts/lumos:16833`
file: `scripts/lumos:16903`
歸因：有證據的修復回歸

**問題**:修補把「`git grep` 回 1 而且錯誤輸出有任何字」一律當成「沒查成」。git 對 `.gitattributes` 的小錯只印提示,離開碼照樣是 1。這時不存在的測試全被歸到「沒驗」,規格閘不再擋。

**攻擊路徑**
- 誰:使用者本人,或照常操作的 AI。
- 從哪:改一次 `.gitattributes`(只在工作目錄、沒提交也算),再跑 `lumos spec-gate <風險高計劃>`。
- 送什麼:一行行尾帶註解的寫法,例如 `*.png binary  # 圖片`。gitattributes 不支援行尾註解,git 會印 `# is not a valid attribute name: .gitattributes:1`。
- 拿到什麼:「keeps 測試要在計劃建立前就存在」這道檢查被走過。依該檢查的擋下訊息,推送前的選擇點檢查還會跳過這幾條的測試。

**重現**:臨時 repo,先提交計劃,之後才加 `t_late` 並標 `[keeps]`。

| 版本 | 乾淨的 repo | 加上那一行 `.gitattributes` |
|---|---|---|
| 修前 d3a13d12 | rc1,擋 | rc1,擋 |
| 修後 5efcdc6b | rc1,擋 | **rc0**,只印「這幾條沒驗」 |

- 印出的原因是「子模組或別的 repo,或 git 讀不到舊版本的內容」,兩者都不是真的,看的人找不到原因。
- 在 git 2.54 上另外試過:`!foo text` 這類否定樣式、超長的屬性行、殘留的 `GIT_TRACE=1`,也會讓回 1 時錯誤輸出非空。這三種只驗了 git 本身,沒有逐一跑 `spec-gate`。
- 風險低那條路不受影響,因為 `_test_name_in_rev` 仍把「沒查成」當不存在。

**修法建議**:只有錯誤輸出出現 `error:` 或 `fatal:` 開頭的行才回 `None`,其他提示照「確定沒有」處理。另補一支帶壞 `.gitattributes` 的測試,它在現在的版本應該是紅的。改完要確認讀不到舊版本內容那個案例仍回「沒驗」。

**嚴重度說明**:我判 major,理由是一次編輯就讓整道檢查失效。但觸發條件偏窄,結果也不是執行任意碼或資料外洩;若嚴格只照嚴重度錨列的那幾類,可降為 minor,由編排者裁。

## 三問

**① 原問題的修復有沒有行為證據?有,症狀⑤的修前結果除外。**
把修後的測試檔放到修前的程式上跑:

| 測試 | 修前程式 | 修後程式 |
|---|---|---|
| `t_spec_gate_high_keeps`(含 unverifiable) | 4 紅 | 22 綠 |
| `t_spec_gate_keeps_manual_shallow` | 1 紅 | 2 綠 |
| `t_canary_scope_lines` | 10 紅 | 48 綠 |
| `t_kotlin_rulepack_check_unchanged_by_alert_pack` | 180 秒逾時,無法判定 | 時限放寬到 580 秒後 26 綠 |

症狀①到④都有先紅後綠。症狀⑤只證到修後是綠的,修前是否紅未判定。

**② 修補處的正常、錯誤與相鄰路徑是否仍成立?除 F1 外,我查到的部分成立。**
- 一個取捨:repo 有任何子模組、平台根又是整個 repo 時,本 repo 新加的 keeps 測試也只會印「沒驗」而不擋。計劃〈範圍 2〉已明寫,所以不列為發現。
- 材料欄只要提到整份快照檔名就放行,這是計劃 S2 明寫的行為。

**③ 新發現的案例在修前、修後各是什麼結果?** 只有 F1:修前 rc1 擋下,修後 rc0 放行。

## 本席三類逐一
- **①提示注入**:已看,無。新增訊息只帶條款編號、測試名和派工單裡的材料路徑,來源和修前相同。
- **②讀寫與執行越界**:已看,無。
  - `git grep` 用 `-e name`,沒有選項注入,也沒有 shell 插值。
  - 材料路徑多了 repo 根這個查找點,讀到的內容只用來數行數。
- **③非刻意繞過守衛**:見 F1。
- **併發類檢核題**:範圍外,標誤報。
- **新增殘留**:沒有要逐條回答的。附加清單沒算出來,我自己查了:`governance/residual-index.json` 在修補範圍內沒有改動;`docs/.governance-log.jsonl` 多一行,但完整快照的新增行裡沒有 `residual-ask` 列。

沒有設任何 `LUMOS_SKIP_` 變數,沒跑全套,沒有改動被審的工作目錄。跑測試時設過 `LUMOS_TEST_TIMEOUT=580`。我的臨時目錄 `/tmp/lumos-seat-work/code-小缺口第二批/資安-sonnet` 已刪除,背景工作也都已結束。
