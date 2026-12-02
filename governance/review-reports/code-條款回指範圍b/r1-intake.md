# code-條款回指範圍 r1 收貨紀錄

八席(正確性、邊界、資源、整合、通才、架構對齊、資安、世界)同輪收齊才落地,從逐字稿存。使用者 2026-12-01 指示範圍回指每輪加世界鏡頭。分級:pitfalls 判 standard,計劃在規格閘判風險高、使用者重視,編排者照 high 編制派(含資安席,世界席不佔人數)。審材 A 包(主程式、筆記、skills)1412 行給五席與架構對齊、世界;B 包(測試)806 行給整合;全份 2218 行給資安。

架構對齊席報告首行是標題,用 report-normalize --write 把檔級行搬到檔首(純格式)。quote-check:架構對齊 A2 引句含跳脫換行、資安 S1 引句寫在反引號裡,工具錨不到,由下表重現撈回;世界 clean 無引句;其餘全錨定。refcheck 八份 0 不存在。

## 分組與重現

| id | 席 | 等級 | 重現 | 組 |
|---|---|---|---|---|
| C1 | 正確性 | major | HIT:讀 `_choice_plan_sections` 標題分支,節名取 `m.group(2)` 未剝標記;標題形式條款 `### [S1] … [test:t_a]` 放在 `## 設計` 底下補 `[scope:1]`,節名變了 | G1 判讀依據指紋 |
| E1 | 邊界 | major | HIT:`_scope_items` 理由取自 `_scope_visible`(反引號換成 `\0`、長度保留),`_scope_noclause_ok` 把 `\0` 算字;`[manual:]` 走 `_clause_visible` 是刪除 | G2 免條款理由 |
| C2 | 正確性 | minor | HIT:同 E1 | G2 |
| A1 | 架構對齊 | major | HIT:路二 `lk.split("|")[0].split("#")[0].strip()` 自刻,不轉 NFC、不去 `.md`;既有 `link_target` 與 `_choice_test_order` 同件事 | G3 連結解析 |
| I2 | 整合 | major | HIT:席位實跑拿掉建 ctx 外的 try/except,`-k choice_points_scope_hint` 全綠 | G4 提示防護的測試 |
| I1 | 整合 | minor | HIT:席位實跑把路一 `if plan in live` 拿掉照綠 | G4 |
| G1 | 通才 | minor | HIT:`_scope_marks_strip` 對每個標記 `any(...)` 掃全部隱藏區段、每圈 `"".join(out)` | G5 平方時間 |
| E3 | 邊界 | minor | HIT:同 G1,另 `_scope_items` 子項字串 `+=` | G5 |
| R1 | 資源 | minor | HIT:同 G1(標記後緊接字母數字時 out 不折回) | G5 |
| C3 | 正確性 | minor | HIT:同 G1 | G5 |
| R2 | 資源 | minor | HIT:`_scope_items` 每節都掃全部 rows | G5 |
| S1 | 資安 | minor | HIT:讀 `_scope_cover_hints`、`_spec_trace_scope_lines` 用 `_esc_clean`(docstring 明說不處理零寬),鄰居印外來文字用 `_kill_esc(hidden=True, wide=True)` | G6 印出跳脫 |
| E2 | 邊界 | minor | HIT:`[test:t_a [scope:1]]` 被 `INV_TAG_RE` 先剝,不算回指也不算變體或錯位,沒有 ⚠ | G7 提醒精度 |
| E4 | 邊界 | minor | HIT:`_spec_gate_scope_part` 孤兒提醒不看 `cov["section"]` | G7 |
| I4 | 整合 | minor | HIT:`_scope_cover` 已有條款回指的項直接 continue,不檢查寫歪的 noclause 理由 | G7 |
| A2 | 架構對齊 | minor | HIT:讀 `_scope_marks_strip` 與 `_slot_strip_keys`,空白吃法逐行同形、各寫一份 | G8 重用與文件 |
| I3 | 整合 | minor | HIT:`_plan_sources_uncomment` 說明仍寫「只給這一節用」 | G8 |
| I5 | 整合 | minor | HIT:寫法段落在 skills/lumos-project-notes/SKILL.md,計劃〈範圍〉6 寫 commands | G8 |

世界席 clean:Spec Kit analyze 的覆蓋與孤兒兩方向、CommonMark 有序清單與 HTML 註解、Python re 形狀,與實作一致或是計劃明文的取捨(`1)`、縮排、3 位數)。

## 先查世界

PRIOR-ART: Python 官方文件說串接不可變序列每次都產生新物件,迴圈裡重複串接是平方時間,應先收進 list 再一次 join https://docs.python.org/3/library/stdtypes.html#common-sequence-operations(註 6)—— 採用:`_scope_marks_strip` 不在迴圈裡重組 head,改維護「輸出末端是否有非空白字」的狀態;子項改收 list。
PRIOR-ART: 已排序且不重疊的區間判重疊用 bisect https://docs.python.org/3/library/bisect.html —— 採用:隱藏區段已排序,標記判重疊改用 bisect 或雙指標;分節改一次走訪或 bisect。
PRIOR-ART: wikilink 正規化專案既有 `link_target`(`_plan_system_links` 註解明說別再刻一份)—— 採用,路二改用它,與 `_choice_test_order` 共用。

## 重記說明

第一次在 code-條款回指範圍 記帳時,拆包各席 --reviewed 填了各自那包的指紋,同輪版本分裂;帳不能撤,已用 loop rewrite 收尾原編號、在本編號重記。八份席報告、審材、派工單從原目錄原樣複製,內容不變;reviewed 統一用全份 r1-snapshot.patch 的指紋,snapshot 填各席那一包。
