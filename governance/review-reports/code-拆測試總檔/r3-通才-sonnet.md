severity: minor

## F1 入口本身撞衝突時，carry 不再事先擋下落在入口的新測試
severity: minor
blocking: 否
依據: repro: `python3.14 probe.py`(在 clone 根目錄跑；腳本步驟見下方敘述)
```
== after(2c4d90c8)
rc 1
⚠ 兩邊改到同一段,要人解:scripts/test_lumos.py
✓ 搬進 scripts/lumos_tests/test_001_a.py
✓ 搬進 scripts/lumos_tests/test_002_c.py
✓ 搬進 governance/anchor-baseline.json
entry has stray: True
== before(646ff807)
rc 1
✗ 測試 t_stray 會落在入口,入口不放測試;重跑 carry 加 --new-file <主題>,...
--- 人手解掉標記、git add 之後,修後版本跑 carry --check ---
check rc 1
✗ 測試 t_stray 會落在入口,入口不放測試;重跑 carry 加 --new-file <主題>,...
```
引句:「# 入口自己留著衝突標記,讀不懂:解完之後 --check 會再看一次」

- **位置**：`scripts/suite_split.py:278-283` 的 `_entry_strays`，呼叫點在 `:406`。
- **輸入**：舊分支改了入口的 `main()`，同時在 `main()` 後面加了 `def t_stray()`。主線也改了 `main()` 的同一行。
- **路徑**：合出來的入口帶衝突標記，`units()` 丟 `SplitError`，`_entry_strays` 回空清單，carry 照樣寫檔。
- **代價**：使用者先手解衝突，跑 `--check` 才被告知要 `git merge --abort` 重來，手解的內容白做。修前是一個檔都不動就擋下。`--check` 仍抓得到，所以不會默默放行，除非使用者沒跑它。
- **重現步驟**：用測試檔的 `_ts_old_branch(...)`，主線端把 `return 0` 改成 `return 9`；`merge --abort` 後在分支的 `main()` 後插入 `t_stray`，提交，再 `merge main`，跑 `carry`。
- **修法方向**：解析不了時，對衝突標記切出的「分支那一側」另行解析。
- **歸因**：有證據的修復回歸。同一案例用兩版 `suite_split.py` 跑，結果如上。

## F2 簽章資料夾裡有名為 `.json` 的雜檔時，核可從此一直失敗
severity: minor
blocking: 否
依據: repro: `python3.14 probe2.py`(臨時 repo 放 `governance/anchors/scripts/.json`，連跑兩次核可再驗簽)
```
== after
approve rc 2 擋下:這個檔名不能拿來寫簽章(會寫到 governance/anchors 外面,或寫法沒整理過):scripts/
approve rc 2 擋下:(同上)
verify rc 1 ... 簽章 governance/anchors/scripts/ 讀不懂(可能還有合併衝突標記)
== before
approve rc 0 ⚠ 不再把關:scripts/(檔不見了;留一份墓碑)
verify rc 0
```
引句:「if _anchor_name_unsafe(rel) or not q.resolve().is_relative_to(top):」

- **位置**：`scripts/lumos:48080`，呼叫端是 `:48130-48135` 的 `retired`。
- **路徑**：`bad` 的鍵是 `scripts/`，進了 `retired`；新增的名字檢查丟 `SuitePartsError`。這時前面的 `signed` 簽章已經寫出去了。
- **代價**：訊息印的是 `scripts/`，沒指出要刪的實際檔案。觸發要有人或工具放出這種怪檔名，機會很低。
- **修法方向**：`retired` 裡不合格的名字，在寫任何檔之前就指名實際簽章檔路徑擋下。
- **歸因**：有證據的修復回歸。同一案例用兩版 `scripts/lumos` 跑，結果如上。

## 修補三問

**① 原問題的修復有沒有行為證據：有。** 我把各支實作檔單獨換回 646ff807 版，配修後的測試逐支跑；修後版本這九支全綠。

