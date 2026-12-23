severity: minor

14 條驗收條款全部已實作,沒有縮水,也沒有未實作;另有 1 項多做,3 項 ⚠ 交編排者判。`python3.14 scripts/test_lumos.py -k t_fix_recheck --serial` 跑出 150 passed、0 failed。以下行號指 `r1-snapshot-main.patch`。

## 已實作

| 條款 | 裁定 | diff 佐證 |
|---|---|---|
| [S1] | 已實作 | `_codeloop_pass_fix_recheck`,接在判定 `rc == 0` 那條路(`@@ -95835`,959–992 行)。訊息講沒人看過並附 `loop next`。測試 `t_fix_recheck_pass_blocks` |
| [S2] | 已實作 | 最後一輪只有 minor 時回 `not-needed`,照常放行。測試 `t_fix_recheck_pass_after_clean_round` |
| [S3] | 已實作 | 共用函式 `_cap_latest_decision_for`(`@@ -29695`),`_codeloop_pass_accept_risk` 改為呼叫它 |
| [S4] | 已實作 | `_fix_recheck_decide` / `_fix_recheck_judge`(`@@ -24122`),判斷順序與〈做法〉表一致,major 折 0、minor 折 3、沒有載體三組也對 |
| [S5] | 已實作 | `cmd_loop_next` 在 `rc == 0` 且要複看時回 `plant-canary`,不寫收斂記號(`@@ -31079`) |
| [S6] | 已實作 | `needs-decision` 回 `cap-reached`,並附記人裁指令(同 hunk) |
| [S7] | 已實作 | `_fix_recheck_seats`,`emit` 內複製名冊後再縮(`@@ -30745`) |
| [S8] | 已實作 | `_cap_retro_record_block` 新增原因碼 `cap-needs-decision`(`@@ -30203`) |
| [S9] | 已實作 | `_fix_recheck_hint`、`_fix_recheck_lines`、`_cap_hint_lines`,以及處置閘傳入 `fr`(`@@ -47626`) |
| [S10] | 已實作 | 適用邊界、時間讀不動排在 `_cap_hint_scope` 之前、環境變數讀不懂退回常數。擋下訊息見 `_FIX_RECHECK_WHY["time"]` |
| [S11] | 已實作 | `_disposal_round_groups` 回錯時判 `order`,在記通過處擋下 |
| [S12] | 已實作 | `steps` 依 `rounds >= cap` 與 `needs-decision` 分出口 |
| [S13] | 已實作 | 手冊三處、參考檔兩處、指令手冊一處、程式兩處、兩篇 Systems 筆記、範本 §3.1、「複看輪不派架構對齊」都在 diff 裡 |
| [S14] | 已實作 | 處置閘只在不是 `recheck` / `needs-decision` 時寫 `converged`(`@@ -47626`) |

〈範圍〉1–7 與〈不做〉各條也核過:沒有新欄位、指令或旗標,處置閘判定沒改,舊計劃那條〈不做〉已補指路。

## 縮水
無。

## 未實作
無。

## 多做

**1. 第四種「判不了」原因:欄位壞掉(`fields`)**

`_fix_recheck_decide` 接住任何例外,一律回 `undecidable`,記通過因此被擋。〈做法〉第一張表的「判不了」只列時間讀不動、輪次順序亂、治理帳讀不到三種。方向是保守的(不放行),S4 的測試與 Systems 筆記也寫了這一種,建議把它補進 spec 的表。

severity: minor
引句:「"fields": ("這個迴圈的審查紀錄有欄位壞掉", "修好 docs/.canary-log.jsonl 裡這個迴圈的列」

## ⚠ 交編排者判(不計入條數)

1. **`loop next` 的閘狀態字樣,連不適用的迴圈也跟著變了。**
   - `_cap_hint(rounds, gate=gate_asked, fr=recheck)` 對所有問過處置閘的迴圈都傳入結果。
   - 我實跑一條設計審迴圈(`plan-x`,三輪,帶 `--spec`),印出「閘:已過閘,可以收」。改動前這個位置印的是「過了沒要帶 --spec 問處置閘」。閘沒過時也會改印原因。
   - 表裡寫「不適用 → 照現況」,但〈做法〉另一條寫「改成把剛問到的結果傳進去」,那句放在複看輪的段落裡,沒說只限複看輪。兩句可以讀出不同結果,建議在 spec 寫清楚。

2. **high 分級的複看輪輸出仍含記人裁的指令。**
   - 〈做法〉寫複看輪「不印「已到上限先記人裁」」。
   - 實跑 high、超過上限的派工輸出,`提醒:` 行仍有「已到上限要先 lumos loop cap-decision(最後一輪修了重大問題、要派複看輪時,上限後第一輪不用)」。
   - `[cap-hint]` 的「人裁:」那段確實沒印。
   - 〈做法〉同時要求程式那兩處提醒「補上例外」,照做後就是現在這樣。S5 只管 standard,standard 不印這行。我傾向視為合規。

3. **生效日常數的值要在合併當天核一次。**
   - diff 寫 `_FIX_RECHECK_SINCE = "2026-12-25T00:00:00+08:00"`。
   - spec 要的是「合進主線隔天的台北零點」。今天是 12-23,只有 12-24 合併才對得上。

## 順帶一提(不是行為變更)
diff 裡 `到期回頭條件清理後續_計劃` 多了第 3、4 項的「開工前試跑」段落,跟本 spec 無關。可能是刻意一起帶上,提交前看一眼即可。

我的實驗目錄 `/tmp/lumos-seat-work/code-末輪修補複看/規格對照-sonnet` 已用字面路徑刪除,repo 沒有改動。

縮水+未實作共 0 條
