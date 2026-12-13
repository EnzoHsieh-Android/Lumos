preflight-4: ran

# r1 收貨紀錄(每席token統計)

## 首輪前掃(2026-12-11,編排者)

四項清單:①未定義的詞 ②壞引用 ③範圍自相矛盾 ④機械宣稱驗語意。

### 語意類(修真檔、留痕)

1. 統計段怎麼拿到沒篩過的列
   - 改前:「自己從審查帳整份讀」。
   - 改後:`cmd_gov` 在套 `--since` 篩選之前另留一份審查帳列給這一段,不重讀檔。
   - 依據:`cmd_gov` 先 `load` 全部帳、再 `rows = [r for r in rows if … >= cutoff]`,`_render_gov_stats` 拿到的是篩過的列。
2. tokens 型別沒人擋
   - 改前:沒寫。
   - 改後:只有非負整數(不是布林)的 tokens 算進中位數。
   - 依據:`_GOV_FIELD_TYPES` 沒有 `tokens`,`_gov_event_types_ok` 不擋怪值。
3. 去重先例的出處
   - 改前:依據來源表指 Systems/loop-convergence-recording。
   - 改後:指 `_review_yield_round` 的說明。

### 其他(直接修)

- 「代碼審帳」沒定義:補 `_roster_kind` 不是 design。
- 載體怎麼認:照 `_review_yield_round`(第一筆帶 `findings_set` 的帳)。
- 時間比較:用 `_loop_ts_key`,讀不出時間的列不算。
- 開關讀法:指名 `_evidence_pack_config`、`_review_basis_config`(兩份前置計劃定的)。

## 舊否決比對

- `lumos rejections` 掃 token、成本、消融:唯一相關是 [[Projects/代碼審收尾強化_計劃]] 否決「先跑消融實驗」、決定先量;本計劃正是只量不改編制,不撞。

## 席報告收貨(四席全數交回後一次寫入)

- 正確性:6 條(major 2);整合:7 條(major 2);資源併發:7 條(major 1);架構對齊:5 條(major 2)。共 25 條、blocking 7。
- 整合、資源併發兩席首交時每條都沒附引句(quote-check 抽不到);依手冊「續談只准問它自己講過的話」請兩席補引句,兩席照原內容重交、只加引句行,卷證存的是重交版。
- 正確性席第 1 條的引句外層又包了一層「」,被截成「「上線後」」不到 10 字;那條改由編排者機械重現(見下表)。
- report-normalize:四份都已正規化。quote-check:補交後整合、資源併發、架構對齊全數錨定;正確性 2 句錨 1 句。refcheck:missing 0。

## 編排者機械重現

| 發現 | 指令 | 結果 |
|---|---|---|
| 正確性1:上線後窗口從切點算 | `grep -n "上線後" governance/review-reports/每席token統計/r1-snapshot.md`(第 36 行:切點後 90 天內) | HIT |
| 正確性2、整合1:乾淨輪沒載體被排除 | `sed -n 20428,20438p scripts/lumos`(`_cap_hint_round` 乾淨輪算 0 的分支) | HIT |
| 整合2、正確性3:窗口無資料提前結束 | `sed -n 19370,19376p scripts/lumos` | HIT |
| 資源併發1:大整數溢位 | `python3.14 -c "import statistics; f'{statistics.median([10**400,10**400]):g}'"` → OverflowError | HIT |
| 架構對齊1、2:另寫認載體與去重 | `sed -n 20364,20385p scripts/lumos`(`_review_yield_round` 已回 F 與 has_carrier,鍵是席名加 sha) | HIT |
| 其餘 minor | 讀快照原文即可確認缺口 | 採信 |

## 先查世界

- PRIOR-ART: 中位數大整數溢位——Python `statistics.median` 偶數筆時取兩數平均(會轉浮點),整數過大即 OverflowError(席位實測重現);採用整數算法(偶數筆相加整除 2)並設上限 10 億。https://docs.python.org/3/library/statistics.html#statistics.median
- PRIOR-ART: JSON 大整數——Python 3.11 起 int 與字串轉換預設上限 4300 位,超過丟 ValueError;帳列在讀帳時就被略過,列為已知邊界。https://docs.python.org/3/library/stdtypes.html#int-max-str-digits
- 其餘(乾淨輪、去重、窗口、段落位置、開關警告)都有本 repo 既有做法可照抄(`_cap_hint_round`、`_review_yield_round`、`_render_gov_stats` 的提前結束、`_note_lint_config` 的 warnings),不另查世界。

## 折入

25 條全折。分組:①折入數改用 `_cap_hint_round`(乾淨輪算 0)②去重沿用 `_review_yield_round` 的鍵、先挑有效 tokens 再去重 ③窗口:上線後從切點到今天、一輪以最早一筆時間只歸一段 ④中位數整數算、tokens 上限 ⑤新段獨立函式、節點縮限時不印 ⑥代碼審只認 `_roster_kind == "code"`、round 只收字串、evidence_path 要非空字串 ⑦取鍵函式與開關 warnings ⑧落點改 Systems/loop-convergence-recording、型別表旁加註解、帳量數字更正。

## 鏡像核對

- 結果:25 條都找得到對應處理;另找出 evidence_path 型別登記跟前置計劃衝突、為什麼節仍把無指紋誤去重列為要補的洞、每輪與每迴圈折入數口徑、S5 折入數前提缺、取鍵函式名寫成既有、review_basis off 的反向偏差沒寫。全部修進計劃(第二次提交)。
