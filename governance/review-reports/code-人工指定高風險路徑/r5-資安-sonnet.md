severity: major

## s1 遠端分支頂端那一類:不同清單超過 8 份就整類作廢,退路又不升,主線叫別名時付款改動被判成 standard
severity: major
blocking: 是 這是新加的那一類(`_risk_paths_remote_tips`)造成的:在「主線叫別名、分支開出去之後主線才加清單」這個它本來要補的情境裡,遠端追蹤分支只要有 9 份不同的清單,該付款的改動就低判。這是修補造成的。
引句:「內容不同的超過 8 份或 git 讀不出,照補讀失敗處理。」

- 攻擊步驟:在臨時專案裡造出與作者說法同樣的情境,再多加 9 條各帶不同清單的遠端追蹤分支。
  1. 主線叫 `trunk`,有分岔點之前的提交沒有清單,`refs/remotes/origin/trunk` 指到後來加了 `{"paths":["src/Payments/**"]}` 的提交。
  2. 本機沒有 trunk,也沒有 main、master 與遠端 HEAD。分支 `feat` 從沒有清單的那一版開出,只改 `src/Payments/Pay.cs`。
  3. 只有 trunk 這一條遠端追蹤分支時:`lumos pitfalls --diff HEAD~1..HEAD --json` 得到 `high`,`hits: ['src/Payments/Pay.cs']`。這是作者要補的情境,補得上。
  4. 再用 `git update-ref refs/remotes/origin/oN <提交>`(N=1..9)加 9 條遠端追蹤分支。各自的 `.lumos/risk-paths.json` 是 `{"paths":["docs/xN/**"]}`,內容各不相同。
  5. 同一個範圍重跑,實際輸出:`standard {'state': 'missing', 'why': 'no-mainline', 'ref': 'HEAD', 'hits': [], 'hits_total': 0, 'list_changed': False}`。
- 為什麼算繞過:
  - 遠端分支頂端有 10 個不同的清單物件編號,超過 `_RISK_PATHS_MAINLINE_MAX`(8),整類回 `too-many-mainlines`。真正有付款清單的 trunk 頂端跟著被丟掉。
  - 主線頂端與遠端已有的提交在這個情境本來就列不到那份清單,所以 `partial` 沒有可信版本可比。
  - 退路只看終點那一版。終點沒有清單就不升,最後是 standard。
  - 這不用偽造任何東西:長期沒清掉的舊遠端分支(清單改過幾次就有好幾份不同物件),或同事推出 9 條帶不同清單的分支,都會觸發。
  - 這一類跟「主線頂端」那一類不同:主線頂端的候選只有 main、master 這幾個名字,遠端分支頂端的數量不設限,正常使用累積就會碰到上限。計劃第 91 行把這個列成「照補讀失敗處理」,沒當缺口寫。已知缺口(二)只講主線頂端超過 8 個那一類。
- 同一個失敗路徑還有反向的副作用(只會多升,也算這段修補的代價):
  - 把 `feat` 改成自己帶同一份清單、只改 `README`,範圍 `base..HEAD`,結果是 `high`、`hits: []`。
  - 原因是退路看到終點有非空清單,就整個當成改到(`_up=too-many-mainlines`)。
  - 所以任何人推出 9 份不同清單的遠端分支,所有人的每一次推送都被升成 high。
- 建議:超過上限時不要整類作廢,改成取前 8 份(例如依提交時間由新到舊)照比;或超過上限時,只要任何一版有清單就升 high。測試 `t_risk_paths_remote_tips_unnamed` 只驗函式回 `too-many-mainlines`,沒有驗「主線在這一類、又超過上限」時的最終分級。測試 `t_risk_paths_extra_category_fail_keeps_others` 只驗了其他類還在的情形,沒涵蓋這種組合。
- 佐證:
  - `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:81723`(`_risk_paths_remote_tips` 的上限判斷在 81747 行)
  - `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:81844`(`_risk_paths_partial` 呼叫)
  - `/Users/enzo/harness/lumos-risk-paths/scripts/lumos:81850`(退路 `_risk_paths_fallback`)
  - `/Users/enzo/harness/lumos-risk-paths/scripts/test_lumos.py:19062`

## 已查過、無發現
- 主線叫 trunk、分支開出後才加清單、本機沒有 trunk 且遠端追蹤分支不超過 8 份不同清單:實跑 `high`,`hits` 是付款那支。這個修補在上限以內確實補上了洞。
- 樣式一律多比 `<樣式>/**`:實際比對。
  - `src/Pay?ents`、`src/*/Payments`、`**/app/Secrets` 都比得到底下的檔(`src/Payments/a.cs`、`src/x/Payments/a.cs`、`x/y/app/Secrets/k`)。
  - `src/Payments` 不會誤中 `src/PaymentsX/a.cs`。
- `_risk_paths_partial` 與原寫法的差別(有分岔點時改比聯集、算不出分岔點或空樹起點時只比補讀版本):讀程式與跑過的情境都沒有找到提早停或不該升的路徑。
- 新加的兩次 git 呼叫(`for-each-ref`、`cat-file --batch-check`)都經 `_lens_git`,有 20 秒逾時與 OSError、ValueError 處理。逾時或失敗回 `decl-git-failed`,只讓這一類被略過,不穿出去。
- 批次輸出與輸入逐行對齊(`tips` 已去重並濾掉非 40 或 64 位十六進位字串,missing 行不是物件編號所以不列)。
- 此席沒有附圖譜固定席節點,無逐條回答。
