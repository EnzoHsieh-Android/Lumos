preflight-4: ran

# r1 收貨紀錄:條款回指範圍

## 前掃(2026-12-01,sonnet 一席,唯讀)

未定義的詞、壞引用、範圍矛盾、存在類直接修計劃真檔。語意類命中逐條列(修改前 → 後);動到核心裁定的:無。

1. 標記剝出指紋:前「收進 `INV_TAG_RE`,`_clause_body_of`、`_clause_block_sha`、`_clause_sha` 都剝掉」→ 後:`_clause_block_sha` 不用 `INV_TAG_RE`(只剝行內程式碼與 `[keeps]`),另比照 `_KEEPS_RE` 加一道剝 `[scope:]`;`[noclause:]` 寫在範圍項行、不進 `INV_TAG_RE`。
2. 抽 `[scope:]`:前「從 `clause_bindings` 的結果抽」→ 後:`clause_bindings` 回傳列沒有行文字,改成在它的定義行結果多一欄 `scope`(從看得見文字 `seg` 讀)。
3. 新計劃判法:前「同一套判法、換這份的生效日常數;生效日前已有規格閘帳的算舊計劃」→ 後:`_plan_sources_is_new` 寫死讀 `_PLAN_SOURCES_SINCE`,改成多收選填生效日參數;判法是 created 與第一次進 git 取較晚者(不是規格閘帳);生效日 `_SCOPE_COVER_SINCE = "2026-12-15"`。
4. 範圍節取先出現的:`_h2_section_lines` 會把所有符合的節串起來,改成用 `heads` 拿標題行號自己切、只取先出現的那一節;切行走 `_note_lines`。
5. 推送前:`_spec_gate_push_sources` 擋下時會寫治理帳,範圍覆蓋只借它的選法、不寫帳。
6. 選擇點提示:`cmd_choice_points` 把判讀轉成字串後條款清單就丟了、`_choice_points_lines` 是純格式化,改成多傳一個選填參數;`_choice_kill_survivor_list` 多收 `env`;提示改印在「為什麼行為不同」那一行之後(既有測試要求存活行的下一行是為什麼那一行)。
7. 新計劃條款全沒標 `[scope:]`:照字面會全擋,計劃補寫明「刻意的;範圍節不是頂層編號條列的新計劃走不適用」。
8. 計劃自己的範圍第 6 項沒有條款也沒有免條款:加 `[noclause:只改系統筆記與技能說明的措辭]`。
9. `[scope:]` 與 `[noclause:]` 只讀看得見的文字(反引號裡的 `[scope:9]` 不算,預期值表補一列);不合格寫法列為寫錯。
10. `INV_TAG_RE` 程式使用點是 14 處(不是 20,20 含定義與註解)。
11. 依據來源表裡連 [[Projects/實驗回饋小修第二批_計劃]] 的連結在這條分支不存在(那份在另一條分支),改成文字說明。

## 第一輪收貨(四席收齊後一次存入,報告從逐字稿存)

四份 report-normalize 已正規化、quote-check 全數錨定。

| 組 | 發現 | 重現 |
|---|---|---|
| `[scope:]` 進 `INV_TAG_RE` 會剝合約行原文 | G1 C2 | HIT:讀 `scripts/test_lumos.py` 的 `t_drift_code_review_r2_regressions` ①,合約行 `[scope:企業戶]` 必須不剝;`_guard_formal_line` 兩邊都用 `INV_TAG_RE.sub` |
| 生效日沒有環境變數覆寫 | G2 C3 K2 A1 | HIT:讀 `_plan_sources_since()` 讀 `LUMOS_PLAN_SOURCES_SINCE`、測試總檔預設 9999;暫存 repo 的第一次進 git 是今天 |
| 存活判讀依據指紋 | K1 | HIT:讀 `_choice_plan_view` 收條款定義行原文、`_choice_layer_deps` 算 `deps_sha` |
| 兩節並存取先出現的 | C1 K3 | HIT:兩席各掃計劃,27 份是 `## 範圍` 散文在前、`## 做法` 編號在後 |
| 不適用印不出來 | C4 | HIT:讀 `_spec_gate_clause_part` 沒有條款時 `return 0, []`、`_spec_gate_front` 遇 rc 非 None 就返回 |
| spec-trace JSON 崩 | G3 | HIT:讀 `clause_bindings` 四種字典只有最後一種有完整欄位 |
| 推送前訊息講錯原因 | A2 G5 C8 | HIT:讀 `_spec_gate_push_bad_head`/`_tail` 只認既有三種標記 |
| 選擇點資料流與讀版本 | G4 A4 C7 K7 | HIT:讀 `cmd_choice_points` 不持有 guard、`_choice_reach_fill` 只回字樣 |
| 讀節要剝註解、混雜條列、編號寫法 | A3 C5 K5 | HIT:讀 `_plan_sources_uncomment`;席位舉 `高風險測試證據加嚴` 從 0 起、`筆記指令健檢與規格閘小修` 子標題重新起算 |
| 標記剝離與寫錯口徑、全形、位數 | C6 G7 | HIT:讀 `MANUAL_REF_RE` 收全形冒號;`_clause_sha` 只 strip 不壓內部空白 |
| 適用過濾 | G6 | HIT:讀 `_plan_sources_applies` |
| 條款拆分 | G8 | HIT:照計劃文字 |
| 合約行條款、新舊判法文件 | K4 K6 | HIT:讀 `_plan_first_days` 淺複製回 None |
| lands_in | A5(架構席第四問) | HIT:spec-trace 沒有明確的家 |

## 先查世界

- PRIOR-ART: 同類檢查的生效日一律「常數 + 環境變數覆寫 + 測試總檔壓到遠未來」(本 repo `_plan_sources_since`、`_expected_since`),採用。
- PRIOR-ART: 需求追溯的回指標記要跟原文自帶的方括號區分;Kiro 用行尾 `_Requirements: 1.1_` 這種跟原文明顯不同的形狀(https://kiro.dev/docs/specs/ );採用:`[scope:]` 只在條款路徑另用一支正則剝,不動共用的 `INV_TAG_RE`。
- PRIOR-ART: BMAD 的 `covers` 規定每條需求都要落在某個故事,而且故事只能是端到端切片(https://github.com/bmad-code-org/BMAD-METHOD/blob/main/skills/method/bmad-agent-po/references/slice.md );採用:範圍節取第一個有編號項的節、混雜條列判不適用,不強迫存量改寫。

## 處置

全部折入計劃(見審計修正紀錄 r1)。沒有放行、沒有重現不到。
