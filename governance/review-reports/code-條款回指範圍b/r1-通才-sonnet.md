severity: minor

## G1 `_scope_marks_strip` 在標記與反引號都很多的長行上是平方時間
severity: minor
blocking: 否
file: `scripts/lumos:13937`(`_scope_marks_strip` 的 spans 過濾),`scripts/lumos:13944`(迴圈裡每個標記都 `"".join(out)` 重組一次)

失敗情境:
- 一份計劃的單一行有約 2 萬個「反引號 span 加 `[scope:1]`」,這是構造的最壞輸入,正常計劃不會有。
- `_scope_marks_strip` 對每個標記都用 `any(...)` 掃整份 `hidden` 清單,也在每個標記上重組整個 `head`,所以總工作量是 標記數 × span 數。
- 這支函式在 `_clause_body_of`、`_clause_block_sha`、`_choice_plan_view`、`_choice_plan_sections`、`_scope_items` 都會被呼叫。長行出現時,規格閘、推送前、choice-layer 都會卡住。
- 我在 `/tmp` 用唯讀載入主程式做了實測。輸入是 `"- [S1] x " + "`c` [scope:1] " * 20000`。

| 函式 | 耗時 |
|---|---|
| `_inline_hidden` | 0.014 秒 |
| `_strip_inline_markup` | 0.015 秒 |
| `_scope_marks_strip` | 18.8 秒 |
| `_clause_rows_noindex` | 0.05 秒 |

- 5000 組時是 1.18 秒。
- 改成「只有標記」交錯一般字(`"a [scope:1]b " * 20000`)時,`head` 重組那段也要 1.2 秒。
- 同一行的 `clause_bindings` 與 `_inline_hidden` 都是線性,只有這支新函式把它變成平方。計劃〈用詞〉明說「掃描是線性時間」,這裡沒做到。
- 全域規則要求修完先對大型輸入跑效能檢查,測試套件裡沒有對應的大輸入測試。

修法方向:`hidden` 已排序且不重疊,用雙指標或二分法判重疊。`head` 改成只維護「目前輸出末端是否有非空白字」的旗標,不要每個標記都重組字串。

引句:「+             if not any(a < mm.end() and mm.start() < b for a, b in hidden)]」

## 通才八角度的其餘結論(沒有可列的缺陷)
- **簽名與回傳形狀,呼叫端與測試替身**:
  - `clause_bindings` 多了 `scope` 與 `scope_bad`。所有呼叫端(`scripts/lumos` 的 54365、77504、80470、80549、83540 行)都只用 `r.get(...)` 或不碰新欄位,沒有人依賴欄位數。
  - `_choice_ledger_status` 與 `_choice_reach_fill` 的新參數都是預設 `None`,呼叫端只有 `cmd_choice_points`,測試裡沒有替身。
  - `_plan_sources_is_new` 多了 `since`。測試替身 `lambda *a, **k: True`(`scripts/test_lumos.py:142911`)吃得下 keyword,另外三個呼叫端沒傳 `since`,行為不變。
  - `_plan_sources_block_event` 抽出 `_gov_vc_fp_seen`。替身 `lambda *a, **k: None` 沒受影響,`-k psrc_block` 6 支與 `-k sources` 143 支全綠。
  - `_choice_plan_view` 的 `scope` 欄只被範圍提示讀,沒有進判讀依據(`block`、`all`)。
- **沒寫新標記的計劃指紋不變**:我把舊提交 a6074273a 與 d3f2971d6 的 `_clause_block_sha` 和 `_clause_body_of(keep_code=True)` 對 390 份計劃逐份比對,只有新計劃本身(條款回指範圍_計劃)不同。
- **被刪掉的守衛**:`_gov_vc_fp_seen` 與原 `_plan_sources_block_event` 比對條件逐項相同(kind、fp、plan、stage),`OSError` 與讀不到時照樣回 False。
- **新守衛與跨檔追蹤**:
  - `_spec_gate_push_bad_head` 與 `_spec_gate_push_bad_tail` 把範圍覆蓋、依據來源、選擇點、帳讀不到幾種原因混在一起時,標題遞迴都收斂。
  - 範圍提示的路二用到的 `_impact_home_map` 有備忘,不會每行重算。
  - 測試總開關 `LUMOS_SCOPE_COVER_SINCE=9999-12-31`(`scripts/test_lumos.py:161`)讓既有測試停在生效前,12-15 之後不會成批變紅。
- **實測的邊界輸入**:多行 HTML 註解、CRLF、全形空格與 tab 的編號、四位數編號都沒有誤判,錯位提示的行號也對得上。

最嚴重 severity:minor;blocking 共 0 條
