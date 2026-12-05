severity: minor

整份 diff 逐 hunk 讀完。資源面(子程序、時間預算、記憶體)沒有比 minor 更重的發現。我跑了 `python3.14 scripts/test_lumos.py -k sgfix`,結果 34 passed、0 failed,共約 23 秒。

## R1 new 多個 --code 混有「非找不到」的理由時,先 return、找不到的那批沒印出
severity: minor
blocking: 否
file: `scripts/lumos`(`cmd_new` 的 `for c in code` 迴圈,約 36396–36408 行)
1. 輸入是 `lumos new system X --code app/Fee.kt --code src`。第一個是找不到,先進 `missing` 並 continue。第二個是目錄,理由代碼是 `dir`,落到 `if err:` 直接 `return 2`。
2. 結果:`missing` 那批沒印,也沒有重下指令。使用者改完目錄那一項,下一次才看到 Fee.kt 找不到。這與「一次講完」的設計意圖不一致。
3. 我沒實際跑這個輸入,只做了程式碼走讀,所以降為 minor。

引句:「        if err and kind == "missing":   # 找不到的先收齊,一次講完、印一行拿掉它們的重下指令(規格閘四個卡點修補_計劃 範圍 1)」

## 本案資源鏡頭(查了沒報)
- **`_gate_event_or_warn` 的成本**:
  - 只在 `greens` 非空且沒有相符留痕的那條擋下分支寫一筆。
  - 走 `_gate_event`:一次 `git rev-parse HEAD`,再用 `O_APPEND` 附加一行。這條路不讀整本帳。
  - 版控帳寫入只讀帳尾一個位元組(`_ledger_tail_needs_newline` 的 `lseek`)。
  - 寫失敗只在 stderr 印一行警告,不改回傳 1。沒有重試迴圈。
  - `_sp_run_text` 沒設逾時,但它是既有函式,其他閘也這樣用,不是這次新增的風險。
  - 單筆事件內容有上限:`greens` 串接後截 300 字。
- **帳會變長**:每擋一次就記一筆 `hard` 事件,不去重。測試 ⑤ 明寫接受這一點,是計劃的設計。同一份計劃反覆擋下才會變長。
- **工作目錄髒的判斷不受影響**:記在 `docs/.governance-log.jsonl`,屬於簿記檔,`_dirty_non_bookkeeping` 會扣掉它。
- **`_about_code_path_kind` 帶很多 --code**:
  - 每支各做一次 `resolve` 加逐層 `os.listdir`,總量是 O(支數 × 路徑深度),沒有二次方工作。
  - `missing` 是 list、`gone` 是 set,`c not in gone` 是 O(1)。
  - 重下指令一行長度與 `--code` 數成正比,屬輸出量。
  - 這段沒有子程序,也沒有逾時問題。
- **子程序、鎖與例外**:`_append_about_code_value` 在 `cmd_append` 外層寫入鎖之內呼叫,所有路徑只 `return`,沒有提早離開卻漏放鎖的問題。`env.notes.get(rel)` 回 None 已處理(`_n is not None`)。`lint` 的呼叫端(13069 行)仍用二元組,簽名相容。
- **新測試的暫存與時間**:
  - 單支最久 8.5 秒,四支共約 21 秒。每支 `run(...)` 開一個子程序。
  - 暫存沿用既有的 `mkvault().parent.parent / "<固定名>"` 寫法,全檔已有 119 處,測試跑完後我的 TMPDIR 底下沒留東西。
  - 這是既有慣例,不是這份 diff 新引入的問題。

## 固定席筆記
本次沒有附固定席節點(鏡頭計算超時),不需逐條答。粗看對圖譜合約的影響:
- 範圍 1 只改訊息與回傳元組。`_about_code_path` 預設回傳不變,lint 呼叫端不受影響。
- 範圍 4 只加提示字串與一筆分支內的記帳,不改判定。

## manifest 判定(1 條)
- source `lint:ruff`,scripts/test_lumos.py 新增註解含 EN DASH(「S1–S3」):誤報,不是真隱患。
  - ruff 的 RUF003 字面上會報這個字元。
  - 同一支檔裡既有的註解已有同樣寫法(例如 128727、129586 行的 `S1–S3`)。我用 `ruff --select RUF003` 對 scripts/test_lumos.py 跑,整檔有 122 筆,所以不是新增類型。
  - 專案的 `lumos lint-new --diff` 已跑過,rc0、狀態 clean。

最嚴重 severity:minor;blocking 共 0 條
