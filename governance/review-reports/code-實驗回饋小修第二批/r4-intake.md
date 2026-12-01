# code-實驗回饋小修第二批 r4 收貨紀錄

第三輪到上限仍有 major,編排者依使用者 2026-12-01 無人值守授權裁定加開一輪(cap-decision extra-round),跑滿回顧已記(cap-retro.json,查方向結論 change-direction;換方向由編排者依同一授權確認,改的是在哪一層編碼,不改功能範圍)。第四輪起照慣例多派一席世界鏡頭。

## 修補配對案例(派工前列,給新席當待驗範圍;不是已修好的證明)

| 組 | 角色 | 待驗行為 | 出處 | 測試或 probe |
|---|---|---|---|---|
| G1 | repair | seat-check 的值原樣放進輸出物件,只在寫出點統一編碼:`--json` 與 `--ledger` 用 `json.dumps` 預設 ensure_ascii、文字輸出經 `_seat_check_line` 整行 `_kill_esc`;陣列或物件裡的孤立代理字元、U+2028、控制字元在三條路都不崩、帳檔一行一筆 | r3 I1、G1、E1、S1、G2、C2、C3 | `t_seat_check_lone_surrogate`(編排者交代每一處寫出點都個別改壞驗證,實作回報 11 處全紅) |
| G1 | preserve | JSON 與帳讀回來的值與原值相等;含孤立代理字元的材料路徑照收 | 舊計劃異常派工單回報輸入錯誤做法 1 | `t_s1_seat_check_surrogateescape_dispatch` |
| G2 | repair | 共用形狀函式只依形狀切;seats 不是陣列時 seat-check 回 rc2(不論頂層有沒有 auditor) | r3 C1、A1 | `t_seat_check_seats_unmatched_rc2` |
| G2 | preserve | roster 對頂層 auditor 加空或非陣列 seats 整份算一席;沒有 auditor 的扁平派工單照舊跳過 | 計劃 S10 | `t_roster_flat_without_auditor_skipped` |
| G3 | repair | 錨點清單的 anchors 是數字或布林時當讀不到 | r3 E2 | `t_small_change_skips_vendored` |
| G4 | repair | 改動清單收得下檔名含 TAB 的檔,新增 `scripts/hooks/a<TAB>b.py` 照點名裁判檔 | r3 E3 | `t_small_change_skips_vendored` |
| G4 | preserve | 選擇點(`_sc_changed_files` 的另一個呼叫端)行為不變 | 原有 | `-k choice_points` |
| G5 | repair | roster 印席名的四行先 `_kill_esc` | r3 E4 | `t_roster_flat_without_auditor_skipped` |

## r4 席報告收貨(八席同輪收齊才落地,從逐字稿存)

正確性席最後一則訊息是補充說明,完整報告取它前一則(檔首 `severity: clean` 那則)。架構對齊席報告少檔首檔級行,用 `report-normalize --write` 補(只補檔級行=最高值,不改內容)。quote-check:架構對齊、邊界、整合、通才、資安全錨定;正確性、世界 clean 沒有引句;資源席 R1 的引句用反引號而非「」,工具抓不到,由下表重現撈回。七席與世界鏡頭沒有讀上一輪報告。

| id | 席 | 等級 | 重現 | 歸因 |
|---|---|---|---|---|
| A1 | 架構對齊 | major | HIT:席位實跑 `seat-check --json` 中文席名與引句全成 `\uXXXX`;讀 `_json_text_escaped`(既有、中文照原樣、只跳脫控制與孤立代理等字元,`--json` 輸出多處用它),主線 seat-check 是 `ensure_ascii=False` | 上一輪修補(G1)選了預設 ensure_ascii,沒先搜專案既有同功能函式 |
| A2 | 架構對齊 | minor | HIT:讀 `_secinv_show`、`_lens_visible` 用 `_kill_esc(..., hidden=True, wide=True)`,`_seat_check_line` 只用預設參數 | 同上 |
| G1 | 通才 | minor | HIT:同 A1(材料 `材料.md` 的 `--json`、帳檔都成跳脫碼) | 同 A1 |
| R1 | 資源 | minor | HIT:席位實測中文 `--json` 2.47MB→4.90MB、帳檔 3.40MB→6.16MB | 同 A1 |
| G2 | 通才 | minor | HIT:讀 `_seat_check_materials` 註解仍寫逐欄位 `_kill_esc` | 上一輪修補沒改註解 |
| I2 | 整合 | minor | HIT:同 G2 | 同 G2 |
| I1 | 整合 | minor | HIT:讀計劃〈範圍〉1 末句「`_sc_changed_files` 本身不改」 | 上一輪修補(E3)改了它 |
| S1 | 資安 | minor | HIT:讀 `_roster_dispatch_entries` 印 `{f.name}`、`_roster_observe` 印編排者欄位未跳脫 | 原有 |
| E1 | 邊界 | minor | HIT:席位實跑材料是 FIFO 時卡住 | 原有(主線也卡) |
| E2 | 邊界 | minor | HIT:席位實跑檔名前後空白與 `\r` 被 `.strip()` 與文字模式改寫 | 原有(`.strip()` 不在這次 diff) |

正確性、世界兩席 clean。世界鏡頭四面(輸出編碼、numstat -z 規格、Robolectric、空樹與縮寫)都對照官方規格或原始碼判一致。

## 處置(待人裁)

這是第三輪到上限後加開的第四輪,仍有 1 條 major(A1)。編排者先前向使用者說明「第四輪若仍有 major 就停下交人裁」,所以載體帳(處置集合)等使用者裁定後再記:加開第五輪折入 A1(建議:`--json` 改 `_json_text_escaped`、帳檔照專案慣例中文原樣加換行類字元跳脫、`_seat_check_line` 帶 hidden 與 wide、改註解與計劃措辭),或接受風險放行。其餘九條 minor 隨同處置。
