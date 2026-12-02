severity: major

## G1 `[noclause:]` 理由含行內反引號時,範圍項本身判為合格,疑似變體提醒卻說它「寫歪了,不算數」
severity: major
blocking: 是
file: `scripts/lumos:15402-15404`(`_scope_cover_hints`)、`scripts/lumos:13975-13981`(`_scope_mark_spans`)、`scripts/lumos:15365`(`_scope_items`)

白話:修補 C1 只讓「讀回指、剝除、疑似變體、錯位」四處對 `[scope:]` 一致。`[noclause:]` 的理由欄另有一套判法,兩邊在這裡對不上。

- **`_scope_items`(範圍項是否合格):**用 `_clause_visible` 刪掉反引號段後再讀理由。r1 E1/C2 的決定是「理由只算看得見的字」,測試 S12 在 154485 行釘著 `[noclause:`碼` 只改手冊措辭]` 為合格。
- **`_scope_mark_spans`(新判法):**拿原文位置判,標記形狀跟反引號段重疊就當不是標記。
- **後果:**反引號夾在理由中間的合格免條款標記,`_scope_cover_hints` 的 `_scope_mark_variants(ln)` 會把它報成疑似變體。
- **修補前:**舊版對 NUL 遮罩後的 `vis` 判,不會報。

重現(已在 `a253b25e2` 與 HEAD 兩版各跑一次,輸出不同):

```
text = "# x\n\n## 範圍\n\n1. 甲 [noclause:`碼` 只改手冊措辭]\n2. 乙 [scope:1] 無\n\n## 驗收條款\n\n- [S1] 當 x,應 y [test:t_a] [scope:2]\n"
m._scope_items(text)["items"][0]["noclause"]   # '只改手冊措辭'(合格),problems == []
m._scope_cover(text, m._clause_rows_noindex(text))["hints"]
```

- HEAD 輸出:`['[spec-gate] 範圍覆蓋: ⚠ 第 5 行:[noclause:`碼` 只改手冊措辭] 像免條款標記但寫歪了,不算數', '[spec-gate] 範圍覆蓋: ⚠ 第 6 行:[scope:1] 不在條款定義行,不算數']`
- `a253b25e2` 輸出:只有第 6 行那條。

後果:作者照提醒把一個本來合格的免條款理由改掉。

測試抓不住:`t_spec_gate_scope_noclause` 的反引號案例只驗 `_scope_items`,不驗 hints;`t_spec_gate_scope_marker_variants` 沒有帶反引號的 noclause。

修法方向:`[noclause:]` 的理由欄在 `_scope_mark_spans` 裡走跟 `_scope_items` 同一套判法(整段形狀看得見,理由內的反引號段不算重疊),或兩邊共用同一個函式。

引句:「variants.append((no, ln[pos:pos + 30], f"像{'範圍回指' if kind == 'scope' else '免條款標記'}但寫歪了,不算數"))」

## G2 空索引 `clause_bindings(text, {}, None, lambda _p: set(), lambda _p: "")` 還有一處沒併進 `_clause_rows_noindex`
severity: minor
blocking: 否
file: `scripts/lumos:78517`(`_situation_rule_insert` 裡的內層 `defined(t)`)

- 修補宣稱「全檔的空索引呼叫共用這一支」。這一處行為跟 `_clause_rows_noindex(t)` 完全等價,但沒改。
- 具體代價:下次有人改空索引的呼叫方式(例如多一個參數),這處會漏掉。

引句:「return [r for r in clause_bindings(t, {}, None, lambda _p: set(), lambda _p: "") if r.get("defined")]」

## 查過、判不影響的項目

- **`_clause_rows_noindex(defined_only)` 的呼叫端:**`_expected_clause_sets`、`_scope_cover`、預期值表、人裁條款、`_ns_clause_rows`(`defined_only=False`)、`_kt_sit_plan_clauses`、`_choice_bound_names`、`_situation_rule_clause_line`,行為都等價。`_kt_sit_plan_clauses` 去掉的 `r.get("defined")` 已由 `defined_only=True` 預設補上。測試裡沒有 `m.clause_bindings = lambda` 或 `setattr` 替身。
- **`_scope_marks_strip`:**對有標記的行,剝除結果跟舊版相同(同一個 `shown` 函式,區段不重疊)。沒標記的行早退原樣回傳,所以指紋不變。
- **`clause_bindings` 改讀原文 `def_raw`:**
  - 與舊版的差別只有一處:`[scope:[test:x]1]` 這類被舊版「先剝欄位、再接起來」湊成合格標記的寫法,現在不再算回指。這是變嚴格,方向跟剝除端一致,不報。
  - HTML 註解:舊讀端的 `_clause_visible` 與新判法的 `_inline_hidden` 都不隱藏註解,所以註解裡的 `[scope:]` 行為沒變。
  - `[manual:…]` 內的 `[scope:]` 一律不讀,新舊一致。
- **`_choice_seg_fill` 交出 `sc["ctx"]`:**
  - `nsha` 為空時提前回傳,沒設 `ctx`,呼叫端用 `sc.get("ctx")` 得 `None`,範圍提示直接空。
  - `_choice_reach_fill` 與 `_choice_kill_survivor_list` 都用同一份 ctx,`_choice_scope_fill` 的簽名只有這兩個呼叫端。
  - 測試替身只換 `_choice_scope_hint`,簽名沒變,例外仍由 `_choice_scope_fill` 的逐鍵 `try` 接住。
  - ctx 建構出錯的路徑:修補前後都在 `_choice_seg_fill` 內,沒有新增暴露面。
- **盲判材料改用 `_home_systems`:**
  - `link_target` 多做 NFC、別名與錨點處理,對圖譜路徑等價。
  - 家節點名與 `_plan_system_links` 的比對更一致。
- **圖譜鏡頭:**`scope-lens-r3.txt` 我沒逐條讀。讀、剝、提醒的合約我只對 `[scope:]` 逐行驗過,`[noclause:]` 那一條即 G1。

附註:我另起 `python3.14 scripts/test_lumos.py -k scope`(複本在 `/tmp/lumos-seat-work/code-條款回指範圍b/通才-sonnet-r3/wt`),跑太久被移到背景,收報時還沒有結果,上面的結論沒有用到它。它跑完後再刪臨時目錄,字面路徑 `/private/tmp/lumos-seat-work/code-條款回指範圍b/通才-sonnet-r3`。

最嚴重 severity:major;blocking 共 1 條
