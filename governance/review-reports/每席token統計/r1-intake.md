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
