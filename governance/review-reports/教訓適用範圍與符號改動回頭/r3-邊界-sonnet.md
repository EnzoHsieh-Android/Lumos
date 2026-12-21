severity: major

固定席(牽連節點)判定:這份設計不破壞 `Systems/記憶過期清掃`、`Systems/筆記內容閘`、`Systems/存量漂移守衛`、`Systems/lumos-cli-lifecycle`(★INVARIANT★ `t_reinject_preserves_outside`)宣稱的行為或合約。
- 記憶清掃新段落唯讀、不改檔。
- lifecycle 那條合約管 CLAUDE.md 的 sentinel 之外內容,本案只動範本文字,同步走既有 `t_claude_block_matches_template`,不影響。
- 存量漂移守衛的「check 判不了算要處理」那條 WHY,本案已明列補第二個例外。

本席沒有改 repo,也沒有跑會寫檔的指令。載入 `scripts/lumos` 和 `memory-sweep.py` 實跑唯讀函式,臨時目錄已刪。

**1. 〈預期值表〉S12 的指令旗標不存在**
severity: major
blocking: 是——寫死在預期值表裡的指令照寫會失敗,預期的「回傳 0」不可能成立。
- 位置:〈預期值表〉S12 第二列。
- 問題:表中寫 `lumos drift ack <節點> <行號> --kind changed --note 看過`,預期「回傳 0」。`drift ack` 沒有 `--note`,必填的是 `--reason`(至少 4 個字)。
- 佐證:file: `scripts/lumos:109936`(`dra.add_argument("--reason", dest="dr_reason", required=True)`)。`python3.14 scripts/lumos drift ack --help` 的選項只有 `--kind --reason --tracked-in --name`。照表執行會被 argparse 擋下,回傳 2。
- 引句:「成立的一行跑 `lumos drift ack <節點> <行號> --kind changed --note 看過`」

**2. 〈做法〉4 的 Java/C# 名稱判法:有參數的標註、元組回傳型別、C# 泛型方法都取不到正確名字**
severity: major
blocking: 是——這是〈做法〉4 自己的名稱規則,條款 S9、S10 沒有任何一例涵蓋這幾種寫法,依規則字面照做會取錯名字。
- 位置:〈做法〉4 第 4 點:「C#、Java 是宣告頭裡第一個深度 0 的 `(` 緊前面那個識別字」。
- 問題(依規則字面推):
  - (a) 同一行有帶參數的標註或屬性:`@GetMapping("/y") public String bar() {…}`、`[HttpGet("x")] public IActionResult Foo()`。宣告頭的第一個深度 0 `(` 是標註的括號,名稱取成 `GetMapping`、`HttpGet`。
  - (b) C# 元組回傳型別:`public (int a, string b) F()`。第一個 `(` 是元組的括號,緊前面的識別字是修飾詞 `public`。
  - (c) C# 泛型方法:`public T Get<T>(int id)`。`(` 緊前面是 `>`,不是識別字,規則取不到名字。
  - ⚠ Kotlin `enum class E`、C# `record struct P(int X)` 有兩個相鄰的型別關鍵字,「關鍵字後面那個識別字」是否跳過第二個關鍵字,規則沒寫。
- 後果:這些方法無法被綁定。綁了之後「符號不在」,條件在第一次推送就成立,而且永遠成立。〈誠實界線〉沒有列這幾種。
- 引句:「C#、Java 是宣告頭裡第一個深度 0 的 `(` 緊前面那個識別字(方法與建構子)」

**3. 〈做法〉4 的 Java/C# 宣告行判法:多行標註讓方法整個認不到**
severity: major
blocking: 是——補丁把宣告行限制成「新敘述開頭」,與多行標註的銜接沒定義,依字面照做會漏認方法。
- 位置:〈做法〉4 第 3 點與第 5 點。
- 重現:Java 寫
  ```java
  @RequestMapping(
      value = "/x",
      method = GET)
  public String foo() {...}
  ```
  `public String foo()` 那行的「上一個程式字」是 `)`,不是 `; { }`。上一行 `method = GET)` 也不是「只有標註」的行,所以它不算宣告行,`foo` 認不到。
- 後果:`foo` 的本體(含標註的幾行)被併進前一個宣告的指紋。改 `foo` 會誤點名前一個方法,綁 `foo` 則永遠成立。C# 的多行屬性同理。
- 若改把 `@RequestMapping(` 那行當宣告行,名稱又變成 `RequestMapping`(同第 2 條)。兩種讀法都不對。
- 引句:「只有標註或屬性的行(`@Override`、`[HttpGet]`)不是宣告行,算下一個宣告的開頭。」

