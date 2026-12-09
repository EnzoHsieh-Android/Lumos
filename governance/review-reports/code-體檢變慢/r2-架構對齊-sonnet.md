severity: minor

## 結論

大體對齊。第一輪點的「另寫一套逐行讀審查帳」已改走共用核心 `_canary_ledger_rows`。批次問 git、單次呼叫內快取、掛在回傳函式上的入口、測試與筆記寫法,都跟鄰居同形。剩一條 minor:`_door_map` 是第三份「迴圈到規格閘留痕」的分組表。

## 三問

**1. 分層與依賴方向:對齊。**
- 新碼都放在同族函式旁邊,依賴方向沒變。
  - `_door_map` 與 `_door_for_loop` 在 `scripts/lumos:22971` 與 `:22984`。
  - `_ns_batch_diffs` 與 `_NS_DIFF_ARGS` 在 `:55599` 與 `:55610`,緊貼 `_ns_diff`。
- `_ns_batch_diffs` 走 `_ns_git`、再走 `_lens_git(data=)`(`:76401`)。這跟 `_ns_diff` 是同一條呼叫鏈,沒有跨層直呼。
- `_NS_DIFF_ARGS` 沿用既有的 `_DIFF_PIN_HUNK_ARGS`(`:55598`),旗標組仍只有一份。
- `_hay_has_def` 與 `def_names` 的形狀跟 `methods_for.profile_of` 一致。建索引的函式把入口掛在回傳函式上(`:26723`),判讀端用 `getattr(...)` 取(`:26738`、`:28021`、`:79917`),取不到就退回舊做法(`_hay_has_def` 在 `:16570`)。
- 讀審查帳的核心換成 `_canary_ledger_rows(path, errors="replace")`。這跟 `_spec_gate_ledger_index`(`:17698`)與 `_canary_ledger_scan` 同一條核心,對齊。

**2. 命名與錯誤處理:對齊。**
- 批次失敗一律回 `None`,「問成了但沒有差異」回空表。這跟 `_nodehome_cat_blobs`(`:54570`)的作法一致:git 失敗或輸出形狀對不上就回 `None`,呼叫端退回逐個問。
- 用到才建的快取用「空 list 當盒子」(`_s5_box`、`_doors_box`、`_n_tree`),跟 `warn_box`(`:29036`)同一寫法。
- 前綴沿用同族:`_ns_` 與 `_notelines_`(`_notelines_prefetch`)。
- 測試沿用 `check(名稱, 條件, 細節)` 與 `m.Path.read_text` 補丁的慣例。新增的 `m.Path.open` 補丁同形,而且有還原。

**3. 第二種做法:一條 minor、一條 ⚠。**

### F1 `_door_map` 是第三份「迴圈到規格閘留痕」的分組表
severity: minor
blocking: 否
引句:「規格閘留痕裡每條迴圈(NFC)最後一次判的門 {迴圈: 門};一次讀完整本審查帳。一次要查很多條迴圈的呼叫端(體檢)先拿這張表。」
- 同一個 S14 區段已經走過 `_spec_gate_latest_records(env)`(`:3643`)。它背後是 `_spec_gate_ledger_index`(`:17687`),也就是「迴圈(NFC)到留痕列」的現成索引,而且逐行核心跟 `_door_map` 同一支。
- `_door_map` 另外重開一次檔,自己重寫路徑、`kind == "spec-gate"` 篩選與 `nfc(...)` 分組。體檢因此在同一段裡讀兩次帳,各自分組一次。
- 次數不隨逃逸筆數成長,所以不影響效能,測試也守得住。
- 降為 minor 的理由:讀法已經收斂到共用核心,「最後一筆帶門的留痕」這個語意也跟 `_spec_gate_latest_records`(只取最後一筆留痕)不同,不能直接拿它的結果。
- 結構上仍多了一份分組,以後改帳的欄位或路徑要改兩處。
- file: `scripts/lumos:22971`、`scripts/lumos:17687`、`scripts/lumos:3643`

### ⚠ 交編排者:`_clause_bindings_for(get_index=...)` 收函式,鄰居收值
- 鄰居把「已讀好的表」當值傳:`_spec_gate_latest_records(env, index=None)`(`:17326`)與 `_door_for_loop(..., doors=None)`(`:22984`)都是。
- `get_index` 收「回索引的函式」。這是計劃〈做法〉寫明的設計:索引建不起來時要讓每一篇各自拿到錯。也有函式型參數先例(`methods_for`、`hay_for` 本來就是函式)。
- 專案沒有既有做法可對。我不硬判,不算進條數。

## 行為證據

**preserve:`_door_for_loop` 換讀法後,輸出不變。**
- 輸入:修前 `45287580` 與修後 `51cf22bc` 各載入,對八種審查帳內容各查迴圈 a、b、c 與「審查-ガ」。八種是:檔不存在、正常且沒帶門的留痕不蓋掉前面的、壞行加空行加非物件行、沒帶門、非 UTF-8 位元組、10 萬層巢狀行、NFD 迴圈名、CRLF 與 U+2028。
- 預期:兩版逐項相同,且不丟例外。
- 結果:修前與修後八種全部 SAME,沒有例外。
- 這證明這批輸入下行為相同,不是整體無回歸的保證。

**未驗範圍。**
- 沒重跑兩支新測試與真實 repo 的 `doctor` 逐位元組比對。
- 沒做改壞驗證。我只判對齊,不判正確性。
- repair 的五項原問題,我只從架構角度看程式與測試的寫法,沒重新翻紅。

不對齊共 1 條,其中 major 0 條(另有 1 條 ⚠ 交編排者,不計入)

臨時目錄已刪(`rm -rf /tmp/lumos-seat-work/code-體檢變慢/架構對齊-sonnet`),測試沒有紅,沒有留下 `gctl-run-*` 現場。
