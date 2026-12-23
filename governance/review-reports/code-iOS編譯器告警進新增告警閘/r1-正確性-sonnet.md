severity: major

### F1 「先寫涵蓋清單、再寫報告」這道守衛沒有測試守著,兩行對調後測試照樣全綠
severity: major
blocking: 是
引句:「"""先寫涵蓋清單、再寫報告:只寫成報告的話,閘會當成這條命令沒交清單、不核對涵蓋。"""」
file: `scripts/lumos:88470`
依據: repro: 在臨時複本把 `_xcb_write` 裡兩個 `_write_bytes_atomic` 呼叫對調,再跑 `env -u FORCE_COLOR python3.14 scripts/test_lumos.py -k xcodebuild`
```
改前:77 passed, 0 failed
對調後:77 passed, 0 failed
```
哪個輸入、壞在哪:
- 對調之後,如果寫完報告、寫清單時磁碟滿(建置資料夾要好幾 GB,磁碟滿是實際情境),指令回 2,但 `xcodebuild.sarif` 會留在資料夾裡。
- 閘不看離開碼,只看到有報告、沒有清單,於是不做涵蓋核對。
- 這時改到卻沒被編到的檔,會被說成乾淨,而不是「沒檢查到」。建置失敗、且兩版是同一條錯誤時,結果也一樣。
- docstring 宣稱要擋的就是這件事,目前沒有任何測試會因此翻紅。缺一支「第二次寫入丟 `OSError` 後,資料夾裡不得只剩報告」的測試。
- 現行的寫入順序本身是對的,問題只在測試。觸發條件很窄,我依派工的判準列為 major。

### F2 巨集展開裡的告警全部記在巨集那一行,換掉一條同類告警會被說成沒有新增
severity: minor
blocking: 否
引句:「got[keys[name]] = (next(iter(same)), int(site[3]))」
file: `scripts/lumos:88437`
依據: repro: 真跑 xcodebuild 確認行號,再直接呼叫比差集函式。`m` 是用 `SourceFileLoader` 載入的 `scripts/lumos`;base 檔內容是 `#Preview("p") {` / `let q = 3` / `return V()` / `}`,head 檔只把第二行換成 `let r = load()`。兩邊各一條 `NoUsage`、行號 1、訊息分別提到 `q` 與 `r`,呼叫 `m._lint_new_diff_claims([c("q")], [c("r")], {"B.swift": base}, {"B.swift": head})`。
```
([], 0)

真建置:原始檔第 24 行的 a、第 25 行的 inner,在報告裡都是
NoUsage warning {'startLine': 23} ...'a' was never used
NoUsage warning {'startLine': 23} ...'inner' was never used
(第 23 行是 #Preview("p") {)
```
哪個輸入、壞在哪:
- 一次提交在 `#Preview` 裡消掉一條 `NoUsage`(或棄用)告警,同時引入另一條同類的。
- 閘的身分是「規則+檔+該行片段」。兩版的片段都是沒變的 `#Preview("p") {`,訊息不參與比對,所以新增 0 條、判乾淨。
- 一般程式行改了片段就會變,只有巨集對回這條路會這樣。同一檔裡多個開頭行相同的 `#Preview {` 也只按條數算。
- 技能文件寫「`#Preview` 裡的對得回去、照擋」,這個情形下不成立。
- ⚠ 判級理由:這是真的「新告警被說成乾淨」,但只在同一個巨集內一消一增時發生,所以沒有往上標。

### F3 接法步驟沒提 `--destination`,照文件接 macOS 專案會每次都建不起來
severity: minor
blocking: 否
引句:「專案檔不只一個時加 `--project` 或 `--workspace`；要加別的 xcodebuild 參數，寫在最後的」
file: `skills/swift-idioms/SKILL.md:296`
依據: file: `scripts/lumos:115189`
哪個輸入、壞在哪:
- 只有 macOS 目的地的方案,照〈怎麼接〉寫宣告,不會帶 `--destination`。
- `cmd_xcodebuild_sarif` 於是用預設的 `generic/platform=iOS Simulator`,兩版都建置失敗,推送時只會印「沒檢查到」。
- `HELP_WHEN` 明寫「iOS、macOS 專案」,參數也存在,但整節接法與「沒檢查到的情形」都沒講 macOS 要加它。
- 這一條是讀程式推出的,我沒有另建 macOS-only 專案實跑。

### 其他鏡頭的結果
- **路徑**:檔名含中文、空白、`#`、`+` 的真建置,告警位置與涵蓋清單都正確。
- **重複告警**:同一行 `old() + old()` 只留一條。之後再加一個呼叫時該行片段會變,仍會擋,不報。
- **巨集對回**:`@Observable`、`@Entry` 這類附掛巨集展開裡的告警對不回,印「有 3 條」。這次那三條在原始位置另有同樣的告警,符合文件講的限制。
- **建置資料夾遮罩、`_lint_project_collect` 分流、`_swift_lint_wired`**:追過具體輸入,沒找到可報的錯。
- **證據 E01b094d03921(資源)**:誤報。
  誤報: E01b094d03921 理由:`scripts/lumos:88383` 的 `open` 在 `with` 區塊裡,會自動關閉。
- **併發類**:依本案威脅模型判範圍外。

### 固定席筆記逐條回答
- **guard-kill**(rc 優先序、`--json` 純淨):不影響。diff 沒動 guard kill 的任何路徑。
- **bound-tests-gate**(綁定測試紅或懸空就擋):不影響。`code-loop check` 的邏輯沒改。
- **lumos-cli-lifecycle**(re-inject 保留 sentinel 之外內容):不影響。沒動注入段。
- **lumos-cli-read**(search 排除 superseded):不影響。沒動搜尋。
- **測試假綠形態**(翻紅釘要有前置斷言):相關。F1 是「守衛沒有任何釘子」,不是該筆記的第④型本身。
- **pitfalls-code-loop、loop-convergence-recording、reversibility-governance-ledger**(★RISK★):不影響。diff 沒改分級、收斂記帳或可逆帳本的程式。
- **只列名的其餘節點**:我沒有逐篇讀。從 diff 看,改動只在轉接指令、整專案告警分流、SwiftLint 接線判定、提醒文字與指令註冊。
- **殘留那一段**(掛鉤說算不出來):`governance/residual-index.json` 在這個範圍沒有改動。`docs/.governance-log.jsonl` 新增 12 行,其中 `residual-ask` 0 筆。所以沒有新的問答要答「換編號、改字重問、第二代理」;憑的是上面兩項 diff 檢查。

### 實際跑過的指令
- 讀派工詞、`lens.txt`、證據包、diff 快照、計劃筆記,並讀 `scripts/lumos` 相關函式。
- `git clone -q --shared` 到我自己的臨時目錄。
- `test_lumos.py -k xcodebuild`:原版一次、寫入順序對調後一次,兩次都是 77 passed。對調後已 `git checkout` 還原。
- `lumos xcodebuild-sarif --scheme Demo` 對自造 SwiftPM 套件真建置兩次,都成功,目的地是通用 iOS Simulator。
- 一支直接呼叫 `_lint_new_diff_claims` 的小腳本。
- `git diff` 檢查殘留索引與治理帳。
- 最後刪掉我自己那一層臨時目錄。原 repo 沒有改動。
