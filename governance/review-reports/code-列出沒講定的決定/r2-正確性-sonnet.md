severity: minor

## 三問

**①修補要解的問題真的解了嗎?** 解了。我用同一組輸入跑修前版(`01d8a6b1b76f`)與修後版,看「列完清單、再 `git add` 或提交」之後指紋變不變。
- 先未暫存、後暫存。修前:`42b1202c…` 變成 `1e5c741c…`,也就是會誤報「照舊版列的」。修後:兩邊都是 `42b1202c…`。
- 另一組含刪檔、純改名、改名加改動、CRLF、無結尾換行、中文加空白檔名、空檔、新檔,各跑「未追蹤、暫存、提交後用 tip」三種狀態。修前版有 2 種指紋,修後版只有 1 種。
- 端到端用 `spec-origin`,先列清單、再暫存、再提交。修前:`staged stale: True`、`committed stale: True`。修後:全部 False。
- 改名後真的又改過內容,仍會印「這份是照舊版列的」。這個對照組在 `t_spec_decisions_stale` 裡也是綠的。

**②修補處的正常、錯誤與相鄰路徑還成立嗎?** 成立。
- `choice-layer --part` 與收判讀結果:`_choice_layer_json`、`_choice_layer_print_part` 的訊息與修前逐字相同(`(共 N 份)` 加 `;重跑…`),清單檔形狀驗證沒變。
- 推送閘那份清單:`_choice_human_lines` 只有 `choice-points` 在呼叫,推送閘走的是 `_choice_push_ask_lines`,沒有 `merge` 參數。`_ask_rank` 的排序值跟修前的元組逐項相同。
- 在 repo 裡跑,19 條 `spec_decisions_choice_points`、3 條 `spec_decisions_push_unchanged`、4 條 `choice_layer_template_parts` 都綠。
- 我的複本因為缺依賴檔,`choice_layer_partial_record` 等 6 條紅。修前版同樣紅,所以是環境造成的,不是這份改動。

**③新發現的案例,修前修後各是什麼?** 見 F1 到 F3,三條都是原本就有的。

## 發現

### F1 `--record` 收到太深的 JSON 會印堆疊、不是講原因
severity: minor
blocking: no
引句:「items = _choice_layer_load_result(path) if lst and lst["plan"] == rel else None」
依據: repro: 對 `--record` 交一個 20 萬層的 `[[[…]]]`
```
deep rc=1  RecursionError: Stack overflow (used 16352 kB) while decoding a JSON array from a unicode string
```
- 輸入:結果檔是 `"["*200000 + "]"*200000`。
- 路徑:`_sd_handed_in` 呼叫共用的 `_choice_layer_load_result`,它只攔 `OSError`、`ValueError`、`UnicodeDecodeError`。`RecursionError` 不是 `ValueError`,所以不會被攔。
- 結果:整支指令印堆疊,rc 1。這個 rc 跟「收了一部分」撞號。
- 對照:同一份新碼裡的 `_sd_load` 有攔 `RecursionError`,只有收件這條漏了。
- 歸因:原本就有。共用函式沒動,是新呼叫端繼承了。修前版同一函式一樣沒攔。

### F2 結果檔字串裡有單獨的代理字元,通過全部核對後在寫檔時崩掉
severity: minor
blocking: no
引句:「_n, why = _note_audit_write_verdict(rr, doc, dirname=_SD_DIR, max_bytes=_SD_DOC_MAX, name=name)」
依據: repro: `--record` 交 `situation` 含 `\ud800` 的一筆
```
rc=1
  File ".../lumos", line 20951, in _sd_record
    _n, why = _note_audit_write_verdict(rr, doc, dirname=_SD_DIR, max_bytes=_SD_DOC_MAX, name=name)
  File ".../lumos", line 70320, in _note_audit_write_verdict
    size = len(body.encode("utf-8"))
UnicodeEncodeError: 'utf-8' codec can't encode character '\ud800' in position 288: surrogates not allowed
```
- 輸入:其他欄位都合格,`situation` 是 `"空的時\ud800候"`。
- 路徑:`_sd_shape` 與 `_sd_check` 都放行,到 `_note_audit_write_verdict` 的 `body.encode("utf-8")` 才崩。
- 結果:印堆疊、rc 1,清單檔沒寫。rc 1 的契約是「收了一部分」,實際一筆都沒存。沒有毀資料。
- 歸因:原本就有。寫檔函式是共用的,新的 `_sd_record` 是第一個把答題 AI 的任意字串送進去的呼叫端。修前版也沒有收件前的字元檢查。

