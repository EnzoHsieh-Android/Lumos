severity: minor

### F1 雲端補查遇到標籤推送時,讀不到起點那一版的排除資料夾與原始碼集宣告
severity: minor
blocking: 否
file: `scripts/lumos:118230`
引句:「可信版本就是起點本身,不必再從本機有哪幾條分支猜哪條是主線」
依據: repro: 臨時專案的主線設定有 `choice.skip_dirs: app/src/dbg`,打一個指向新提交(不在任何分支)的標籤 `v1`;雲端式複本停在 `v1`、沒有本機主線分支;載入修前(c62e6a966)與修後(0dfb82804)兩版,各叫 `_choice_push_range(C, "000…0..<標籤提交>", ("origin","refs/tags/v1"), None, "ci")`,再叫 `_choice_skip_dirs_at(C, rng)`
```
main pre  起點 fb418d590e86 | skip_dirs=([('app','src','dbg')], [])
main post 起點 fb418d590e86 | skip_dirs=([], ['找不到主線(只認 main、master 與它們的 upstream),這次不讀 choice.skip_dirs、全挑'])
develop pre  起點 6f47919154bf | skip_dirs=([('app','src','dbg')], [])
develop post 起點 6f47919154bf | skip_dirs=([], ['找不到主線(只認 main、master 與它們的 upstream),這次不讀 choice.skip_dirs、全挑'])
```
歸因:這次修補造成。

- **哪條路**:`site="ci"` 遇到 `refs/tags/` 時不走 `_choice_ci_push_range`,走推送那條路,所以起點不會放進 `_TRUSTED_STARTS`。
- **壞在哪**:之後讀設定落到 `_mainline_ref`。雲端取出標籤時沒有本機 `main`、`master`,結果是 `no-mainline`。`skip_dirs` 與 `source_sets` 因此整個不讀,主線排除的資料夾在雲端照查,缺處置就紅。預設分支是 `main` 的一般專案也一樣。
- **方向與範圍**:只會多擋,不會少擋。只在標籤指到遠端分支上沒有的提交時發生(已經有的標籤直接判不適用)。
- **跟說明的落差**:計劃與 `Systems/規格閘` 寫「雲端讀的那一版就是範圍起點」,標籤這條不是;考題也沒有涵蓋標籤讀設定。

### 上一輪重大問題(甲組)是否收掉
- **部署遠端的 main 被當成主線(sec-F1)**:收掉了。同一案例是:分支拿掉平台宣告後推上部署遠端的 `main`,問 `_lens_trusted_ref(C, 分支提交)`。

```
deploy pre  reads gone(branch itself)
deploy post reads new(mainline)
deploy main reads new(mainline)
```

- **遠端名帶斜線、沒記預設分支時未推的提交、`master/wip`(cor-F1、sec-F2、cor-F3)**:沒有逐案重跑兩版。依據是下面的原文比對:出問題的 `_trusted_mainlines` 已刪,本機讀法回到主線版。
- **多個分岔點沒有考題(cor-F2)**:讀設定那條路已不再自己挑分岔點,同樣只靠原文比對確認。

### 其他查證結果(比對原文與讀碼,除註明外沒有實跑)
- **還原宣稱成立**:我把 4e8b5e58c 與修後版的 `_lens_trusted_ref`、`_trusted_decl_ref`、`_mainline_ref`、各組 `_TRUSTED_REF_WHY*`、`_EVIDENCE_PACK_RANGE_WHY` 抽出來 diff。唯一差異是 `if base in _TRUSTED_STARTS: return base, None` 那兩行。`declared_any` 的本機分支與主線版等價。
- **`_TRUSTED_STARTS` 會不會外溢**:只有 `_choice_ci_push_range` 放東西進去。本機推送前與記通過前的預判(`site="pass"`)都不走那裡。`choice-ci` 是一次一個程序。
- **放進去的是不是主線上的提交**:
  - 分支與合併請求:是跟主線候選的分岔點。
  - 推主線:是舊值,或跟其他主線候選的分岔點;強推主線且舊值不是祖先時是舊值,那是原本的主線頂端。
  - 起點是空樹:不放。
  - 淺複本:在放之前就擋掉。
  - SHA-256 版本庫、多個共同祖先:沒有看到這次修補新增的問題。
- **`declared_any` 改看 `_push_mainlines`**:推主線時會排除 `origin/main`,但雲端那個 ref 本來就等於被推的頂端,而頂端另外有看,所以結果跟修前相同。
- **考題 `_CKC_LAYOUTS`**:本機的擺法只套在本機複本,雲端複本一律是乾淨複製,只隨遠端的分支與預設分支變化。這符合雲端實況。我沒有重跑這些布局,也沒有找到具體的「改壞而測試照綠」。
- **說明**:README、技能說明、新專案總表、健檢那幾句與本機讀法一致,問題單也一致。除 F1 外沒看到寫得比實際好的地方。

### 固定席筆記與證據包
- `Systems/bound-tests-gate`、`Systems/pitfalls-code-loop`:合約綁的判定沒有改。敏感路徑讀哪一版的程式回到主線版,宣稱不受破壞。
- `Systems/lumos-cli-lifecycle`(re-inject)、`Systems/guard-kill`、`Systems/lumos-cli-read`(search):這次修補沒碰它們合約所在的函式,不影響。
- `Systems/專案檢查總表`、`Issues/code-loop守衛main-direct盲區`:`new_project.py` 只多了說明文字,判定狀態不變。
- `Systems/測試執行器`:只在既有分檔裡增改考題,不影響執行器。
- 其餘只列名的節點:判不影響,因為修補只動讀設定的版本與提示文字。
- **新增殘留**:沒有新增。修補沒有加索引或問答列,只新增一篇 Issue 筆記。
- **證據包**:0 筆。其中 `secret-scan` 是 `partial`,有 1 支檔太大或讀不到,沒掃到。

臨時目錄 `/tmp/lumos-seat-work/code-選擇點雲端補查/正確性-sonnet/` 已刪。repo 內沒有改任何檔。

最高等級:minor