**4. Java 名為 `record` 的方法或變數會讓本體被當成類別層,呼叫處被當成宣告**
severity: major
blocking: 是——這直接違反 S9 與〈做法〉4 第 2 點「方法本體裡的呼叫、區域變數一律不會被當成宣告」的宣稱。
- 位置:〈做法〉4 第 2 點,新加的 `_JAVA_HDR_KW_RE`(`class|interface|enum|record`)。
- 重現:載入 `_kt_sit_levels`,關鍵字表用 `class|interface|enum|record`,輸入如下。
  ```java
  class A {
      public void record(Event e) {
          foo(1);
          bar();
      }
      void foo(int x) { }
  }
  ```
  第 2 行 `public void record(…) {` 的標頭最後一個關鍵字是 `record`,方法本體被判成類別層,第 3、4 行回 True。對照組 `Record record = new Record() {` 內的呼叫行回 False。
- 後果:第 3 行 `foo(1);` 依〈做法〉4 第 3、4 點成為宣告行(層級 C、括號深度 0、上一字是 `{`),名稱取成 `foo`。綁 `foo` 時,`record()` 裡的呼叫行也被算進指紋。
- `record` 是 Java 常見的方法名和變數名。沒有排除「`record` 當識別字」的寫法。
- 引句:「方法本體、lambda、匿名類別的本體不是類別層,裡面的呼叫、區域變數一律不會被當成宣告。」

**5. 〈做法〉3 把 `>` 文字區塊歸給既有 `_scannable`,實際它不處理**
severity: minor
blocking: 否——記憶清掃只印提醒、不改檔,影響只是可能多點名。
- 位置:〈做法〉3 第一項:「先用既有 `_scannable` 剝掉開頭欄位裡 `|-`、`>` 這類文字區塊」。
- 佐證:file: `scripts/hooks/claude/memory-sweep.py:491`。它只剝 `^[a-z_]+:\s*\|-?` 的區塊,要求鍵在行首、用空格縮排。實測 `description: >-`、`|+`、tab 縮排、含連字號的鍵(`last-note: |-`)、縮在 `metadata:` 底下的區塊都沒被剝。
- 連帶問題:區塊裡有空行時,空行之後的內容也不會被剝。
- 實務風險:真實記憶檔的 `type` 放在 `metadata:` 底下縮排兩格,和區塊內容的縮排一樣,所以區塊內一行 `  type: feedback` 可能被當成類型。
- S4 只釘 `|-` 一種寫法,`>` 這句宣稱沒有測試保護。

**6. r3 的指紋正規化讓多行字串內容的改動偵測不到**
severity: minor
blocking: 否——只影響提醒的漏報,而且屬於文字層級的已知界線。
- 位置:〈做法〉4 指紋第一項:「原文每一行去頭尾空白,去掉之後是空的行不收」。
- 問題:r2 寫的是「字串裡的字照原樣」,r3 改成逐行處理後,Kotlin 的 `"""` 原始字串、Java 的文字區塊、C# 的 `@"…"` 跨行字串,內容裡加減空行、改縮排都不改指紋。這些內容常是 SQL 或樣板,改了會改執行結果。
- 〈誠實界線〉只寫了 Python 多行字串的情形,沒提大括號語言這個退步。

**7. S12 沿用 `drift ack` 的說法與實作不符:`changed` 的表態沒有期限或去處**
severity: minor
blocking: 否——只是只提醒類的提醒被永久靜音,不產生擋。⚠ 這是設計取捨,規格沒決定。
- 位置:〈做法〉5「`drift ack --kind changed` 的表態照既有能扣」與 PRIOR-ART「表態全部沿用」。
- 佐證:file: `scripts/lumos:74261`,`_DRIFT_EXPIRING_KINDS = ("probe", "retire")`。有期限(30 天)或綁 Issue 的規則是按種類名分派的(`_drift_ack_route`、`_drift_split_acked`)。
- 問題:新種類 `changed` 不在這個元組裡,而〈做法〉5 的登記清單也沒列它。結果是:
  - `--tracked-in` 被拒;
  - 表態永不過期;
  - 之後綁定的符號再改幾次都不再列。
- 同族的 `probe` 種類是刻意設計成有期限的。

**8. 路徑含 `@` 時的指紋切法沒指定先切哪一段**
severity: minor
blocking: 否——只影響路徑含 `@` 的少見綁定,後果是條件判不了或回報寫錯。⚠ 切法的實作順序規格沒寫,判不準。
- 位置:〈做法〉5:「`_drift_cond_split(v, "changed")` 回(路徑, 名稱)、把 `@指紋` 那段切掉」。
- 問題:沒說是先從整個值切 `@`、還是先 `::` 再切 `@`。路徑含 `@`(例如 `@scope/` 目錄)又沒寫指紋時,若先從整個值切 `@`,路徑會被截掉。

