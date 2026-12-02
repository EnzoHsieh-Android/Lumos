severity: minor

結論:這輪 `_scope_fields` 改排序加二分搜尋、免條款標記改走 `_scope_mark_spans`,新增的範圍函式實量都是線性,沒有時間或記憶體的 blocker 或 major。上一版(37b9d5cf3)有兩處平方時間,這版已消除。我只找到一條 minor。

量測環境:python3.14、同一台機器。三個版本是新版 d94e4e5d4(改動內容等於 1813ee4fe)、上一輪 37b9d5cf3、主線舊版 a6074273a。時間單位是秒,欄位依序是 n=5k/10k/20k/40k。記憶體用 tracemalloc 量峰值。腳本在 `/tmp/lumos-seat-work/code-條款回指範圍b/資源-sonnet-r4/`,收尾已刪,鎖檔 `.warming` 不存在,沒動。

## R1 spec-trace 的範圍欄對「範圍項數 × 條款數 × 每條回指數」做線性掃描
severity: minor
blocking: 否
file: `scripts/lumos:18062`(`_spec_trace_scope`)
場景:每個範圍項都對全部條款掃一遍,再用 list 的 `in` 查回指。`_SCOPE_ITEM_RE` 限制項號 1 到 3 位數,所以項數最多 999,代價實際是 999 × 條款數 × 回指數。
實量(`_spec_trace_scope(text)`,900 項、每條一個回指):

| 條款數 | 5k | 10k | 20k | 40k |
|---|---|---|---|---|
| 新版 | 0.48 | 0.96 | 1.97 | 4.2 |
| 同尺寸的 `_clause_rows_noindex` | 0.26 | 0.49 | 0.96 | 1.9 |

多出的部分約 55 微秒每條,是線性的。每條帶 `[scope:1,…,200]` 時:1000 條 1.5 秒、2000 條 3.1 秒、4000 條 6.3 秒(同尺寸的 rows 只要 0.65 秒)。上一版也是這樣。

實際計劃是幾十條,影響約 0。收斂做法是 `scope_of` 改存 set,或先反向建 `{項號: [條款]}`。給不出實際計劃會踩到的場景,所以只列 minor。
引句:「    items = [{"no": it["no"], "clauses": [c for c in order if it["no"] in scope_of[c]], "noclause": it["noclause"]} for it in sc["items"]]」

## 逐項量測

**單行大輸入,新版**(函式依序是 `_scope_mark_spans`、`_scope_marks_strip`、`_scope_marks_read`、`_scope_mark_variants`、`_scope_fields`,輸入 n 到 40000 個標記):
- 40000 個 `[scope:1]`、`[noclause:…]`、反引號對加標記、不收尾反引號、不收尾 `[scope:`、`[test:] [scope:1]` 交錯,各函式都在 0.01 到 0.23 秒。
- 40000 個不收尾的 `[audit: `、`[manual: `、全形 `[manual：`、`[keeps `,加 `[scope:1]` 在尾巴:最慢的函式 0.03 秒。
- 疑似變體(`[sc`o`pe:1]`、`[scope 1]`、全形括號、`[scope`x`:1]`)和 40000 次 `[noclause:`碼` 只改手冊措辭]`:最慢的是 `_scope_mark_variants` 0.234 秒。
- 40000 組「`理由很長`」的單一 `[noclause:]` 理由:0.02 到 0.09 秒。
- 每一列倍增 n 時,時間約倍增。

**上一版同樣輸入**,有兩處平方:
- `_scope_marks_read`,`[test:t_a] [scope:1] ` 交錯:0.71、2.8、11.2、45.1 秒。新版 0.104 秒(40k)。
- `_scope_marks_read`,`[audit: x [scope:1] ] ` 重複:0.39、1.6、6.2、25.1 秒。新版 0.078 秒(40k)。

**整份計劃端到端**(`_clause_rows_noindex` 加 `_scope_cover` 加 `_scope_items` 加 `_spec_trace_scope`,單條條款的一行塞 n 個標記),`[test:t_a] [scope:1] ` 交錯:
- 上一版 1.57、6.10、25.4、105 秒。
- 新版 0.10、0.20、0.40、0.79 秒。