| 測試 | 修前結果 | 判讀 |
|---|---|---|
| `t_tsplit_known_hook_message` | 紅 3 條 | 簽章撞衝突或不見時被說成沒登記 |
| `t_tsplit_prepush_unsaved_signature` | 紅 2 條 | 查不出來時又記了通過；git 警告被當成有改動 |
| `t_tsplit_parts_force_split` | 紅 1 條 | 空殼分檔資料夾被當成有分檔 |
| `t_tsplit_old_list_bad_names` | 例外(surrogates not allowed) | 壞檔名讓程式噴錯 |
| `t_tsplit_carry_old_branch` | 紅 2 條 | `merge --abort` 報 not uptodate |
| `t_tsplit_carry_writes_checked` | 紅 1 條 | 字串裡的假測試被擋 |
| `t_tsplit_carry_leftover_markers` | 紅 1 條 | 主程式撞衝突時噴錯誤堆疊 |
| `t_tsplit_big_file_in_pieces` | 紅 1 條 | 同一份內容重複解析 |
| `t_tsplit_replay_reads_names` | 紅 1 條 | 拆過之後入口的名字沒進對照表 |

**② 正常、錯誤與相鄰路徑是否仍成立（以下是我跑過的案例）：**
- 真 repo 的 clone 上 `anchor verify` 通過，17 支簽章一致。
- 真切一次：142 個分檔、5,262 支測試、8,413 個單位，`verify` 通過，與 Verification 筆記寫的數字一致。
- 沒有衝突的 carry 後立刻 `merge --abort`：修後 rc 0、工作目錄乾淨；修前 rc 128。
- `merge_replay.py --until 2026-12-23T12:00`：兩版輸出相同（116、112、88、42）。
- 不成立的兩處就是 F1、F2。

**③ 新發現在兩版的結果：** 見 F1、F2，兩條都是修前正常、修後出現。

**未驗範圍：**
- 沒跑整套測試。
- 沒有重跑 Verification 筆記寫的「拿掉 15 道、改寫 8 道」。
- 掛鉤在 git 失敗時第二次呼叫 `git status` 取錯誤訊息，只讀碼，沒另造暫時性失敗。

## 棧別表態與證據包

- **py-eventloop、py-parallel、py-external**：修補沒有新增 async、並行或網路呼叫，表態成立。
- **py-memory**：`units` 加了無上限快取，跑完即結束的命令列程式可接受。記憶體峰值數字我沒有量。
- **py-hotpath**：`t_tsplit_big_file_in_pieces` 修後綠，加了「不解析第二次」的斷言，換回舊版會紅。
- 誤報: E1be9a7926f64 理由:這是複雜度提示，指不出會做錯的行為。
- 資安掃描那一項證據包標示沒有檢查。

## 固定席

- **anchor-integrity**：不破壞。把關範圍沒有變窄：分檔資料夾只有雜檔才不算有分檔；掛鉤名單改成「該簽的加簽過的」後，多出的掛鉤仍會擋。新增的兩條 PITFALL 與行為相符。F2 是怪檔名下的可用性問題，方向偏嚴。
- **bound-tests-gate**：不影響。修補沒碰 `code-loop check` 跑合約測試的邏輯。
- **code-loop守衛main-direct盲區**：不影響。`pre-push` 只改簽名檔有沒有提交這一段。
- **lumos-cli-lifecycle**：不影響。re-inject 與安裝路徑沒有改。
- **lumos-cli-read**：不影響。search 的濾網沒有改。
- **guard-kill**：兩條合約不影響，修補沒碰 `guard kill` 的離開碼與 JSON 輸出。
- **測試執行器**：不影響。入口的分檔載入規則沒改；修補只改 `_anchor_is_split` 用到的主程式那一側判斷。
- **pitfalls-code-loop**：不影響。分級邏輯沒改。
- **只列名的其他節點**：修補動到的是驗簽、推送掛鉤一段、切檔工具與重演工具，沒看到牽動它們的行為。這一組沒有逐篇開讀。
- **新增殘留**：沒有看到。`docs/.ledger` 與 `docs/.governance-log.jsonl` 在版本 2c4d90c8 搜不到 `residual-ask`，`governance/residual-index.json` 不存在。所以沒有問答可比對換編號、改字重問，或第二個代理是不是另一個。

我的臨時目錄已用指定的字面指令刪除。原 repo 的 `git status` 多了一個未追蹤的 `docs/.ledger/kill/20261224T152329472970Z-69d257f8.jsonl`，開場的狀態快照裡沒有。我沒有在原 repo 目錄下過會寫檔的指令，來源未查，請編排者確認。

最高等級：minor（F1、F2）。
