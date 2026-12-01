# code-實驗回饋小修第二批 r1 收貨紀錄

七席同輪收齊才落地,從逐字稿存。整合席首版檔首沒有檔級行、另有一行粗體段落標題會被數成一條,退回原席只改格式重交。三道收貨:report-normalize 七份已正規化;quote-check 五份全錨定,正確性席(C1 第二句跨行引句)與架構對齊席(A1 跨行引句)各一句錨不到,兩條都由下表機械重現撈回;seat-check 七份都過。

審材:`r1-snapshot.patch` 2145 行(排除設計審卷證、判定檔與帳本),超過 1800 行上限;沒拆包,因為測試要對照程式看、而且拆包會讓同輪指紋分裂。這輪結果照帳上規則算範圍過大。

通才席在暫存目錄試跑時被指令守衛擋下,全部讀碼判斷,沒有逐條答固定席;邊界席也沒有讀固定席。固定席由正確性、整合兩席逐條判過(都判不影響)。

## 重現

| id | 席 | 等級 | 重現 |
|---|---|---|---|
| C1 | 正確性 | major | HIT:邊界席實跑 `loop status code-seat-input-validation --roster`,主線 `實派 2 席(…unknown 0)`、新版 `實派 4 席(…unknown 2)`;讀 `_dispatch_seat_elems` 對沒有 auditor 的扁平物件回 `[obj]` |
| E1 | 邊界 | major | HIT:同 C1(兩席獨立) |
| G1 | 通才 | minor | HIT:同 C1;另 `seats: []` 加頂層 auditor 由 1 席變 0 席(讀碼) |
| C2 | 正確性 | minor | HIT:席位把 `.search(line, m.end())` 改成 `.search(line)`,`-k tq_config_sdk` 13 passed |
| C3 | 正確性 | minor | HIT:讀 `_choice_waive_target` 的 rerun 字串接在「指定要看的範圍」前 |
| E2 | 邊界 | minor | HIT:席位實跑材料 `"\udc80x"`,`UnicodeEncodeError` traceback |
| E3 | 邊界 | minor | HIT:讀 `_tg_config_range_skip` 逐行比對;計劃〈天花板〉第 3 點只寫了一半 |
| G2 | 通才 | minor | HIT:同 E3 的跨行那一半,程式註解沒寫 |
| R1 | 資源 | minor | HIT:席位實測 `_vendored_skip` 70 次 git 1.34 秒、`_sc_judge` 再 70 次 1.39 秒 |
| G3 | 通才 | minor | HIT:同 R1 |
| A2 | 架構對齊 | minor | HIT:讀碼,捷徑在 `_small_change_check` 與 `_lint_new_tools` 各一份、正規化寫法不同 |
| R2 | 資源 | minor | HIT:席位實測 `t_small_change_skips_vendored` 單支 46.2 秒 |
| G4 | 通才 | minor | HIT:讀碼 `raise LookupError(why)` 與 `except LookupError` |
| A1 | 架構對齊 | minor | HIT:同 G4(引句跨行錨不到,讀碼重現) |
| A3 | 架構對齊 | minor | HIT:讀碼 `lint-new` 起點仍是 `_EMPTY_TREE_SHA if … else _lens_full_sha` |
| I1 | 整合 | minor | HIT:讀 Projects/異常派工單回報輸入錯誤_計劃 [S1] |
| I2 | 整合 | minor | HIT:讀兩份 reference.md 與子命令 help |
| I3 | 整合 | minor | HIT:讀 Android測試防竄改檢查_計劃 [S1] 與 `t_tq_guard_skip_added` |
| S1 | 資安 | minor | HIT(推論,範圍外):自填指紋清單屬刻意偽造 |

## 先查世界

- PRIOR-ART: 觀測端讀取者遇到不認得的形狀就略過、不猜(Tolerant Reader,https://martinfowler.com/bliki/TolerantReader.html );採用:roster 對沒有 auditor 的扁平物件照舊跳過,只有 seat-check 這個「明確要挑一席」的讀取者把扁平算一席。
- PRIOR-ART: `os.fsencode` 在 POSIX 用 surrogateescape,孤立代理字元會被放行(https://docs.python.org/3/library/os.html#os.fsencode );採用:材料路徑驗證改成 UTF-8 嚴格編碼。
- PRIOR-ART: 自訂例外類別讓呼叫端只接自己要處理的錯(https://docs.python.org/3/tutorial/errors.html#user-defined-exceptions );採用:挑不到席改用專屬例外。

## 處置

19 條全部折入:C1/E1/G1(roster 扁平無 auditor 照舊跳過)、R1/G3/A2/R2(工具副本狀態只算一次、捷徑收進 `_vendored_skip`、量測試秒數)、G4/A1(專屬例外)、E2(UTF-8 嚴格驗證)、C2(補測試列)、C3(提示措辭)、A3(lint-new 起點走共用函式)、I1/I2/I3(文件)、E3/G2(程式註解、WHY 與天花板寫清楚兩個邊界例子)、S1(依〈工具鏈範圍外〉固定做法記進 [[Issues/工具鏈範圍外手法紀錄]],finding-kind=process)。沒有放行,沒有重現不到的條目。
