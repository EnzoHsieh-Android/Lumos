---
type: project
status: todo
created: 2026-12-11
updated: 2026-12-11
tags:
  - type/project
  - status/todo
  - scope/loop-engineering
lands_in:
  - Systems/loop-convergence-recording
related:
  - "[[Projects/證據先行代碼審_計劃]]"
  - "[[Projects/記帳依據判讀與誤報紀錄_計劃]]"
  - "[[Projects/證據包產生與派工注入_計劃]]"
  - "[[Projects/代碼審收尾強化_計劃]]"
---
# 每席token統計_計劃

## 白話

[[Projects/證據先行代碼審_計劃]] 拆出來的第三份(2026-12-11 使用者裁「拆成三份小計劃」):`lumos gov --stats` 多印一段「每席 token 與折入數」,比較證據包上線前後,審查席花的 token 有沒有變少、抓到的問題有沒有變少。只讀帳、只印,不改任何閘,也不改席位編制(總綱 d3:第一版只量 token,第二版有數字再決定要不要依證據多寡調席位)。

## 為什麼

總綱的撤除條件看的是「每席 token 中位數有沒有降」與「每個迴圈折入數有沒有掉三成以上」——這兩個數是審查員自己控制不了的。現在帳上已有 `canary record --tokens`,但 `gov --stats` 的讀帳映射沒帶出 tokens,也沒有地方把它跟折入數一起印出來;總綱第三輪設計審另指出四個量法上的洞(只讀最近 90 天會讓上線前那段被裁掉、同席同報告重複記帳、沒報告指紋的帳被誤去重、上線後混進沒用證據包的輪)。這份只補這段統計。

PRIOR-ART: 量測先於改編制的先例是 [[Projects/代碼審收尾強化_計劃]] 否決先跑大規模消融實驗、改成先量;去重做法照既有 `_review_yield_round`(同席同報告只算一次)。最小解層級=`gov --stats` 讀帳映射多帶兩個欄位、多印一段;不加帳欄、不加指令。

RETIRE-IF: 證據包上線滿六個月後,這段統計的兩個數(每席 token 中位數、每迴圈折入數中位數)都已被總綱的撤除條件判讀過一次(留下判讀紀錄),或證據包整個撤掉——就拿掉這一段。

## 範圍

1. **讀帳映射帶出 tokens**:`cmd_gov` 讀審查帳(`.canary-log.jsonl`)那支映射多帶 `tokens` 與 `evidence_path` 兩欄(後者由 [[Projects/記帳依據判讀與誤報紀錄_計劃]] 寫進帳;沒有就是 None)。兩欄都不登記進 `_GOV_FIELD_TYPES`(登記了型別錯的整列會被跳過,連帶讓「審查有沒有用」等既有段少算那一列);改在這一段讀的時候判有效值,並在 `_GOV_FIELD_TYPES` 旁加一行註解說明這兩欄為什麼例外。
2. **統計段自己的列與位置**:這一段不吃 `gov --stats` 的 `--since`(預設 90 天)篩過的列:`cmd_gov` 在套 `--since` 篩選(`rows = [r for r in rows if … >= cutoff]` 那一步)之前另留一份 `gate` 是 canary 的列,不重讀檔。印的位置:新開 `_render_gov_seat_tokens(canary_rows, repo_root)`,由 `cmd_gov` 在呼叫 `_render_gov_stats` 之後另外呼叫(不放進 `_render_gov_stats` 裡,免得被它開頭「窗口內無資料」那個提前結束吃掉)。帶了節點縮限(`gov <節點> --stats`)時這一段不算,只印一行「每席 token 段是全庫數字,縮限到單篇時不印」。切點用 [[Projects/記帳依據判讀與誤報紀錄_計劃]] 的 `_REVIEW_BASIS_SINCE`,轉成可比鍵用那份計劃照 `_finding_seat_since_key` 寫的取鍵函式(`_review_basis_since_key`,讀 `LUMOS_REVIEW_BASIS_SINCE`、純日期當台北 00:00、看不懂時退回常數,所以一定有值)。
3. **分段**:只算代碼審迴圈:`loop` 是非空字串而且 `_roster_kind(loop) == "code"`(`None` 的歷史迴圈名與設計審都不算;依據判讀只在代碼審寫 `evidence_path`,混進來兩段不可比)。`round` 只收非空字串(其他型別那列不算)。以「迴圈加輪次」為一輪;**一輪的時間取這輪帳列裡讀得出時間(`_loop_ts_key`)的最早一筆**,整輪只歸一段,讀不出任何時間的輪不算。「上線前」= 輪時間落在切點前 90 天內(切點往前 90 天到切點);「上線後」= 輪時間在切點(含)之後到今天為止,而且這一輪至少有一筆的 `evidence_path` 是非空字串;沒有證據包的輪不算進上線後。印的時候兩段各附起訖日期。
4. **去重與有效 tokens**:一輪之內照 `_review_yield_round` 的鍵(席名、`report_sha256`)併筆,同一席同一份報告(留痕一筆、當載體一筆)只算一次;沒有 `report_sha256` 的列也照這個鍵(同一席同一輪的無指紋列併成一筆),跟同一份報表「審查有沒有用」段的口徑相同。先挑有效 tokens 再去重:同鍵幾筆裡取帳上順序第一筆有效的;都無效就那一席不算 token。有效 tokens = 整數(不是布林)、0 以上、不超過 10 億;其他值(沒有、字串、浮點、負數、超過上限)不算。
5. **印什麼**:兩段各印「每席 token 中位數」「每輪折入數中位數」,各附樣本數(幾筆席帳、幾輪)。每輪折入數用 `_cap_hint_round(<輪>, <那輪的列>)["folded"]`:有載體取載體的折入條數,各席發現數全是 0 的乾淨輪算 0,其餘(沒載體也不是乾淨輪)回 None、那輪不算。中位數全程用整數算:奇數筆取中間那個,偶數筆取中間兩個相加整除 2,印成整數(不用 `statistics.median` 與 `:g`,大數不會溢位)。某一格沒有資料印「—」。兩個開關用兩份前置計劃各自的 `_evidence_pack_config`、`_review_basis_config` 讀:模式是 off 時多印一行「目前 X 關著」,`warnings` 有內容時照印一行一則。只印不擋,回傳碼不變。

