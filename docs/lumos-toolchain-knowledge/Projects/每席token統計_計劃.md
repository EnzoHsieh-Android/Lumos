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
  - Systems/reversibility-governance-ledger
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

PRIOR-ART: 量測先於改編制的先例是 [[Projects/代碼審收尾強化_計劃]] 否決先跑大規模消融實驗、改成先量;去重做法照既有 `_review_yield_round`(同席同報告只算一次)。最小解層級=`gov --stats` 讀帳映射多帶一個欄位、多印一段;不加帳欄、不加指令。

RETIRE-IF: 證據包上線滿六個月後,這段統計的兩個數(每席 token 中位數、每迴圈折入數中位數)都已被總綱的撤除條件判讀過一次(留下判讀紀錄),或證據包整個撤掉——就拿掉這一段。

## 範圍

1. **讀帳映射帶出 tokens**:`cmd_gov` 讀審查帳(`.canary-log.jsonl`)那支映射多帶 `tokens` 與 `evidence_path` 兩欄(後者由 [[Projects/記帳依據判讀與誤報紀錄_計劃]] 寫進帳;沒有就是 None)。
2. **統計段自己讀帳**:這一段不吃 `gov --stats` 的 `--since`(預設 90 天)篩過的列:`cmd_gov` 在套 `--since` 篩選(`rows = [r for r in rows if … >= cutoff]` 那一步)之前,另留一份審查帳的列給這一段用,不重讀檔,才看得到上線前那 90 天。切點是程式常數 `_REVIEW_BASIS_SINCE`(跟 [[Projects/記帳依據判讀與誤報紀錄_計劃]] 共用同一個常數與同一個環境變數覆寫 `LUMOS_REVIEW_BASIS_SINCE`)。
3. **分段**:只算代碼審迴圈(`_roster_kind(<迴圈>)` 不是 `"design"` 的;依據判讀只在代碼審寫 `evidence_path`,設計審混進來會讓兩段不可比)。時間用 `_loop_ts_key` 比,讀不出時間的列不算。「上線前」= 切點前 90 天內、帶 `--loop` 與 `--round` 的代碼審帳;「上線後」= 切點後 90 天內、**同一輪(迴圈加輪次)至少有一筆帶 `evidence_path`** 的輪,沒有證據包的輪不算進上線後(免得把沒用證據包的輪混進去)。
4. **去重**:同一迴圈、同一輪、同一席、同一份報告(`report_sha256`)的多筆帳只算一次 token(同一席會先留痕一筆、再當載體一筆);沒有 `report_sha256` 的列不去重、各算一筆。只有 `tokens` 是非負整數(不是布林)的列算進 token 中位數,其他值(沒有、字串、負數)那列不算 token 但照算那一輪(`tokens` 不在 `_GOV_FIELD_TYPES`,讀帳不會先擋掉怪值,所以在這裡判)。
5. **印什麼**:兩段各印「每席 token 中位數」「每輪折入數中位數」(折入數取那一輪載體的 `folded_set` 條數,載體照 `_review_yield_round` 認:那一輪第一筆帶 `findings_set` 的帳;`folded_set` 不是清單或沒有載體的輪不算),各附樣本數(幾筆席帳、幾輪);某一格沒有資料印「—」。[[Projects/證據包產生與派工注入_計劃]] 的 `evidence_pack.gate` 或 [[Projects/記帳依據判讀與誤報紀錄_計劃]] 的 `review_basis.gate` 是 off 時(讀法用兩份計劃各自的 `_evidence_pack_config`、`_review_basis_config`),多印一行「目前 X 關著」。只印不擋,回傳碼不變。

## 驗收條款

