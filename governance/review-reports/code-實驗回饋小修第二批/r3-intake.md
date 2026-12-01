# code-實驗回饋小修第二批 r3 收貨紀錄

## 修補配對案例(派工前列,給新席當待驗範圍;不是已修好的證明)

| 組 | 角色 | 待驗行為 | 出處 | 測試或 probe |
|---|---|---|---|---|
| G1 | repair | seat-check 的席名、lens、round、材料路徑、unreported、unreadable、resolved、出界引句、錯誤訊息,在組進文字、`--json`、`--ledger` 前先 `_kill_esc`;含孤立代理字元或控制字元時三條路都不崩、帳檔每行是合法 JSON | r2 A1、C1、C2、G1、S1、E1 | `t_seat_check_lone_surrogate`(出界引句與 resolved 兩處沒有個別改壞驗證,請特別看) |
| G1 | preserve | 挑席、讀材料、比對引句仍用原字串;含孤立代理字元的材料路徑照收 | 舊計劃異常派工單回報輸入錯誤做法 1 | `t_s1_seat_check_surrogateescape_dispatch`、`-k seat_check` |
| G2 | repair | 只有 seats 是非空陣列才優先於頂層 auditor;空陣列、null、非陣列照主線整份算一席 | r2 G2 | `t_roster_flat_without_auditor_skipped` |
| G2 | preserve | 沒有 auditor 的扁平派工單照舊跳過;seat-check 對空 seats 照舊 vacuous | 計劃 S10、S5 | `-k roster`、`-k seat_check` |
| G3 | repair | 派工單、錨點清單是超深巢狀 JSON 時當壞檔(seat-check rc2、roster 跳過、裁判檔當讀不到) | r2 E2 | `t_seat_check_deep_json`、roster 與小改動閘補的列 |
| G4 | repair | lint-new 起點認成空樹時,縮寫或完整、兩點或三點一律改寫成完整空樹..終點 | r2 E3 | `t_lint_new_diff_accepts_empty_tree` |
| G5 | repair | 裁判檔判斷看改名前的路徑,`git mv` 搬走 hook 照點名 | r2 S2 | `t_small_change_skips_vendored` |
| G5 | preserve | 只豁免這次新增的原封不動副本;換掉、刪掉 hook 照點名 | 計劃 S1、S2 | `t_small_change_skips_vendored` |
| 文件 | repair | 規格閘、design-loop 的舊 KEY 與新 WHY 一致;兩篇 Verification 與舊計劃加註不推翻 | r2 I1–I4 | `lumos lint` |

## r3 席報告收貨(七席同輪收齊才落地,從逐字稿存)

report-normalize 七份已正規化;quote-check:正確性、整合、通才、架構對齊全錨定;資源 clean 沒有引句;邊界 5 句有 3 句錨不到(E1 跨行引句、E3 引的是這次沒動的 `_sc_changed_files`、E4 席位自承沒有 diff 對應行),資安 1 句跨行錨不到;這幾條由下表的實跑重現撈回。

