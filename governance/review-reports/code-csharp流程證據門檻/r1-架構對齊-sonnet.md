severity: minor

整體來看，這份 diff 跟專案既有的做法大致一致。題目規格沿用 `_stack_spec_by_id` 和 `shape_only` 這類旗標，提示句分題走 fmt 參數，沒有事後 `.replace`。寫側與讀側共用 `_disp_test_only_err`。沒有跨層直呼，也沒有另一套查規格的方式。唯一的出入是 tension 缺證據那句的處理手法，跟 satisfied 那句不同（F1），屬於結構對、寫法不齊。另外測試檔裡 `_TENS_SEQ ="class` 少了一個空格，推測是這次順手帶進來的雜訊，純格式，不列 finding。

**1. 分層與依賴方向：對齊。**
- 兩個常數 `_CS_FLOW_WHEN` 和 `_CS_RETRY_WHEN` 放在題目表之前，跟 `_EXTCODE_WHEN` 同一個位置和命名。題目用 `list(...)` 展開，跟外部回應碼題的 `list(_EXTCODE_WHEN)` 一樣，見 ``file: `scripts/lumos:44804` ``。
- 寫側在 `_dispositions_validate` 裡用迴圈內已有的 `spec`，見 ``file: `scripts/lumos:86623` ``。
- 讀側在 `_one` 裡用 `_stack_spec_by_id(qid)[1]`，見 ``file: `scripts/lumos:96490` ``。`_backing_warn` 也是各自查規格，所以不算跨層。
- `_disp_test_only_err` 只收 `spec` 和證據字串，不碰檔案或 git，依賴方向跟 `_disp_type_err` 一樣單向。
- 檢查放在 `_dispositions_validate` 和 `_one` 兩處，沒有塞進 `_disp_satisfied_shape` 或 `_dispositions_tension_shape`。形狀函式讀側也會用，但讀側 satisfied 並不經過 `_disp_satisfied_shape`。跟 `kt-situation` 在迴圈裡分流的先例同一個層次，見 ``file: `scripts/lumos:86629` ``。

**2. 命名與錯誤處理：大致對齊，有一處不齊（F1）。**
- 函式前綴 `_disp_*` 和旗標 `test_evidence_only` 的取名，跟 `shape_only`、`needs_backing` 一致。
- 錯誤回傳方式：`_disp_test_only_err` 回單句或 `None`，跟 `_disp_type_err` / `_disp_value_type_err` 一致，見 ``file: `scripts/lumos:86564` ``。
- fmt 的預設值有兩種寫法並存。新增的 `_disp_evidence_fmt` 回 `None`，由各函式用 `fmt or _DISP_EVIDENCE_FMT` 補上。`_disp_value_type_err` 則直接把常數當預設值。docstring 已說明原因是常數定義順序，所以我不列。

**3. 第二種做法：僅在 tension 缺證據那句有輕微分歧（F1）。** 其餘沒有。

### F1 缺證據的提示句，satisfied 與 tension 用了兩種組句方式
severity: minor
blocking: 否
引句:「return f"chosen=suggested 要附 evidence({fmt[0]})"」
同一份 diff 裡，satisfied 缺證據那句是 `f"satisfied 要附 evidence({fmt[0]})"`。預設的 fmt 組出來剛好等於舊句，所以只有一條路徑。tension 則另開 `_disp_suggested_missing(fmt=None)`，用 `None` 分支硬留舊句。原因是舊句帶「這次改動裡採新做法的那一行」，跟 fmt[0] 不一樣。

結果是同一類提示（缺證據）有兩種組句機制。之後新增一題有不同證據規則的題，要改兩處而且做法不同。對照：satisfied 見 ``file: `scripts/lumos:86601` ``，tension 的 `_disp_suggested_missing` 見 ``file: `scripts/lumos:86900` ``。

不對齊共 1 條，其中 major 0 條
最高等級:minor
