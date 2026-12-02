severity: minor

## I1 預期值表 S2 列仍寫已刪除的排序機制
severity: minor
blocking: 否
file: `docs/lumos-toolchain-knowledge/Projects/條款回指範圍_計劃.md:282`(預期值表 S2 列)
這次修補刪掉了 `_clause_id_key`,也刪掉對應斷言。這一列卻還寫「條款號排序先比位數再比字串,跟數字排序相同」。程式現在是轉整數排序,沒有比位數的實作,測試也不再驗這句。
這句不會讓測試或推送擋下,所以只算措辭不一致。規格閘手動跑的結果是 ✓ 110 列。
審計修正紀錄 r6 那行、Systems/規格閘 那行 WHY、SKILL.md 兩句都沒有再提 `_clause_id_key`。程式、測試、scripts 裡也已清乾淨。
引句:「條款號排序先比位數再比字串,跟數字排序相同」

## I2 範圍三處的排序是死碼,新手冊句子沒套用到它自己
severity: minor
blocking: 否
file: `scripts/lumos:15504`、`scripts/lumos:18074`、`scripts/lumos:82319`
`clause_bindings` 的輸出本來就由 `sorted(set(defined) | …)` 的整數序產生,`first` 與 `sc` 的插入順序已是數字序。三處的 `sorted(..., key=lambda c: int(c[1:]))` 因此不改變任何結果。
我在臨時 clone(`ab3df27dc`)驗證:三處各改成 `key=lambda c: 0`(等於拿掉排序),`-k scope` 全是 674 passed、0 failed。
這正是 SKILL.md 新句「存活落在碰不到的分支…時刪掉那段程式」描述的情形,排序卻留了下來。
目前沒有壞行為,只是日後有人改 `clause_bindings` 的輸出順序時,這三處會悄悄補回數字序,測試不會發現。
引句:「ids = sorted(first, key=lambda c: int(c[1:]))   # 條款號已由 clause_bindings 規整成 S<整數>」

## 驗收結果(無其他發現)
**① `t_spec_gate_scope_huge_clause_no` 改寫**
- 拿掉的斷言:`_clause_id_key` 排序三條(含超長排序、全形與前導 0、`_scope_cover` 吃超長列)。
- 保留的斷言:規格閘 rc 1 且沒有 traceback、推送前範圍覆蓋擋下且原因固定。
- 新加的斷言:條款號規整(S007 變 S7、全形 S９ 變 S9),以及 spec-trace 範圍欄照數字排 S7、S9、S10。
- 新斷言只管到 spec-trace 這一處。其他兩處的排序由別的測試守。

各變異的結果如下(基準 `-k scope` 674 passed):

| 改壞方式 | 結果 | 翻紅的測試 |
|---|---|---|
| `_scope_cover` 字串序 | 翻紅 | `t_spec_gate_scope_orphan_clause` |
| `_scope_cover` 反向 | 翻紅(1 支) | 未逐支確認名稱 |
| `_spec_trace_scope` 字串序 | 翻紅 | `t_spec_trace_scope_column` |
| `_spec_trace_scope` 反向 | 翻紅 | `t_spec_trace_scope_column` |
| `_choice_scope_hint` 字串序 | 翻紅 | `t_choice_points_scope_hint_live_only` |
| `_choice_scope_hint` 反向 | 翻紅(4 支) | 未逐支確認名稱 |
| `_scope_rows` 的 `except ValueError` 換成別的例外 | 翻紅 | `t_spec_gate_scope_huge_clause_no`(2 條斷言) |
| 三處各拿掉排序 | 全綠 | 見 I2 |

我沒有找到「改壞了而 `-k scope` 照綠」的必要行為。

**② 文件對程式與測試**
- 〈用詞〉〈範圍〉沒有句子提到已刪的排序鍵。
- 預期值表共 110 列,數目與計劃一致,只有 S2 列有 I1 的問題。
- 審計修正紀錄 r6 那行與程式、測試相符。
- Systems/規格閘 那行 WHY 與程式相符。
- SKILL.md 兩句與程式相符。
- 我沒有核對手冊裡 Stryker 與 PIT 運算子的外部說法。

**③ 圖譜鏡頭**
- 這次附的鏡頭檔裡有幾個節點的 ★INVARIANT★ 合約行,我逐條看過,這份 diff 都碰不到:
  - lumos-cli-read 的 search 濾網
  - guard-kill 的離開碼與 JSON 純度
  - bound-tests-gate
  - lifecycle 的 re-inject
  - 測試假綠形態
  - design-loop 處置閘第五步
- 判「不影響」的依據:這次修補只動範圍三處排序、手冊兩句、規格閘 WHY 與一支測試,沒有改到這些合約行宣稱的行為。
- 鏡頭檔最後的「新增殘留」問題,檔內寫的是算不出來,所以我無從回答。

**④ 指令**
`python3.14 scripts/lumos spec-gate 條款回指範圍_計劃 --no-run` 的結果:
- 依據來源 ✓ 12 列
- 範圍覆蓋 ✓,6 個範圍項
- 條款綁定 ✓,26 條全標
- 預期值表 ✓,110 列

`spec-trace`:26 條全綁、懸空 0,範圍項 1 到 6 的對應都印出。

**配對案例逐列**
- G1 repair:程式、測試、文件三方一致,`S007` 變 `S7` 與全形 `S９` 變 `S9` 都由 `clause_bindings` 規整。
- G1 preserve:超長條款號仍印「判不了」並擋下,行為同 r6。
- doc 列:SKILL.md 句子已改成自訂運算子說法。
- 放行列:不重報。

臨時目錄已用派工詞指定的那一行刪除。

最嚴重 severity:minor;blocking 共 0 條
