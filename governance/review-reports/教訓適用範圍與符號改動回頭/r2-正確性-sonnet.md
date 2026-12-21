severity: major

我把四份 Kotlin、Java、C#、Python 片段照〈做法〉4 走了一遍,也核對了推送分流、`drift scan` 和 `drift ack` 的實際程式。以下 6 條 major 能用具體輸入或具體程式位置重現,另有 5 條 minor。

## Findings

### 1. Kotlin 擴充函式被宣告判法拒掉
severity: major
blocking: 是——綁 Kotlin 擴充函式的 `when-changed` 永遠偵測不到後續改動,是判錯。

- 段落:〈做法〉4「宣告只認在敘述開頭」的③,與其中 Kotlin 的但書互相矛盾。
- 引句:「Kotlin 另要求名稱前面是 `fun`(可隔泛型與接收者)或型別宣告關鍵字。」
- 引句:「名稱緊前面(跳過空白)不能是 `.`,而且名稱與前面的型別之間要有空白或」
- 重現輸入:`fun Context.showToast(msg: String) { Toast.makeText(...) }`,綁 `[when-changed:a.kt::showToast]`。
- 走法:名稱前一個字元是 `.`(接收者 `Context.`)。③ 的字面規則把它當成方法呼叫,不是宣告。
- 結果:符號判成「不在」,條件成立。第一次推送以「新寫就已成立」點名一次,之後起點終點都「不在」,不會再有轉變,函式本體再怎麼改都不會被點名。
- 影響面:`fun Modifier.xxx()`、`fun String.xxx()` 這類擴充函式在 Kotlin 與 Compose 裡很常見。
- 缺口:③ 沒有給「Kotlin 接收者」的例外,S8 也沒有擴充函式的案例。

### 2. 「整段出口與有沒有 when-changed 無關」對 `_drift_probe_prepare` 不成立
severity: major
blocking: 是——宣稱「`when-changed` 任何結果都不會造成擋」是錯的,新鍵確實引進新的擋。

- 段落:〈範圍〉7、〈不做〉、〈做法〉5「推送判定」、S11。
- 引句:「那是整道檢查判不了,跟有沒有 `when-changed` 無關,既有就會擋。」
- 引句:「整段準備(`_drift_probe_prepare`)失敗時照既有回判不了(同〈範圍〉7 那幾條整段出口)。」
- 查證:file: `scripts/lumos:75719-75740`。`_drift_probe_check` 先過濾條件行,沒有任何條件行就 `return [], [], []`,才進 `_drift_probe_prepare`。
- 查證:file: `scripts/lumos:75863-75876`。`_drift_probe_prepare` 有三個失敗出口:`git 算不出這次推送改了哪些檔`、`預算用完`、`git 讀不出起點的筆記`,都回 `[over 或 err]` 當 unknown。block 模式下 unknown 會擋。
- 重現輸入:全 repo 唯一的條件式回頭條件行是一條 `when-changed`,推送時 git diff 逾時或起點筆記讀不出。
  - 沒有那一行:`not lines` 提早返回,不擋。
  - 有那一行:走進 prepare,回 unknown,擋。
- 問題:〈範圍〉7 的清單只列「讀不出頂端筆記、預算在開始前就用完、算不出範圍事件」,那三條在 `_drift_check_core` 裡,確實與條件行無關。`_drift_probe_prepare` 的失敗只在有條件行時才發生。
- 問題:〈不做〉把「整段準備失敗」併進同一個理由,理由不成立。
- 缺口:S11 沒有驗這條出口,〈實務隱患〉「守衛面」也沒處理。

### 3. 沒把 `changed` 加進 `_DRIFT_KINDS`,scan 不列、ack 被拒
severity: major
blocking: 是——S12 的「scan 應列出」做不出來,〈範圍〉7 的「ack 能扣」也不成立。

- 段落:〈做法〉5「推送判定」、「drift scan」,〈做法〉6 的登記表,S12。
- 引句:「成立的 changed 行照列(種類寫 changed)、判不了照列,直到加 `[closed:]` 或重新定錨。」
- 查證:file: `scripts/lumos:74237`、`scripts/lumos:74247`。`_DRIFT_KINDS` 是種類單一來源,`_DRIFT_SCAN_KINDS` 由它推出。
- 查證:file: `scripts/lumos:79054-79057`。`_drift_scan_print` 只迴圈 `_DRIFT_SCAN_KINDS`。
- 查證:file: `scripts/lumos:109934`、`scripts/lumos:76663`、`scripts/lumos:76465`。`drift ack --kind` 的 `choices` 是 `_DRIFT_KINDS`,載入表態時也用它過濾。
- 計劃只說 `_DRIFT_KIND_NAMES` 加中文名,以及 `_DRIFT_FIX_*` 五張表,漏了 `_DRIFT_KINDS`。
- 後果:
  - kind 為 `changed` 的發現在 scan 輸出裡被默默丟掉。
  - `drift ack --kind changed` 被 argparse 拒絕。
