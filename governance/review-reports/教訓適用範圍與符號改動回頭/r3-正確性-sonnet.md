severity: major

我讀完全文與差異,把 `_kt_sit_levels`、`_choice_strip`、`_strip_c_comments`、`_DriftProbeTree`、`_drift_probe_check`、`_drift_scan`、`drift ack`、`drift fix` 和 `memory-sweep.py` 都對著真實程式查過。四個宣稱我用真函式加臨時原型逐列跑過,證實四個宣稱對不上(findings 1–4)。S7–S10 的絕大多數列,照〈做法〉4 算出來都是表上的值。

## 逐條 finding

1. S12 預期值表的 `drift ack` 旗標不存在,條款照寫會得到 rc 2。
severity: major
blocking: 是——照條款寫出來的測試跑不過,是驗收條款本身的錯。
- 位置:〈預期值表〉S12 第二列,連同條款 [S12]。
- 引句:「成立的一行跑 `lumos drift ack <節點> <行號> --kind changed --note 看過`」
- 問題:`lumos drift ack` 沒有 `--note`,理由旗標是 `--reason`,而且必填、至少 4 個字。
- 佐證:`python3.14 scripts/lumos drift ack --help` 的 usage 是 `--kind {…} --reason DR_REASON [--tracked-in 節點] [--name 名稱] 節點 行號`。
- 佐證:file: `scripts/lumos:76662`(`_drift_ack_args_err`)缺理由會回 "--reason 要寫為什麼照留,一行、至少 4 個字"。
- 後果:表上的指令 argparse 直接拒絕。條款 [S12] 只寫 `drift ack <節點> <行號> --kind changed`,也缺必填的 `--reason`,同樣過不了。
- 附帶:ack 記在 `governance/drift-acks.jsonl`,推送檢查是從被推的提交讀它,所以要先提交才算(`--help` 寫「要提交才算」)。「之後推送不再列」的測試步驟要先提交帳檔。

2. Java 的宣告名稱判法在標註與方法寫在同一行時會取錯名字。
severity: major
blocking: 是——名稱取錯是靜默錯,不是判不了。
- 位置:〈做法〉4 步驟 4。
- 引句:「C#、Java 是宣告頭裡第一個深度 0 的 `(` 緊前面那個識別字(方法與建構子)」
- 重現輸入:`class C {\n    @SuppressWarnings("unchecked") public <T> T cast(Object o) { return (T) o; }\n    @Test(expected = Foo.class) public void bar() { }\n}`
- 走到的段落:步驟 3 只排除「只有標註的行」,這兩行不是純標註行,所以是宣告行。步驟 4 取到的第一個深度 0 的 `(` 是標註自己的括號。
- 結果:兩個方法的名稱變成 `SuppressWarnings` 和 `Test`。我用原型實跑,decls 名稱就是這兩個。
- 後果:綁 `cast` 或 `bar` 會「符號不在 → 成立」,scan 永遠列著。`@Autowired(required=false) Foo foo;` 這類欄位也會被當成名為 `Autowired` 的宣告。
- 佐證:file: `scripts/lumos:69107` 的 `_tg_functions` 註解明寫 `@Test(expected = …) fun x()` 這種「寫在同一行」要處理。既有程式有這個先例,本案沒處理。
- ⚠ C# 的 `[HttpGet("api")] public IActionResult Get()` 同樣,取決於「深度」有沒有把 `[]` 算進去。步驟 3、4 的「括號深度」沒講,我判不準。

3. Kotlin 的宣告行判法漏掉帶修飾詞的 `constructor` 與 `typealias`,它們會被併進前一個成員的本體。
severity: major
blocking: 是——靜默地讓前一個成員的指紋含到別的宣告。
- 位置:〈做法〉4 步驟 3 與步驟 5。
- 引句:「Kotlin:符合既有 `_KT_SIT_DECL_RE`,或行首是 `init`、`constructor`、`typealias`」
- 重現輸入:`class A {\n    fun f() { one() }\n    private constructor(x: Int) : this() { two() }\n    internal typealias L = List<Int>\n    fun g() { three() }\n}`
- 結果:`_KT_SIT_DECL_RE` 只認 `fun|val|var|class|object|interface`,「行首是 `constructor`」又要求第一個字就是它。`private constructor`、`@Inject constructor`、`internal typealias` 都不是宣告行。
- 實測:f 的本體收成 `fun f() { one() }` + `private constructor… { two() }` + `internal typealias …`,不是只有第一行。無修飾詞的 `constructor(…)` 正常只收一行。
- 後果:`private constructor` 在 Kotlin 單例與工廠寫法裡很常見。改建構子就會點名 `f`,方向上跟 S8 要保證的「只改另一個成員不應改變」相反。

