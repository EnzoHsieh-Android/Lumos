severity: clean

席名:邊界-sonnet(finding 字母 E)。我沒有找到 blocking 或非 blocking 的發現。

## 實跑範圍
- 實跑在副本與臨時 fixture,沒碰被審 repo。程式用 `git archive HEAD`(857e48a41)取出;repo 的 `scripts/lumos`、`scripts/test_lumos.py` 沒動。
- 條款號形狀有 `S0`、`S007` 與 `S7` 並存、全形 `S１２`、阿拉伯-印度 `S١٢`、天城文、泰文、高棉、數學粗體 `S𝟕`、`1٢`、4300 位、4301 位、10 萬位、4301 個前導 0 加 5。
- 另放了 `S²`、`S⑧` 這類 `\d` 不認的形狀。
- 走過規格閘、推送前、spec-trace、選擇點提示四處。

## 結果
- **規整與排序**:`clause_bindings` 回的 id 一律是 `S<整數>`。`S007` 變 `S7`,全形、阿拉伯-印度、天城文、泰文、`𝟕` 都變半形整數。
  - `S²`、`S⑧` 本來就不是條款。
  - 高棉 `S១` 規整成 `S1`,與 `S1` 重複,走既有的重複定義規則。
  - `S0` 排最前。
  - 三處 `int(c[1:])` 排序在這些形狀下都沒丟例外,順序是數字序(`S0、S1、S7、S10`)。
- **規格閘**(`spec-gate --no-run`):
  - 4300 位:rc 0,沒有 traceback。
  - 4301 位、10 萬位、前導 0 型:rc 1,印「判不了範圍覆蓋」與「測試索引建不起來(ValueError…)」,沒有 traceback。
  - `S007` 與 `S7` 並存:先報重複定義,rc 1。
- **推送前** `_spec_gate_push_scope`:4301 位與 10 萬位都回 `['[範圍覆蓋] Projects/甲_計劃.md:讀條款丟 ValueError,判不了範圍覆蓋']`,不丟例外。
  - 4300 位的新計劃整齊擋下,整套 `_spec_gate_push_check` 約 0.2 秒。
- **spec-trace 範圍欄**:`_spec_trace_scope` 對 4301 位以上回 `({}, None, 'ValueError: …')`,不崩。
- **選擇點提示**:`_choice_scope_hint` 與 `_choice_scope_fill` 對 4301 位的計劃,hint 丟 ValueError,fill 接住回 `{}`,整段不印。
  - 4300 位正常印。
- **帳上留舊寫法的條款號**:`#S007`、`#S１２`、`#S0`、5000 位號、`#S`、`#Sabc` 都不崩。
  - `view["clauses"]` 的 key 是規整後的 `S7`,所以 `S007` 對不上,路一靜默跳過、退回路二。路二命中時印「第 2 項(還沒有條款)」。
  - 本碼寫進帳的 reach 條款號都來自 `clause_bindings`,本來就已規整,沒有實際失敗場景,不報。
- **外部傳 rows**:`_scope_cover(text, rows)` 的呼叫端只有 `_spec_gate_scope_part` 與 `_spec_gate_push_scope`,rows 都來自 `_scope_rows`。測試替身不傳手造 rows,沒有未規整的條款號進來。
- **int 上限調低**:設 `PYTHONINTMAXSTRDIGITS=640` 時,641 位在 `_scope_rows` 被接住,640 位正常。
- **`[scope:N]` 的值**:只收 1 到 6 位半形數字,不受條款號長度影響。

## 已知範圍外
- 以下 traceback 是已知共用路徑,不報:`cmd_spec_trace` 開頭的 `int(m) for m in SPEC_CLAUSE_RE.findall(text)`,和 `_spec_gate_push_check` 內 `_expected_push_one` 到 `_expected_clause_sets`。
- 兩處基準版 a6074273a 就崩,r6 G3 已代裁不擴。
- 4301 位時 spec-trace 與 `--json` 仍崩,推送前整套 `_spec_gate_push_check` 仍丟 ValueError,本席實跑重現,不重報。

## 修補配對案例驗收(`r7-intake.md`)
- **G1 repair(拿掉 `_clause_id_key`、改回 `int(c[1:])`、規整與 ValueError 由 `_scope_rows` 接住)**:成立。
  - `-k scope_huge_clause_no` 4 條全過。
  - 我把 `_scope_rows` 的 `except ValueError` 改成 `except KeyError`,E1 規格閘與推送前兩條翻紅,規整與排序兩條不受影響。
  - 孤兒條款、spec-trace 欄、選擇點提示三處的排序翻紅,依編排者在複本的變異紀錄,我沒有重做。
- **G1 preserve(超長條款號行為同 r6)**:成立,見上面規格閘與推送前兩項。
- **doc 列(手冊改法出處、「存活落在碰不到的分支時刪掉那段」)**:純文件,不在邊界鏡頭內,沒驗。
- **放行列(條款號重複定義時先報範圍覆蓋、詞後緊接反引號段)**:不在本席鏡頭,沒驗。

## 固定席(圖譜鏡頭)
我只讀了 `scope-lens-r7.txt` 的節點清單與 INVARIANT 摘要。邊界鏡頭範圍內,這次修補只改三處排序鍵,沒有碰這些節點宣稱的行為或合約,判不影響。

## 已刪臨時目錄
已跑:`rm -rf /tmp/lumos-seat-work/code-條款回指範圍b/邊界-sonnet-r7`。

最嚴重 severity:clean;blocking 共 0 條
