severity: major

## s1 本機 main 沒設上游又落後時,清單讀到舊版,改付款檔照判 standard
severity: major
blocking: 是 本機推送前掛鉤把該過最高級審查的改動判成 standard。這個判定偏低(CI 補算會補回來,見下)。
引句:「ref, why = _lens_trusted_ref(root, base, deadline=deadline)」
- 原因:`_risk_paths_result` 讀清單的版本是 `merge-base(範圍起點, _mainline_ref)`。`_mainline_ref` 的順序是 `main@{upstream}`、`master@{upstream}`,然後才是本機 `main`、`master`。推送範圍的起點(`push-range`)卻是看遠端追蹤分支(`refs/remotes/origin/main`)算的。兩邊看的主線不同,本機 `main` 比遠端舊就會讀到舊清單。
- 攻擊步驟(在 `/tmp` 臨時專案,main 有三個提交:c1 沒有清單、c2 加入 `{"paths":["src/Payments/**"]}`、c3;分支 f 從 c3 開出,改 `src/Payments/Pay.cs`):
  1. 沒動手腳時:`lumos pitfalls --diff main..f --no-lint --json` 的結果是 `high | 改到專案宣告的敏感路徑(src/Payments/Pay.cs;清單讀的是跟主線分岔點 dbfdea4cd21f 那一版)`。
  2. 執行 `git branch --unset-upstream main`,再執行 `git update-ref refs/heads/main <c1>`。
  3. 用掛鉤實際會用的範圍:`lumos push-range --diff 0000…0000..<f 頂端> --push-remote origin --pushed-ref refs/heads/f`,輸出 `起點——新分支首推:從跟主線(refs/remotes/origin/main)最近的分岔點 dbfdea4cd21f 算`。
  4. `lumos pitfalls --diff dbfdea4c..<f 頂端> --no-lint --json` 的輸出:`standard | 有程式檔改動、沒命中風險型樣`,`risk_paths: {'state': 'missing', 'ref': '5880a389…'(c1), 'hits': [], 'list_changed': False}`。
- 為什麼算繞過:不改工具、不偽造帳,只動本機 ref。這也能不經手動就發生:`main` 沒設上游而且很久沒更新,就是這種狀態。
- CI:CI 會先補一條追蹤 `origin/main` 的本機 main,所以重算會是 high、找不到留痕而變紅。這是事後偵測,不是本機放行前的擋下。我沒有實跑 CI,這是讀 `ci.yml` 的推論。
- 測試:`t_risk_paths_*` 沒有「本機 main 比遠端舊、沒有 upstream」這個案例。
- 建議修法:讀清單時,把範圍起點本身,以及起點跟 `push-range` 同一組主線候選的分岔點,都讀進來,樣式取聯集(任一版有就算)。這樣單靠改本機 ref 就拉不低了。
- 佐證:`/Users/enzo/harness/lumos-risk-paths/scripts/lumos:79891`(`_lens_trusted_ref`)、`/Users/enzo/harness/lumos-risk-paths/scripts/lumos:86688`(`_mainline_ref`)、`/Users/enzo/harness/lumos-risk-paths/scripts/lumos:86220`(`_push_range_start`)

## s2 沒有共同祖先(孤兒分支)首推時,範圍起點變空樹,改讀分支自己的清單
severity: minor
blocking: 否 只繞過首推那一次的審查。要併進主線時,主線推送的分級仍讀主線自己的清單,所以會被擋。
引句:「起點是空樹(no-base,整個 repo 第一次推):沒有更早的版本,讀範圍終點那一版。」
- 計劃接受的缺口寫的是「遠端還沒有主線」。這裡的情況不同:遠端有主線,但分支跟它沒有共同祖先。
- 攻擊步驟:
  1. 在 main 的專案上建孤兒分支:`git checkout --orphan o`,把 `.lumos/risk-paths.json` 從索引與工作目錄拿掉,改 `src/Payments/Pay.cs` 後提交。
  2. 執行 `lumos push-range --diff 0000…0000..<o 頂端> --push-remote origin --pushed-ref refs/heads/o`,輸出 `4b825dc6…..dbdc8946…`。起點是空樹。
  3. `lumos pitfalls --diff <那個範圍> --no-lint --json` 輸出 `standard`,`risk_paths: {'state': 'missing', 'why': 'no-base', 'ref': '<o 頂端>', 'list_changed': False}`。
- 為什麼算繞過:`_risk_paths_fallback` 對「沒有共同祖先、有清單就升」的嚴格處理,在掛鉤這條路徑上走不到。空樹起點會先被判成 `no-base`,再讀分支自己的版本。
- 建議修法:`no-base` 且本機找得到主線時,另外讀主線頂端的清單。
- 佐證:`/Users/enzo/harness/lumos-risk-paths/scripts/lumos:86220`(`_push_range_start` 的空樹分支)、`/Users/enzo/harness/lumos-risk-paths/scripts/lumos:81643` 附近的 `_risk_paths_result`(`read = head if why == "no-base" else ref`)

## 已查過、無發現
- 分兩次推送(先改清單、再改檔):第二次推送仍讀分岔點那一版,第一次改清單那次就是 high。
- 清單檔被刪、改名、改樣式:`list_changed` 為 true,`high`。
- 範圍寫法(`A..B`、`A...B`、單一版本、分支名、標籤作起點):結果一致,或只會多升、不會少升。
- 改名搬出清單範圍:`--no-renames` 把新舊兩邊都列出,舊路徑會命中。
- 符號連結:
  - 把受保護檔換成連結,路徑名不變,仍命中。
  - 清單檔本身是連結,算讀不懂,升 high。
  - 資料夾本身是連結,用寫成 `src/Payments` 的樣式能命中。樣式若只寫 `src/Payments/**`,改連結目標比不到那個路徑本身,但那是清單作者的寫法問題。
- 清單檔寫成超過 256 KiB,或深層巢狀 JSON(12 萬層 `[`):升 high,不崩潰,耗時約 3.7 秒。
- 檔名含 ESC、`\v`、`\f`、`\x1c`、DEL、零寬連接字元、RTL 覆寫、韓文填充字、U+2028/2029、引號、`"tier":"standard`、`"suite": "docs"`:
  - 輸出經跳脫,`hits` 與 `tier_reason` 裡都不會出現原始控制字元。
  - JSON 單行,掛鉤的 `grep '"suite": *"docs"'` 比不到被偽造的字樣。
  - 這台 macOS 建不出 NEL(U+0085)與非法 UTF-8 的檔名,沒測到。
- 資源耗盡:
  - 1.5 萬支檔乘 100 條樣式,耗時約 6.5 秒,在 200 萬次比對上限內。
  - 超過上限時走 `too-many` 升 high。
  - 例外有 `_risk_paths_safe` 接住。
- 大小寫、Unicode 組合形式、子模組路徑本身:計劃已寫明接受,沒找到比計劃更嚴重的用法。
- 從舊提交重接父提交、分支開出後主線才加清單:結果都是合併後才紅,屬於計劃已接受的缺口,沒有更糟。
- CI 補本機 main 那一句:`show-ref || branch --track || true`,對 `fetch-depth: 0` 的 push 事件成立。
- 圖譜固定席節點:這次沒附(鏡頭計算超時),沒有逐條回答。證據包也沒附上。
- 臨時目錄 `/tmp/lumos-seat-work/code-人工指定高風險路徑/r1-資安` 已刪。
