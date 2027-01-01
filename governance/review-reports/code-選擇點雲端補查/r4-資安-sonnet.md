severity: major

### F1 部署或備份遠端的 main 收過功能分支後,本機閘改讀分支自己的設定
severity: major
blocking: 是
file: `scripts/lumos:100168`
引句:「for pats in ([f"refs/remotes/*/{x}" for x in ("HEAD", "main", "master")], ["refs/heads/main", "refs/heads/master"]):」
依據: `repro: PYTHONDONTWRITEBYTECODE=1 python3.14 repro.py`
```
before | range start == old: True | trusted: fork point | blocked: True
[spec-gate 推送前] 選擇點對帳:改到 1 支——沒查成 1

after | range start == old: True | trusted: branch commit | blocked: False
[spec-gate 推送前] 選擇點:這次不用處置(C#:沒有宣告 C# 測試平台)
```
實驗的狀態(用 `update-ref` 在臨時專案設出來,沒有實際推送;`before` 是 95144c7ee,`after` 是工作樹):
- 有 `origin` 和另一個遠端 `staging`。
- 功能分支第一個提交只改 `.lumos/config.json`,拿掉平台宣告。因為沒改到程式,那一次推送不會進判定。
- 這個分支的頂端在 `origin/feat`,也部署到了 `staging` 的 main。
- 第二個提交改 `.cs`,再推 `origin/feat`。

攻擊路徑:
- **誰**:使用者本人,或照常操作的 AI。
- **從哪**:把功能分支推到部署、備份或自己分叉複本的 main 這一步。
- **送什麼**:分支上尚未合進主線的提交。
- **拿到什麼**:之後的增量推送中,本機選擇點閘讀分支自己的設定,被拿掉的平台宣告沒被發現,直接放行。

走到哪一段:增量推送的範圍起點是遠端分支舊頂端,它是分支提交。`_trusted_mainlines` 把 `staging/main` 也算成主線,於是 `_lens_trusted_ref` 算出的分岔點就是那個分支提交本身。

與已知限制的差別:計劃寫的是「加了別人的複本當遠端」、「從它的主線開分支」。這裡是自己的遠端,分支是被推進它的 main,結果是未合併的分支改設定就能放鬆檢查。

影響範圍:`_lens_trusted_ref` 是共用的,讀碼可知審查角色、目標架構(派工詞附加段)、證據包開關、原始碼集宣告、`choice.skip_dirs` 也會讀到同一版。這些我只讀了呼叫端,沒有逐一實跑。雲端只有 origin,接了 `choice-ci` 的專案仍會紅;沒接的專案沒有第二道。

歸因:這次修補造成。

### F2 遠端主線不叫 main 且沒記預設分支時,本機未推的提交被當成主線
severity: minor
blocking: 否
file: `scripts/lumos:100168`
引句:「return list(dict.fromkeys(r.stdout.split())), False」
依據: `repro: PYTHONDONTWRITEBYTECODE=1 python3.14 cases.py`
```
main tracks origin/trunk, no origin/HEAD, unpushed commit (want new): before=new after=feat
```
- **誰**:使用者本人或 AI。
- **從哪**:本機 `main` 追蹤 `origin/trunk`、沒有 `origin/HEAD` 的專案。
- **送什麼**:`main` 上還沒推的提交。
- **拿到什麼**:那個提交裡的設定被當成可信版本。

原因是不再看 `main@{upstream}`,遠端三種名字都找不到就退到本機 `main`。這跟 `r4-behavior-cases.json` 要求不變的「本機主線上還沒推的提交不算可信」衝突。這種布局少見:本機 git 2.54 在抓取時通常會自己記下預設分支。

歸因:這次修補造成。

### 上一輪重大問題是否修好
以下是同一支 `cases.py` 對 `_lens_trusted_ref` 的結果,`new` 是正確版本:

| 案例 | 修前 | 修後 | 判定 |
|---|---|---|---|
| 記的預設分支是舊的(cor-F1、sec-F1) | old | new | 已修復 |
| 本機 main 跟著功能分支(sec-F2) | feat | new | 已修復 |
| 落後的分叉 origin 加正本(cor-F3) | old | new | 這種布局已修復;其他分叉布局我沒跑 |
| 遠端只有一條主線 | new | new | 不變 |
| 本機 main 有未推提交、追蹤 `origin/main` | new | new | 不變 |
| 沒有遠端 | new | new | 不變 |
| 什麼主線都沒有 | no-mainline | no-mainline | 不變 |

- **敏感路徑那一道**:只讀了碼,沒有實跑。`with_why=True` 走 `first_only`,用 `_mainline_ref`。
- **推送範圍、筆記形狀擋、每支檔有家**:修補差異沒動它們的主線算法,只讀了碼。

### 三類逐項
- **①提示注入**:除 F1 所述派工附加段會讀到分支版本外,這次修補沒有新增自由文字進入派工詞或指令的路徑。
- **②讀寫與執行越界**:這次修補只多了唯讀的 git 查詢,已看,無。
- **③一步繞過**:見 F1、F2。
- **併發類檢核題**:範圍外,標誤報。

### 固定席與證據包
- **`lumos-cli-lifecycle`(re-inject 合約)**:這次修補沒碰 re-inject,不影響。
- **`bound-tests-gate`、`guard-kill`、`lumos-cli-read`**:修補沒碰它們的判定、離開碼或 search 過濾,不影響。
- **`pitfalls-code-loop`(RISK)**:敏感路徑讀版本走 `first_only`,讀碼看不出受影響;它共用的可信版本讀法受 F1、F2 影響。
- **`專案檢查總表`**:修補沒改流程檔或總表,不影響。
- **`測試執行器`**:修補沒改執行器,不影響。
- **事故 `code-loop守衛main-direct盲區`**:修補沒改直接推主線的判定,不影響。
- **只列名的節點**:我沒有逐篇打開,依修補差異只改主線讀法判斷,未見直接牽連。
- **新增殘留**:沒有新增,修補差異裡沒有新的殘留索引或問答列。
- **證據包**:0 筆,沒有可逐條回答的項目;其中秘密掃描標為部分完成,有 1 支太大或讀不到的檔沒看到。

臨時目錄已刪。席位掛鉤擋過一次同時含 git 與推送字樣的指令,我改用 `update-ref` 模擬遠端狀態。

最高等級:major