## 驗收條款

- [S1] 當審查帳有一筆帶 `tokens` 與 `evidence_path` 的帳,`gov` 讀帳映射後的列應帶出這兩欄;`tokens` 是字串的那列應照樣出現在「審查有沒有用」段的計算裡 [scope:1] [test:t_gov_canary_mapper_tokens]
- [S2] 當 `gov --stats --since 30` 而上線前那輪在 60 天前、窗口內沒有任何帳,統計段的上線前那格仍應算到那一輪;帶節點縮限時應只印一行不印的說明 [scope:2] [test:t_seat_tokens_ignores_since]
- [S3] 當切點後有兩輪,一輪有帶非空 `evidence_path` 的帳、一輪只有空字串的 `evidence_path`,上線後應只算前一輪;切點後第 120 天的有證據包輪應算進上線後;一輪的席帳在切點前一天、載體在切點後一天,整輪應歸上線前 [scope:3] [test:t_seat_tokens_after_needs_evidence]
- [S4] 當同迴圈同輪同席同報告記了兩筆、先 `tokens:"500"` 後 `tokens:1000`,那一席應算 1000 一次;同席同輪兩筆都沒有 `report_sha256` 時應併成一筆;不同輪的同一份報告應各算一筆;`tokens` 是 `true`、`-1`、`2000000000` 的列不算;迴圈名 `codestage` 與設計審迴圈的帳不算 [scope:4] [test:t_seat_tokens_dedupe_key]
- [S5] 當上線前有三輪各一席 tokens 100、200、900 且其中一輪是各席發現數全 0 的乾淨輪、上線後沒有資料、`evidence_pack.gate` 是 off,應印上線前 token 中位數 200、樣本 3、折入數樣本 3(乾淨輪算 0)、上線後印「—」、多一行說明關著;另一份帳有兩席 tokens 都是 1000000000、一席是 10 的 400 次方時應照常印完(後者不算),回傳碼跟沒有這段時相同 [scope:5] [test:t_seat_tokens_render]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 一筆 canary 帳 `tokens:1200`、`evidence_path:"governance/review-reports/x/r1-evidence.json"`;另一筆 `tokens:"x"` | 映射後列 `tokens==1200`、`evidence_path` 同值;沒這兩欄的舊帳是 None;`"x"` 那列仍在「審查有沒有用」段的列裡 | 本計劃範圍第 1 項 |
| S2 | 切點前 60 天一輪 tokens 800、窗口內沒有帳;`--since 30`;另一次加節點縮限 | 上線前中位數 800、樣本 1;縮限那次只印不印的說明 | 總綱第三輪:只讀 90 天會裁掉上線前 |
| S3 | 切點後 rA 有 evidence_path、tokens 500;rB 只有空字串 evidence_path、tokens 9000;切點後第 120 天 rC 有 evidence_path、tokens 700;rD 席帳在切點前一天 tokens 300、載體在切點後一天 | 上線後中位數 600(500 與 700)、樣本 2;rD 歸上線前 | 本計劃範圍第 3 項 |
| S4 | 同鍵先 `"500"` 後 1000;同席同輪兩筆無 sha 各 400;另一輪同報告 600;`true`、`-1`、`2000000000` 各一筆;`codestage` 一筆 5000;設計審一筆 7000 | 席帳樣本 3(1000、400、600) | 範圍 4;`_review_yield_round` 去重先例 |
| S5 | 上線前三輪 tokens 100、200、900,其中一輪各席 findings 全 0;上線後無;evidence_pack off;另一份帳兩席 tokens 各 1000000000、一席 10 的 400 次方 | 上線前 token 中位數 200、樣本 3,折入數樣本 3;上線後「—」;印「目前 evidence_pack 關著」;另一份印中位數 1000000000、樣本 2、不中斷 | 本計劃範圍第 5 項 |

