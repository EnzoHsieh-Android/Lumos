# code-實驗回饋小修第二批 r5 收貨紀錄

第四輪(上限後加開)仍有 1 條 major,使用者 2026-12-01 裁定「加開一輪」(cap-decision extra-round),回顧已更新到 r4。這是第五輪,照第四輪起的慣例含世界鏡頭。

## 修補配對案例(派工前列,給新席當待驗範圍;不是已修好的證明)

| 組 | 角色 | 待驗行為 | 出處 | 測試或 probe |
|---|---|---|---|---|
| G1 | repair | seat-check 的 `--json`(含 vacuous 那一處)與越界帳每一行都走 `_json_text_escaped(..., indent=None)`:中文照原樣、單行、控制字元與零寬與 U+2028/U+0085 與孤立代理字元換成 `\uXXXX`、讀回值相等、帳檔 splitlines 一行一筆 | r4 A1、G1、R1 | `t_seat_check_lone_surrogate`(三個寫出點各以 ensure_ascii、不跳脫、多行三種改壞,8 處全紅) |
| G2 | repair | 文字出口 `_seat_check_line` 用 `_kill_esc(line, hidden=True, wide=True)`,韓文填充字與標籤字元席名看得到 | r4 A2 | `t_seat_check_lone_surrogate` |
| G3 | repair | 材料是 FIFO、裝置檔、目錄時當讀不到,不卡住 | r4 E1 | `t_seat_check_lone_surrogate` 的 mkfifo 列 |
| G4 | repair | 改動清單讀位元組再解碼、路徑不 strip,檔名前後空白與 `\r` 保留 | r4 E2 | `t_small_change_skips_vendored` |
| G4 | preserve | 選擇點(`_sc_changed_files` 另一個呼叫端)不受影響 | 原有 | `-k choice_points` |
| G5 | repair | roster 印派工快照檔名的兩條提醒先 `_kill_esc`;編排者欄位只收白名單值,以測試釘住帶控制字元的編排者不被認 | r4 S1 | `t_roster_flat_without_auditor_skipped` |
| 文件 | repair | `_seat_check_materials` 註解、計劃〈範圍〉1 與 2、Systems/design-loop WHY 改成新說法 | r4 G2、I1、I2 | `lumos lint` |

實作者自承一處未以改壞驗證:roster 編排者那一行不加跳脫(白名單限制使跳脫無從觀察),改以前提測試守。

## r5 席報告收貨(八席同輪收齊才落地,從逐字稿存)

正確性席完成通知分多則,取最長、以 `severity:` 開頭的那則。七席與世界鏡頭沒有讀上一輪報告。

| id | 席 | 等級 | 重現 | 歸因 |
|---|---|---|---|---|
| I1 | 整合 | major | HIT:讀 `skills/lumos-code-loop/SKILL.md` 步驟 5,仍寫「JSON 與帳檔用 `json.dumps` 預設的 ensure_ascii」,與 r4 修補後的 `_json_text_escaped` 相反 | 兩輪之間把跑滿回顧的 changes 寫進手冊那個提交,照 r3 做法寫,不是 r4 程式修補造成 |
| I2 | 整合 | minor | HIT:讀計劃〈審計修正紀錄〉r3 條目,沒標 ensure_ascii 已被 r4 取代 | r4 修補沒回頭標舊紀錄 |
| G2 | 通才 | minor | HIT:讀 `t_seat_check_lone_surrogate` docstring 與標籤仍寫「全是 ASCII」,斷言已改成中文照原樣 | r4 修補改了斷言沒改說明 |
| G1 | 通才 | minor | HIT:讀 lint-new 工具副本跳過走 `_posix_norm`,它對檔名 `.strip()` | 原有 |
| E1 | 邊界 | minor | HIT:讀 seat-check 讀報告檔、派工單、`--ledger`、roster 讀快照,都沒判一般檔 | 原有(r4 只修材料那一處) |
| E2 | 邊界 | minor | HIT:讀 `_sc_changed_files` 以 `errors="replace"` 解碼 | r4 修補(改讀位元組)帶進來 |
| E3 | 邊界 | minor | HIT:讀材料涵蓋判斷,`.` 正規化後是所有路徑的前綴 | 原有 |
| S1 | 資安 | minor | HIT:讀 `_json_text_escaped` 只跳脫 `_PATH_SPECIAL_CATS`;`_kill_esc(hidden=True, wide=True)` 另處理 U+FE0F、私用區 | r4 修補選了既有函式,範圍較窄 |

正確性、資源、架構對齊、世界四席 clean。

## 處置(使用者 2026-12-01 裁「改文件就收」)

- 折入:I1(手冊句子改成 `_json_text_escaped` 與 `_kill_esc(hidden=True, wide=True)`)、I2(計劃 r3 紀錄標明被 r4 取代)、G2(測試說明與標籤改成現況);只改字串,提交 c1ec096a1,`-k t_seat_check_lone_surrogate` 29 過 0 敗。
- 放行:E1、E2、E3、G1、S1,都只在非常態輸入(FIFO、非 UTF-8 檔名、材料寫根目錄、檔名帶前後空白、少見隱形字元)出現,延後到 [[Issues/seat-check與lint-new放行的五條邊界小問題]]。
- 不再開第六輪。

## 修補因果

上一輪修補造成的:E2、G2、I2、S1。I1 來自兩輪之間的手冊提交(不是程式修補)。E1、E3、G1 原有。