4. 步驟 2 的「匿名類別本體不是類別層」在 Kotlin 與 Java 各有一個反例。
severity: major
blocking: 是——「一律不會被當成宣告」是承重宣稱,實測不成立。
- 位置:〈做法〉4 步驟 2。
- 引句:「方法本體、lambda、匿名類別的本體不是類別層,裡面的呼叫、區域變數一律不會被當成宣告。」
- 根因:`_kt_sit_hdr_is_class` 取宣告頭裡「最後一個」類別關鍵字,而且先把括號內容拿掉。
- 反例 a(Kotlin):在函式本體裡寫 `val r = object : Runnable {\n    override fun run() { println(1) }\n    val z = 3\n}`。
  - `levels` 實測 `override fun run()` 那行是類別層,被收成名為 `run` 的宣告。
  - 頂層的 `fun run() { prepare() }` 於是把這個匿名物件裡的 override 一起算進指紋。
  - Android 的 `object : Callback { override fun onX }` 與同名函式碰撞就會中。
- 反例 b(Java):方法名叫 `record`,例如 `void record(Event e) {\n    foo(e);\n    bar(1);\n}`。
  - 括號拿掉後宣告頭是 `void record`,命中 `record` → 整個方法本體被當類別層。
  - 實測 `foo(e);` 被收成名為 `foo` 的宣告。
  - 這正是 S9 要求「只改呼叫它的那一行不應改變 foo」的情形,在 `record(...)` 方法裡會失效。
  - 同理,C# 的 `var record = new Rec {` 與 Java 的 `Foo record = new Foo() {` 都會把初始化區塊判成類別層。C# 這個我看到的後果只是多出無名稱的宣告行,無害。
- 修法方向:Kotlin 的 `object :` 表達式要排除,Java 的 `record` 要限定在後面接 `(` 以外的型別宣告位置。

5. 記憶清掃的 type 判法宣稱用 `_scannable` 剝掉 `>` 區塊,但它只剝 `|` 與 `|-`。
severity: minor
blocking: 否——現有記憶沒有這種寫法,只是文字與程式不符。
- 位置:〈做法〉3 第一個項目。
- 引句:「先用既有 `_scannable` 剝掉開頭欄位裡 `|-`、`>` 這類文字區塊」
- 佐證:file: `scripts/hooks/claude/memory-sweep.py:491`,`_scannable` 的正則是 `^[a-z_]+:[ \t]*\|-?[ \t]*\n(?:[ ]+.*\n)*`。
- 漏掉的情形:`>`、`>-`、`|+`,以及含大寫或連字號的鍵名。
- 重現輸入:`type: project` 加上 `description: >` 底下縮排一行 `  type: feedback`,若 type 正則允許縮排一層就會被誤判成 feedback。S4 的表只測了 `|-`。
- 修法:把文字改成「只剝 `|`、`|-`」,或在條款加 `>` 的列並擴充 `_scannable`。

6. 補指紋跳過乾淨檢查,會讓之後別種 `drift fix` 的乾淨檢查失效。
severity: minor
blocking: 否——工具只改自己要改的行,不會毀資料。
- 位置:〈做法〉6 乾淨檢查那一項。
- 引句:「changed 只替換那一行裡 `@` 後面 8 個字(其他字逐字保留),而它的主要用途就是剛寫下、還沒提交的那一行。」
- 問題:`_drift_fix_record` 對每種 fix 都寫 `after_sha256`。`_drift_fix_clean_err` 的放行條件是「跟 HEAD 沒差,或目前指紋等於帳上最後一筆 `after_sha256`」。
- 重現流程:
  1. 一份有「別的會談未提交改動」的筆記,先跑 `drift fix --kind changed`。這次跳過檢查,會連別人的改動一起寫進帳上的指紋。
  2. 同一篇接著跑 `--kind c2`、`c3`。這時乾淨檢查看到指紋等於帳上最後一筆,放行。
- 後果:全域規則在意的並行會談保護,被兩步繞過。原因說明只講了 changed 本身只改 8 個字,沒講它寫進的帳會成為後續豁免的依據。
- 修法方向:changed 的 fix 寫帳時標記「未經乾淨檢查」,或讓後續乾淨檢查不認這種帳。

