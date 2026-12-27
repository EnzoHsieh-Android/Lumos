severity: clean

架構對齊三問都對齊,沒有要列的發現。

## 第 1 問:分層與依賴方向 — 對齊

- **新函式放的區段**:跟鄰居一致。
  - 規則判定放在 `_pq_*` 區(`scripts/lumos:16225-16299`),併進既有的單一入口 `_pq_rule_problems`(`scripts/lumos:16301`)。寫入指令、lint、規格閘、推送前仍走同一支,沒有另開一條判定路徑。
  - 原話讀法放在 `_so_*` 區(`_so_handed`,`scripts/lumos:20686`),沿用 `_so_quote_section` / `_so_quote_rows`,沒有另寫解析器。
  - 規格閘那一段抽成 `_spec_gate_handed`(`scripts/lumos:19210`),掛在 `_spec_gate_pending` 底下。
- **跨區呼叫**:`_pq_*` 現在會呼叫 `_so_handed`、`_so_flat`、`_so_show`、`_SD_FULL`、`_door_one_way_hits`。這是單一檔案裡重用既有函式,我沒看到專案有禁止這個方向的分層規則。
- **掃危險詞**:每行的幾份寫法抽成 `_door_line_scans`(`scripts/lumos:16849`),門掃描和新的 `_pq_stop_words` 共用,沒有複製一份正規化。

## 第 2 問:命名與錯誤處理 — 對齊

- **前綴**:`_PQ_*`、`_pq_*`、`_so_*`、`_spec_gate_*` 都照所在區的慣例。測試是 `t_handed_*`、輔助函式是 `_hd_*`,分檔名與檔頭照 `scripts/lumos_tests/test_need_quotes.py:1-6` 的寫法。
- **寫入被擋**:仍丟 `ValueError`、尾巴寫「檔案沒動」,走 `_pq_commit`(`scripts/lumos:43436`)。
- **回傳形狀**:`_pq_handed_quote` 回 `(值, None)` 或 `(值或 None, 原因)`,同區常見寫法。
- **規格閘**:擋下回 1、沒事回 None,印 `✗` 再附可照抄的指令,跟 `_spec_gate_pending`(`scripts/lumos:19223`)與 `_spec_gate_sources_part`(`scripts/lumos:18018`)一致。
- **出處報告**:`handed_error` 有值才進 JSON,跟 `decision_problems` 同樣做法;人讀版警告用 `⚠`,跟 `_so_print_items`(`scripts/lumos:21974`)一致。
- **長文截斷**:「…(共 N 字,看計劃)」沿用 `_sd_restate_text`(`scripts/lumos:23063`)的寫法。

## 第 3 問:有沒有第二種做法 — 沒有

- **新狀態與欄位**:加進既有的 `PQ_STATUSES`、`_PQ_KEYS`,兩支寫入指令只多一個 `--undo`(`scripts/lumos:43463`)。
- **原話標頭**:在既有 `_SO_QHEAD_PAT` 多接一段分支。「問的是」沿用 `_SD_ASKED`。
- **補充危險詞表**:`_PQ_STOP_PAT` 是新的一張表,但我搜「清空、銷毀、抹除」沒找到同功能的既有詞表。不併進風險分類表的理由寫在註解與 `Systems/lumos-cli-write`。
- **測試寫法**:`_HdRepo` 這種 context manager 類別有先例(`scripts/lumos_tests/test_063_drift_m1.py:14` 的 `_M1Home`);行程內呼叫加 `redirect_stdout` 也是鄰居常用寫法。

不對齊共 0 條,其中 major 0 條。

## 兩處還沒人看過的修補
1. **對照測試改成人讀版整份比**:對。新寫法比較整份行序列(拿掉那三行後要跟原本相等,且剛好多 3 行),比原本用「不在舊集合裡的行」篩選更嚴,寫法仍是同檔的 `check` 慣例。這是讀碼判斷,沒跑測試。
2. **手冊補「五題扣掉已交給 AI 的就沒題可問時加 `--all`」**:對。`--all` 是既有旗標(`_so_print_rest`,`scripts/lumos:21966`),補的句子跟計劃〈已知限制〉同一段說法一致。

## 固定席筆記:會不會破壞它
- **`lumos-cli-read`(search 預設排除 superseded)**:不會,沒動搜尋。
- **`design-loop`(處置閘第五步、條款綁定)**:不會,沒動條款解析與處置閘。
- **`bound-tests-gate`**:不會,沒動 `code-loop check`。
- **`guard-kill`(rc 與 JSON 合約)**:不會,沒動。
- **`lumos-cli-lifecycle`(re-inject 保留區塊外內容)**:不會,沒動。
- **`測試假綠形態`**:不會。新測試有前置斷言,例如 S8 先確認舊讀法拿得掉、S6 先確認工具清單有題可比。
- **`pitfalls-code-loop`**:不會。`pitfalls --stage` 只是多列交給 AI 的題。
- **`測試執行器`**:不影響,新分檔照既有命名規則。
- **只列名的其餘節點**:沒有逐篇開。

## 看了哪些、沒驗到什麼
- **看了**:`r1-pack.patch` 裡主程式與新測試檔的部分、`r1-unseen.patch`、`templates.md` 的 7.6 節,以及上面引到的鄰居函式。
- **沒看**:`r1-snapshot.patch` 整份沒讀。`.lumos/lint-waivers.json` 那 23 筆放行不在架構對齊範圍,沒檢查。
- **沒跑**:任何測試都沒跑。沒建臨時目錄,所以沒有東西要刪。

最高等級:clean
