preflight-4: ran

# r1 收貨紀錄(記帳依據判讀與誤報紀錄)

## 首輪前掃(2026-12-11,編排者)

四項清單:①未定義的詞 ②壞引用 ③範圍自相矛盾 ④機械宣稱驗語意。①②③與存在類直接修真檔;語意類逐條列改前→改後。

### 語意類(修真檔、留痕)

1. 凍結閉包
   - 改前:「這些欄位不進凍結閉包、不被任何閘讀。」
   - 改後:新欄位隨帳列整行進凍結閉包的指紋(閉包本來就收整行),處置閘、凍結判定、回放不讀;S7 補回放判定相同。
   - 依據:`scripts/lumos` 凍結判定收 `"rows": raw` 與 `all_row_shas`(整行)。
2. 區塊切分撞舊否決
   - 改前:「到下一條的 severity: 行或下一個同級以上標題為止,先到者為準」。
   - 改後:只用 `_report_severity_lines` 的宣告行切,不讀任何標題;計劃新增〈舊否決比對〉節。
   - 依據:`_report_findings_missing_severity` 說明記的使用者裁甲(逐段找範圍三輪被標題寫法打穿)。新形狀不分析標題結構,屬於裁甲允許的「只看宣告行」做法;未動核心裁定節,不升級為正式發現。
3. 去重鍵出處
   - 改前:依據來源表指 Systems/loop-convergence-recording。
   - 改後:指 `_review_yield_round` 的說明(同席同報告兩筆以席名加報告 sha256 併筆)。

### 矛盾、未定義、名字類(直接修)

- 標題層級「同級以上」沒基準:隨第 2 條一起刪除。
- 記帳端沒核對證據包範圍與讀檔防護:範圍 2 補讀檔照證據包讀端、head 對本輪派工單 `base_commit`(`_fix_dispatch_base`)、format 核對。
- `review_basis.gate` 沒預設值、非法值、讀法:範圍 8 補(沒設=on、看不懂當 on 並警告、`_review_basis_config` 照 `_note_lint_config` 形狀)。
- 欄位數寫「三個」實際五個以上:範圍 3、5 列明七個欄位與型別(basis_items、basis_total、basis_rev、evidence_path、evidence_sha256、false_positives、false_positives_total)。
- off 時「不寫新欄位」與「記 path 與 sha」打架:改成 off 時連路徑與 sha256 也不記。
- S6 漏 `rule:`、沒寫條款從哪棵樹讀:S6 與範圍 2 補;條款從 head 樹讀、用 `_clause_rows_noindex`。
- 沒限定只判代碼審:範圍 1 與 S1 補(`_roster_kind` 為 design 時不跑)。
- basis_items、false_positives 每筆鍵名與「來源」取值:範圍 3、5 補。
- 密鑰命中怎麼認:範圍 2 定 `source` 等於 `secret-scan`;證據包計劃沒寫字面鍵名,改在本計劃定讀端鍵名,文末 REVISIT 要求證據包實作照用(沒有回頭改已過審的證據包計劃)。
- pitfalls 題目編號讀哪幾張表:`_STACK_QUESTION_SPECS` 每題 `id` 加 `_PITFALL_QUESTIONS` 的鍵;`_PITFALL_GENERAL` 沒編號不收。
- `_REVIEW_BASIS_SINCE` 值、壞時間列、測試總檔預設:範圍 8 補(合進主線隔天、讀不出當生效前、測試總檔預設推到 9999-12-31)。
- 圍欄、引句行、總結句的定義沿用既有:範圍 1 寫明 `_visible_lines`、`引句:` 開頭、`_SEV_SUMMARY_LINE_RE`、`repro:` 用 `keep_fenced=True`。

## 排乾結果

- refcheck:ok 2、missing 0。
- prose-lint:沒掃到。
- pitfalls --check:有節。
- spec-gate:預期值表 13 列格式過;13 條測試全懸空(未實作,合法)。
