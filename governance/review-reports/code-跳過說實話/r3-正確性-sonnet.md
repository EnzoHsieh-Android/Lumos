severity: major

修補本身我找不到會判錯的輸入。唯一的重大發現是新的對照式測試漏掉一個具體改壞。

### F1 列檔指令拿掉中文路徑設定,跳過紀錄的測試全綠,正常提交卻被記成跳過
severity: major
blocking: 是
引句:「CHANGED="$(git -c core.quotePath=off diff --name-only "$_base" HEAD)"」
依據: repro: 把 `scripts/` 複製到自己的實驗夾,將上面那行的 `-c core.quotePath=off` 拿掉。然後做兩件事:①跑 `python3.14 scripts/test_lumos.py -k t_skip_`;②在拋棄式 repo 正常提交 `new.py` 加 `docs/x-knowledge/中文筆記.md`。

```
① 改壞版:320 passed, 0 failed(其中 t_skip_rule_same_as_precommit 單跑 61 passed)
② new zh: precommit=PASS (normal rows=0)   ← 原版掛鉤
   mut zh: precommit=PASS (normal rows=1)   ← 改壞版:正常放行的提交被記成跳過
```

1. 拿掉設定後,中文筆記路徑會印成帶引號的八進位寫法。
2. `grep "^${GRAPH_ROOT}/.*\.md$"` 因此比不到,程式檔照列,正常提交就進了跳過帳。
3. 這個 repo 的筆記檔名大多是中文,所以這是必要行為。
4. 新測試的十五種提交內容全是英文檔名,`test_skip_record.py` 裡也沒有中文筆記路徑。
5. 這一輪新增的規則行寫「列檔要跟提交前掛鉤用同一個指令」,並綁定這支測試,但指令改得不一樣時它抓不到。
6. 建議在 `_SR_MIXES` 加一種「程式加中文檔名的筆記」。

歸因:有證據的原有漏查。修前 927fee39c 的掛鉤同樣靠 `-c core.quotePath=off`(第 82 行,`diff-tree`)。測試這次只增不減,修前也沒有中文筆記路徑的案例。現行兩版掛鉤本身行為正確,改壞版我只在修後那版跑過。其他測試檔我只用 grep 查過提到提交後掛鉤的地方,沒看到中文筆記的現場,沒有整套跑。

### 三問

**① 兩個原問題有沒有修好:有。** 修前(927fee39c)與修後(9466822de)的掛鉤各跑一次:

| 情境 | 修前 | 修後 |
|---|---|---|
| 正常提交把程式檔改名成非程式檔(12 種 git 設定裡除 orderFile 外的 11 種) | 放行卻記 1 筆 | 放行,0 筆 |
| 只提交指定路徑的改名(`git commit -- 舊 新`) | 1 筆 | 0 筆 |
| 修改合併提交、加程式、沒有記號、`--no-verify` | 0 筆 | 1 筆 |

「修改上一筆時改名」我沒有另寫情境,由 `t_skip_rule_same_as_precommit` 涵蓋,它在現行版本通過。

**② 相鄰路徑:以下修後的結果都跟提交前檢查一致。**
- 提交方式:`git commit -- 路徑`、`-o`、`-a`、`--amend -- 路徑`。
- 歷史形狀:孤兒分支、淺層複本修改上一筆、互動式變基停下時修改、還原衝突後自己提交、新工作樹第一次就修改。
- git 設定:`diff.noprefix`、`diff.external`、`diff.relative`、`color.ui`、`core.quotePath`、`log.showSignature`、`diff.renames=copies`、`diff.ignoreSubmodules`、`diff.renameLimit`、`diff.autoRefreshIndex`。子模組本身沒有建現場。
- `diff.orderFile` 指到不存在的檔時,`git commit` 自己就失敗,走不到提交後掛鉤。
- `/bin/bash` 3.2 在 `set -u` 下展開空陣列不會出錯,所以合併收尾沒有程式檔時不會安靜離開。

從子資料夾提交、挑揀衝突沒有另外手動跑。兩支掛鉤開頭都先 `cd` 到根目錄,挑揀衝突在 `t_skip_marker_only_real_commits` 裡有案例。

**③ 新發現的案例在兩版的結果**
- F1:兩版掛鉤本身都不會誤記,缺的是測試。
- 順帶看到一個極邊角的情況,不列為發現,也與這次修補無關。游離 HEAD 上,同一秒做 `git commit --amend --no-edit` 且內容不變時,提交編號相同,操作紀錄不新增一行。掛鉤讀到上一筆的 `commit: x`,會把上一筆跳過過的內容再記一次。兩版結果相同,都多記 1 筆。

**對照式測試的標準答案:** 是真的。它另造一份現場實跑提交前檢查,再用「有沒有被擋下」決定跳過該不該記。弱點只在情境清單,見 F1。

**文件:** 技能手冊 08、治理帳那篇筆記、計劃的範圍與已知限制,跟我跑到的行為一致。

### 固定席筆記
- **reversibility-governance-ledger**:新增的規則行與改寫的 WHY 符合程式行為。它綁的測試有 F1 的缺口。
- **測試假綠形態**(翻紅前要先證明現場成立):新測試有前置斷言,也驗了兩種標準答案都出現過,沒有破壞這條合約。
- **code-loop 守衛盲區事故、bound-tests-gate、pitfalls-code-loop、loop-convergence-recording**:這次修補沒改推送前掛鉤與 `scripts/lumos`,不受影響。
- **測試執行器、lumos-cli-read**:沒改執行器與查詢指令,不受影響。
- **只列名的其餘節點**:修補只動提交後掛鉤的列檔、對應測試與文件,我沒有逐篇開讀,不對它們下結論。

實驗資料夾已用派工詞給的指令刪除。repo 裡的未追蹤檔是開工前就有的,我沒有動。
