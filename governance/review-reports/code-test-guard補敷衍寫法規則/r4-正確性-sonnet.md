severity: clean

## 對照紀錄(不是發現)

我沒找到 finding。三項修補在實跑下都有效,也沒有回歸。

引句:「kf = dict(f, raw=_tg_strip(f["raw"], keep_strings=True))」
引句:「(re.match(r"(?:if|for|while)\b", t) and not t.endswith("{"))」
引句:「_TG_CONT_END = "=,(.+-*/%><&|:"」

### 做法

- 修前版本是 `git show cf21536a:scripts/lumos`,修後版本是 `git show e12a4bdb:scripts/lumos`。
- 兩份用 importlib 載入,對同一份 Kotlin 或 Java 原文跑 `_tg_functions` 加 `_tg_fn_findings`。
- 以下「前」是修前,「後」是修後。
- 對照紀錄附的是候選的規則、行號與原文比對文字。

### 問題一:原問題的修復效果

三項修補在同一輸入上,修前修後結果不同。

1. 註解隔在斷言與鏈之間(輸入是 `assertThat(r) // note` 換行 `.isEqualTo(1)`)
   - 預期:不列 dangling。
   - 修前:誤列 `tq/dangling-assert`,身分文字帶著 `// note`。
   - 修後:不列。
   - 同類輸入結果相同:區塊註解 `/* c */`、兩行註解夾在中間、CRLF、CJK 加 emoji 註解、Java。
2. `val l: Int?` 換行 `assertThat(l)`
   - 預期:列 dangling。
   - 修前:漏列。
   - 修後:列(第 7 行)。
3. `if (x) {` 換行 `assertThat(r)`,以及 `while (x) { // go`
   - 預期:列 dangling。
   - 修前:漏列。
   - 修後:列(第 7 行)。

### 問題二:相鄰路徑

這些輸入的結果,修前修後一致:

| 輸入 | 結果 |
|---|---|
| 字串含 `//`,如 `assertEquals("http://x","http://x")` | 照列 `tq/self-compare` |
| 字串含 `/*` | 照列 |
| 三引號多行字串含 `//` | 照列 |
| Java text block、`'"'` 字元常值 | 判斷不變 |
| 字串前面有多行區塊註解 | 行號正確,不跑掉 |
| `else {` | 仍算獨立成句 |
| 無大括號的 `if (x)` 換行 `assertThat` | 仍不列 |
| 一行寫完的 `for (...) { f(); }` 之後換行 | 仍不列 |

- 註解夾在斷言中間時,修前不列的 `assertEquals(a, /* c */ a)` 現在會列 `tq/self-compare`,`assertThat(x) // c` 換行 `.isEqualTo(x)` 也一樣。修前這兩種不是漏列,就是被誤歸成 dangling,所以這是修補的預期效果。
- 同一個修補讓 `assertThat(svc.get()) // c` 換行 `.isEqualTo(5)` 從誤報 dangling 變成正確列 `tq/mock-echo`。`= assertThat(f()) // c` 換行 `.isEqualTo(1)` 也從漏判變成列 `tq/not-run`。
- 輸出的身分文字不再帶註解。同一句換註解不會換指紋,這是預期的行為變化。
- `_tg_fn_cands` 裡 `assert-weakened` 用的是 `_tg_statement_spans` 的原 spans,`_tg_fn_findings` 只改自己區域變數裡的 spans。`_tg_statements` 的輸出沒變。

### 問題三:新發現同一案例的修前與修後

沒有新發現,所以沒有需要回答的案例。

### 效能與測試

- 3000 支函式的檔:修前 0.52 秒,修後 0.52 秒。
- 單函式 10 萬行斷言,每句帶註解:修前 3.38 秒,修後 3.46 秒。
- 2000 句 dangling 候選,body 4.2MB:修前 3.11 秒,修後 3.26 秒,沒有平方級。
- 1000 筆 mock stub(同呼叫與不同呼叫兩種):都是 0.1 秒。
- `python3.14 scripts/test_lumos.py -k tq_guard` 的結果是 529 通過、0 失敗。

### 未驗範圍與既有限制

我只有用 `t_tq_guard_*` 子集,沒有跑不帶 `-k` 的全套。下面三項在修前修後行為相同,不歸因於修補,也不是 blocking:

- Java 的 `case 1:` 或 `default:` 換行 `assertThat(x);` 不列,因為行尾 `:` 算續行。
- 只有字串樣板裡再包字串時,剝註解會讀錯。這是計劃〈限制〉已經寫明的,兩版都漏列。
- 非巢狀的區塊註解剝法遇到 Kotlin 巢狀註解不準,兩版相同。

我在寫 finding 時沒有看到回歸或新的 blocking 問題。

實驗目錄已用指定那一行刪除。

最嚴重 severity:clean;blocking 共 0 條
