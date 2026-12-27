severity: clean

兩處沒人看過的修補都是對的,八個角度也沒有找到講得出具體失敗情境的缺陷。

**看了哪些**
- 材料:`r1-unseen.patch` 全部。`r1-pack.patch` 的主程式、分檔測試、手冊、現況筆記段落,超長的輸出分段讀。
- 計劃:`docs/lumos-toolchain-knowledge/Projects/交給AI決定的回答_計劃.md`。
- 主程式周邊:讀原話那一族(`_so_quote_head`、`_so_quote_rows`、`_so_quote_section`、`_so_quotes`、`_so_handed`)、舉證依據(`_so_basis_atoms`)、寫回原話的取號、待決問題的寫入、健檢、規格閘、推送前提醒、`pitfalls --stage`、`spec-origin` 人讀與機讀輸出。
- 沒讀 `r1-snapshot.patch` 的其餘部分,也沒讀任何席報告、intake、cap-retro、fix.json。

**跑了什麼**
- 包鎖跑 `python3.14 scripts/test_lumos.py -k t_handed`:98 passed, 0 failed。
- 跑完 `git status` 只有原本就在的未追蹤資料夾 `governance/review-reports/code-delegate-answer-high/`。
- 我沒有建自己的臨時目錄,所以沒有東西要刪。

**各角度查到的重點**
- **刪除的主線行**:每一行都有對應的替換行。
  - `_door_keyword_hits` 抽出 `_door_line_scans`,運算式相同。
  - `_so_gate_line` 的 `bare` 改看 `rep["quotes"]`,比原本只多排除交給 AI 的那幾筆,跟 S4 一致。
  - `_so_print` 的 `why` 多一個優先分支,其他分支的順序沒變。
  - 原話標頭的錯誤提示保留「同意」那一支。
- **呼叫端**
  - 原話取號(`_so_write_answers`)用正規式掃原文,不經 `_so_quotes`,所以濾掉交給 AI 的原話不會造成撞號。
  - `_pq_rule_problems` 新增的 `handed` 參數,寫入、健檢、`_pq_handed` 三個呼叫端都有傳。
  - `_pq_settled` 沒改,護欄的 `question_refs` 照舊算沒結。
- **重用、簡化、效率**:`_so_handed` 在一次 `spec-origin` 裡會重複解析幾次,只是單一計劃檔的小成本,不列。

**沒驗到什麼**
- 沒做改壞翻紅,沒跑整套測試,沒跑 ruff。
- 沒實際拿舊版主程式讀新計劃;S8 只靠現有測試模擬。
- 門掃描釘值註解裡「16 萬行逐一比對」的說法沒有重做,只比對了抽出前後的運算式。

**兩處沒人看過的修補**
1. **對照測試改成人讀版整份比:對。** 現在要求「拿掉交給 AI 那三行後,跟原本逐行相等,而且剛好多三行」,舊寫法只看新增行、抓不到少掉的行。找不到標題行時走前兩個條件就短路,不會索引越界。它只比了 `--all` 的輸出,沒比預設輸出,我不認為這構成缺口。
2. **手冊補「扣掉已交給 AI 的沒題可問時加 `--all`」:對。** 照 `_so_print_rest`,不帶 `--all` 時其餘的題只印題數與展開指令,帶了才逐題印,手冊與計劃〈已知限制〉的說法都跟實際一致。

**固定席筆記:這份改動會不會破壞它**
- **`lumos-cli-read`(search 排除 superseded)**:不會,沒碰 search。
- **`design-loop`(處置閘第五步、條款綁測試)**:不會,沒改處置閘;新計劃的條款照格式寫。
- **`bound-tests-gate`、`guard-kill`**:不會,兩者的程式路徑都沒改。
- **`lumos-cli-lifecycle`(re-inject 只覆蓋 sentinel 之間)**:不會,沒碰注入。
- **`pitfalls-code-loop`**:不會;`--stage` 只是多列一種狀態,`--diff` 沒變。
- **`測試假綠形態`(翻紅釘要有前置斷言)**:沒看到違反;S6、S8 都有前置斷言,但我沒有逐支做還原翻紅。
- **`lumos-cli-write`、`測試執行器`**:前者的新規則與程式一致;後者不受影響,新分檔的測試照關鍵字跑得到。

最高等級:clean