7. scan 接線有兩處既有的「只認 probe 與 retire」特判,設計沒列到。
severity: minor
blocking: 否——都是可從既有程式推出來的實作細節,但沒寫會被實作漏掉。
- 位置:〈做法〉5 最後一個項目。
- 引句:「新寫就成立的照 `_drift_born_annotate` 的既有做法加」
- 佐證 a:file: `scripts/lumos:76276` 的 `_drift_born_annotate` 是 `todo = [f for f in findings if f.get("kind") in ("probe", "retire")]`,changed 不在裡面。
- 佐證 b:`_drift_born_print` 固定印「改成真的會發生的條件,或刪掉」。對沒寫指紋而「生來成立」的 changed 行,該做的是 `drift fix` 補指紋,這句會誤導。
- 佐證 c:`_drift_probe_scan` 的發現說明在 `kind != "retire"` 時固定寫「條件已經成立,該處理了」,跟「只提醒」的設計不符。
- ⚠ 把含 changed 的行與其他行拆成兩次 `_drift_probe_scan`,若兩個 `extract` 都回同一份 `dead`,「寫在不評估的地方」的問題會重複列兩次。條款沒寫怎麼拆,我判不準。

## 逐節

- 需求原話、為什麼、PRIOR-ART、RETIRE-IF:已讀,無 finding。引用的函式、常數、指令都存在。
- 〈範圍〉1–4(教訓提醒與文件):已讀,無 finding。`_note_shape_eval` 簽名現有 hints、tags、slots、relaxed、wording 五個容器,與文字相符。`t_r5path_hooks_verbatim`、`t_slots_single_table`、`t_claude_block_matches_template` 都存在。
- 〈範圍〉5–9 與〈做法〉5 的推送分流:已讀。
  - 結論:我沒找到 changed 結果進「要處理」或「判不了」的路徑。
  - `_drift_check_core` 回傳 `must + pm, listed + pl, unknown + pu`,`_drift_check_c` 對 listed 只印不擋。
  - 準備失敗那條出口也已被設計涵蓋。
  - 唯一進得去的 block 是三條既有早退出口,設計已寫明不改。
  - 其餘只有 finding 7 的 scan 接線細節。
- 〈做法〉4 Python 段:已讀,無 finding。
  - `ast.parse` 實測主程式 7.44 秒、RSS 約 764 MB,與設計一致。
  - `scripts/lumos` 為 7,034,018 位元組,在 8 MB 上限內;`scripts/test_lumos.py` 16 MB 會判不了,設計已寫明。
  - S7 各列照規則算都是表上的值。
- 〈做法〉4 大括號語言:見 findings 2–4。
  - 其餘 S8–S10 的列我用原型跑過,結果與表一致:`data class A` 只收一行、`fun f() = 1` 後接 `val x`/`init`、`@Test` 改 `@Ignore` 不影響 h、`#region`、`record P(int X);` 後接 `class Q`、運算式本體含 lambda 大括號。
  - Java 的 text block 與字元字面值 `'"'`、`'{'` 被 `_strip_c_comments` 正確處理。
  - 效能:`_kt_sit_levels` 對 5.2 MB 約 0.46 秒,線性。
- 〈誠實界線〉、〈不做〉、〈回退〉、〈依據來源〉:已讀,無 finding。
- 驗收條款 S1–S11、S13 與預期值表:S12 見 finding 1。其餘各列中,S6 的七個輸入照文法算出來都與表一致;S3 的字表邏輯與禁止詞切法我推演過也一致。

## 實務隱患(此功能碰到的風險類)

- 守衛面(新擋):無。種類 `changed` 只進 listed,既有 block 出口不變。
- 資安與路徑:無。路徑經 `_probe_bad_path` 擋絕對路徑、`..`、方括號,讀檔只讀 `tree.files` 內的一般檔,符號連結進不了。
- 效能與記憶體:無新問題。
  - 解析一次約 7.4 秒、764 MB。同檔 `when-symbol` 加 `when-changed` 會解析兩次,設計已寫明。
  - 補一點:born 標註對每個不同的起源提交各建一棵樹,綁 `scripts/lumos` 時每棵 7.4 秒,預算 60 秒會先爆,結果是退成「超過預算」,不是錯。
- 並行會談:有,見 finding 6。
- 金流與對外:無,設計已排除。
- 相容:無新增隱患。設計寫的舊版 lumos 會把 `when-changed` 判成不認得的條件鍵,我同意。

總結:最嚴重等級為 major,共 7 條,其中 blocking 4 條(findings 1–4)、非 blocking 3 條(findings 5–7)。

我的臨時目錄 `/tmp/lumos-seat-work/教訓適用範圍與符號改動回頭/正確性-sonnet` 已照字面指令刪除,沒有留下程序。
