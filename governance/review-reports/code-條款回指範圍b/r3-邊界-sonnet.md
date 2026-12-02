severity: minor

這次審查沒找到 blocker 或 major。我在 d74fc0b63 的乾淨副本上實跑,找到 4 條 minor。`-k scope` 子集跑完是 509 passed、0 failed。副本和我的腳本都已刪。`.warming` 鎖不是我的,我沒碰。

## E1 免條款標記夾反引號:⚠ 說「不算數」,閘卻照樣放行
severity: minor
blocking: 否
file: `scripts/lumos:15363`(`_scope_items` 讀理由)、`scripts/lumos:15407`(`_scope_cover_hints` 印變體)

修補聲稱讀、剝、變體、錯位四處共用 `_scope_mark_spans` 這一個判法。`[noclause:]` 的讀取一條路沒走這個判法,它拿 `_clause_visible` 刪掉反引號後的字去判理由。範圍項是否免條款,與 ⚠ 的說法因此會互相矛盾。

實跑指令是 `_scope_cover(plan)`,範圍項 2 寫 `[noclause:<理由>]`,範圍項 1 有條款回指:

| 理由寫法 | `problems` | `hints` |
|---|---|---|
| ``理由``x``很長`` | `[]`,範圍項被放行 | ⚠ 第 6 行 `像免條款標記但寫歪了,不算數` |
| ``` `x`理由很長 ``` | `[]`,範圍項被放行 | 同上 |
| ``` `理由很長很長` ``` | 擋:`理由不合格:[noclause:]` | 同上 |

前兩列的 ⚠ 說不算數,實際卻當成有效免條款;第三列既擋又印 ⚠。對照 `[scope`x`:1]`:這種寫法沒有被讀進來,範圍項因此判沒條款。計劃預期值表 S12 只寫了「反引號裡的字不算理由」,沒寫夾反引號的標記算不算免條款。

引句:「variants.append((no, ln[pos:pos + 30], f"像{'範圍回指' if kind == 'scope' else '免條款標記'}但寫歪了,不算數"))」
引句:「reasons = [mm.group(0)[10:-1].replace("\0", "") for mm in _NOCLAUSE_TAG_RE.finditer(vis)]」

要統一的話,讓免條款也先過 `_scope_mark_spans`,或把變體提醒對免條款改措辭。

## E2 `_scope_marks_read` 對標記數量是平方時間
severity: minor
blocking: 否
file: `scripts/lumos:14001`

`any(x <= a and b <= y for x, y in fields)` 對每個標記掃全部欄位。計劃〈預期值表〉S16 對同類輸入的標準是 2 萬次在 1 秒內。單行放 `[scope:1] [test:t] ` 重複 N 次,實測時間如下:

| N | 時間 |
|---|---|
| 2500 | 0.18 秒 |
| 5000 | 0.70 秒 |
| 10000 | 2.79 秒 |
| 20000 | 11.13 秒 |

同樣 N=20000 的單行,`_scope_marks_strip`、`_scope_mark_spans`、`_scope_mark_variants` 都在 0.1 秒內。5000 行條款的整份計劃,`_scope_cover` 只要 0.34 秒,3000 個範圍項也只要 0.23 秒。這條得有人故意造出長達數百 KB 的單行才碰得到,所以只算 minor。
引句:「if any(x <= a and b <= y for x, y in fields):」

## E3 `LUMOS_SCOPE_COVER_SINCE` 只用 `\d{4}-\d{2}-\d{2}` 判格式
severity: minor
blocking: 否
file: `scripts/lumos:14538`(`_DAY_RE`)、`scripts/lumos:15307`(`_scope_cover_since`)

`\d` 會認全形與阿拉伯數字,月日也不驗。實跑結果:

| 環境變數值 | 結果 |
|---|---|
| `２０２６-１２-１５`(全形數字) | 被採用,之後 `'2026-12-20' >= since` 為 False,所有計劃都判成舊計劃,範圍覆蓋實際上永不擋 |
| `0000-00-00` | 被採用,之後所有計劃都判成新計劃 |
| `2026-13-45`、`9999-99-99` | 被採用 |
| 空字串、只有空白 | 回預設 2026-12-15 |
| `2026-12-15x` | 回預設 |
| `2099-01-01` | 被採用 |

被採用的值會在 stderr 講一次,所以不是無聲失效。

