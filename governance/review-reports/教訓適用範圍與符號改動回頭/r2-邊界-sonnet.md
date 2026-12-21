severity: major

邊界可執行鏡頭,r2 第 2 版。共 13 條:major 6 條、minor 7 條。我在臨時目錄實跑了 `_strip_c_comments`、`_rg_bracket_map`、`ast.parse`(Python 3.14)。〈做法〉4 的宣告判法沒有程式可跑,那部分用 spec 自己的字句逐條套樣本推演。臨時目錄已刪。

附帶說明:我用 `importlib` 載入 `scripts/lumos` 時,repo 裡 `scripts/__pycache__/lumoscpython-314.pyc` 的時間是 23:16:06,早於我的執行,不是我寫的,我沒動它。

**固定席:這份設計會不會破壞節點宣稱的行為或合約?**
- 「記憶過期清掃」:不影響。第 3 項只印、不改檔,節點的唯讀承諾不變(見 11、12 兩條的小洞)。
- 「lumos-cli-lifecycle」的 ★INVARIANT★(re-inject 只覆蓋 sentinel 之間,sentinel 外 byte-equal):不影響。第 4 項只改範本本體,沿用既有注入流程,沒碰 sentinel 之外。我沒有跑 `t_reinject_preserves_outside`。
- 「筆記內容閘」與「存量漂移守衛」:我沒讀這兩篇節點全文,只按附件摘要判。設計沒有破壞「只提醒不擋」,但下面 1~6 條會讓 changed 行大量誤報「條件成立」。這兩篇節點寫的「只提醒、不擋」的行為不受影響。

1. 〈做法〉4 宣告判法(Kotlin 擴充函式):③與 Kotlin 專條互相矛盾
severity: major
   blocking: 是,spec 規則自相矛盾,照字面寫出來的程式會讓 Kotlin 擴充函式永遠找不到。
   引句:「名稱緊前面(跳過空白)不能是 `.`」
   引句:「Kotlin 另要求名稱前面是 `fun`(可隔泛型與接收者)或型別宣告關鍵字」
   - 輸入:`fun String.shout(): String = this.uppercase()`,綁 `shout`。
   - 走到的段落:③ 要求名稱前不能是 `.`,但擴充函式的名稱前面一定是接收者的 `.`。Kotlin 專條卻明說「可隔接收者」。
   - 結果:`shout` 不被認成宣告,被判「符號不在」,條件等於一建立就成立,每次推送都列一次。S8 預期值表沒有擴充函式案例。

