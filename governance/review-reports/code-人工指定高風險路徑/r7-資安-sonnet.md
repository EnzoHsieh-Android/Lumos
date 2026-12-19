severity: clean

這一輪沒有找到能被利用的洞。我一共造了 14 個臨時 git 專案實跑,修補本身也看不出新問題。

## 已查過、無發現

指令一律是在臨時專案裡跑 `python3.14 <clone>/scripts/lumos pitfalls --diff <範圍> --json`,下面列的結果都是實際輸出。

- **`/*` 結尾樣式(`_risk_path_expand`)**
  - 清單寫 `src/Payments/*`、改 `src/Payments/a.cs` 與 `src/Payments/deep/b.cs`,兩個都是 high 並命中。
  - 同樣在 `src/Payments/**`、`src/Payments`、`Payments/`、`src/*/deep`、`src/Payments/*.cs` 下,該命中的都命中了。
  - `src/*/deep` 改 `a.cs` 沒命中,這是正確的,因為它本來就不管 `a.cs`。
  - `/*.cs` 這種帶別的字的只多展開一條底下的每支檔,不比資料夾路徑本身,行為跟作者說的一致。
  - 子模組換指標那組由 `t_risk_paths_star_tail_matches_self` 守住。我沒有改壞它再跑。
- **候選篩選的子模組分支(`_risk_paths_listed`)**
  - 本機 git 是 2.54.0。我實測 `cat-file --batch-check='%(objectname)'` 的輸出有兩種:
    - 宣告檔路徑底下沒有東西時,印「`<輸入> missing`」。
    - 宣告檔路徑本身是子模組(160000)時,印「`<編號> submodule`」。
  - 宣告檔的上層 `.lumos` 是子模組時,git 一樣回 missing,不是 submodule。這樣主要那一版也是 missing,判定一致,不是漏洞。
  - 我造了一個遠端分支,頂端的 `.lumos/risk-paths.json` 本身是子模組。分級結果是 high,理由是「讀不懂的是遠端分支頂端 … 那一版」,state 是 unreadable,理由句講對了是哪一版。
  - 候選逐種形狀的判斷(`missing` / `submodule` / 其他一律 decl-git-failed)是往嚴的方向失敗,我沒找到會把整類補讀誤判成沒有清單的輸出形狀。
  - 輸入用完整提交編號,不會出現 ambiguous。
- **分兩次推送、範圍寫法、起點**
  - 本機 main 落後、遠端追蹤分支有清單:`main..HEAD`、`origin/main..HEAD`、`HEAD~1..HEAD` 都是 high,另併了主線頂端或範圍起點的清單。
  - 沒共同祖先的孤兒分支:`origin/main..HEAD` 是 high 並命中。三點寫法直接被擋下(no merge base),不會放行。
  - 本機一個遠端追蹤分支都沒有、而且本機主線落後時,結果是 standard。這是計劃已寫明接受的缺口,不重報。
- **大小寫**
  - 用 `update-index --cacheinfo` 造了 `src/payments/x.cs` 與 `SRC/Payments/y.cs`,比不到 `src/Payments/**`,是 standard。
  - 計劃第 262 行寫明「不另外處理大小寫、跟著作業系統」,屬接受的缺口,不重報。
- **新測試的強度**
  - `t_risk_paths_listed_keeps_submodule_decl` 用真的 git 狀態造子模組那一版,斷言到理由句逐字。它另用 mock 驗了不認得的格式和 missing 兩種輸出。
  - `t_risk_paths_every_tier_call_passes_risk` 只檢查 `risk=` 這個關鍵字有沒有帶,不檢查傳進去的值對不對。這是測試精度的小事,不構成會錯的判斷,所以不列發現。
- **資源耗盡**:每一類補讀內容不同的清單超過 8 份就往嚴的方向倒(too-many-mainlines),不走只看終點那一版的退路。樣式展開是在計入 `_RISK_PATHS_MATCH_MAX` 之前做的,所以乘積上限仍然有效。我沒有發現讓分級指令卡住或吃光記憶體的用法。
- **圖譜固定席節點**:這次沒附,不用逐條回答。

我的臨時目錄 `/tmp/lumos-seat-work/code-人工指定高風險路徑/r7-資安` 已用字面路徑刪除。
