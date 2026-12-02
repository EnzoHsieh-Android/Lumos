severity: clean

資安-sonnet 對 r7-snapshot.patch 全份審查,沒有成立的 finding。攻擊面逐項看過,結果如下。

1. **`int(c[1:])` 三處**:`_scope_cover`、`_spec_trace_scope`、`_choice_scope_hint` 都只會收到 `f"S{int}"` 形狀的條款號。
   - 來源是 `clause_bindings` 裡的 `int(m.group(1))`。全形數字會先被轉成半形,超過 4300 位的條款號在那裡就丟 ValueError。
   - 我實測了 4300、4301、5000 位,半形與全形各一組:
     - `_scope_rows` 把例外轉成字串回傳。
     - `_spec_trace_scope` 回傳原因字串,沒有 traceback。
     - 推送前 `_spec_gate_push_scope` 看到 `err` 就擋(fail-closed)。
     - 規格閘只印 ⚠,條款綁定那一道照樣檢查。
   - 直接呼叫 `_scope_cover(text)` 不帶 rows 時,4301 位以上會丟 ValueError。但呼叫端只有規格閘與推送前兩處,都先經 `_scope_rows` 傳 rows 進來。
   - 沒有哪個外來輸入能讓檢查被跳過而放行。

2. **選擇點帳上的條款回指**:`_choice_scope_route1` 取 `Projects/x#S<任意文字>` 後,要先過 `plan in live` 與 `cid in v["clauses"]`,才會走到 `_choice_scope_hint` 那條 `int(c[1:])`。`v["clauses"]` 的鍵是規整過的條款號,帳上亂寫的值進不到排序。其餘例外(`reach_clauses` 形狀不對、`ctx.view` 因超長條款號丟例外)都由唯一的呼叫端 `_choice_scope_fill` 接住,只是不印提示,不影響擋或放行的判定。

3. **RUF001 放行**:放行的是 `scripts/lumos:13952` 那一行 `_SCOPE_MARK_VARIANT_RE`,字元類裡只有刻意寫的 `［ 【 ：`。放行用 key 綁行指紋,不是整檔放行,沒有擴大放行別的全形字元。

4. **skills 新句子**:新增的句子是範圍標記寫法、條款用詞、變異測試做法,以及要求編排者給席位一整行字面的刪除指令。沒有指示子代理做危險動作。
   - 唯一要留意的是刪除指令的 `{loop}`、`{席名}` 若沒填就照抄,會刪到上層目錄。這靠編排者填字面值,在單人、AI 依序操作的威脅模型下不成立,所以不列 finding。

5. **`LUMOS_SCOPE_COVER_SINCE`**:有驗證是不是真日期,不合法就退回預設並印提醒。能設環境變數的人本來就是本機使用者,不算洞。

我的臨時目錄已用派工詞給的那一行刪除。

最嚴重 severity:clean;blocking 共 0 條