2. 〈做法〉4 宣告判法(C# 預處理行):`#region`、`#nullable`、`#pragma` 會污染前綴
severity: major
   blocking: 是,常見 C# 檔會讓緊接預處理行的成員判不成宣告。
   引句:「名稱那個位置往前到上一個敘述邊界之間,剝過的文字要同時符合三條」
   引句:「`#if`/`#else` 各開一個 `{` 這種預處理分支會讓個數不平,整支檔判不了,只列出」
   - 輸入:`class A {\n#region Helpers\n    public void Foo() { }\n#endregion\n    public int Bar() => 1;\n}`,綁 `Foo`。
   - 實測:`_strip_c_comments(..., csharp=True)` 只剝註解與字串,`#region ...` 整行原樣留在剝過的文字裡,Foo 的前綴因此含 `#region Helpers`。
   - 走到的段落:C# 的敘述邊界只有 `;`、`{`、`}`、檔頭,換行不算(只有 Kotlin 另加換行)。前綴裡的 `#` 不在 ① 的允許字元清單裡,所以 `Foo` 判不成宣告,條件成立。
   - 同樣會中的還有 `#endregion` 之後的成員、檔頭的 `#nullable enable`、`#pragma warning disable`。〈誠實界線〉只寫了 `#if/#else` 讓括號個數不平,沒寫 `#region` 這一類。
   - 另一個實測:`#region It's here {` 讓 `{` 為 3、`}` 為 2,整支檔判不了。

3. 〈做法〉4 宣告判法(Java/C#):判法沒寫名稱「後面」的條件,型別名和區域變數會被當成宣告
severity: major
   blocking: 是,指紋的語意是「這個符號的本體」,現在會混進不相干的陳述,漏洞不在 S9 的測試表裡。
   引句:「例外:Java、C# 的建構子名稱等於所在型別的名稱,前綴可以只有修飾詞或是空的」
   - 三條規則只看名稱「前面」的文字,沒要求名稱後面接 `(`(方法)或前面有 class 類關鍵字(型別)。
   - 輸入 A:`class Bar { private Foo make() { return new Foo(); } }`,綁類別 `Foo`。`Foo` 前面只有 `private`,通過 ①②③,於是 `make()` 的整個方法被算進 `Foo` 的指紋。回傳型別是 Foo 的方法改一行,`Foo` 的指紋就變。
   - 輸入 B:方法內有區域變數 `String name = name();`,綁方法 `name`。第一個 `name` 是變數名,前綴 `String` 合規,這句陳述會被當成 `name` 的宣告。整個檔每一句 `String name = …;` 都混進指紋。
   - 建構子例外「前綴可以是空的」,而且沒要求後面是 `(`。在類別 `Foo` 裡的區域變數 `Foo f = new Foo();` 也會中。
   - S9 的表只測了前綴有 `=`、`(` 或空的呼叫形式,沒測到這兩種。

4. 〈做法〉4 本體終點(Kotlin `=` 本體):會吞掉下一個宣告前面的非宣告成員
severity: major
   blocking: 是,Kotlin 類別裡 `=` 本體函式後面接屬性是最常見的版面。
   引句:「Kotlin 的 `=` → 收到上界之前最後一個非空白的程式字」
   - 輸入:`class A {\n    fun f() = 1\n    val x = 2\n    init { println() }\n    fun g() = 3\n}`,綁 `f`。
   - 走到的段落:上界是「下一個宣告的開頭」。`val`、`init` 不是宣告(〈誠實界線〉明寫 Kotlin `val` 不支援),所以 `f` 的本體一路吞到 `fun g` 前面。
   - 結果:改 `val x`、改 `init` 都會讓 `f` 的指紋變。反引號函式名(`` fun `does x`() ``)同樣不被認成宣告,也會被吞。
   - S8 的表只測了 `=` 本體後面接另一個 `fun` 或 `class` 的情形。

5. 〈做法〉4 敘述邊界(Kotlin 換行):`<>` 計深度沒有說怎麼跟比較運算和箭頭分開
severity: major
   blocking: 是,照字面計數,尋常 Kotlin 運算式就會讓後面的宣告全部認不出來。⚠ spec 沒給消歧規則,以下是照字面推演。
   引句:括號深度 0(不在 `()`、`[]`、`<>` 裡)的換行
   - 輸入:`val big = n > 3\nfun f() = 1`,或 `val lt = a < b\nfun f() = 1`,綁 `f`。
   - `>`、`<`、`->`、`>=` 在 Kotlin 裡到處是運算,不是泛型括號。照字面計數,深度不是變負就是永遠卡在 1,下一行換行不再是邊界。
   - 結果:`fun f` 的前綴吃進上一行的 `val big = n > 3`,含 `=`,被當成呼叫處。`f` 判成不存在,條件成立。
   - 補充:spec 提到「泛型裡有 `>>`」,要看的是這個計深度規則在 `Map<K, List<V>>` 以外的用法下會不會壞。

6. 〈做法〉4 共同(讀檔口徑)與〈實務隱患〉效能:「同一口徑」其實有 2 MB 上限,和 spec 自己舉的例子衝突
severity: major
   blocking: 是,旗艦例子 `scripts/lumos` 照這個口徑會永遠判不了,spec 的效能數字也失去依據。
   引句:不是就判不了,跟 `when-gone` 的字串讀法同一口徑
   引句:2026-12-21 實測解析 11 萬行的主程式 7.5 秒
   - file: `scripts/lumos:75610` 的 `_DRIFT_GONE_MAX_BYTES = 2 * 1048576`。`_drift_gone_text`(約 75537)超過就回「超過 2 MB」判不了。
   - `_read_raw` 把這個上限烤在讀取層:disk 版看 `st_size`,git 版用 `_nodehome_cat_blobs_capped`。
   - 實測檔案大小:`scripts/lumos` 7,034,018 位元組;`scripts/test_lumos.py` 16,188,069 位元組。
   - 後果:照「同一口徑」,spec 例子裡的主程式(7.5 秒那條)一律判不了,〈實務隱患〉「實測 5.4 MB 的檔切一遍 0.1~0.3 秒」的情境也到不了。若要放寬上限,spec 得另立常數並重估讀取成本,spec 沒寫。

7. 〈做法〉4 Python:`ast.parse` 失敗不只 SyntaxError,BOM 也沒交代
severity: minor
   blocking: 否,只影響判不了的邊角輸入。
   引句:語法錯誤 → 判不了。
   - 實測 `ast.parse("x = " + "+".join(["1"]*100000))` 丟 `RecursionError`,不是 SyntaxError。
   - `ast.parse("\ufeffdef f(): pass")` 丟 SyntaxError(invalid non-printable character U+FEFF)。
   - 既有 `_drift_py_names`(`scripts/lumos:75204`)接 `(SyntaxError, ValueError, MemoryError, RecursionError)`,註解註明是 r2 邊界席踩過的洞。
   - spec 只寫「語法錯誤」,又明說不用 `_drift_decode`(它用 `utf-8-sig` 去 BOM)。若「嚴格 UTF-8」寫成 `decode("utf-8")`,Windows 存的帶 BOM 檔(Visual Studio 的 .cs 預設也帶 BOM)會多出一個 `\ufeff` 混進首段前綴。

8. 〈做法〉4 Python:「原文行」的切法沒定義
severity: minor
   blocking: 否,只在含特殊換行字元的檔才錯位。
   引句:本體是從第一個裝飾器的行(`decorator_list` 裡最小的 `lineno`,照既有 `_lens_py_defs` 的取法)到 `end_lineno` 的原文行
   - 實測:ast 的行號只認 `\n` 與單獨的 `\r`。
   - 用 `str.splitlines()` 會在 `\x0c`、`\x0b`、`\x85`、U+2028 多切一刀,取到的行整個錯位。例如 `x = 1\n\x0c\ndef f()…`,`splitlines()` 取到 `['', 'def f():']`。
   - 用 `split("\n")` 會漏掉單獨 `\r`,取到空。spec 只寫「`\r\n` 先換成 `\n`」。
   - repo 的 `scripts/test_lumos.py` 就含 U+2028、U+2029(實測掃描結果)。

9. 〈做法〉4 Python 縮排正規化:S7「搬深一層不變」的通則,縮排字串內容會破
severity: minor
   blocking: 否,搬動函式本來就少見。
   引句:或把被綁函式整段搬進更深一層時,指紋不應改變
   - 規則是「每行開頭至少有定義行縮排就減掉」。
   - 輸入:定義行縮排 0,函式內有多行字串,字串內容的一行是 4 個空格加 `x`。整段放進 `if True:` 底下後定義行縮排 4。字串內容不能跟著動(動了值就變),但這行現在滿足「至少 4 格」,被減掉 4 格變成 `x`,指紋改變。
   - spec 只保證「頂格(0 格)的字串內容」不變。YAML、JSON 範例這類有縮排的字串內容不在保證內。

10. 〈做法〉4 指紋正規化(Java/C#/Kotlin):字串範圍沒有 API,換行壓空白會吃掉 `//` 註解的結尾
severity: minor
    blocking: 否,兩個都是邊角,但第一個是 spec 引用了不存在的介面。
    引句:字串裡的字照原樣(字串範圍用剝註解函式給的位置)
    - file: `scripts/lumos:7895` 的 `_strip_c_comments` 只回文字,沒回位置;docstring 還寫「全庫只有這一個入口」。
    - 位置 API 只有 Kotlin 與 C# 兩支:`_kt_strip_spans`(8012)、`_cs_strip_spans`(8072)。Java 走 `_C_STRIP_PAT` 正規式,沒有對應的位置 API。
    - 從 `keep_length` 的輸出反推位置不可行:字串與註解都被換成空白,分不出誰是誰。
    - 另一個洞:「空白(含換行)壓成一格」。`foo(); // note\nbar();` 與 `foo(); // note bar();`(後者的 `bar();` 已被註解吃掉)正規化後完全相同,指紋不變。

11. 〈做法〉3 記憶清掃:否定詞「別」是單字,會誤傷常見詞,窗口只有 4 字
severity: minor
    blocking: 否,只造成漏提醒,不會誤擋。
    引句:那是禁止的規矩,不是要人去做的教訓
    - 「前面 4 個字以內有『別』」會被「特別」「分別」「區別」「個別」「別人」命中。
    - 例:feedback 寫「特別是改預期值之前要先確認」。`改預期值` 前面有「特別是」,`別` 在 4 字內,被當成禁止而不計。這正是本功能要抓的動作型教訓。
    - 反向:「禁止在這種情況下改測試」的「禁止」離命中位置超過 4 字,不算禁止,誤報。

12. 〈做法〉3 記憶清掃:`type:` 的正規式在 `|-` 區塊內可能誤中
severity: minor
    blocking: 否,只影響 type 判斷的邊角。
    引句:行首可縮排,值可帶引號、後面可接 `#` 註解
    - 規則是「在開頭欄位原文找任一行 `type: feedback`,行首可縮排」。
    - `scripts/hooks/claude/memory-sweep.py` 的 `_scannable` 就是為了剝開頭欄位裡的 `key: |-` 文字區塊而存在。一篇 `type: project` 的記憶,若 `description: |-` 區塊內剛好有一行 `  type: feedback`,會被判成 feedback。
    - 其他邊界我查過沒問題:沒有結尾換行(`_FM_RE` 結尾收 `$`)、CRLF(`frontmatter()` 先轉)、BOM(先去除)、空開頭欄位、沒有關閉 `---` 的檔(`frontmatter()` 回 None,略過)。

13. 〈做法〉4 括號配對:`_rg_bracket_map` 不分括號種類,spec 只查 `()` 與 `{}` 個數,`[]` 沒查
severity: minor
    blocking: 否,觸發條件罕見。
    引句:`()`、`{}` 各自左右個數不相等就判不了
    - 實測 `_rg_bracket_map("( ] ) }")` 回 `{0: 2}`,把 `(` 配到 `]`。
    - 若剝過的文字有落單的 `[` 或 `]`(C# 的 `#region Foo [legacy` 這類預處理行不會被剝),`(`、`{` 的配對全部錯位,但個數檢查照過。
    - 個數相等但順序反的(`}` 先於 `{`)也同樣過關。

**已讀、查過沒有 finding 的部分**
- Java 匿名類別 `new Runnable() { public void run() {…} }`:`{` 是邊界,內層方法在內部深度,不搶外層上界。
- Java lambda `() -> { foo(); }`:`{` 後前綴為空,不是宣告。
- `boolean b = a > foo(1);`:S9 已列。
- 泛型 `Map<String, List<Int>>`:Java/C# 不靠 `<>` 算深度,宣告判法照常。
- 字串裡的大括號與分號、Java 文字區塊 `"""`、字元常值 `'{'`、Kotlin 樣板 `${…}`、C# 逐字與內插字串:實測都被正確蓋成空白,括號個數保持平衡。
- 5.4 MB 左右的大檔:`_strip_c_comments` 處理約 9.5 MB 的 Kotlin 檔 0.22 秒,`_rg_bracket_map` 0.47 秒;10 萬層巢狀大括號 0.016 秒。效能不是問題(但受第 6 條的 2 MB 上限限制,這些檔進不來)。
- Python 的 `async def`、巢狀函式、類別裡的同名方法:`ast` 版本涵蓋。連續指派 `P = Q = 1` 有兩個 target,spec 沒寫處理,算小空洞,不另立一條。
- 〈範圍〉5 文法:單行混寫被擋、`[retire:when-changed:…]` 被擋。〈做法〉5 `_REVISIT_PROBE_KEYS` 分表。S11 的「第二個回傳值是只列出」,對 `_drift_probe_check` 回傳的 `(要處理, 只列出, 判不了)` 三元組。
- 交叉引用:spec 引用的 `_ns_wording_*`、`_note_shape_eval`、`_ns_tag_hints_collect`、`_ns_tag_hints_doctor_lines`、`_probe_bad_path`、`_probe_check_value`、`_drift_probe_prepare`、`_drift_check_c`、`_DRIFT_FIX_*` 五張表、`_DRIFT_KIND_NAMES`、`_DRIFT_NO_FIX`、`_drift_fix_hint`、`_drift_fix_load`、`t_claude_block_matches_template` 全部存在。
- 〈範圍〉4 與 9(文件)、〈回退〉、〈依據來源〉:已讀,無 finding。

**實務隱患鏡頭**(本功能碰到的風險類)
- 守衛與擋:推送閘預設會擋。changed 行的誤報只會多列「只列出」,不會變成擋。但整道檢查在逐行評估前失敗的出口照舊會擋,spec 已寫進〈不做〉。無新增隱患。
- 誤判與噪音:第 1~5 條。形狀比對的宣告判法對擴充函式、`#region`、型別名、`=` 本體後面的屬性、比較運算都有實測或推演可重現的誤報。這正是 2026-09-30 否決自動綁定的那一類噪音,spec 主張本案避開了,但「同名不同物」在這裡以「型別名與變數名同名」的形式又出現。
- 效能與記憶體:5 MB 以內沒問題;超過 2 MB 的檔因口徑直接判不了(第 6 條)。
- 讀取邊界:BOM、RecursionError、行切法見第 7、8 條。
- 金流、對外送出、不可逆:無,spec 已排除,我也沒看到相反證據。
- 併發:`drift fix` 放寬乾淨檢查,只改一行 8 個字、走原子寫入。無新增隱患。

總結:最嚴重等級是 major;blocking 共 6 條(第 1~6 條),minor 共 7 條(第 7~13 條)。
