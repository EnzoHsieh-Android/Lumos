severity: minor

**問 1 分層與依賴方向:對齊。**
- `_render_gov_ai_decisions` 仍由 `cmd_gov` 在 `_render_gov_seat_tokens` 之後呼叫,節點縮限放在函式裡判。這跟鄰居一致(`scripts/lumos:23828-23830`)。
- 新拆出的 `_render_gov_ai_lists_line` 讀清單,走 `_gov_ai_lists`。
- `_render_gov_ai_choice_lines` 讀選擇點,走 `_gov_ai_layer1`,再走 `_gov_choice_counts`(`scripts/lumos:22751`)。這跟 `_render_gov_choice_ruled` 走 `_gov_choice_counts`(`scripts/lumos:22661`)同一條路。
- 沒有跨層直呼。
- `_gov_ai_lists` 的檔名正規式改成由 `_SD_KIND_ZH`(`scripts/lumos:21147`)組出來,跟 `_sd_load` 共用同一個常數,是往既有做法靠攏。
- 我沒找到 `_sd_load` 內檔名組字串的位置。對 `_SD_KIND_ZH` 的用處我只看到 21457 和 21570,所以「檔名格式同 `_sd_load`」這句註解,我只能確認 kind 集合一致。

**問 2 命名與錯誤處理:大致對齊,有兩處小差異。**
- 命名:`_render_gov_ai_lists_line` 和 `_render_gov_ai_choice_lines` 沿用 `_render_gov_*` 前綴。`_gov_ai_*` 跟 `_gov_choice_*` 同構。
- 兩半防護:鄰居 `_sd_points`(`scripts/lumos:21758`、`21779`)和 21747、21844 都是「附帶資訊 try/except Exception,印算不出來」。這次用同一種 `except Exception` 加 `_so_show(f'{e.__class__.__name__}: {e}', 160)`,對齊。
- 差異 A:鄰居的算不出來訊息多半帶「不影響…結論」的尾註(21748、21845)。這裡的 `{what}:算不出來(…)` 沒有。唯讀報表沒有結論可影響,所以影響很小。
- 差異 B:鄰居都是各自一個 try 區塊。這裡改成 `for what, fn, arg in (...)` 的表驅動迴圈,把兩種不同簽名的函式(`env` 和 `rows`)塞進同一個迴圈。結構正確,但這種寫法在同層沒有先例。
- 印字:仍是 `print(f"    …")` 加四格縮排,跟 `_render_gov_choice*` 一致。

**問 3 第二種做法:沒有引入。** `alive` 判定直接讀 `c["last_v"]`,跟 `_gov_ai_layer1` 原本讀 `c["layer_last"]`、`c["row_waive"]` 的方式一樣,沒有另外建新的計數路徑。

---

severity: minor
blocking: no
file: `scripts/lumos:22773-22777`
引句:「for what, fn, arg in (("AI 決定清單", _render_gov_ai_lists_line, env), ("選擇點存活", _render_gov_ai_choice_lines, rows)):」
依據: rule:同層鄰居(`scripts/lumos:21758`、`21779`、`21747`、`21844`)都是各自獨立的 try/except 區塊,沒有用表驅動迴圈包兩個不同簽名的函式

severity: minor
blocking: no
file: `scripts/lumos:22777`
引句:「print(f"    {what}:算不出來({_so_show(f'{e.__class__.__name__}: {e}', 160)})")」
依據: file: `scripts/lumos:21748`(鄰居的算不出來訊息帶「;不影響推送前的結論」這類尾註,這裡沒有)

不對齊共 2 條,其中 major 0 條

rm -rf /tmp/lumos-seat-work/code-統計AI決定翻出與攔下/架構對齊-sonnet
