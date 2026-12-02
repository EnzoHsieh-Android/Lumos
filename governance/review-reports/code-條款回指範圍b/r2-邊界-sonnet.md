severity: minor

邊界-sonnet 對 r2-A.patch 的審查結果:輸入邊界沒有找到會做出錯行為的洞,只有 2 條 minor。範圍涵蓋 r2-A.patch(scripts/lumos、Systems 筆記、skills 說明、放行檔),所有實驗都在 `/tmp/lumos-seat-work/code-條款回指範圍b/邊界-sonnet/`,已用字面路徑刪除,repo 沒動。

## 圖譜鏡頭(固定席)
- 我沒讀 `scope-lens-r2.txt`,這部分未判,請另一席補。

## 逐列驗收 r2-intake.md〈修補配對案例〉

| 組 | 結果 | 依據 |
|---|---|---|
| G1 | 通過 | `_scope_marks_strip`、`_scope_marks_read` 的值與變體輸入全表實跑正確。`-k scope` 子集 492 passed、0 failed。 |
| G2 | 大致通過 | 4 字剛好合格、3 字不合格,全標點、全底線、全形空白五個、反引號內全不算;多個理由取第一個合格的。只有 E2 那個小縫(程式在字面 NUL 處理上的漏洞)沒補。 |
| G3 | 行為通過,指令有誤 | 見 E1。 |
| G4 | 子集全綠 | 子集裡沒有不綠的項,我沒另外造壞輸入。 |
| G5 | 通過 | 見下方 G5 / G8 比對。 |
| G6 | 通過 | 控制字元與零寬字元在問題清單裡都印成 `\uXXXX`。 |
| G7 | 通過 | 寫在 `[test:…]` 括號裡的 `[scope:]` 印錯位 ⚠。範圍節判不了時不印孤兒。已有條款回指的項,壞 `[noclause:]` 照列。 |
| G8 | 通過 | 見下方 G5 / G8 比對。 |

### G5 / G8 比對
- **`_slot_strip_keys`:** 隨機產生 30 萬行,拿 a6074273a 的舊版和現版比對(兩種鍵集、兩種 `keep`),0 差異。
- **`_scope_items`、`_scope_cover`、`_scope_marks_strip`:** 拿 r1 的 d3f2971d6 和現版,用隨機計劃各比 2 萬份(3 個種子),0 差異。我刻意排除了兩種預期中的改動:tab 與全形空白在輸出裡改印 `\u0009` 這類跳脫(G6),以及已有條款回指的項、寫歪的 `[noclause:]` 照列(I4)。
- **既有指紋:** repo 內 1141 份沒寫新標記的 docs,逐份比對 `clause_bindings`(去掉新增兩欄)、`_clause_block_sha`、`_clause_sha`、`_clause_body_of`、`_choice_plan_view` 的 all/block,0 差異。有標記字樣的 2 份(計劃本身與規格閘筆記)不在比對內。

## 我送的輸入(都用 `python3.14` 直接載入 `scripts/lumos` 實跑)
- **`[scope:]` 值:** `1`、`1,2`、`1，3`、`0`、全形 `１`、`1,`、空值、7 位數、`01`、`+1`、`1_0`、含 NUL、`[scope:1][scope:2]` 相連、大小寫、全形或實心方括號、冒號前空白、等號、沒收尾,結果都合理。
- **標記位置:** 寫在 `[test:…]`、`[manual:…]` 括號裡的不計入,有印 ⚠。反引號與圍欄內的不讀。續行與子項上的 `[noclause:]` 有印 ⚠。
- **範圍節形狀:** 空範圍節、只有散文、混雜、剛好一半、重複編號、編號 0、`1000.`、全形數字、`1)`、`###` 子標題下重新編號、HTML 註解、圍欄、BOM、CRLF,結果合理。
- **連結:** `[[Systems/X.md]]`、`|別名`、`#錨`、NFD、`![[…]]`,走 `link_target` 都命中。
- **大輸入(N=8 萬):** 同一行 8 萬個標記、沒收尾的 `[scope:`、大量反引號、1 萬以上個範圍節或項或子項、大量變體行,都在 1.2 秒內,N 加到四倍時間約為四倍,沒有平方成長。
- **整條 spec-gate 與 spec-trace:** 計劃含 CRLF、BOM、NUL、`\x1b[…`、`\u202e`、`\u200b`、空範圍節、無範圍節、空檔案,rc 與輸出合理。

## E1 G3 保持列的指令選不到任何測試
severity: minor
blocking: 否
file: `/Users/enzo/harness/lumos-scope-trace/governance/review-reports/code-條款回指範圍b/r2-intake.md`(〈修補配對案例〉G3 preserve 列)

該列寫「`-k choice_test_order`」守排序不變。實跑:
```
python3.14 scripts/test_lumos.py -k choice_test_order
✗ -k 'choice_test_order' 選中 0 個測試(t_ 名單無此子字串)——視為失敗
```
`_choice_test_order` 的排序目前只被 `t_choice_points_scope_hint_route2` 末段那條(第 154873 行附近)守著。我在複本裡把 `_home_systems` 的 `link_target(h)` 換成 `h`(不去 `.md`),該測試 8 條斷言紅(含排序那條)。守衛有效,但那列的指令照著跑會被當失敗。

引句:「`_choice_test_order` 守的測試排序不變 | 原有 | `-k choice_test_order`」

## E2 條款文字裡字面 NUL 會進 `item["noclause"]`
severity: minor
blocking: 否
file: `scripts/lumos`,`_scope_items` 取 `reasons` 的地方

G2 宣稱 `item["noclause"]` 不含 NUL。反引號段確實乾淨,但使用者貼進計劃的字面 `\x00` 會留在理由裡,spec-trace 的 `--json` 會輸出 `"noclause": "這是\u0000理由字"`。實跑 `_scope_items(plan(['1. 甲','2. 乙 [noclause:這是一\x00個理由字]'],…))`,得到 `'這是一\x00個理由字'`。NUL 還會算進 4 字門檻,例如 `理\x00\x00\x00由` 這種只有 2 個實字的理由也過。人讀版有走 `_scope_show` 不受影響。

引句:「`reasons = [mm.group(0)[10:-1] for mm in _NOCLAUSE_TAG_RE.finditer(vis)]`」

## 範圍內未報的觀察(沒有具體失敗場景,不算 finding)
- 規格閘印問題清單時,「條款指到不存在的範圍項」與「範圍編號重複」那幾條沒有上限,不像提醒與推送路徑有 5 條上限。我造了 5 萬個重複編號的範圍項,得到一條 29 萬字元的問題字串,處理 0.7 秒。這只會出現在刻意餵的輸入,正常計劃碰不到。
- `cmd_spec_trace` 讀到非 UTF-8 計劃會丟 `UnicodeDecodeError`。那一行的 `except OSError` 是這次沒動的既有程式,不是這次引入。

最嚴重 severity:minor;blocking 共 0 條
