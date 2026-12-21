severity: major

**對照基準**:`_kt_sit_levels`、`_KT_SIT_*`、`_CS_HDR_*`、`_choice_strip` 的呼叫端我全數 grep 過,全部在選擇點功能裡(`scripts/lumos:50599`、`:98748`、`:101928` 和 `_CHOICE_LANGS` 表)。漂移守衛現在一個都沒碰。

## 1. 分層與依賴方向:不對齊

計劃把大括號語言的符號切法放進漂移守衛(`_drift_probe_*` 一帶,`scripts/lumos:75719`、`:75939`)。切法要直接呼叫選擇點的內部東西:
- `_kt_sit_levels`(`scripts/lumos:50388`)。
- `_KT_SIT_HDR_*`(`scripts/lumos:50343-50344`)與 `_CS_HDR_*`(`scripts/lumos:99156-99157`)。
- `_choice_strip`(`scripts/lumos:99338`)。它是「讀 `_CHOICE_LANGS[lang]["strip"]`」的包裝,吃選擇點的語言表。

鄰居的做法有兩條:
- 漂移守衛現況自給自足。Python 切法是自己的 `_drift_py_names`(`scripts/lumos:75204`),解碼是自己的 `_drift_gone_text`(`scripts/lumos:75615`),沒有回頭呼叫別的功能。計劃寫的 `_lens_py_defs` 也只是抄取法,沒有呼叫。
- 專案確實有跨功能共用層:`_strip_c_comments`(`scripts/lumos:7895`)的 docstring 寫「全庫只有這一個入口」,而且已有 `kotlin=`、`csharp=` 旗標。漂移守衛要剝註解,走這個入口才合規矩。

所以「剝註解」該走 `_strip_c_comments` 而不是 `_choice_strip`。「層級」那段目前只有選擇點在用,`_kt_sit_levels` 沒有共用層的身分。計劃的做法是跨功能直呼內部函式,符合你給的 major 定義。

severity: major
blocking: 是——漂移守衛直呼選擇點內部函式(`_choice_strip`、`_kt_sit_levels`、`_KT_SIT_*`、`_CS_HDR_*`),專案現況裡別處是走 `_strip_c_comments` 這種共用入口。
引句:「每一行在不在頂層或類別層:用既有 `_kt_sit_levels`(剝過的全文, 標頭關鍵字表, 類別層關鍵字)」
引句:「Kotlin、C# 用既有 `_choice_strip`,Java 用 `_strip_c_comments(原文, blank_strings=True, keep_length=True)`」
file: `scripts/lumos:7895`——共用入口,已有 kotlin、csharp 旗標。
file: `scripts/lumos:99338`——`_choice_strip` 是選擇點語言表的包裝。

## 2. 命名與錯誤處理:大致對齊,有兩處不一致

- 命名:`lesson_hints` 那組(`_note_shape_lesson_hints_parse`、`_ns_lesson_hints_*`)跟 `_note_shape_wording_parse`(`scripts/lumos:64399`)、`_ns_wording_prepare`(`:64404`)一致。記憶清掃的 `lesson_scope(files, tally, deadline)` 和 `cross_check`(`memory-sweep.py:800`)的簽名、`_Clock`、broken 計數與「! …跳過」寫法一致。
- 判不了的回傳:`one` 回 True/False/None,原因另存,這個形狀照既有。

severity: minor
blocking: 否——原因的存放形狀跟既有 `gone_why` 不同,結構大致對。
引句:「原因照既有 `gone_why` 的慣例另一支 `changed_why(v)` 給」
file: `scripts/lumos:75426`、`:75507`、`:75545`——`gone_why` 是 dict 屬性(`self.gone_why[v] = …`),`unread_for` 用 `.get(v)` 讀。計劃把 `changed_why` 做成方法,慣例並不相同。

severity: minor
blocking: 否——解碼與「判不了」的檢查在既有 `_drift_gone_text` 之外又寫了一套。
引句:「跟 `when-gone` 的 `_drift_gone_text` 同一口徑」
file: `scripts/lumos:75615-75630`——NUL、LFS 指標、`utf-8-sig` 這些檢查都在這支。它寫死 2 MB(`len(b) > _DRIFT_GONE_MAX_BYTES`),7 MB 的主程式過不了。建議給它加上限參數重用,不要平行再寫一份。

## 3. 第二種做法

