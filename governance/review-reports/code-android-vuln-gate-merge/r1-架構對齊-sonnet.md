severity: major

## F1 合併後的範本讓我方自己的考題 `t_edge_ci_shapes` 翻紅
severity: major
blocking: 是
位置: `configs/new-project/ci/head.yml:13`;`scripts/lumos_tests/test_check_edges.py` 的 `t_edge_ci_shapes`(約 977–979 行)
引句:「timeout-minutes: 75   # 後面的選擇點補查自己最多 20 分鐘、Android 官方檢查最多 15 分鐘,要留得下它們」
依據: 在複本裡跑 `python3.14 scripts/test_lumos.py -k t_edge_ci_shapes`。
- 合併結果 1b7cfb8a3:`✗ 工作時限有寫,扣掉只提示那一步還有 30 分鐘給會擋的  None <re.Match ... '\n        timeout-minutes: 20\n'>`,3 passed, 1 failed。
- 接之前的 65f878948:4 passed, 0 failed。

說明:
- **直接原因**:考題用 `timeout-minutes: (\d+)\n` 抓整個工作的上限,數字後面必須直接換行。我方原本那行沒有註解,合併時接上主線的行尾註解後就抓不到,`job` 變成 `None`。這是手動解衝突造成的,推上去 CI 會紅。
- **第二個問題**:考題的 `hint` 抓的是檔裡第一個步驟層級的 `timeout-minutes`。主線的「選擇點補查」(20 分)排在 Android 那步之前,所以現在抓到的是 20,不是官方檢查的 15。只修行尾註解的話,考題會轉綠,但量錯了步驟。
- **建議**:工作上限的式子容許行尾註解;`hint` 限定在「Android 官方檢查四條」那一步的文字裡找。這支考題檔有簽章,改了要重簽。

## F2 合起來的 75 分鐘沒有考題守,降到 50 兩邊的判準照樣成立
severity: minor
blocking: 否
位置: `scripts/lumos_tests/test_choice_cloud.py` 的 `t_choice_ci_wired`(約 914–916 行);`test_check_edges.py` 的 `t_edge_ci_shapes`
引句:「整個工作的上限是 75 分鐘:原本的 30 分鐘、選擇點補查最多 20 分鐘、這一步最多 15 分鐘」
依據: 我把 `ci_text(("kotlin",))` 裡的工作上限換成 75 和 50(去掉行尾註解),照兩支考題的式子各算一次:
```
75 edge: True hint matched 20 choice: True
50 edge: True hint matched 20 choice: True
```
說明: 主線那支只要求「上限 ≥ 20+30」。我方那支只扣一個步驟上限,而且抓到的是 20。計劃寫的合約是 30+20+15(另加 10 分鐘餘裕),沒有任何一處把兩個步驟一起扣。建議在修 F1 時改成「工作上限 − 選擇點上限 − 官方檢查上限 ≥ 30」。

## F3 主線的選擇點補查計劃仍寫範本工作上限是 60 分鐘
severity: minor
blocking: 否
位置: `docs/lumos-toolchain-knowledge/Projects/選擇點雲端補查_計劃.md:121`
引句:「timeout-minutes: 60   # 最後的選擇點補查自己最多 20 分鐘」
依據: `grep` 圖譜得到第 121 行:「新專案範本整個工作的上限跟著放寬到 60 分鐘,不然前面的建置與測試用久了,先被砍的是整個工作。」實際範本現在是 75。
說明: 新值與理由只記在我方的 Android 計劃。建議在那一行後面補一句「2027-01-01 接線後合成 75」,並連到 Android 計劃。

## 查過、沒發現問題的部分
- **兩邊改動有沒有掉或重複**:用 `git merge-tree --merge-base=a8e352cd8 0e87f13b2 65f878948` 重做一次合併,再跟 1b7cfb8a3 比。差異只落在五個衝突檔與計劃筆記的三行補記;五處解法兩邊內容都在。除 `governance/` 外沒有衝突記號。
- **重複定義**:`scripts/lumos`、`new_project.py`、`merge_pr.py` 沒有因合併多出同名的頂層定義;考題分檔之間也沒有 `t_`/`_` 函式撞名。
- **流程檔**:C#、Kotlin、兩者三種組合都能用 YAML 讀入,每個 `run` 過 `bash -n`,`FROM` 在使用前已設,工作上限都是 75,步驟順序合理。
- **`_ci_state`**:我用假的專案物件跑了三種技術棧 × 有/沒宣告 × 閘 block/warn/off/未設 × 流程檔齊全/空的。要求的項目都符合預期。「有宣告才要選擇點補查」「閘開著才要漏洞與起點檢查步驟」兩個條件互不干擾。
- **簽章與筆記**:`lumos anchor verify` 顯示 224 個檔與簽章一致。計劃、專案檢查總表、測試執行器三篇 `lumos lint` 都是 0 問題。
- **手冊**:07 手冊寫 `tail` 是六道檢查,跟 `tail.yml` 一致。

## 沒涵蓋的
- **凍結材料沒有逐字讀完**:801 行的輸出被截斷,我只看到開頭預覽。內容改用 git 三方比對與 merge-tree 差異核對,程式與衝突處看過原文;我方功能的大段內容沒有逐行讀。
- **考題實跑範圍**:
  - `-k t_edge_ci`:12 過 1 紅,紅的就是 F1。
  - `-k t_edge_newproj`:113 過 0 紅。
  - `-k t_newproj_ci`、`-k t_choice_ci`:排隊超過 5 分鐘(排第 8、9),我停掉了,沒跑到。
  - `merge_pr`、`csharp_starter`、`gradle_vuln` 相關考題與整套測試:沒跑。
- **沒有實跑的環境**:流程檔沒有在 GitHub Actions 上跑過;`merge_pr` 遇到主線新增的「選擇點補查」步驟時的行為也沒實跑。

## 收尾(給派工的人)
- 我的臨時檔都在 `/private/tmp/lumos-seat-work/code-android-vuln-gate-merge/`。
- 紅掉的考題另外在 `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/` 下留了 `gctl-run-*` 現場。確定是我的有 `gctl-run-nu_po6g7`;背景那次跑紅可能還有一個。那個資料夾裡有很多別人的同名目錄,請不要整批刪。
- 主工作樹沒有改動;`git status` 仍只有開工時就在的兩項未追蹤檔。
