severity: minor

## F1 入口本身撞衝突時,carry 不再預先擋「測試落在入口」,先寫檔,解完衝突後才叫人整個放棄重來
severity: minor
blocking: 否
依據: repro: `python3.14 repro.py`(用 repo 的 `_ts_old_branch` 造現場:分支在 `main()` 後面加 `t_stray`,主線改 `mkvault` 同一行;同一案例跑修前、修後的 `suite_split.py`)
```
===== BEFORE 646ff807d
 $ carry carry -> rc 1
✗ 測試 t_stray 會落在入口,入口不放測試;重跑 carry 加 --new-file <主題>,…
===== AFTER 2c4d90c8e
 $ carry carry -> rc 1
⚠ 兩邊改到同一段,要人解:scripts/test_lumos.py
✓ 搬進 scripts/lumos_tests/test_001_a.py
…
解完衝突標記、git add 之後跑:python3.14 scripts/suite_split.py carry --check。要放棄就 git merge --abort
t_stray in entry: True
 $ carry carry --check -> rc 1
✗ 測試 t_stray 會落在入口,…(已經搬過了就先 git merge --abort 再合併一次)
```
引句:「except SplitError:      # 入口自己留著衝突標記,讀不懂:解完之後 --check 會再看一次」

- **位置**:file: `scripts/suite_split.py:275`,`_entry_strays`。
- **走到哪一行**:入口有衝突時,`units(result[ENTRY])` 讀到衝突標記丟 `SplitError`,函式回空清單。`cmd_carry` 的 `clash` 分支只靠這一支把關,所以照樣寫檔。修前用逐行比對,有衝突標記也認得出 `def t_stray`,一個檔都不動。
- **後果**:使用者照指示手解完衝突,`carry --check` 才說要 `git merge --abort` 重來,手解的內容白做。沒照手冊跑 `--check` 的話,`t_stray` 會留在入口提交進去。
- **測試沒守到**:`t_tsplit_carry_writes_checked` 的「別檔另外撞到」撞的是分檔 `test_001_a.py`,沒有撞入口的案例。
- **歸因**:有證據的修復回歸,兩版查證命令與結果如上。
- **嚴重度理由**:`--check` 仍擋得下,repo 內容沒有損壞,所以列 minor。

## F2 手冊最後一步只 `git add governance`,核可留下的治理帳沒有提交
severity: minor
blocking: 否
依據: file: `skills/lumos-project-notes/commands/04-自檢與健康.md:47`
引句:「git add governance && git commit」

- **重現**:在複本真切一次(142 個分檔、5262 支測試),拆檔前分支加一支測試、改一行後接主線,照手冊跑 `carry`、`carry --check`、`anchor approve`、`git add governance && git commit`。
- **結果**:提交成功、`anchor verify` 通過,但 `git status --porcelain` 還有 `?? docs/.ledger/governance/…jsonl`。其中一份是合併後那次核可寫的,另一份是分支上先前那次核可用 `commit -a` 時沒帶到的。
- **後果**:照抄手冊,這次代跑核可的紀錄會留在工作目錄,沒進版控。
- **歸因**:有證據的原有漏查。修補差異沒改這幾行;我只在修後版本走過,沒跑修前版本。

## 三問

### ① 原問題的修復效果有沒有行為證據
- 我在修後版本跑了九支配對測試,全綠:
  - `t_tsplit_carry_old_branch`
  - `t_tsplit_known_hook_message`
  - `t_tsplit_prepush_unsaved_signature`
  - `t_tsplit_old_list_bad_names`
  - `t_tsplit_parts_force_split`
  - `t_tsplit_carry_writes_checked`
  - `t_tsplit_carry_leftover_markers`
  - `t_tsplit_replay_reads_names`
  - `t_tsplit_big_file_in_pieces`
- 再逐項把修補改回舊寫法或拿掉,守它的測試 11 項全部翻紅:

