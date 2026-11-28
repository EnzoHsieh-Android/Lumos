severity: minor

## 資安席(S)報告:code-選擇點挑法易混淆寫法優先 r1

整份 `r1-snapshot.patch` 1228 行的 diff 我都看過。可執行部分(check.py、scripts/lumos)全是純計算:`random.shuffle`、字典查表、帳上欄位比對。新增行裡沒有 subprocess、環境變數讀取、檔案路徑拼接、網路下載或 shell 插值。

### 逐類結果

**① 提示注入:已看,無。**
- diff 沒有把筆記內容、檔名、分支名、帳本欄位或席報告這類自由文字放進派工詞、hook 附加段或指令。
- `CHOICE_TIERS` 是寫死在程式裡的常數。型錄裡的類別名只拿來查表,不會回顯進給 AI 的文字。

**② 讀寫與執行越界:已看,無。**
- diff 沒有新的讀寫路徑,沒有執行不可信位置檔案的邏輯,也沒有安裝腳本或下載網址。
- diff 裡沒有密鑰、信箱或 token。我 grep 了 subprocess、environ、http、secret、token、password、open( 等字樣,新增行唯一命中的是 `.md` 筆記裡既有的 ast-grep 呼叫文字,是描述,不是新程式。

**③ 非刻意、一步就能繞過的守衛:已看,無。**
- `_choice_disposition` 新增的 `new_sha` 比對方向是更嚴格:帳上存活那筆缺 `new_sha` 或不同,就當沒紀錄,推送閘判「缺紀錄」並擋下。
- 舊帳缺欄位會被擋、不會被放行,守衛不會被意外走過。
- 殺掉、放行、過期、跑不出結果、依覆蓋判的存活都不看 `new_sha`,所以這次改動不會把原本放行的情況變成擋下,也不會反向放行。
- 我檢查了 `_choice_x_new_sha` 會不會對 `identity` 是 None 的行丟 `TypeError`。`_choice_line_pick` 只有在 `mut["identity"]` 有值時才把 status 標成 `mutant`,所以所有呼叫端拿到的 `mutant` 行都有 identity,不會崩。就算崩了也是擋下,不是放行。
- 等級表自檢拒絕布林值(`type(v) is not int`),值錯的類別不會靜默掉到別級,這部分沒有繞過路徑。
- 非刻意環境(`LUMOS_SKIP_*`、`PYTHONPATH`):diff 沒有新增對環境變數的依賴。

### 範圍外順手提(minor,不擋)

## S1 `governance/anchor-baseline.json` 與 `.governance-log.jsonl` 由 AI 依睡前授權代簽
severity: minor
blocking: 否(範圍外:刻意多步偽造或自己手填帳本欄位,系統天花板,不加機制)
引句:「+  "note": "T69 選擇點三級挑法:test_lumos.py 新增 t_choice_pick_tier_* 五支、t_choice_tables_tier_mismatch_reported、」
1. 測試檔簽章基準是用 AI 代簽更新的。這是使用者在對話裡授權過的既有慣例,簽章原話也有留在 note,我不認為這是洞。
2. 只提醒一句:簽的是 `test_lumos.py` 的 hash,而 S10、S11 的 8 行重釘值是新程式實跑填的。簽章只擔保檔案沒被偷改,不擔保預期值獨立。這屬於正確性席的範疇,不是資安問題。

最嚴重:minor
blocking 條數:0