## 實務隱患

- 自我治理:審查系統量自己的效果。處理:只量審查員控制不了的 token 與折入數;不用「回指比例」這種會被規則推高的數;乾淨輪算折入 0(S5),證據包讓乾淨輪變多時折入數中位數會跟著降。
- 數字可信度:`--tokens` 是編排者自報(同既有成本欄,GIGO)。處理:印樣本數與兩段起訖日期;撤除條件判讀時一併看樣本數。
- 數字可信度已知邊界:帳上看不出記帳當時 `evidence_pack.gate` 是不是 off;off 期間仍帶 `--evidence` 記帳的輪會被算進上線後。這一段只印目前開關狀態,判讀撤除條件時要對照開關改動的時間。
- 數字可信度已知邊界:tokens 超過 4300 位數的帳列在讀帳時就被略過(JSON 解析的整數位數上限),不會進任何統計。
- 已排除:對外送出:只讀本機帳。
- 已排除:不可逆:只讀帳、不寫任何帳。
- 已排除:金流:不碰付款或點數。
- 資源:審查帳目前約 8200 行、9 MB,`cmd_gov` 本來就整份讀一次,這段只多留一份 canary 列的參照,不重讀檔。

## 回退

- 這段只印不擋;出錯時拿掉 `cmd_gov` 那一行呼叫即可,帳不動。

## 不做

- 不改席位編制(總綱 d3)。
- 不加帳欄、不加旗標;tokens 仍由 `canary record --tokens` 自報。
- 不做統計顯著性檢定:樣本少時只印樣本數,由人判。
- 不改既有「審查有沒有用」段與逐席沒用率段的去重與認載體口徑。

## 審計修正紀錄

- r1(2026-12-11,4 席):25 條/blocking 7/乾淨輪被排除會讓折入數量不出下降、上線後窗口從切點起算會停在第 90 天、段落被提前結束吃掉、大整數讓中位數溢位、認載體與去重另寫一套是主要缺口,全折;席報告與收貨紀錄在 `governance/review-reports/每席token統計/`。

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 先量 token、不動編制 | 使用者 d3;先量再改編制的先例 | [[Projects/證據先行代碼審_計劃]] d3;[[Projects/代碼審收尾強化_計劃]] |
| 乾淨輪算折入 0 | 既有跑滿上限提示的每輪折入數 | `scripts/lumos` 的 `_cap_hint_round` |
| 中位數用整數算 | 浮點中位數與 `:g` 遇大整數溢位(席位實測) | `governance/review-reports/每席token統計/r1-資源併發-sonnet.md` |
| 段落不放進既有統計函式 | 既有統計函式窗口內無資料會提前結束 | `scripts/lumos` 的 `_render_gov_stats` |
| 同席同報告去重 | `_review_yield_round` 的說明:同席同報告的留痕與載體兩筆以席名加報告 sha256 併成一筆 | `scripts/lumos` 的 `_review_yield_round` |
| 限定證據後 token 下降 | OpenCodeReview 限定證據與工具集後 token 少 5–15 倍 | [[Projects/靜態翻出AI隱含決定與證據先行審查_調研]] |
| 量不受審查員控制的數 | 總綱 RETIRE-IF 推論:回指比例會被規則推高 | [[Projects/證據先行代碼審_計劃]] |

REVISIT:[when-status:Projects/記帳依據判讀與誤報紀錄_計劃=done][by:2027-06-30] 依據判讀上線後才有 evidence_path 欄、`_REVIEW_BASIS_SINCE` 常數與取鍵函式;到時確認欄名、常數名與取鍵函式名(本計劃寫 `_review_basis_since_key`)以及 `_evidence_pack_config`、`_review_basis_config` 一致再實作範圍 1–3