| 改壞的地方 | 守它的測試 |
|---|---|
| 拿掉索引刷新 | `carry_old_branch` |
| 不接 `SyntaxError` | `carry_leftover_markers` |
| 拿掉檔名「整理後要一樣」的判斷 | `old_list_bad_names` |
| 拿掉寫簽章前的檔名檢查 | `old_list_bad_names` |
| 分檔判定退回只看資料夾在不在 | `parts_force_split` |
| 分檔資料夾有怪東西時改回「沒有分檔」 | `parts_force_split` |
| 重演工具不把入口放進對照表 | `replay_reads_names` |
| 拿掉掛鉤處置提示 | `known_hook_message` |
| 掛鉤名單退回只拿簽過的 | `known_hook_message` |
| 拿掉解析快取 | `big_file_in_pieces` |
| 推送掛鉤把標準錯誤混回標準輸出 | `prepush_unsaved_signature` |

- 這是「在修後版本改回去」的證據,不是在 `646ff807d` 上逐支跑新測試。

### ② 正常、錯誤與相鄰路徑是否仍成立
- **成立的**:上面那條端到端流程(單邊衝突、`--new-file`)走得通。入口的簽章檔也撞衝突時,`anchor approve` 會重寫它,`git add governance` 即解掉。
- **新測試檔不需要家**:`scripts/lumos_tests/test_*.py` 被判成測試檔,不會被「每支檔有家」擋。
- **筆記**:本次改的三篇 `lumos lint` 都 0 問題。
- **不成立的**:入口撞衝突加上入口有新測試這條,見 F1。
- **未驗**:
  - 端到端只走了無需手解的分支(`carry` 回 0)。需手解的路徑只在小型複本上走過。
  - 沒有推送、沒有跑整套、沒有驗線上檢查。
  - Verification 筆記的「8,413 個單位」與「改壞 15 道、改寫 8 道」沒核對。

### ③ 同一案例修前修後
F1 跑了兩版,修前擋下且不寫檔,修後寫檔。F2 只跑修後。不對整體下「無回歸」保證。

## 棧別表態
- **`py-hotpath satisfied`**:拿掉快取後 `t_tsplit_big_file_in_pieces` 翻紅,背書成立。
- **`py-memory`**:峰值數字未驗。我只量到 `split` 約 360MB,沒量 `carry`。
- **`py-parallel`、`py-external`、`py-eventloop`**:修補差異沒有引入相反的東西。

## 固定席
- **`Systems/bound-tests-gate`、`Systems/guard-kill`、`Systems/lumos-cli-lifecycle`、`Systems/lumos-cli-read`**:不影響。本輪修補沒動綁定測試的執行、殺傷力的離開碼與 JSON 輸出、CLAUDE.md 重注入、搜尋濾網。
- **`Systems/anchor-integrity`**:不破壞。名單改成「該簽的加簽過的」後,壞掉或不見的簽章照樣擋,多出的掛鉤照樣指名。處置提示移出機讀輸出。分檔資料夾有不認得的東西時仍走嚴的那種模式。
- **`Issues/code-loop守衛main-direct盲區`**:不影響。推送掛鉤只改了「簽名檔有沒有提交」那一段,沒動分支與主線判定。
- **`Systems/測試執行器`**:不影響。修補沒動載入器與挑測試。
- **`Systems/pitfalls-code-loop`**:不影響。修補沒動分級與審查迴圈。
- **只列名的其餘節點**:修補差異沒碰它們管的行為,沒有逐篇展開讀。
- **殘留題**:派工段寫「算不出來」,我自己查。`837ae9342..2c4d90c8e` 沒有改到 `governance/residual-index.json` 或 `docs/.governance-log.jsonl`,筆記差異裡「殘留」一詞 0 筆。所以沒有新增殘留問答,也就沒有換編號重問或第二代理可比對。

## 清理
我自己那一層 `/tmp/lumos-seat-work/code-拆測試總檔/整合-sonnet` 已刪。

改壞測試那幾次翻紅時,測試執行器在 `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/` 留了 11 個 `gctl-run-*` 現場。它們在我那一層之外,派工詞不准刪,請編排者處理。名稱尾碼:`a2lasuys`、`_cehbxo_`、`92zitrmr`、`j4qnwhub`、`cwt5m31q`、`c6289zxv`、`cwemfazq`、`hhdm2q3o`、`8dvhwfro`、`zg92cngp`、`i586ap03`。

(整份最高等級同檔首,兩條發現都不擋)