**本體範圍自己算(不借 `_kt_sit_decl_end`/`_choice_enclosing_decls`):站得住,不算第二套。**
- 理由屬實:`_kt_sit_decl_end`(`scripts/lumos:50409`)有 `_KT_SIT_MAT_MAX` 行上限,而且第一個 `{` 收回就結束;`_choice_enclosing_decls`(`scripts/lumos:98674`)的樣式只認型別。
- 專案自己的先例就是這樣:`_choice_enclosing_decls` 是 C# 因為 `_kt_sit_material` 的 120 行上限不合用而另寫的姊妹函式(docstring 寫明)。「借層級、另寫範圍」跟這個先例同一形狀。
- 只要層級與剝註解走共用層(見第 1 問),這部分我判對齊。

⚠ **交編排者:C#/Java 的「方法宣告行」認法,我判不準。**
- 計劃〈做法〉4 第 3 點的 C#/Java 判法是「上一個程式字是 `;`、`{`、`}`,或上一行只有標註」。這不是借樣式,是新的敘述邊界規則,精神跟 r1 被否決的「從敘述邊界往前看」很近。Kotlin 有 `_KT_SIT_DECL_RE`(`scripts/lumos:50338`)可借。
- `_CS_DECL_RE`(`scripts/lumos:99153`)只認型別宣告,註解寫明「方法層不認」。Java 完全沒有對應表。
- 方法層需求是真的,所以不一定是壞事。但它是專案裡 C#/Java 方法宣告的第一份判法,我沒辦法只靠對照判它算不算第二套。建議編排者請整合席或正確性席看它跟 r1 被否的規則差在哪。

severity: minor
blocking: 否——Java 標頭表放哪沒有講清楚,結構上可補。
引句:「Java 新加一組 `_JAVA_HDR_KW_RE`(`class|interface|enum|record` 與 `@interface`)/`_JAVA_HDR_CLASS_KWS`」
file: `scripts/lumos:99156-99157`、`:99182`——Kotlin、C# 的標頭表與 `_CHOICE_LANGS` 並排放,Java 沒有選擇點條目。
- 計劃沒說新表放哪、怎麼命名。若放在漂移守衛裡,守衛就擁有一張選擇點那邊沒有的標頭表,日後選擇點加 Java 會出現兩份。建議跟 `_CS_HDR_*` 並排放並寫一句理由。

severity: minor
blocking: 否——`_read_raw` 加上限參數加分開快取,跟既有「單一快取、讀端自己判大小」的慣例不同,但影響範圍小。
引句:「所以給它加一個上限參數,上限不同的讀法各用一份快取(when-gone 照舊 2 MB 與原快取)」
file: `scripts/lumos:75472-75503`——`_raw` 一份快取,過大記成 `_DRIFT_RAW_TOO_BIG`。
file: `scripts/lumos:75620`——讀端 `_drift_gone_text` 已經用 `len(b) > MAX` 自己再判一次,表示慣例是讀端判上限。
- 較順的做法是用最大上限讀一次、共用一份快取,各消費端自己判。現在的 `_DRIFT_RAW_TOO_BIG` 哨兵語意是「超過 2 MB」,分上限就得分哨兵,所以計劃才要分快取。這是新增一種快取維度,不是 major。

另外兩項我判對齊:記憶清掃字表的逐字複本加守衛,沿用 `t_r5path_hooks_verbatim`(`scripts/test_lumos.py:164422`)的語法樹逐字比對做法;lesson-hints 自成一套容器,照 `_ns_wording_collect`(`scripts/lumos:64645`)。

## 4. 落點:部分不合理

`lands_in` 三篇(筆記內容閘、記憶清掃、存量漂移守衛)對各自的新碼合理,漂移守衛家那篇也會被改到。缺的是借用方向。
- `_kt_sit_levels`、`_KT_SIT_*`、`_CS_HDR_*` 是選擇點的東西,家在 Kotlin 規則包與 C# 規則包一帶(`_CHOICE_LANGS` 的描述見 `Systems/csharp規則包.md`、`Systems/規格閘.md`)。
- 計劃只在自己的〈做法〉裡寫了「借」,沒有在那些函式的家留一句。日後改 `_kt_sit_levels` 的簽名、標頭表或 `_choice_strip` 的人,看不到漂移守衛也依賴它們。
- 專案有這種慣例:`Systems/kotlin規則包.md:54` 的 WHY 就寫了「scripts/lumos 用 importlib 借用」。
- 若第 1 問改成走共用層(`_strip_c_comments`)再另外只借層級,仍建議在管 `_kt_sit_levels` 的那篇留一行「漂移守衛的 when-changed 借它,改簽名要連動」。

severity: minor
blocking: 否——落點缺借用方的反向提醒,補一行即可。
引句:「兩支都不動,本案只借層級計算、宣告樣式與剝註解。」
file: `docs/lumos-toolchain-knowledge/Systems/kotlin規則包.md:54`——既有的「借用」記法先例。

不對齊共 5 條,其中 major 1 條(另有 ⚠ 1 項交編排者)
