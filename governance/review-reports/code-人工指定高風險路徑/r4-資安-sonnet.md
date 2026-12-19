severity: major

## s1 列遠端已有的提交那一步失敗或超過 8 個時,連主線頂端那幾版一起丟掉,清單被繞過
severity: major
blocking: 是 讓本來會升 high 的付款檔改動被判成 standard,屬於繞過;這是修補造成的。
引句:「    pushed, err = _risk_paths_pushed_boundary(repo_root, head)」
- 攻擊步驟(在臨時專案實跑,工具是凍結版 4f25e94):
  1. 專案有 `src/Payments/a.py`,本機 `main` 落後,指在還沒有清單的 c0。
  2. 遠端追蹤分支 `refs/remotes/origin/main` 指在已有 `.lumos/risk-paths.json`(`{"paths":["src/Payments/**"]}`)的 c1。
  3. 另有 9 個遠端追蹤分支 `origin/b1..b9`,各有一個提交。
  4. 從 `main` 開 `feat` 分支,改 `src/Payments/a.py` 並提交,然後跑 `lumos pitfalls --diff <main 的完整編號>..HEAD --json`。
  5. 輸出:`high {'state':'ok', ... 'hits':['src/Payments/a.py'], 'hits_total':1}`。這一步靠 `origin/main` 那版的清單命中。
  6. 接著在 `feat` 上依序 `git merge --no-ff` 那 9 個 `origin/bN`,用同一個範圍再跑一次。
  7. 輸出:`standard {'state':'missing', 'why':'', 'ref':'HEAD', 'hits':[], 'hits_total':0, ...}`。付款檔改動沒有被判成 high。
- 為什麼算繞過:合併 9 個遠端分支後,`_risk_paths_pushed_boundary` 列出的邊界提交超過 `_RISK_PATHS_MAINLINE_MAX`(8),回傳 `too-many-mainlines`。`_risk_paths_extra_refs` 一收到這個 err 就整個 `return [], err`,前面已經算好的主線頂端(`origin/main` 那版,清單就在那裡)和範圍起點全部丟掉。
- 之後 `_risk_paths_result` 的 `merged=None`。分岔點那一版(c0)沒有清單,所以先比一次沒升,再走 `_risk_paths_fallback` 讀終點那一版。終點那一版沒有清單,就不升。
- 修補前,主線頂端不受邊界提交數量影響。
- 邊界提交的數量由分支歷史決定。合併一批遠端已有的分支、很多個 PR 分支,都會超過 8 個。
- 列歷史那次 git 失敗或逾時(20 秒),也走同一條路,同樣丟掉主線頂端。
- 建議:`pushed` 失敗或超過上限時只略過「遠端已有的提交」這一類,保留 `tips` 與範圍起點。或者超過上限時取前 8 個,不要整批作廢。
- 測試缺口:`t_risk_paths_pushed_boundary_unnamed_mainline` 等新測試只測了邊界提交數量在上限內的情形,沒有測「邊界提交超過上限後,主線頂端是否還被保留」。
- 佐證:file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:81734`(`_risk_paths_extra_refs` 的丟棄點)、`/Users/enzo/harness/lumos-risk-paths/scripts/lumos:81701`(`_risk_paths_pushed_boundary`)

## s2 有萬用字元的資料夾寫法不補「底下的每支檔」,跟 git 路徑樣式規則不一致
severity: minor
blocking: 否 只影響宣告者寫成「`**/…/資料夾名`」或「`src/*/資料夾名`」這種樣式的情形,而且計劃寫的是「有星號的照原樣」。
引句:「    return [p] if any(ch in p for ch in "*?") else [p, p + "/**"]」
- 實測:`_risk_path_expand` 對 `**/app/Secrets` 只回 `['**/app/Secrets']`,不補 `/**`。
- `_glob_first_match("x/y/app/Secrets/k", …)` 回 None,只有 `app/Secrets` 這支同名檔命中。
- 作者用「照 git 路徑樣式規則」說明新增的底下寫法,但帶星號的資料夾樣式沒有套同一條規則,宣告者容易以為整個資料夾都算。
- 建議:樣式最後一段沒有萬用字元、也不是 `**` 時,一律補 `/**`。
- 佐證:file: `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:81523`

## 已查過、無發現
- `src/Payments` 展開後,`src/Payments/a/b.py` 與 `src/Payments` 會命中,`src/PaymentsX/a`、`src/Payments.py` 與大小寫不同的 `src/payments/a.py` 不命中。資料夾樣式沒有多比到不該比的檔。
- `_risk_paths_pushed_boundary` 的 `git rev-list --boundary` 把終點先解成完整提交編號再交給 git(`--end-of-options` 解析),範圍字串無法當成選項。
- 新加的三次 git 呼叫(`for-each-ref`、`_lens_full_sha`、`rev-list`)都走 `_lens_git`,預設逾時 20 秒,失敗和逾時都有處理。處理的結果就是 s1 的問題。
- 本機一個遠端追蹤分支都沒有時,`_risk_paths_pushed_boundary` 不跑 `rev-list`,不會列整條歷史。
- 本機主線改用 `refs/heads/` 全名,同名標籤蓋不過分支。

沒有附圖譜固定席節點,所以沒有逐條回答。
