severity: clean

這一輪我沒找到能把「該判 high 的推送放行」的洞。修補本身也沒帶進新的洞。實驗都在臨時 git 專案裡跑 `lumos pitfalls --diff <範圍> --no-lint --json`,補讀超過上限的行為另在我自己 clone 的測試裡驗過。

## 已查過、無發現

**補讀超過上限(修補主題)**
- **直接造的情境**:主線叫 `trunk`、本機沒有 trunk,遠端追蹤分支有 `origin/trunk`(帶付款清單)加 9 條各帶不同清單的分支(共 10 份)。第一次推送先刪掉清單,第二次推送(`origin/feat..HEAD`)改付款檔,結果 `tier=high`。
  - 範圍是 `origin/trunk..origin/feat`(只刪清單那一步)時,`list_changed=true`,也是 high。
  - 這次 high 是因為內容不同的清單超過上限,沒有被丟成 standard。
- **失敗回報優先順序**:超過上限優先於 git 失敗,`_risk_paths_extra_refs` 的回報照這個順序。`_risk_paths_partial` 遇到超過上限時一律停在這裡,不走只看終點那一版的退路。只改簿記檔時不誤升,另外不論有沒有升,已讀到的版本都會先逐條比。
- **候選篩選**:`_risk_paths_listed` 用 `cat-file --batch-check=%(objectname)`。
  - 沒有那支檔時 git 回「<輸入> missing」,`_LENS_SHA_RE` 是兩端錨定,不會把這種行當成物件編號。
  - 宣告檔是符號連結、資料夾時,物件編號照樣被收進來,之後 `_risk_paths_at` 判成讀不懂,往嚴倒,沒有漏。
  - 子模組(gitlink)會被當成沒有清單,跟 `_risk_paths_at` 看到的一致,沒有一邊升一邊放的落差。
  - 輸出行數與輸入對得上。去重只靠物件編號,內容相同的候選讀不讀都一樣。
  - 主線頂端、遠端已有的提交、遠端分支頂端三類最多各 8 份、合計最多 24 份,git 呼叫數有上限。
  - 補讀的每一類都只會多併清單,不會少併。
- **測試改壞驗證**:兩處我自己改壞後跑相關測試,都紅。
  - `> _RISK_PATHS_MAINLINE_MAX` 改成 `>=`:`t_risk_paths_remote_tips_unnamed`、`t_risk_paths_union_mainline_tips` 裡「剛好 8 份」的斷言紅。
  - 拿掉 `blob not in blobs` 去重:`t_risk_paths_remote_tips_unnamed` 的兩條斷言紅。
  - 未改壞時 `-k risk_paths`:480 通過、0 失敗。

**樣式修補**
- `Payments/` 補成 `**/Payments/**` 後,`src/Payments/P.cs`、根層 `Payments/Q.cs` 都命中,`PaymentsX` 不誤中。
- 符號連結換目標,實跑四種位置,hits 都只列那一筆路徑:
  - 根層 `Payments`
  - `src/Pay`,樣式是 `src/Pay/**`
  - `a/Payments`,靠 `Payments/` 任何層級的補法命中
  - `lib/xa`,樣式是 `lib/x*`
- 子模組換指標由作者的 `t_risk_paths_dir_pattern_any_level_and_self` 覆蓋。
- `*/`、`**/*/`、`a*/`、`**/` 都在讀懂檢查被擋下,結果是讀不懂、往嚴倒。

**其他你點名要試的**
- **範圍寫法**:`main..HEAD`、`main...HEAD`、標籤起點、分支名起點、`refs/heads/` 全名、單一版本、起點等於終點,都照預期。起點等於終點沒有改動,所以是 light。
- **檔名**:NFD 檔名比 NFC 樣式與帶非 ASCII 的樣式都命中。含 ESC、換行、U+202E 的檔名,在 `tier:` 行與檔案清單裡都被跳脫成 `\uXXXX`,偽造不出一行 `tier: standard`。
- **預設分支名**:主線叫 `trunk`、本機沒有主線時,讀的是範圍起點那一版,另外併遠端追蹤分支。
- **掛鉤**:推送前掛鉤只用 `grep -q '"tier": *"high"'` 讀單行 JSON。檔名裡的引號會被 JSON 跳脫,只能偽造升級,不能偽造降級。
- **宣告檔形狀與大小**:超深巢狀 JSON(20 萬層 `[`、10 萬層物件)都判成讀不懂,往嚴倒,沒有崩潰。
- **CI**:新增的 `git branch --track main origin/main || true` 沒有把外來字串拼進指令。`BRANCH` 走環境變數。
- **配對耗時**:實測在 `_cochange_excluded`(fnmatch)裡,6 萬個 `*a` 的單一樣式編譯加比對約 0.4 秒。
  - 單一樣式不會爆。
  - 200 條各帶 1000 個 `*a`、對上 1500 字長檔名的最壞配對,外推到 2M 次上限約 10 分鐘。
  - 要碰到這個耗時,清單得是惡意的、改動檔得有上萬支長路徑,而且清單來自受信任版本或被審分支自己。
  - 這只是拖慢自己的推送,不算繞過,所以不列發現。

**沒有逐項驗到的(誠實說)**
- 大小寫不同的目錄(`payments` 對 `Payments`):計劃已明寫接受,我沒有另外找更嚴重的用法。
- 本機一個遠端追蹤分支都沒有、遠端分支頂端都沒清單、本機主線落後且沒有遠端追蹤:計劃已列為已知缺口,不重報。
- `.gitattributes` 與 git 設定:`--name-only -z --no-renames --ignore-submodules=none` 不受影響,我沒有逐一改設定實跑。
- 淺層複製、沒有共同祖先:靠作者的 `t_risk_paths_union_always_shallow_and_git_failed` 與 `t_risk_paths_no_trusted_ref`,我沒有另外造專案。

**固定席節點**:這次沒附,無逐條回答。

我已刪掉臨時目錄 `/tmp/lumos-seat-work/code-人工指定高風險路徑/r6-資安`。實驗放的 `/tmp/deep.json`、`/tmp/deep2.json` 也一起刪了。

主要看的程式(絕對路徑):
- `/Users/enzo/harness/lumos-risk-paths/scripts/lumos` 的 `_risk_paths_listed`(約第 81680 行)
- `_risk_paths_extra_refs`(約第 81757 行)
- `_risk_paths_partial`(約第 81873 行)
- `_risk_path_norm`、`_risk_path_expand`(約第 81517、81526 行)
