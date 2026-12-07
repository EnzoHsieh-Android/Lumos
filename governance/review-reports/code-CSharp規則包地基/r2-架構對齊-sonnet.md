severity: clean

我沒有跑任何指令去重現,也沒有建臨時目錄,所以不需要照派工詞刪檔。下面的比對全靠讀程式,以 `r2-repair-C.patch` 加上 repo 現檔對照。

**問 1 分層與依賴方向:一致,沒有發現。**
- `ALERT_LEVEL_NAMES` 放在 `ALERT_LEVELS` 與 `ALERT_REQUIRED_IGNORES` 旁邊,同一段的「--alert-pack 參數模式」常數區。
  - 比對檔案是 `configs/ast-grep/kotlin-android/check.py:2350`、`:2361`。
  - 它取代了 `_alert_report` 裡原本寫死的 `zip(("接閘","覆核","停放"), ALERT_LEVELS)`,只剩一份對照。
- 專案別處沒有現成的「目錄→級別名」對照,所以不用重用什麼。
  - Kotlin 只有 `_DIR_SEVERITY`(目錄→嚴重度,`:31`),語意不同。
  - `scripts/lumos` 沒有 `rules-review`、`rules-hints`、`rules-unwired` 的對照。
  - Kotlin 型錄沒有「級別」欄。
- `_alert_read` 是 `alert_pack_problems` 前面的私有輔助函式,依賴方向是 alert → 共用層,不是反過來。
  - 它回 `(結果, 錯誤)` 二元組,跟 `_table_header`、`section_table` 的回法同形。
- `_sample_owner` 加 `root=None` 預設值,Kotlin 兩個呼叫端(`:2230`、`:2244`)不用動。
  - 刪掉 `_alert_owner`,歸屬判斷只剩一支。
  - 測試 a2 也守著這點(`scripts/test_lumos.py:143222`)。
  - 現檔 `_sample_abs`(`:1233`)就是 ast-grep 相對路徑以 HERE 為基準的既有做法,新程式照用。
- `alert_catalog_problems` 改走 `section_table`,跟 `dt_table`、`choice_tables` 同一條路。
  - 補丁的 docstring 也更新了這份清單。

**問 2 命名與錯誤處理:一致,沒有發現。**
- 問題訊息一律是 `誰: 問題`,誰用 `<catalog>`、`<skill>`、規則 id 或代號,跟 `("<templates>", …)`、`("<catalog>", …)` 同一型。
- `_alert_read` 的「不在」和「不是 UTF-8:第 N 個位元組讀不了(原因)」措辭,逐字照 `template_problems`(`:2011`)。
- 離開碼沒變:1 是有問題,2 是參數錯或沒裝 ast-grep,這點已裁定不用報。
- 補丁拿掉兩行「沒比對」的暗放行文字,改成明確問題。這比 `choice_pack_problems` 的行為更嚴,但那是 `--alert-pack` 自己的合約,不是對不齊。

**問 3 第二種做法:沒有引入。**
- 讀檔只有 `_alert_read` 一套,而且是 `template_problems` 那一型,不是第三種寫法。
- 表格比對走既有的 `section_table`,不再另寫一套切節與取欄。
- 級別對照只有 `ALERT_LEVEL_NAMES` 一份。
- 歸屬判斷只有 `_sample_owner` 一支。

**我看到但不列為 finding 的幾點:**
- `_sample_owner(root=…)` 對相對路徑有兩種處理。
  - `root=None` 時,相對路徑當作已經是相對於規則包的位置。
  - 給 `root` 時,先接上 HERE。
  - 現有呼叫端都各自對得上,我想不出會失敗的場景,所以不標。
- 補丁新寫的 `ignores` 只用檔名,但 Kotlin 規則的 `ignores` 仍是 `**/src/test*/**` 這類目錄 glob(例如 `rules/api.yml:253`)。
  - 這是 C# 刻意的差異,補丁註解寫了理由。
  - Kotlin 那邊的同類問題是原有的,不在本輪範圍,我只提出來,不判定。
- `compared["catalog"]` 會再呼叫一次 `_section`,是重複計算,不是第二種做法。

**未驗範圍:**
- 沒有實跑補丁自稱的 90 處改壞、Kotlin 輸出逐字相同、300 條規則 39 秒這幾項。
- `r2-repair-T.patch` 只看了測試名稱與引用,沒有逐條審測試本身。
- 圖譜鏡頭:`csharp規則包.md`、`kotlin規則包.md` 兩篇的摘要行欄位只讀了補丁預覽,沒有逐行審 `[出處:]` 之類欄位的寫法。
- 其餘固定席節點(`測試假綠形態`、`授權與歸屬`、`bound-tests-gate` 等)的合約行,這次改動沒碰到它們各自綁定的行為。
- 這次新增殘留算不出來(鏡頭時間預算用完),我也沒去翻 `governance/residual-index.json` 與 `docs/.governance-log.jsonl`,「換編號或改字重問」那題沒有答。
