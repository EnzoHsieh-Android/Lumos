severity: major

我實跑了約 120 種輸入,找到 1 條 major、3 條 minor。其餘輸入都處理得對:全形數字、全形逗號、`[Scope:2]`、`［scope:2］`、`[scope :2]`、`[scope=2]`、沒收尾標記、0 和 7 位數、重複標記、CRLF、BOM、純 CR、NUL、空計劃、999 項、`###` 子標題、`1)` 和 `1.標題`、一半剛好的範圍節、HTML 註解和圍欄裡的範圍項、`created` 等於生效日、`created` 帶時間。這些要嘛正確放行,要嘛有 ⚠ 提醒。

鎖檔 `d1193024…json.warming` 的內容是 PID 21587 加時間戳 1796114348。我沒有刪它,也沒有動它。

## E1 `[noclause:]` 理由用反引號墊字數,可繞過「至少 4 字」,輸出裡還混進 NUL
severity: major
blocking: 是
file: `scripts/lumos`,`_scope_items` 在 `vis = _scope_visible(ln)` 那段取理由,`_scope_noclause_ok` 判字數(r1-A.patch 約第 319-340 行與第 298-301 行)

`_scope_visible` 把反引號 span 換成 `\0`,長度保留。`reasons` 因此帶著 `\0`,而 `_scope_noclause_ok` 拿 `len(r.strip())` 判斷,把 `\0` 也算成字。計劃要求這條判法「沿用 [manual:]」,而 `[manual:]` 走 `_clause_visible`,反引號內容是被刪掉的,不是換成 `\0`。兩邊因此不一致。

後果有兩個:
- 理由只有一個實字,加上一段反引號,就能過關。範圍項沒條款卻被放行,擋不到。
- `\0` 會原樣進到 `item["noclause"]`。spec-trace 的人讀版印出空白洞,JSON 的 `noclause` 欄位帶 NUL。

重現(在 `/tmp/lumos-seat-work/` 的暫存目錄,已刪):
```
t = plan(["1. 甲","2. 乙 [noclause:`abcdefgh` 好]"], ["- [S1] 應 x [scope:1] [test:t_a]"])
L._scope_cover(t)["problems"] == []          # True,放行
[i["noclause"] for i in L._scope_cover(t)["items"]]
  -> [None, '\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00 好']
L._clause_rows_noindex(plan(["1. 甲"],["- [S1] 應 x [manual:`abcdefgh` 好]"]))[0]['manual']  -> []   # 同樣字串在 [manual:] 被拒,狀態 untagged
L._spec_trace_scope_lines([{"no":2,"clauses":[],"noclause":<上面那筆>}], None)
  -> ['範圍覆蓋:', '  範圍項 2:免條款(           好)']
```
引句:「good = next((r.strip() for r in reasons if _scope_noclause_ok(r)), None)」

修法:取理由時用刪除隱藏 span 的版本(同 `_clause_visible`),不用 `\0` 版。

## E2 `[scope:]` 寫在 `[test:…]` 裡面時被安靜吞掉,沒有任何提醒
severity: minor
blocking: 否
file: `scripts/lumos`,`_scope_marks_read`(`INV_TAG_RE.sub("", text)` 先剝)與 `_scope_cover_hints`

輸入 `- [S1] 應 x [test:t_a [scope:1]]`:
- `rows` 回 `scope=[]`、`scope_bad=[]`、`refs=['t_a [scope:1']`。
- 範圍回指沒算進去。
- `[scope:1]` 在合格形狀位置,所以不算變體。
- 它又在定義行上,所以不算錯位。
- 結果:一個「寫了卻沒算數」的標記完全沒有 ⚠。

這種標記在新計劃會讓範圍項顯示沒條款回指,只是原因看不出來。
引句:「t = INV_TAG_RE.sub("", text)」

## E3 兩處二次方時間:`_scope_marks_strip` 與 `_scope_items` 的子項累加
severity: minor
blocking: 否
file: `scripts/lumos`,`_scope_marks_strip` 迴圈內的 `head = "".join(out)`,以及 `_scope_items` 的 `cur["text"] += "\n" + …`

實測:
- 單行 10 萬個 `[scope:1]`(約 1MB):`_scope_marks_strip` 花 23.8 秒。1 萬個標記是 0.25 秒。
- 單一範圍項底下 8 萬行子項:`_scope_cover` 花 3.84 秒。2 萬行是 0.3 秒,行數四倍、時間 13 倍。

這種規模在真實計劃裡幾乎不會出現,所以只列 minor。改法是用 `len(head.strip())` 的旗標取代每圈重組字串,子項改收進 list 最後再 join。
引句:「head = "".join(out)」

## E4 範圍節無法判定時,新計劃仍對每條條款印「沒有 [scope:]」
severity: minor
blocking: 否
file: `scripts/lumos`,`_spec_gate_scope_part` 末段 `if new and cov["orphans"]:`

新計劃的範圍節是散文(`範圍改用 1. 2. 編號才會檢查`)時,`cov["section"] is None`,覆蓋判不了。但孤兒提醒不看 `section`,仍然印:

```
[spec-gate] 範圍覆蓋: ⚠ 新計劃有條款但範圍節不是頂層編號條列(看過:## 範圍 0/2),這次判不了範圍覆蓋;…
[spec-gate] 範圍覆蓋: ⚠ 條款 S1 沒有 [scope:],驗的範圍項不明
[spec-gate] 範圍覆蓋: ⚠ 條款 S2 沒有 [scope:],驗的範圍項不明
```

作者無處可補 `[scope:N]`,這幾行只是噪音。
引句:「if new and cov["orphans"]:」

## 已確認不是問題
- `[scope:]` 在反引號、圍欄、整行 HTML 註解裡不算,範圍項在註解和圍欄裡也不算。
- 行內 `<!-- [scope:1] -->` 會算數,這是計劃〈天花板〉第 7 條已承認的限制。
- 新舊判法的邊界正確:`created` 等於生效日算新,前一天算舊,沒有 `created` 且沒進 git 時以今天判,所以現在判舊。
- 這個 repo 全部 390 份計劃都有 `created`,不受淺複製「讀不到日期當成今天」的影響。
- 推送前的範圍檢查對非 UTF-8 計劃有擋,刪除的計劃不擋。
- 空計劃:規格閘與推送前都放行,不崩。
- 改動前後的指紋:有無 `[scope:]`、`[noclause:]`,`_clause_sha` 和 `_clause_block_sha` 都相同。
- repo 內沒有既有計劃在條款行上寫了可見的 `[scope:…]` 或 `[noclause:…]`,所以舊指紋不會被影響。

最嚴重 severity:major;blocking 共 1 條
