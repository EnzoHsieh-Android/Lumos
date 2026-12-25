severity: major

## F1 席位收貨檢查:派工單或席報告本身沒取出時,裡面提到的別的迴圈證據不會補

severity: major
blocking: 是
引句:「says.append(Path(getattr(args, dest)).read_text(encoding="utf-8", errors="replace"))」
file: `scripts/lumos:117124`
依據: repro: `python3.14 scripts/lumos seat-check governance/review-reports/code-clause-bindings-b/r1-單reviewer-sonnet.md --dispatch governance/review-reports/code-clause-bindings-b/r1-dispatch.json --seat 單reviewer-sonnet --json`,在沒取出證據的複本裡連跑兩次
```
第一次:[證據補取] 27 份 …
  "out_of_scope_skipped": true, "unreadable": ["governance/review-reports/code-clause-bindings/r3-intake.md"]   rc=0
第二次:[證據補取] 27 份 …
  "out_of_scope_skipped": false, "unreadable": []   rc=0
```
1. 輸入是 repo 裡現有的派工單。它的 `materials` 列了另一個迴圈的 `code-clause-bindings/r3-intake.md`。
2. `_evidence_fetch` 先讀 `texts` 指到的檔,之後才呼叫 `tree.fetch`。派工單本身就在證據資料夾裡、還沒取出,`read_text` 丟 `OSError` 後被 `pass` 吞掉。
3. 接著只靠參數路徑補了派工單自己那個迴圈。派工單內文提到的另一個迴圈沒有補。
4. 結果是材料讀不到、出界判定整段跳過,離開碼仍是 0。這跟完整工作樹的答案不同,而且是安靜變鬆,違反 S6 與 S9。
5. 席報告本身沒取出時走同一段程式。派工單放在證據資料夾是常態,不是邊角情況。
6. S9 的測試把報告放在暫存目錄、派工單放在 `keep/k.txt`,兩者都在磁碟上,所以抓不到。
7. 修法方向:先把參數路徑指到的證據補回來,再讀 `texts`,然後補第二輪。

## F2 記審查帳的行數硬擋,在瘦身版會安靜放行並寫進只能追加的帳

severity: major
blocking: 是
引句:「"canary record": {"loop": "loop"},」
file: `scripts/lumos:29862`
依據: repro: 兩個相同的小 repo(一個完整、一個稀疏)。`aa/r1-snapshot.patch` 有 3000 行,`aa/r1-dispatch.json` 的 `materials` 只列 `bb/r3-intake.md`(1 行)。執行 `lumos canary record none --loop aa --round r1 --auditor s1-sonnet --scope-lines 3000`
```
完整版:擋下:--scope-lines 填 3000 是整份審查材料的行數,但派工單只給 s1-sonnet 這一席下面這幾份…  rc=2
稀疏版:[證據補取] 2 份 …(只補了 aa)
        提醒:這輪要審的東西有 3000 行,超過建議的軟上限 1800 行 …
稀疏版加上 --severity clean --findings 0 --report …:✓ 這筆審查結果(none)記下來了  rc=0
帳列:"scope_lines": 3000, "scope_oversize": true
```
1. `canary record` 只登記 `loop`,會補同名資料夾,以及帳列與判定檔提到的資料夾。派工單 `materials` 的內容不在掃描範圍內。
2. `_scope_lines_dispatch_block` 讀 `materials`。別的迴圈那份沒取出時,`_newline_count` 回 `None`。
3. 這支函式的規則是「有一份讀不到就放行」,所以 `any(k is None …)` 直接回 `None`,硬擋消失。
4. 第一輪還沒有任何帳列時一定中。材料跨迴圈是現有的用法,例如 `code-clause-bindings-b/r1-dispatch.json`。
5. 帳寫了改不掉,這正是那道擋存在的理由。
6. 修法方向:指名迴圈時,也掃該迴圈資料夾裡 `r*-dispatch*.json` 的內容(要在資料夾補回來之後掃)。或讓 `_newline_count` 對沒取出的檔改讀索引。

## F3 掃讀取函式的守衛測試看不到經由輔助函式讀證據的寫法,F2 就這樣漏掉

severity: major
blocking: 是
引句:「主程式新寫一支碰證據路徑的函式:在同一支測試檔的函式名單寫明它靠什麼不會漏。」
file: `scripts/lumos_tests/test_evidence_sparse.py:694`
依據: repro: 從測試檔取出 `_evsp_reader_functions`,對現在的主程式原文,以及「原文加一支用 `_retro_dir` 讀別的迴圈的新函式」各跑一次
```
_scope_lines_dispatch_block 在名單裡? False;_roster_dispatch_entries 在名單裡? False
new reader detected: []
```
1. 掃描只認函式裡直接寫出的 `review-reports` 字面,或 `report_path`、`snapshot_path`、`intake_path` 三個欄名。
2. 具體改壞:新增 `def cmd_new_reader(root): return [p.read_text() for p in _retro_dir(root,'other').iterdir()]`。測試照綠。
3. 現成的例子是 F2 的 `_scope_lines_dispatch_block`。它經 `_retro_dir` 組路徑、讀 `materials`,從沒進過名單,也就沒人寫過它靠什麼不會漏。
4. 筆記與計劃把這道測試當成「新程式繞過共用入口會被擋」的保證,實際上擋不到最常見的寫法,因為主程式本來就有組路徑的輔助函式。
5. 修法方向:把呼叫 `_retro_dir`、`_fr_loop_dirs` 等回傳證據路徑的函式也算成讀取者。

## 證據包逐筆判讀

- 誤報: Eb67ca222e0db 理由:只是複雜度提示,沒有行為問題。
- 誤報: E3506760ea913 理由:補取的量受迴圈數與檔數限制,沒找到可感的效能問題。
- 誤報: E0b6483d54831 理由:併發類在本 repo 判範圍外,`_EVIDENCE_RC` 是單一指令程序內的全域值。
- E(py-eventloop)與 E(py-external)(Efd5da2dd1c6e、E876b46d7022a):表態的 na 我同意,沒有事件迴圈,也沒有新增網路呼叫。

## 固定席筆記

- **lumos-cli-read**(search 排除 superseded):不影響,search 登記為不需要,濾網沒改。
- **design-loop**(處置閘):判定邏輯沒改;`loop status` 與 `loop next` 會先補取。跨迴圈材料的缺口見 F2。
- **guard-kill**(離開碼與 `--json` 純度):不影響,擋下時走標準錯誤、離開碼 2,在指令執行之前。
- **bound-tests-gate**:不影響,`code-loop check` 的紅綠判定沒改,擋下時回 1。
- **lumos-cli-lifecycle**(re-inject 保留手寫內容):不影響,只把新模組加進工具清單。
- **pitfalls-code-loop、loop-convergence-recording**:`canary record` 受 F2 影響,其他沒看到。
- **vendored 測試套件假紅**:新模組已進工具清單;沒有在消費端實跑。
- **只列名的其餘節點**:沒有逐篇打開。

## 鏡頭補充

- **be-api-compat**:完整工作樹的輸出與離開碼在這次看的路徑上沒有改變。
- **be-authz**:沒有端點,不適用。
- **損壞情境**:另外試過讓目標資料夾唯讀,使 `sparse-checkout add` 寫檔失敗。指令有擋下,檔仍標成沒取出,改回權限後重跑補得回來,沒有問題。
- **沒做的事**:沒有跑任何測試子集,以上重現都是直接跑指令或抽函式執行。自己的暫存目錄已刪。

最高等級:major
結束
