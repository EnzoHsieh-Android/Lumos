severity: major

### F1 主線被強制推送後,雲端把被丟掉的舊提交當成可信版本,原本會紅的變綠
severity: major
blocking: 是
file: `scripts/lumos:118214`
引句:「補查看的範圍起點本來就在主線上(分支是跟主線的分岔點,主線是推之前的舊值),所以直接讀起點那一版」
依據: repro: `python3.14 <修前或修後的 scripts/lumos> choice-ci --diff B1..B2 --push-remote origin --pushed-ref refs/heads/main --repo <雲端複本>`
```
情境:A 宣告 C# 平台;B1 拿掉宣告並加程式,進 main;再 amend 成 B2(父提交仍是 A)強制更新 main
A..B1 修後 → ✗ C# 的測試平台宣告在這次改動裡被拿掉或換掉了,主線上還有   rc=1
B1..B2 修前 c62e6a966 → ✗ 同上一句   rc=1
B1..B2 修後 0dfb82804 → [choice-ci] 選擇點:這次不用處置(C#:沒有宣告 C# 測試平台) ✓ 沒有要擋的   rc=0
```
- 歸因:這次修補造成。
- 攻擊路徑:
  - 誰:使用者本人或照常操作的 AI。
  - 從哪:直接推主線的專案,雲端紅了之後 amend,再強制推送。
  - 送什麼:仍然沒有平台宣告的新提交 B2。
  - 拿到什麼:雲端補查轉綠,B2 這次新改的判斷行完全沒查,拿掉宣告也留在主線上。
- 走到哪裡:
  - 流程那一步會先向遠端取回 `BEFORE`(B1),所以 `_choice_ci_push_range` 不走「舊值不在」那條紅燈。
  - 只有一條 main 時,`_push_mainlines` 跳過被推的那條,候選是空的。`_push_no_mainline` 回舊值 B1。
  - 第 118214 行把 B1 放進 `_TRUSTED_STARTS`。B1 已經不在任何主線的歷史上。
  - 宣告比對讀到 B1 自己的「沒有宣告」。
  - 修前是算 `merge-base(B1, origin/main)`,得到 A,所以照擋。
- 這違反本輪要保留的行為「雲端補查讀的那一版一定在主線的歷史上」。
- 這不在「主線直接推送只紅一次」那條取捨內:B2 的行是這次新推的,一次都沒查到。
- `choice.skip_dirs` 與 `source_sets` 走同一個起點。這一點是讀碼推論,沒有實跑。
- ⚠ 實驗裡 B1 是從本機另一個庫取回的。真的 GitHub 能不能用完整編號取回被蓋掉的提交,沒有驗;取不回的話那一步會紅。

### F2 沒人保護的 main 或 master 含有分支提交時,合併請求那次直接判不適用
severity: minor
blocking: 否
file: `scripts/lumos:99290`
引句:「mls, err = _push_mainlines(rr, remote, ref)」
依據: repro: `python3.14 <scripts/lumos> choice-ci --diff 0000000000000000000000000000000000000000..B1 --push-remote origin --pushed-ref refs/pull/1/merge --repo <複本>`
```
預設分支 develop(停在 A);遠端另有 master = 功能分支頂端 B1(拿掉平台宣告並加程式)
修前 c62e6a966 → 頂端已在主線(refs/remotes/origin/master)上——沒有新東西,不適用   rc=0
修後 0dfb82804 → 同一句   rc=0
```
- 歸因:原有漏查,跟這次修補無關。
- 攻擊路徑:
  - 誰:使用者或 AI。
  - 從哪:把功能分支推到沒保護的 `master`(例如拿它當部署分支),再對 `develop` 開合併請求。
  - 送什麼:沒處置的判斷行。
  - 拿到什麼:合併請求上的補查是綠的。
- 降為 minor 的理由:
  - 計劃把 `main`、`master` 一律算主線。
  - 推到 `master` 的那一次,若流程有在該分支觸發,會照舊值看而紅一次。這一步是讀碼推論,沒有實跑。
  - 流程的 `on.push` 若只列預設分支,就一次都不紅。

### 上一輪兩條重大有沒有收掉
- **部署遠端的 main 被當主線:已收掉。** 直接叫 `_lens_trusted_ref(複本, B1)`,`staging/main` = B1:修前回 B1(分支自己的提交),修後回 A。
- **沒記預設分支時本機未推的提交被當主線:本機那一側仍讀到 B1,雲端那一側未判定。**
  - 同一支函式在「沒有 `origin/HEAD`、本機 `main` 停在 B1、遠端主線叫 `trunk`」時,修前、修後都回 B1。
  - 修後這是本機已知缺口,函式內容除了 `_TRUSTED_STARTS` 之外跟主線相同,不另報。
  - 雲端改用範圍起點,我沒有對這個布局另跑雲端。
- **正常路徑:** 一般的主線推送(A..B1,拿掉宣告)修後照擋,見 F1 第一段輸出。
- **本機有沒有比主線 4e8b5e58c 更鬆:** 讀 diff,`_TRUSTED_STARTS` 只有 `site="ci"` 那條路會放東西;`declared_any` 本機分支仍用 `_mainline_ref`。沒看到更鬆。

### 三類逐項
- **①提示注入:** 已看,無。健檢與略過訊息裡的事件名只取 `[a-z_]+`,分支名、檔名進訊息前有消毒。
- **②讀寫與執行越界:** 已看,無。
  - 流程步驟的事件欄位都走 `env` 並加引號。
  - 規則檔只從寫死的公開網址取,`source` 要通過「是主線祖先」的檢查。
  - 新增文字裡沒有看到密鑰或信箱。
- **③非刻意繞過:** 見 F1、F2。`LUMOS_SKIP_CHOICE` 殘留在雲端會直接紅。

### 固定席與證據包
- 證據包是 0 筆,沒有要逐條答的。`secret-scan` 標 partial,有 1 支太大或讀不到的檔沒掃。
- `Systems/lumos-cli-lifecycle`(re-inject 合約):這次修補沒動注入那段,不影響。
- `Systems/bound-tests-gate`、`Systems/guard-kill`、`Systems/lumos-cli-read`:修補沒動合約測試的執行、kill 的回傳碼與 JSON、search 過濾,不影響。
- `Systems/pitfalls-code-loop`(RISK):分級與派工鏡頭讀版本的函式,在本機路徑上跟主線相同,不影響。
- `Systems/專案檢查總表`:只改健檢與總表的提示字,不影響判定。
- `Systems/測試執行器`、`Issues/code-loop守衛main-direct盲區`:修補沒碰切片執行與 code-loop 的 main 直推判法,不影響。
- 其餘超出上限、只列名的節點:沒有逐篇讀,未判定。
- 新增殘留:沒有新增。修補改的是起點與可信版本的取法和訊息字串,沒看到新的殘留索引或問答列。

臨時目錄已刪。實驗時有一條指令被席位守衛擋下,我照它的指示拆成分開的呼叫,只在臨時目錄裡操作。

最高等級:major