**9. Java enum 第一個常數被當成宣告,後面的常數被併進它的指紋**
severity: minor
blocking: 否——只影響 enum 常數的綁定,〈誠實界線〉可以補一句。
- 位置:〈做法〉4 第 3 點、第 4 點。
- 重現:載入 `_kt_sit_levels` 實跑 `enum Op { PLUS("+") {…}, MINUS("-") {…}; private final String s; … }`。`PLUS("+") {` 那行是類別層,上一字是 `{`,依規則成為宣告行,名稱取成 `PLUS`。`MINUS(...)` 的上一字是 `,`,不是宣告行。
- 後果:`PLUS` 的本體範圍涵蓋兩個常數,到 `private final String s;` 才結束。改 `MINUS` 會誤點名 `PLUS`,綁 `MINUS` 則永遠成立。
- 〈誠實界線〉沒列 enum 常數。

**10. 〈做法〉4 第 1 點的 C# 預處理行只說「行首是 `#`」**
severity: minor
blocking: 否——⚠ 歧義點,規格沒明講是否容許行首空白。
- 位置:〈做法〉4 第 1 點:「C# 另把剝過後行首是 `#` 的整行換成空白」。
- 問題:Visual Studio 會把 `#region` 縮排到成員的位置。若「行首」是字面第一個字元,縮排的 `#region Helpers` 不會被清掉。接著下一行的方法,上一個程式字變成 `s`(`Helpers` 的尾字),依第 3 點不算新敘述開頭,方法認不到。
- S10 的例子是第一欄的 `#region`,蓋不到縮排的寫法。

**已讀,無 finding 的部分**
- 〈範圍〉1–3、〈做法〉1–2、3 其餘部分:字表與禁止詞規則、lesson-hints 的接線點(`_note_shape_eval` 簽名已核對,多一個容器參數)、清掃新函式的隔離與時間預算,都沒有找到邊界問題。
- 〈做法〉4 Python:空檔、單行檔、檔尾無換行、巢狀類別與同名方法,語法樹路徑都沒有問題。
- C# 檔案範圍 `namespace X;`、屬性 `{ get; set; }`、partial、`#if` 只包一行(只要平衡):不影響宣告判法。
- Kotlin `companion object`、`sealed interface` 內的 data class、多行主建構子、`when` 運算式本體、頂層擴充屬性:實跑 `_kt_sit_levels` 都符合預期。
- 字元字面量 `'{'`、`'"'`、C# 逐字與內插字串、Java 文字區塊:`_choice_strip` 與 `_strip_c_comments` 剝完括號平衡。
- 效能:5–7 MB 的 Java/C# 檔剝註解加層級計算約 0.5–0.8 秒;14 MB 的 Kotlin 檔(標頭無大括號)約 1 秒。32 MB 上限不是問題。
- 引用的函式、常數、測試名:本席抽查的(例如 `_kt_sit_levels`、`_probe_parse` 的 `bad`、`_drift_probe_scan(kind=…)`、`_DRIFT_KINDS`)都存在,行為與描述一致。`t_r5path_hooks_verbatim`、`t_slots_single_table`、`t_claude_block_matches_template` 都存在於 `scripts/test_lumos.py`。

**〈實務隱患〉逐類**
- 守衛面:`bad=True` 補丁與整段準備失敗的新出口,與現有程式的三個出口位置相符(`_drift_check_core`)。無新增問題。
- 效能與記憶體:見上。Python 8 MB 上限加上單次 `ast.parse` 不可中斷,預算只能在檔與檔之間檢查,規格已承認。
- 並行:`drift fix --kind changed` 不做乾淨檢查,是整篇讀進再寫回。規格靠原子寫入,他會談在讀寫之間改同一篇的窗口很小。無新增問題。
- 相容:舊版 lumos 讀到 `when-changed` 會當不認得的鍵,規格已寫。無新增問題。
- 資安:被綁路徑沿用 `_probe_bad_path`,且只讀樹上的一般檔,取指紋只輸出 8 個十六進位字。無。
- 外部連結:`lore.kernel.org` 那條 Git 討論串因連線限制沒能開,**未驗證**它是否真的在講 Git 的行首宣告樣式。

總結:最嚴重等級是 major,共 4 條 blocking(第 1–4 條),另有 6 條 minor 非 blocking。