其餘形狀(`[scope:1]`、反引號對、`noclause`、變體)新舊都線性,0.04 到 1.3 秒。

**大量條款**(900 個範圍項,條款數 5k/10k/20k/40k):
- 新版 `_scope_cover` 0.33、0.65、1.30、2.69 秒,`_clause_rows_noindex` 0.26、0.49、0.96、1.92 秒,`_scope_items` 0.02 到 0.08 秒。
- 新舊版差在 5% 內,線性。
- 全錯標記(`[scope:x] [scope 1] [Scope:1]`)的條款:20k 條 1.5 秒,跟上一版相同。

**共用剝空白函式**(`_strip_spans_ws`,用在 `_slot_strip_keys`):
- 行首縮排加 `[test:v] ` 重複(`indent_only_marks`):舊版 0.04、0.14、0.55、2.19 秒(平方),新版 0.005、0.01、0.02、0.04 秒(線性)。
- 其他形狀(相鄰欄位、大段正文加相鄰欄位、欄位間長空白)新舊相同,線性。
- 範圍標記走同一支(`_scope_marks_strip`):相鄰 40000 個 0.028 秒,縮排版 0.028 秒。

**記憶體**(n=40k,單行約 0.4 到 1.3M 字,新版峰值):
- 單行最大 `_scope_mark_variants` 在 `[noclause:`碼` …]` 重複時 67MB;其他函式最高 36MB。
- `_scope_mark_variants` 的峰值是上一版的約 2 到 3 倍(例:`bt_pairs_marks` 14MB 變 34MB),原因是拿掉反引號後的位置對照表,仍是線性。
- 其餘函式新舊相同。

**真實計劃跑 CLI**(`/usr/bin/time -l`,三個版本都跑過):
- `安全主張驗收閘_計劃`(196KB、69 條條款):`spec-gate --no-run` 新 2.81 秒 / 518MB,上一版 2.79 秒,舊版 2.94 秒;`spec-trace` 新 1.62 秒 / 473MB,上一版 1.69 秒,舊版 1.64 秒。
- `舊句檢查_計劃`(113KB):`spec-gate --no-run` 新 2.40 秒、上一版 2.44 秒、舊版 2.43 秒;`spec-trace` 新 1.55 秒、上一版 1.56 秒、舊版 1.54 秒。
- `條款回指範圍_計劃`:新 `spec-gate --no-run` 2.68 秒、`spec-trace` 1.64 秒;舊版沒有這份計劃所以不能比。
- 常駐記憶體的底噪約 470 到 520MB,各版相同,範圍函式沒有加上可見的量。

**選擇點範圍提示路二**(`_choice_scope_fill`,直接呼叫,假的守衛):
- 每個存活都會對每份進行中計劃的每個範圍項重做 `WIKILINK_RE.findall`,代價 = 存活數 × 計劃文字總量。
- 合成的 10 份計劃、每份 900 項、共 5.2MB,200 個存活要 8.8 秒,400 個要 17 秒。
- 真實計劃全放進去(453 份、4.7MB、518 項),75 個存活只要 0.20 秒;只放最大的 10 份(0.6MB)要 0.02 秒。
- 現實規模下不構成問題,不報成 finding。

## 範圍外
- `_clause_body_of` 對不收尾的 `[audit: `、`[manual: ` 是平方時間:新版 `_clause_body_of`(輸入 `- [S1] 應 ` 加 n 個 `[audit: `)n=2500 / 5000 / 10000 時 0.264 / 1.062 / 4.234 秒;`[manual: ` 是 0.632 / 2.539 / 10.199 秒。主線舊版與上一版結果相同(舊版 `[audit: ` 0.258 / 1.033 / 4.138 秒),所以是既有的 `INV_TAG_RE` 與 `[manual:` 那支正則的問題,這輪沒有改動它們。
- 新版在 `[audit: ` 重複 40000 次、尾巴帶 `[scope:1]` 時 `_clause_body_of` 要 66 秒;`[manual: ` 用 40000 時超過 120 秒的測量上限(10000 時 10.2 秒)。因為它在這輪要改的函式裡,我記錄在此但不列為這輪的 finding。

最嚴重 severity:minor;blocking 共 0 條