- [S1] 當審查帳有一筆帶 `tokens` 與 `evidence_path` 的帳,`gov` 讀帳映射後的列應帶出這兩欄 [scope:1] [test:t_gov_canary_mapper_tokens]
- [S2] 當 `gov --stats --since 30` 而上線前的帳在 60 天前,統計段的上線前那格仍應算到那筆 [scope:2] [test:t_seat_tokens_ignores_since]
- [S3] 當切點後有兩輪,一輪有帶 `evidence_path` 的帳、一輪沒有,上線後應只算前一輪 [scope:3] [test:t_seat_tokens_after_needs_evidence]
- [S4] 當同迴圈同輪同席同報告記了兩筆、各帶 tokens 1000,應只算一次;兩筆都沒有 `report_sha256` 時應各算一筆;不同輪的同一份報告應各算一筆;`tokens` 是 `"500"` 字串或 `true` 的列不算進中位數;設計審迴圈的帳不算 [scope:4] [test:t_seat_tokens_dedupe_key]
- [S5] 當上線前有三筆席帳、上線後沒有資料、`evidence_pack.gate` 是 off,應印上線前的中位數與樣本數 3、上線後印「—」,多一行說明關著,回傳碼跟沒有這段時相同 [scope:5] [test:t_seat_tokens_render]

## 預期值表

| 條款 | 輸入 | 預期 | 來源 |
|---|---|---|---|
| S1 | 一筆 canary 帳 `tokens:1200`、`evidence_path:"governance/review-reports/x/r1-evidence.json"` | 映射後列 `tokens==1200`、`evidence_path` 同值;沒這兩欄的舊帳是 None | 本計劃範圍第 1 項 |
| S2 | 切點前 60 天一筆 tokens 800;`--since 30` | 上線前中位數 800、樣本 1 | 總綱第三輪:只讀 90 天會裁掉上線前 |
| S3 | 切點後 rA 有 evidence_path、tokens 500;rB 沒有、tokens 9000 | 上線後中位數 500、樣本 1 | 本計劃範圍第 3 項 |
| S4 | 同鍵兩筆各 1000;另兩筆無 sha 各 400;另一輪同報告 600;另一筆 tokens `"500"`、一筆 `true`;另一筆設計審迴圈 tokens 7000 | 席帳樣本 4(1000、400、400、600) | 範圍 4;`_review_yield_round` 去重先例 |
| S5 | 上線前 tokens 100、200、900;上線後無;evidence_pack off | 上線前中位數 200、樣本 3;上線後「—」;印「目前 evidence_pack 關著」 | 本計劃範圍第 5 項 |

## 實務隱患

- 自我治理:審查系統量自己的效果。處理:只量審查員控制不了的 token 與折入數;不用「回指比例」這種會被規則推高的數。
- 數字可信度:`--tokens` 是編排者自報(同既有成本欄,GIGO)。處理:印樣本數;撤除條件判讀時一併看樣本數。
- 已排除:對外送出:只讀本機帳。
- 已排除:不可逆:只讀帳、不寫任何帳。
- 已排除:金流:不碰付款或點數。
- 資源:整份審查帳讀一次(目前約兩千筆),跟 `gov --stats` 其他段同一量級。

## 回退

- 這段只印不擋;出錯時拿掉印的那段即可,帳不動。

## 不做

- 不改席位編制(總綱 d3)。
- 不加帳欄、不加旗標;tokens 仍由 `canary record --tokens` 自報。
- 不做統計顯著性檢定:樣本少時只印樣本數,由人判。

## 依據來源

| 機制 | 依據 | 出處 |
|---|---|---|
| 先量 token、不動編制 | 使用者 d3;先量再改編制的先例 | [[Projects/證據先行代碼審_計劃]] d3;[[Projects/代碼審收尾強化_計劃]] |
| 同席同報告去重 | `_review_yield_round` 的說明:同席同報告的留痕與載體兩筆以席名加報告 sha256 併成一筆 | `scripts/lumos` 的 `_review_yield_round` |
| 限定證據後 token 下降 | OpenCodeReview 限定證據與工具集後 token 少 5–15 倍 | [[Projects/靜態翻出AI隱含決定與證據先行審查_調研]] |
| 量不受審查員控制的數 | 總綱 RETIRE-IF 推論:回指比例會被規則推高 | [[Projects/證據先行代碼審_計劃]] |

REVISIT:[when-status:Projects/記帳依據判讀與誤報紀錄_計劃=done][by:2027-06-30] 依據判讀上線後才有 evidence_path 欄與 `_REVIEW_BASIS_SINCE` 常數;到時確認欄名與常數名一致再實作範圍 1–3