### F3 `choice-points` 查舊範圍時,「照舊版列的」可能被誤判,決定因此不併進存活
severity: minor
⚠(只在合併過主線的分支上成立,只降級成一行提示、不改檢查結果)
blocking: no
引句:「rep = _so_report(env, rel, (env.vault / rel).read_text(encoding="utf-8-sig"), tip=at_sha)」
依據: repro: 在 `feat` 提交含清單的改動後,main 前進一個提交,`feat` 再合進 main,然後用 `_sd_changes` 比兩種起點
```
base(HEAD) 7cc29895  base(tip) 9abb23f9  main 7cc29895  c1 093be7dd
HEAD-base stale? True ['app/src/main/java/x/Menu.kt', 'other.kt']
tip-base stale? False ['app/src/main/java/x/Menu.kt']
```
- 輸入:`choice-points --diff <舊範圍>` 或 `--branch`,而 HEAD 比那個範圍的頂端新,中間合進過主線新提交。
- 路徑:`_so_report` 的 `base` 一律是 `_lens_default_base(rr, deadline=…)`,用的是 HEAD,不是 `tip`。`tip` 只被傳給 `_sd_stale` 當比對終點。
- 結果:起點用新的主線、終點用舊提交,差異裡多出主線新增的 `other.kt`,指紋不同。於是印「這份是照舊版列的…不拿它跟存活併題」,`v["files"]` 變 None,決定不跟存活併題。
- 歸因:原本就有。修前版 `_so_report` 已經有 `tip` 參數,也是同樣的算法。修補沒碰這段。
- ⚠ 我沒有在 `choice-points` 指令層級重現,只在 `_sd_changes` 層級重現。我也只重現了「少併題」,沒有看到錯併。

## 其他走過、沒找到問題的地方
- 空清單:收下,印請人看一眼的提示。
- 一筆與上限:`alts` 與 `quotes` 各 5 個、單欄 600 字、一次 201 筆,都照規格退,不會崩。
- 引句核對:全形半形、少一字、引到不存在的 Q 都會退。
- 收第二次:同編號補交會併起來,換編號會留下已回答的題,較舊的編號會被擋。
- 位置:未追蹤的新檔、純改名、刪檔、中文與空白檔名、空檔,都能出指紋。純改名的檔在 skipped 裡顯示成 `a/a/Ren.kt b/a/Ren2.kt` 這種合併字串(修前版一樣),是不影響行為的顯示問題。
- `--answer`:實測把含 `>`、`[S1]`、`<!--`、反引號、換行的情況字串寫回。計劃其他內容(`## 備註` 裡的 `[S9]`、`|`、註解)逐字不變,只多 Q2 三行,且〈問的是〉那一行已換成全形。
- 大 diff:300 檔、各 1500 行的材料 4.8 秒,清單檔 35 MB,收件 1.7 秒,報告 2.6 秒,`--part` 1.6 秒。
- 新舊互讀:`_sd_load`、`_sd_row_ok` 對手改或壞檔會退回「當成沒列過」並印原因。
- 清理:我的測試複本留下的 5 個 `gctl-run-*` 與我的工作資料夾都已刪掉。

## 固定席
- `Systems/lumos-cli-read.md`:不會受影響。這份改動不碰 `search` 的過濾。
- `Systems/guard-kill.md`:不會受影響。改動不碰 `guard kill` 的離開碼與 JSON 輸出。
- `Systems/pitfalls-code-loop.md`、`Systems/loop-convergence-recording.md`:不會受影響。
- `Systems/bound-tests-gate.md`:不會受影響,只多了綁定測試的名單。
- `Systems/design-loop.md`:不會受影響。只多了一條讓設計審迴圈提示的路徑,處置閘第五步沒變。
- `Systems/lumos-cli-lifecycle.md`:不會受影響。re-inject 沒動。
- `Systems/測試假綠形態.md`:不會受影響。
- 其餘「只列名」的節點(`reversibility-governance-ledger`、`check-t-sentinel`、`測試執行器`、`lumos-refcheck`、`節點範圍與索引守衛`、`doctor-irreversible-hint`、`arch-alignment-lens`、`授權與歸屬`、`test-quality-handbook`、`check-r-guard`、`lumos-deinit`、`cochange-guard`、`canary-audit`、三篇 slim 安裝卸載、以及列出的 Projects 計劃):依標題判斷不受影響。例外是 `Projects/推播附一句重點_計劃` 與 `Projects/規格閘不把不做節的詞算進風險_計劃`。前者因為推送閘會多印一行提醒,後者因為規格閘摘要後多一句提示,都有被間接影響的可能,但沒有任何判定或回傳碼改變。

最高等級:minor。三條都是原本就有、只在邊角輸入才出現的問題,而修補要解的「改名後誤報又改過」確實解了。

主要檔案:
- `/Users/enzo/orca/workspaces/lumos-toolchain/sauger/scripts/lumos`(`_sd_changes`、`_sd_record`、`_so_report`、`_choice_layer_load_result`)
- `/Users/enzo/orca/workspaces/lumos-toolchain/sauger/scripts/test_lumos.py`(`t_spec_decisions_*`)