| id | 席 | 等級 | 重現 | 歸因 |
|---|---|---|---|---|
| I1 | 整合 | major | HIT:席位實跑 `lens:["\udc80L",{"a":"\udc80"}]` 加 `--json`、`seat:["\udc80"]` 加 `--ledger`,兩條都 UnicodeEncodeError | 上一輪修補(G1)只跳脫字串型別 |
| G1 | 通才 | major | HIT:同 I1(`lens:["\udc80"]` 加 `--json`) | 同上 |
| E1 | 邊界 | major | HIT:同 I1;另 U+2028 在非字串值裡不被跳脫,帳本用 splitlines 讀會切成兩筆 | 同上 |
| S1 | 資安 | minor | HIT:同 I1(兩條路 traceback) | 同上 |
| G2 | 通才 | major | HIT:席位把出界引句與 resolved 的 `esc` 拿掉,`-k seat_check_lone_surrogate` 16 passed;引句帶 ESC 時原始控制碼印到終端 | 上一輪修補的測試沒涵蓋這兩處(實作者自承) |
| C2 | 正確性 | major | HIT:同 G2(兩處變異都照綠) | 同上 |
| C1 | 正確性 | major | HIT:席位實跑 `{"round":"r2","auditor":"orch","seats":{"x":1}}`,seat-check 回 vacuous rc0,計劃 S5 要 rc2 | 上一輪修補(G2)改共用函式時連帶改了 seat-check |
| A1 | 架構對齊 | minor | HIT:讀 `_dispatch_seat_elems` 開頭的 auditor 判斷,是 roster 專屬的概念放進共用層 | 同 C1 |
| C3 | 正確性 | minor | HIT:讀碼,`_kill_esc` 之後再截 `[:80]` 等 | 上一輪修補 |
| I2 | 整合 | minor | HIT:讀計劃第 102 行「恆 rc0(壞輸入與挑不到席 rc2)」 | 文件沒跟上 |
| S2 | 資安 | minor | HIT(推論,範圍外):錨點清單寫成超深巢狀才會走到 | 範圍外刻意偽造 |
| E2 | 邊界 | minor | HIT:席位實跑 `{"anchors": 5}`,`_sc_judge` TypeError | 上一輪修補只補了 RecursionError |
| E3 | 邊界 | minor | HIT:席位實跑檔名含 TAB 的新 hook,`_sc_changed_files` 回空清單 | 原有行為(這次沒動那段) |
| E4 | 邊界 | minor | HIT:席位直接呼叫 `_roster_observe`,auditor 含孤立代理字元時 UnicodeEncodeError | 原有行為 |

## 先查世界(到上限前查方向)

- PRIOR-ART: 不可信資料在「寫出去的那一點」統一做輸出編碼,不是在每個欄位或輸入端各自處理(OWASP XSS 防範手冊:每個用在輸出的變數都過輸出編碼函式,https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html ;輸出編碼在 sink 做,https://safeguard.sh/resources/blog/what-is-output-encoding )。
- PRIOR-ART: Python `json.dumps` 預設 `ensure_ascii=True` 會把所有非 ASCII 字元(含孤立代理字元、U+2028、控制字元)轉成 `\uXXXX`,巢狀容器一併處理,讀回來不失真(https://docs.python.org/3/library/json.html#json.dumps );本機實測 2026-12-01:`json.dumps({"lens":{"k":"\udc80"},"r":[" x","\x1b[31m"]})` 輸出全 ASCII、`json.loads` 讀回相等、UTF-8 編碼不丟例外。
  - 方向:要換 — 前兩輪都在「哪些欄位要跳脫」上補(r1 包 stdout 補救、r2 逐欄位 `esc` 只認字串),每輪都被新的欄位或型別打穿;換成在三個寫出點統一處理:JSON 與越界帳用 `json.dumps` 預設(ensure_ascii),文字輸出在 print 那一刻整行過 `_kill_esc`,欄位與型別不必再列舉。

## 處置

到上限(r3)仍有 major。14 條全部折入,但折入要再派一輪全新席審,所以照規矩先記 cap-decision、寫跑滿回顧,再加開一輪(見 cap-decision 紀錄)。各條折法:I1/G1/E1/S1(輸出端統一編碼,換形狀)、G2/C2(測試補出界引句與 resolved 帶 ESC、帶非字串欄位、帶 `--ledger` 的列)、C1/A1(共用函式只切形狀、`seats` 非陣列回錯誤,roster 自己決定當扁平)、C3(截斷改在跳脫之前或改用 `--json` 不截)、I2(計劃措辭)、E2(錨點清單非物件併進讀不到)、E3(`_sc_changed_files` 路徑含 TAB 不丟,用 -z 欄位數判)、E4(roster 印席名前 `_kill_esc`)、S2(範圍外,記 [[Issues/工具鏈範圍外手法紀錄]],finding-kind=process)。
