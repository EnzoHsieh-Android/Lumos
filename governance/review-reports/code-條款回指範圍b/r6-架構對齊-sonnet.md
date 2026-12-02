severity: minor

## 三問

**1. 分層與依賴方向:對齊。**
- `_clause_id_key`、`_scope_rows`、`_scope_cover_since` 都放在範圍覆蓋區塊(`scripts/lumos:15349`、`15540`)。
- 它們由 `_spec_gate_scope_part`、`_spec_gate_push_scope`、`_spec_trace_scope` 呼叫。
- 條款列照舊走 `_clause_rows_noindex`(`scripts/lumos:14712`),沒有跨層直呼。

**2. 命名與錯誤處理:大致對齊,有一處小差異(A1)。**
- `_scope_rows` 回 `(rows, err)`,跟專案「讀不了就照實講」的寫法同一套。
  - file: `scripts/lumos:16378`(`_clause_bindings_for`)就是 try 接例外、回 `([], 一句原因)`、呼叫端印出來不炸查詢。
  - 規格閘那端的輸出「⚠ 判不了範圍覆蓋(讀條款丟 …),條款綁定那一道照樣檢查」也跟全檔「判不了/讀不了」措辭一致。
  - 只有細節不同:`_clause_bindings_for` 接 `(ValueError, OSError)` 並帶例外訊息,`_scope_rows` 只接 `ValueError` 且只回類名。這裡只有 `ValueError` 會出現,不算分歧。
- 函式內 `import unicodedata`:檔頭 `scripts/lumos:63` 已有 module 級 `import unicodedata`。
  - 檔內另有 `scripts/lumos:38961`、`63728`、`63972` 三處函式內 import,還有 `import unicodedata as _ud` 多處,所以新寫法沒有引入新做法。
  - 它在 module 級已匯入的情況下算多餘,但這屬於風格,不列。
- 手冊補的變異清單:
  - 位置在 `skills/lumos-code-loop/SKILL.md`〈一輪怎麼跑〉第 1 點底下,緊接「首輪派審前先自己變異」。
  - 寫法同鄰居:粗體前綴、冒號、括號補來源、卷證路徑用 `governance/review-reports/<迴圈>/cap-retro.json`。
  - 位置在鄰居旁,寫法也一致,對齊。

**3. 第二種做法:有一條 minor。**

## A1 條款號排序出現第二種寫法
severity: minor
blocking: 否

- file: `scripts/lumos:15349`(`_clause_id_key`)。
- file: `scripts/lumos:82060`、`82508`、`82513`、`16610`、`16934`、`14517`、`14903`、`15689`、`77009`。這些地方對同一批條款號都還是 `sorted(..., key=lambda x: int(x[1:]))`。
- 專案裡沒有現成的條款號排序或自然排序工具可重用。`_pq_stage_sort_key`(`13909`)是別的用途。
- 新鍵存在的理由成立:超過 4300 位的條款號轉 `int` 會丟 `ValueError`。
- 但現在同一批 `S<數字>` 排序有兩種寫法:範圍相關三處(`15512`、`18082`、`82327`)用 `_clause_id_key`,其餘照舊用 `int`。
- 這是 r6-intake 已代裁「不擴」的範圍。不擴就等於這兩套會並存,之後接手的人要猜該用哪一套。
- 降為 minor 的理由:新鍵跟 `int` 排序在合法輸入上結果相同,而且 docstring 把來源和原因寫明了。
- 要補的是回頭條件,不是現在改:在 `_clause_id_key` 的 docstring 或 `Systems/規格閘` 寫一行 `REVISIT`,說明其餘 `int(x[1:])` 排序何時收編進同一個鍵,例如基準版那兩處共用路徑被處理時。

引句:「ids = sorted(first, key=_clause_id_key)」

不對齊共 1 條,其中 major 0 條。

最嚴重 severity:minor;blocking 共 0 條