- 另一個缺口:`_drift_probe_scan` 把 kind 寫死成參數(`scripts/lumos:75940` 附近的 `kind="probe"`),計劃沒說 scan 怎麼把 `when-changed` 行改標成 `changed`。
  - 若仍標 `probe`,`_drift_fix_hint('probe')` 會印「沒有工具改法」,跟〈做法〉5 的「發現的提示」相反。
  - 若仍標 `probe`,`_drift_born_annotate` 還會對它往回找寫下版本,跟〈做法〉5 沒提到的行為衝突。
- 另一個缺口:scan 對沒寫指紋的行走 `probs`(問題清單),不在「發現」裡。「判不了照列」的 `drift fix` 提示掛不上。

### 4. 計劃沿用的讀檔口徑有 2 MB 上限,卡死自己的主要例子
severity: major
blocking: 是——不是 `when-changed` 判不了,就是要另寫一條讀檔路徑,計劃沒說。

- 段落:〈做法〉4「共同」與「成本」。
- 引句:「讀進來先檢查是嚴格 UTF-8(不是就判不了,跟 `when-gone` 的字串讀法同一口徑;」
- 引句:「成本:2026-12-21 實測解析 11 萬行的主程式 7.5 秒;推送檢查預算 60 秒,兩版約 15 秒,只有綁到那支檔時才付。」
- 查證:file: `scripts/lumos:75488-75500`、`scripts/lumos:75533`。既有嚴格讀位元組的路徑是 `_read_raw`,上限 `_DRIFT_GONE_MAX_BYTES = 2 MB`,超過回 `_DRIFT_RAW_TOO_BIG`,判不了。
- 查證:`_DriftProbeTree._read` 走的 `_drift_decode` 是替代字元解碼,計劃已明說不能用。
- 實測:`scripts/lumos` 是 7,034,018 位元組、110,868 行。
- 後果:若照「同一口徑」重用 `_read_raw`,綁 `scripts/lumos` 的函式(計劃自己的例子)永遠判不了。
- 另一個後果:若自寫無上限的嚴格讀,〈做法〉4 與 5 都沒交代,也沒給記憶體上限(見 finding 11)。
- 缺口:S10 只驗 Big5,沒有驗大檔。

### 5. Kotlin 敘述邊界的 `<>` 深度沒定義怎麼分比較運算與箭頭
severity: major
blocking: 是——自然實作下,後面的宣告全部被判成「不在」。
⚠ 這條取決於實作怎麼數 `<`、`>`,規格沒寫,所以標 ⚠。

- 段落:〈做法〉4「敘述邊界」。
- 引句:括號深度 0(不在 `()`、`[]`、`<>` 裡)的換行
- 問題:`()`、`{}` 有 `_rg_bracket_map` 與個數檢查,`[]` 沒有檢查,`<>` 兩者都沒有。Kotlin 的 `<`、`>` 同時當比較運算與 `->`、`>=` 用。
- 重現輸入:
  ```
  fun f(x: Int) = x < 3
  fun g() = 1
  ```
  - 若把 `<` 數成開角括號,f 之後的換行不再是邊界。
  - g 前面的敘述片段變成 `fun f(x: Int) = x < 3 fun`,含 `=`,被判為呼叫處。
  - g 不是宣告,符號「不在」,條件永遠成立,之後的改動不再被偵測。
  - f 找不到下一個宣告,本體一路吃到區塊結尾,後面任何改動都讓 f 的指紋變。
- 缺口:計劃沒有要求 Kotlin 的深度只數泛型的 `<>`,也沒有排除 `->`、`>=`、`<=`。
- 缺口:S8 沒有含比較運算的案例,只有 `(c)`、`{ 1 }`。

### 6. Kotlin `=` 本體的終點會吃到鄰居
severity: major
blocking: 是——同一份 S8 說的「只改另一支函式不應改變」在常見排版下失敗。

- 段落:〈做法〉4「本體的終點」。
- 引句:「Kotlin 的 `=` → 收到上界之前最後一個非空白的程式字」
- 引句:「上界讓沒有本體的宣告不會搶到下一個宣告的大括號。」
- 問題 (a):上界是「下一個宣告的開頭」。Kotlin 的標註在換行邊界之前,那個宣告的片段起點在 `fun` 才開始。
  - 重現輸入:
    ```
    fun h() = foo(1)

    @Test
    fun g() {}
    ```
  - h 的終點是 `fun g` 之前最後一個非空白字,也就是 `@Test`。
  - g 的標註從 `@Test` 改成 `@Ignore`,h 的指紋會變。
  - 計劃只說「宣告開頭往前收緊鄰的標註行」是給宣告自己的本體,沒說上界也往前退到標註行之前。
- 問題 (b):沒有本體的宣告後面接不是宣告的敘述。
  - 重現輸入:
    ```
    data class P(val x: Int)
    private const val TAG = "p"
    class Q { }
    ```
  - 跳過 `(val x: Int)` 後,深度 0 先出現的是 `TAG` 那行的 `=`,不是上界。
  - 套用「Kotlin 的 `=`」那條,P 的本體會吃進 `private const val TAG = "p"`。
  - 計劃把 `val`、`const val` 排除在宣告之外,所以它們也不是上界。
  - 這樣改 `TAG` 會讓 P 的指紋變。
  - 同理,`interface` 或 abstract 的無本體方法後面接屬性也一樣。
- S8 只驗過 `data class A` 直接接 `class B`。

### 7. 混寫條件的錯誤沒指定要設 `bad`,可能漏進只列出那組
severity: minor
blocking: 否——正常路徑被提交時的檢查擋住,只有沒擋的舊行或被略過檢查的行才會漏。
⚠ 這條取決於實作細節。

- 段落:〈做法〉5「值的檢查與切法」、〈實務隱患〉「守衛面」。
- 引句:「守衛面:一行混寫 changed 與別的條件會變成繞過擋的路——處理:文法層就拒收混寫(〈範圍〉5)。」
- 查證:file: `scripts/lumos:75730`。推送與 scan 看的是 `pr["bad"]`,而 `bad` 只在 `_probe_check_value` 回錯時才設。
- 查證:file: `scripts/lumos:63926`。提交時的檢查看的是 `pr["errs"]`。
- 問題:計劃只說 `_probe_parse` 在一行有 changed 又有別的條件時「記錯誤」,沒說要設 `bad=True`。
  - 若只加進 `errs`,提交擋得住新寫的行。
  - 已存在、或用過略過開關的混寫行在推送時 `bad` 為假,會被評估。
  - 含 changed 那組只列出,when-file 部分被吞掉,正是計劃想封的繞路。

### 8. 嚴格 UTF-8 沒說去 BOM,Python 與 C# 會判錯
severity: minor
blocking: 否——最多是判不了或永遠成立,不會誤擋。

- 段落:〈做法〉4「共同」。
- 引句:「讀進來先檢查是嚴格 UTF-8(不是就判不了,跟 `when-gone` 的字串讀法同一口徑;」
- 查證:file: `scripts/lumos:75520-75530`。`when-gone` 的 `_drift_gone_text` 用的是 `decode("utf-8-sig")`,會去 BOM。計劃宣稱「同一口徑」,但沒寫去 BOM。
- 實測:`ast.parse('\ufeffdef f(): ...')` 回 `SyntaxError: invalid non-printable character U+FEFF`。
- 後果:
  - 有 BOM 的 Python 檔整支判不了。
  - 有 BOM 的 C# 檔(Visual Studio 預設)若第一個宣告緊接檔首,前綴含 `\ufeff`,不在①允許的字元裡,被判成非宣告。

### 9. Kotlin、Java、C# 指紋正規化需要的字串與註解範圍,剝註解函式沒提供
severity: minor
blocking: 否——只影響「只改縮排不變」這一條保證。
⚠ 要看實作怎麼補。

- 段落:〈做法〉4「指紋」。
- 引句:字串以外的空白(含換行)壓成一格、去頭尾;字串裡的字照原樣(字串範圍用剝註解函式給的位置)。
- 查證:file: `scripts/lumos:7895-7935`。`_strip_c_comments` 只回文字,不回位置清單;Java 走的 `_C_STRIP_PAT` 路徑根本沒有 span。只有 Kotlin 與 C# 的內部函式有。
- 問題:剝後的文字裡,註解內容與字串內容都變成空白,無法分辨誰是誰。
- 缺口:計劃沒定義註解裡的空白要不要壓。
  - 若逐字保留(因為「註解改了算變」),格式化器重新對齊本體內的區塊註解 ` * ` 前導,就會讓指紋變,違反「只改縮排不變」。
  - 若壓空白,「註解改了算變」只剩可見字的改動。

### 10. 動作字表的「別」會誤殺「類別、特別」等詞
severity: minor
blocking: 否——只造成漏提醒,本案本來就只提醒。

- 段落:〈做法〉1。
- 引句:(那是禁止的規矩,不是要人去做的教訓)
- 問題:「命中位置前面 4 個字以內有禁止字的不算」,禁止字含單字「別」「勿」。「別」是「類別、特別、差別、識別」的字。
- 重現輸入:`PITFALL:特別是失敗的測試要改測試` 或 `RULE:類別不同時改預期值`。前 4 字內有「別」,動作命中被當成禁止句,不提醒。
- 缺口:計劃沒說比對的是詞還是子字串。

### 11. Python 解析的記憶體沒討論,既有 m1 路徑有明確上限
severity: minor
blocking: 否——是實務隱患,尚無證據說會超出機器。
⚠ 取決於「記住結果」到底存 AST 還是只存指紋片段。

- 段落:〈做法〉4「Python」、〈實務隱患〉「效能」。
- 引句:「成本:2026-12-21 實測解析 11 萬行的主程式 7.5 秒;推送檢查預算 60 秒,兩版約 15 秒,只有綁到那支檔時才付。」
- 實測:在這份 repo 上 `ast.parse(scripts/lumos)` 要 7.56 秒,尖峰常駐記憶體約 764 MB(macOS `ru_maxrss`)。
- 查證:file: `scripts/lumos:74296` 附近的 `_DRIFT_M1_PARSE_MAX_BYTES`。既有 m1 路徑為了記憶體,把大於 4 MB 的檔改成文字抽取,不用 AST。
- 問題:計劃只談時間,沒談記憶體,也沒有大檔上限。
  - 起點與終點兩版同時存活再各自保留 AST,約 1.5 GB。
  - 在〈不做〉也明說沿用既有 60 秒預算,沒有記憶體預算。

## 逐節結論

- 〈白話〉〈需求原話〉〈為什麼〉〈PRIOR-ART〉:已讀。2026-09-30 報告的引用數字(精度 2/30、召回 3/20 的算式、2,685 段標 665 段)我沒有逐項核對報告原檔,這部分不給 finding。
- 〈範圍〉1–4、〈做法〉2、3:已讀,無 finding。
  - 引用的函式 `_ns_tag_hints_collect`、`_ns_wording_collect`、`_note_shape_mode_parse`、`_ns_tag_hints_doctor_lines`、`Tally`、`cross_check`、`_Clock`、`_body`、`_clean`、`_emit` 都存在。
  - 記憶清掃唯讀、新段落兜例外的做法與既有 `cross_check` 先例相符。
- 〈做法〉1 動作字表:見 finding 10。
- 〈範圍〉5–9、〈做法〉4–6:見 findings 1–9、11。
- 預期值表逐列照設計算過。
  - S6:7 個輸入與預期對得上。
  - S7:9 項「變、不變、不變、不變、變、變、變、不變、成立」對得上,但那是假設 Python 路徑正常。
  - S8:對得上,但限於 `fun`、`data class` 直接相鄰且沒有標註的排法(見 finding 6)。
  - S9:8 項對得上。
  - S10:對得上。
  - S11–S13:S12、S13 受 finding 3 影響;S11 第 3 列(when-file 照擋)對得上,但整段出口那一類沒被驗(見 finding 2)。

## 實務隱患鏡頭

- 守衛面:有新增的擋。見 finding 2。
- 效能與記憶體:時間有量,記憶體沒量。見 finding 11。
- 相容:撤除條件的鍵表照舊,「不認得的條件鍵」錯誤能自然得到。這部分查證無誤。
  - `_retire_lines` 把 `[retire:when-…]` 改寫成 `[when-…]` 後交給 `_probe_parse`,接 `_PROBE_KEYS`;計劃讓 `_probe_parse` 多一個參數收鍵表,這個方向可行。
- 不可逆:`drift fix --kind changed` 放寬乾淨檢查只改指紋那 8 個字。我沒找到會誤改別處的路徑,但沒有實際跑指令驗證。
- 資安:新條件的路徑照既有 `_probe_bad_path`,沒有新的讀檔範圍。
- 金流、對外送出:無,因為沒有碰金流程式或外送程式。

## 固定席逐條判

- 〈Systems/筆記內容閘〉:不影響。`lesson_hints` 自成容器與開關,`_SLOT_KEYS` 加 `不適用` 與範本表由 `t_slots_single_table` 釘住,計劃已列同步。
- 〈Systems/記憶過期清掃〉:不影響。只加唯讀段落、不改 `verify` 與既有輸出順序,衝突仍排最前。
- 〈Systems/存量漂移守衛〉:影響。「check 判不了算要處理」那條 WHY 被多開第二個例外,計劃已列要補;但 finding 2(prepare 出口)與 finding 3(`_DRIFT_KINDS`、scan、ack)會讓節點宣稱的行為與實作對不上。
- 〈Systems/lumos-cli-lifecycle〉★INVARIANT★「re-inject 只覆蓋 sentinel 之間 body」:不影響。本案只改 sentinel 內的範本本體,並用既有注入流程同步,沒有碰 sentinel 之外的內容。

最嚴重等級是 major,blocking 共 6 條(findings 1–6)。