同一個正規式也用在 `_plan_sources_is_new` 讀計劃的 `created`。`created: ２０２０-０１-０１` 與 `٢٠٢٠-٠١-٠١` 都被判成新計劃,範圍覆蓋照新計劃擋它。實跑 stub 兩者都回 `True`。這個舊函式一向如此,但範圍覆蓋現在也靠它判新舊。環境變數的寫法依計劃字面「同 `_plan_sources_since`」,所以這條只提醒一下。
引句:「if _DAY_RE.fullmatch(c) and c >= since:」

## E4 `[sc`o`pe:1]` 與 `[scope 1]` 寫歪了卻沒有任何提醒
severity: minor
blocking: 否
file: `scripts/lumos:13949`(`_SCOPE_MARK_VARIANT_RE`)

變體開頭的正規式要求 `scope` 字面連續,後面緊接 `:`、`：`、`=` 或反引號。`[sc`o`pe:1]` 與 `[scope 1]` 都不會讀進回指,也不印 ⚠。新計劃的結果是整份計劃每個範圍項都判「沒有條款回指」,作者只看到這個結果,看不到原因。我不確定這是不是想收的範圍。
引句:「_SCOPE_MARK_VARIANT_RE = re.compile(r"[\[［【]\s*(scope|noclause)\s*(?:[:：=]|`)", re.I)」

## 其餘查過、沒有問題的項目

**配對案例**
- **G1 範圍項:** 0. 開頭、四位數開頭(2026.、1234.)、`1.5`、`123.` 都照計劃處理。頂層散文後的縮排子項不併入前一項,子項裡的 `[noclause:]` 也不會被收進去。重複編號(含 `###` 底下重新編號)、tab 與 nbsp 分隔都照預期。
- **G2:** 標記中間各位置夾反引號(單、雙、三個、反引號加 NUL)時,`_scope_mark_spans` 回空、`_scope_marks_read` 讀不到、剝除端不剝、變體印出。`[test:… [scope:1]]` 與 `[manual:… [scope:1] …]` 括號裡的標記不讀,剝除端會剝。同一行 `[scope:1][scope:2]` 取聯集。
- **G3:** `[noclause:]` 理由的字數判定如下。

  | 理由 | 結果 |
  |---|---|
  | `ab\0cd`、`a\0b\0c\0d` | 存成 `abcd`,算合格 |
  | `ab\0c`、`abc\0` | 3 字,不合格 |
  | 剛好 4 字 | 合格 |
  | `!!!!`、`____`、`。。。。。` | 無實字,不合格 |
  | 全 NUL | 存成空字串,不合格 |
  | 未閉合反引號 | 不是標記,變體印出 |
- **G4:** `_clause_rows_noindex` 的四個呼叫端與修補前的過濾條件等價。選擇點存活行與 choice-kill 存活清單都從 `sc["ctx"]` 取讀端現場,提示出錯只由 `_choice_scope_fill` 接住。S16 之外的大輸入沒有新的耗時:20000 行壞標記整份計劃 `_scope_cover` 2.0 秒,20000 子項的單一範圍項 0.07 秒。

**連結與提示**
- 路二的連結形狀都正規成同一個目標,包括別名、錨點、`.md`、NFD 與空白;`[[]]` 與沒收尾的連結不產生目標。
- `_scope_choice` 的路一若計劃名含 `#S`,切法和條款號不一致,但 `_choice_layer_plans` 一向如此,不算新增。
- 條款定義重複時,`_choice_plan_view` 的 `scope` 取第一次定義,與 `_scope_cover`、`_spec_trace_scope` 一致。

**固定席節點**
- 鏡頭檔列的節點(`lumos-cli-read`、`guard-kill`、`bound-tests-gate`、`lumos-cli-lifecycle`、`測試假綠形態`、`design-loop` 等)的合約,這份 diff 都沒碰到。範圍提示是只讀、出錯不印。`bound-tests-gate` 的測試綁定判定沒動。
- 鏡頭檔附的「這次新增的殘留」段寫著算不出來(時間預算用完)。對照 diff 裡沒有 `residual-index.json` 或殘留問答列的改動,所以我判沒有換編號或改字重問。這是我讀 diff 的判斷,沒有機械重算。
- 順帶發現的舊問題:條款編號超過 4300 位時,`clause_bindings` 的 `int(lead.group(1))` 會丟 ValueError,既有行為。

最嚴重 severity:minor;blocking 共 0 條
