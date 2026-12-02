severity: clean

審查範圍:`r5-A.patch` 加 `r5-repair-review.patch` 的 `scripts/lumos` 與筆記部分,被審程式與 `a03f0bf18` 無差。

## 判定:沒有 finding

**1. `_INV_TAG_KEYS` 與 `INV_TAG_RE`:不影響。**
- 組出來的 `INV_TAG_RE.pattern` 跟修補前逐字相同:`\[(?:(?:test|audit|kill|src|git|residual):\s*[^\]]+|manual:\s*[^\]]*|keeps)\]`。
- 全檔 grep:`INV_TAG_RE` 的讀者都是 `.sub`、`.search` 用法,沒有地方拿 `.pattern` 組字串或比對。
- 測試替身也沒有手抄第二份鍵清單,連 `scripts/*.py` 與 hooks 都沒有。
- 定義順序正確:`_INV_TAG_KEYS`(6064 行)在 `INV_TAG_RE` 與 `_SCOPE_FIELD_OPEN_RE` 之前。
- `-k inv_tag` 的 5 個測試全過。
- 「`[residual:]` 括號裡的 `[scope:]` 不算回指」有 `t_` 測試守著(`scripts/test_lumos.py` 約 154578 行)。

**2. `_SCOPE_MARK_LOOSE_RE` 加的負向先行斷言:沒有漏報。**
- 我實際跑過幾個輸入,結果如下。

| 輸入 | 結果 |
|---|---|
| `[sc`o`pe]`、`[no`clause ]` | 不報(跟沒反引號的 `[scope]` 一致) |
| `[sc`o`pe:1]`、`[sc`o`pe 1]` | 報 |
| `[scope`]`` | 報(靠 `_SCOPE_MARK_VARIANT_RE`) |
| `x [scope`x`]` | 報 |
| `[scope of work]` | 不報 |

- 兩支正則的分工沒有留縫。

**3. `_choice_scope_route1` 新增讀範圍項:沒有破壞。**
- 呼叫者只有 `_choice_scope_hint`,再往上只有 `_choice_scope_fill`,它用 `try/except` 接住。
- `ctx` 只有 `_ChoiceLayerCtx` 一種真實作,`scope_items` 有快取。
- 測試替身把 `_ChoiceLayerCtx.view` 和 `.scope_items` 一起換成會丟例外的版本,可以確認丟例外時整段不印。
- `-k choice_scope` 的 19 個測試全過。
- `[scope:999]` 路一落空時退回路二,所以〈預期值表〉S24 那列「只寫 `[scope:999]` → 不印」要在路二也沒命中時才成立。這句是我自己推的,沒有找到具體場景,所以不算 finding。

**4. `_scope_item_new` 首行改成「先切編號、再剝標記」:沒有新的例外。**
- `vis[_SCOPE_ITEM_RE.match(vis).end():]` 少了舊版的 `if match` 防護。我確認過 `vis` 一定以同一個編號開頭:`ln` 開頭就是編號與空白,`_inline_hidden` 只會藏反引號段,而反引號不是數字。
- 實測這幾行都不丟例外:`1. [scope:3]`、`1.\t`a`、`12.\u3000[[Systems/甲]] 內容`、行內有未閉合的三反引號、`1. [noclause:`a`]`。
- 整行只有標記時 `first` 是空字串,符合設計。

**5. 刪掉的 `_scope_visible`:沒有殘留引用。**
- grep `scripts`、`docs`、`.lumos`、`skills`、`~/.claude/skills`,只剩 `條款回指範圍_計劃.md` 第 312 行的修補紀錄在提它,那句是在說「已刪」。
- `scripts/test_lumos.py` 也沒有引用。

**6. 筆記與程式的一致:對得上。**
- 計劃〈範圍〉5 路一(97 行)、〈預期值表〉S24(272 行)、`Systems/規格閘.md` 的 WHY(144 行)都已寫「只取範圍裡存在的項」,跟程式行為一致。

最嚴重 severity:clean;blocking 共 0 條

臨時目錄 `/tmp/lumos-seat-work/code-條款回指範圍b/通才-sonnet-r5` 已用派工詞指定的那一行刪掉。
