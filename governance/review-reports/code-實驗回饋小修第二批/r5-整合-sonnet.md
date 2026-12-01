severity: major

## I1 SKILL.md 步驟 5 的「輸出端統一編碼」還寫 ensure_ascii,跟修補後的程式相反
severity: major
blocking: 是
file: `skills/lumos-code-loop/SKILL.md:56`,對照 `scripts/lumos:24273`(`_json_text_escaped`)與 `scripts/lumos:39919` 起的 `cmd_seat_check`。

文件說 JSON 與帳檔用 `json.dumps` 預設的 ensure_ascii。程式已不這樣做:`--json` 與 `--ledger` 都走 `_json_text_escaped`。它是 `ensure_ascii=False` 加危險字元跳脫,中文照原樣。

這個修補就是為了改掉 ensure_ascii。計劃〈審計修正紀錄〉r4 寫「major 是 `--json` 與越界帳用 ensure_ascii 把中文全轉成 `\uXXXX`、跟專案慣例分家」。照 SKILL.md 做的下一個修補者,會重新做出被判 major 的那種寫法。

我用 `grep -rn "ensure_ascii" skills docs/lumos-toolchain-knowledge` 掃過,SKILL.md 這句是唯一仍把 ensure_ascii 當正確做法的地方,最小重現就是這條 grep。

引句:「JSON 與帳檔用 `json.dumps` 預設的 ensure_ascii、文字在 print 那一刻整行過 `_kill_esc`」

這句同時違反步驟 5 自己在上一句要求的「補防護工具先找既有」。建議改成「JSON 與帳檔用專案既有的 `_json_text_escaped`」。

## I2 計劃〈審計修正紀錄〉的 r3 條目沒標已被 r4 取代
severity: minor
blocking: 否
file: `docs/lumos-toolchain-knowledge/Projects/實驗回饋小修第二批_計劃.md:250`

r3 條目寫「`--json`、`--ledger` 用 ensure_ascii」,r4 條目(行 248)寫它已改成 `_json_text_escaped`。這是依時間倒序排的歷史紀錄,r4 條目就在上面,讀者不太會被騙。不過這份計劃的讀者主要是下一個 session 的 AI,r3 那句沒有標「後被 r4 取代」。

引句:「換形狀成三個寫出點統一編碼(`--json`、`--ledger` 用 ensure_ascii,文字整行 `_kill_esc`)」

## 逐項判讀(其餘一致)
- **計劃〈範圍〉2 的「驗證」條、S12 條款、預期值表**:
  - 與 `cmd_seat_check` 一致:`_json_text_escaped(indent=None)`、`_seat_check_line` 整行 `_kill_esc(hidden, wide)`、材料先判 `is_file`。
  - 計劃列的 `[test:]` 名稱全部能在 `scripts/test_lumos.py` 找到(逐一 grep,沒有 MISSING)。
- **〈天花板〉第 5、7 點**:與程式一致。程式沒有後綴比對,空樹縮寫只接到四個 `--diff` 指令。
- **Systems/design-loop**:新的 KEY(觀測 rc0、壞損與挑不到席 rc2)和 WHY(`_json_text_escaped` 單行、`_kill_esc(hidden, wide)`、FIFO 當讀不到)與程式一致,未發現殘留的舊說法。
- **規格閘、pitfalls-code-loop、test-guard**:這三篇新增的 WHY 與計劃範圍 1、3、4 對得上;逐行判斷、跨行漏報、空樹縮寫的敘述也與計劃的〈天花板〉一致。
- **`skills/lumos-project-notes/commands/03-寫回圖譜.md` 第 6 條**:現在是「改共用函式時守住每個呼叫端」,沒有任何編碼說法,所以沒有與 `_json_text_escaped` 衝突。
- **seat-check 的 help 與 docstring**:
  - argparse help 的「觀測 rc0/輸入壞損與挑不到席 rc2」、`--seat` 說明與程式一致。
  - docstring 已寫成 `_json_text_escaped` 加 `_seat_check_line`,與程式一致。
  - `skills/lumos-code-loop/reference.md:95`、`skills/lumos-design-loop/reference.md:517`、`skills/lumos-project-notes/commands/05-設計審查迴圈.md:20` 的 `--seat` 與 rc2 說法一致。
- **repo 其他舊說法**:
  - 在 `scripts/lumos`、`skills`、`docs/lumos-toolchain-knowledge` 搜尋「整份 ASCII」,沒有命中。
  - `ensure_ascii` 只剩 `json.dumps(..., ensure_ascii=False)` 的既有用法,另有 I1 與 I2 兩處。
- **圖譜固定席**:
  - 這份 diff 沒有破壞 design-loop、bound-tests-gate、guard-kill、lumos-cli-lifecycle、測試假綠形態、lumos-cli-read 這些節點宣稱的行為。
  - 理由:`cmd_seat_check` 與 `_dispatch_seat_elems` 的改動沒有碰這些節點的 ★INVARIANT★。我沒有逐一跑它們綁定的測試。
  - 殘留段寫「算不出來」(時間預算用完),我沒有自行重算。

臨時目錄沒有建立,不需刪除。

最嚴重 severity:major;blocking 共 1 條
