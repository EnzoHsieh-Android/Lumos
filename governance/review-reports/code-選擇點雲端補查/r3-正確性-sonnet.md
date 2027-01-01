severity: major

### F1 本機的 origin/HEAD 過期時,改讀到舊預設分支的設定,原本會擋的平台宣告移除變成放行
severity: major
blocking: 是
file: `scripts/lumos:100166`
引句:「先問遠端記的預設分支叫什麼(refs/remotes/<遠端>/HEAD,git clone 會建),」
依據: repro: 臨時專案加 `python3.14`,修前(923a1afcc)與修後兩份主程式各叫一次
```
布局:遠端預設是 master 時 clone(設定是舊的,沒宣告平台);之後遠端預設改成 main(master 留著,main 才有
csharp-xunit 宣告);本機只做 fetch,再切到跟著 origin/main 的 main;feature 分支把宣告拿掉。
git symbolic-ref refs/remotes/origin/HEAD → refs/remotes/origin/master(fetch 不會改它,git 2.54.0)

_lens_trusted_ref      before reads=CURRENT   after reads=OLD
_ChoicePushRun.declared(['csharp'])
before declared-> [] problems= ['C# 的測試平台宣告在這次改動裡被拿掉或換掉了,主線上還有']
after  declared-> [] problems= []
```
- **歸因:** 這次修補造成。
- **走到哪:** `_trunk_ref` 只要讀得到 `origin/HEAD` 就照它取 `master@{upstream}` 或 `origin/master`,完全不看 `main`。修前先取 `main@{upstream}`,讀的是對的那一版。
- **壞在哪:** `origin/HEAD` 是 clone 當下記的,遠端改預設分支後它不會跟著變。舊分支還在遠端時,退路(指到不存在的分支才退回名字)也不會啟動。
- **影響:** 這台電腦上共用同一個讀法的檢查(審查角色、目標架構、證據包開關、原始碼集、`skip_dirs`、選擇點)都讀舊版。選擇點那道本機放行,雲端的乾淨取出記的是新預設,又會紅,正是這次要消掉的本機、雲端不一致。敏感路徑另有多版聯集,影響較小(讀程式判斷,未實跑)。
- **保留項:** G1 的「遠端記的預設分支是 main 的專案,讀到的版本不變」沒有涵蓋「遠端實際是 main、本機記的是舊名」。

### F2 分叉複本讀正本的考題沒考到 upstream 那個候選,拿掉它照樣綠,功能分支上會讀到落後的分叉版
severity: major
blocking: 是
file: `scripts/lumos_tests/test_choice_cloud.py:139`
引句:「_ckd_git(c, "branch", "-q", "--set-upstream-to", "upstream/main", "main")」
依據: repro: 把 `_trunk_ref` 原文的候選 `(full[len(head):] + "@{upstream}", full)` 改成 `(full,)`,在考題布局與功能分支布局各叫一次
```
original test-layout    -> main@{upstream}            CURRENT
original feature-branch -> main@{upstream}            CURRENT
mutant   test-layout    -> refs/remotes/upstream/main CURRENT
mutant   feature-branch -> refs/remotes/origin/main   OLD
```
- **歸因:** 這次修補造成(新考題)。
- **原因:** 考題停在 `main` 上,又把 `main` 的上游改成 `upstream`。`_lens_default_remote` 於是選到 `upstream` 這個遠端,只靠 `upstream/HEAD` 就讀到正本。
- **漏掉的情形:** 真實的分叉流程是在功能分支上,它追蹤 `origin`(分叉),本機 `main` 追蹤正本。這時只有 `main@{upstream}` 能讀到正本,改壞它考題抓不到。
- **範圍:** 這是 G1 保留項「從分叉複本推、本機 main 跟著正本時讀正本」。我只比對了這支考題的布局,其他考題沒逐支查。

### F3 目前分支追蹤分叉遠端時,仍可能讀到落後的那一條
severity: minor
blocking: 否
file: `scripts/lumos:100162`
引句:「remote = _lens_default_remote(repo_root, None, deadline)」
依據: repro: 同一支比對腳本的另外兩種布局
```
C:正本預設 master、另有落後的 main(本機也有);feat 追蹤 fork,fork/HEAD 不存在
   before reads=OLD   after reads=OLD
D:fork 的 main 落後、fork/HEAD 存在;本機沒有 main;feat 追蹤 fork
   before reads=None why=no-mainline(呼叫端讀範圍起點或不讀)   after reads=OLD why=None
```
- **C(原有漏查,修補沒蓋到):** 選到 `fork` 後讀不到 `fork/HEAD`,直接退回 `main`、`master` 的名字順序,不再問 `origin/HEAD`。甲組的原問題在這個布局還在。
- **D(這次修補造成):** 修前認不出主線,修後改讀分叉那條落後的預設分支。
- **範圍:** 兩者都要分叉工作流再加特定的本機狀態,所以列 minor。

### 上一輪重大問題與其他組
- **甲組,原案例已修好:** 遠端預設 `master`、另有落後的 `main`(本機也有)時,修前讀到 OLD,修後讀到 CURRENT。同一類在 F1、F3 的布局仍壞。
- **乙組:** 新考題掃兩個語言並比兩次拿到的時限,讀碼看來能抓到換回舊寫法。我沒跑測試,未判定。
- **丙組:** 讀碼確認單行、跨行的中括號清單都在第一個 `]` 收尾,清單之後的 `env:` 不會被當事件;逐行與對照表寫法沒動。沒有另外實跑,未判定。
- **流程拿掉建本機主線分支:** 讀碼看補查路徑上靠本機 `main`、`master` 的只有 `_trunk_ref` 的退路與 `_push_mainlines` 的 `@{upstream}` 候選。後者另有 `origin/HEAD`、`origin/main`、`origin/master`,沒看到讀到的東西會不同。沒有實跑流程那一步。
- **其他呼叫端情形:** 多個遠端與分離 HEAD 走 `origin` 或唯一的遠端。`origin/HEAD` 指到已刪分支時退回名字順序。以上是讀碼判斷,淺層複本與 git 逾時沒有另外實驗。

### 固定席與證據包
- **`lumos-cli-lifecycle`(re-inject 合約):** 這次修補沒動注入區段的處理,不影響。
- **`bound-tests-gate`、`guard-kill`、`lumos-cli-read`:** 沒動綁定測試的真跑、`guard kill` 的退出碼與 JSON、search 濾網,不影響。
- **`pitfalls-code-loop`:** 敏感路徑走 `_lens_trusted_ref`,受 F1 牽動;它另外併讀多個主線頂端,所以沒看到分級因此降低(讀碼)。
- **`專案檢查總表`、`code-loop 守衛 main-direct 盲區`:** 前者只牽到 `_ci_on_events` 的解析;後者的推送範圍算法沒改。
- **`測試執行器`:** 只加改考題,不影響。
- **只列名的其餘節點:** 修補沒碰它們的指令或帳本格式,沒看到影響。
- **新增殘留:** 沒有新增,這份修補差異沒有新的殘留索引或問答列。
- **證據包:** 0 筆,無可答。

臨時目錄已刪,repo 沒有改動。實驗中遠端一律用本機目錄加 clone、fetch 建,沒有推送任何東西。

最高等級:major
