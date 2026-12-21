severity: major

## 1. 分層與依賴方向:對齊
- 新碼全放 `scripts/lumos` 主檔,記憶清掃那段放 `scripts/hooks/claude/memory-sweep.py`,沒有跨層直呼。呼叫鏈也照鄰居的形狀:
  - lesson-hints 掛在 `_note_shape_eval` 逐篇呼叫鏈,緊接 `_ns_tag_hints_collect`,同 `_ns_wording_collect` 的位置(file: `scripts/lumos:64298`、`scripts/lumos:64645`、`scripts/lumos:65169`)。
  - `lesson_scope` 仿 `cross_check`,自己建 `_Clock`、寫進 `tally.lines`(file: `scripts/hooks/claude/memory-sweep.py:800`)。
  - `when-changed` 走既有的條件解析、判定樹與推送判定(file: `scripts/lumos:75111`、`scripts/lumos:75414`、`scripts/lumos:75719`)。
- 清掃程式抄一份字表、不 import 主程式,由守衛測試比對。這是清掃程式本來就獨立於主程式的做法,不算跨層。
- 落點見第 4 問。

## 2. 命名與錯誤處理:基本對齊,有一條 minor
- 命名對齊:
  - 子開關 `note_shape.lesson_hints` 對 `tag_hints`、`wording`。
  - 帳上 check 名 `lesson-hints` 對 `tag-hints`。
  - 函式名 `_ns_lesson_hints_*` 對 `_ns_wording_*`。
  - 容器各自隔離、出錯清自己、印「這次沒跑完」,都跟 `_ns_wording_collect` 一樣(file: `scripts/lumos:64645`、`scripts/lumos:64657`)。
  - 清掃程式出錯時記 `tally.broken` 並加一行,時間到寫 `tally.flood`,跟 `cross_check` 一樣(file: `scripts/hooks/claude/memory-sweep.py:810`、`scripts/hooks/claude/memory-sweep.py:824`)。
- 不對齊:計劃要新加 `_DriftProbeTree.changed_fp(v)`、`_drift_changed_fp(v)`,以及「判不了」的原因字串。既有判定樹回 `None` 加原因的慣例是 `gone_why` 與 `unread_for`(file: `scripts/lumos:75414` 起)。新做法是另一支方法回 `(值, 原因)`,結構上對得上。這只是命名與回傳形狀的小分歧,列 minor。

severity: minor
blocking: 否
判準:命名與回傳形狀跟鄰居略不一致,結構沒有另立一套。
引句:「另寫 `_DriftProbeTree.changed_fp(v)` 回(現在的指紋或 None, 原因),給發現說明與 drift fix 用。」

## 3. 第二種做法:有 major 一條、minor 一條,另有兩項對齊與一項 ⚠

**(a) 大括號語言的宣告判法:不對齊。**

- 專案裡已經有一套認 Kotlin、C# 宣告的基礎,計劃沒提到:
  - `_CHOICE_LANGS` 語言表,每個語言帶 `decl_re`、`hdr_kw_re`、`hdr_class_kws`(file: `scripts/lumos:99160` 起,kotlin 約 `scripts/lumos:99199`、csharp 約 `scripts/lumos:99227`)。
  - Kotlin 宣告樣式 `_KT_SIT_DECL_RE` 與 `_kt_sit_decl_end`:從宣告起點用大括號配對找結尾,碰到下一個同層宣告就停(file: `scripts/lumos:50338`、`scripts/lumos:50409`)。
  - C# 宣告樣式 `_CS_DECL_RE`(file: `scripts/lumos:99153`)。
  - `_choice_enclosing_decls`:C# 一次掃完整檔找每行最內層的型別宣告。它已處理 `record Money(int Cents);` 這種沒本體、以 `;` 結束的宣告,跟計劃的 `record P(int X);` 是同一個邊界(file: `scripts/lumos:98672`)。
- 計劃〈做法〉4 另寫了一套「敘述邊界加三條前綴規則加本體終點上界」的宣告判法,套用到 Kotlin、Java、C# 三種。它做的是同一件事:找宣告在哪、本體收到哪。
- 計劃的 PRIOR-ART 與〈依據來源〉只引 Git 的 `userdiff.c`,沒有說明為什麼不沿用這套語言表,也沒有說它跟這套是什麼關係。
- 跟 `_tg_functions`、`_so_cs_functions`、`_rg_methods` 的比對:這三支都以標註為錨,認的是測試方法或 DAO 方法(`_rg_methods` 要求宣告上方有註記行,`_tg_functions` 用 `_RG_DECL_RE` 與 `_TG_TEST_ANNS`,`_so_cs_functions` 用 `TEST_METHOD_RE`)。它們不能直接拿來認任意名稱的宣告,這點計劃沒錯。但它們與 `_choice_enclosing_decls`、`_kt_sit_decl_end` 並存,正好說明專案已經有兩三種各自為政的切法,本案再加第四種。
- 計劃有重用的部分是對的:`_strip_c_comments`、`_rg_bracket_map`、`()` `{}` 個數相等的判不了(file: `scripts/lumos:7895`、`scripts/lumos:65888`、`scripts/lumos:69077`)。
- 不對齊的是「宣告怎麼判、本體怎麼收」本身。計劃要嘛擴充 `_CHOICE_LANGS` 的 `decl_re` 與 `_choice_enclosing_decls`(Java 沒有現成條目,要補),要嘛在計劃裡寫明為什麼它們不適用。可能的理由是它們以行為單位、有 `_KT_SIT_MAT_MAX` 120 行上限、只認型別或不給本體終點。不寫就是引入第二套。

severity: major
blocking: 是
判準:Kotlin 與 C# 的宣告判法、本體終點判法在專案裡已有現成做法,本案另寫一套且沒說明為什麼不用,是第二種做法。
引句:「**宣告只認在敘述開頭**:名稱那個位置往前到上一個敘述邊界之間,剝過的文字要同時符合三條」
引句:「先找「下一個宣告的開頭」(同一套宣告判法、深度不大於這個宣告的下一個)或所在區塊的右大括號,哪個先到哪個是上界。」
file: `scripts/lumos:50338`、`scripts/lumos:50409`、`scripts/lumos:98672`、`scripts/lumos:99153`、`scripts/lumos:99199`

**(b) Python 語法樹與快取:大致對齊,有一條 minor。**
- 用標準庫 `ast`、`_drift_decode` 之外另做嚴格 UTF-8,這些都沿用既有的口徑,方向一致。
- 既有 `_DriftProbeTree` 的快取是 `self._py[p] = _drift_py_names(txt)`,存的只是三個名稱集合,語法樹解析完就丟掉(file: `scripts/lumos:75204`、約 `scripts/lumos:75570`)。
- 計劃寫「跟既有 `_DriftProbeTree` 判 `when-symbol` 時同一個做法,每支檔每一版只解析一次、記住結果」,但要的是帶行號範圍的節點。這個結果既有的 `_py` 快取裝不下,等於另開一份快取。同一支檔若同時有 `when-symbol` 與 `when-changed`,就解析兩次,約多 7.5 秒(計劃自己量的主程式解析時間)。
- 收「任意深度的函式、類別,以及模組層指定」也是第三支 AST 走訪:`_drift_py_names` 收任意深度名稱但不帶範圍,`_lens_py_defs` 帶範圍但只收頂層(file: `scripts/lumos:75204`、`scripts/lumos:88190`)。
- 建議:計劃要寫明是共用解析結果,還是另開 `_DriftProbeTree` 欄位。裝飾器取最小 `lineno` 照 `_lens_py_defs`,這點計劃已經講了。

severity: minor
blocking: 否
判準:語法樹方向跟鄰居一致,但快取形狀不同,不算另立一套解析。
引句:「跟既有 `_DriftProbeTree` 判 `when-symbol` 時同一個做法,每支檔每一版只解析一次、記住結果。」

**(c) 指紋:對齊。** sha256 加固定前綴、版本常數、取前 8 個十六進位字,跟專案既有雜湊指紋同一風格(file: `scripts/lumos:15197`、`scripts/lumos:15587`、`scripts/lumos:15611`)。8 位十六進位在筆記裡的 id 也有先例(`d-[0-9a-f]{8}`,file: `scripts/lumos:21546`)。

**(d) 兩張條件鍵表:⚠ 交編排者。**
- 既有只有一張 `_PROBE_KEYS`,撤除條件與回頭條件共用(file: `scripts/lumos:74835`、`scripts/lumos:75111`、`scripts/lumos:75173`)。
- 計劃新增 `_REVISIT_PROBE_KEYS = _PROBE_KEYS + ("changed",)`,並讓 `_probe_parse`、`_probe_value_err` 多收一個「認哪幾個鍵」的參數。
- 專案裡沒有同類的「只收某一種條件」做法可對:既有 `_retire_lines` 已能把撤除條件交給同一支 `_probe_parse`,但目前沒有任何鍵只屬於其中一邊,所以判不出算不算第二種做法。
- 另有一個可選的小做法:既有的 `_rule_when_symbol_non_py` 是靠提醒教人換條件(file: `scripts/lumos:5433`)。專案偏好共用一張表加提醒,不是分表;計劃也已經在〈審計修正紀錄〉第 4 條寫了不分表會漏的理由(「不分表就得在撤除條件三條路各自擋」)。
- 「一行只能有一個條件」也是只對 changed 這個鍵加的新限制,既有的 `_probe_parse` 本來就收多個條件。這同樣沒有鄰居可對,一併交編排者裁。

**(e) 判定與推送的分流:對齊。** `_drift_probe_check` 本來就回 `(要處理, 只列出, 判不了)` 三組,並帶 `kind` 與 `extract` 參數。計劃把 changed 的結果一律放進第二組(file: `scripts/lumos:75719`),沒有另開出口。

## 4. 落點:基本合理,一條 ⚠
- `lands_in` 三篇:
  - `Systems/筆記內容閘`:已存在,管 `scripts/lumos`、`scripts/hooks/pre-commit`、`scripts/hooks/pre-push` 等 5 支檔,有寫負責範圍。lesson-hints 掛在這個閘上,對。
  - `Systems/記憶過期清掃`:已存在,只管 `scripts/hooks/claude/memory-sweep.py` 一支檔,有寫負責範圍。記憶清掃新段落放這裡,對,不用另開。
  - `Systems/存量漂移守衛`:已存在,管 18 支檔,有寫負責範圍。`when-changed` 與補指紋放這裡,對。
- ⚠ 一個容易被忽略的落點:〈做法〉4 的符號本體切法(大括號語言宣告判法、Python 本體)是「可重用的程式碼分析能力」,不只是漂移守衛的內部細節。如果依第 3 問(a)改成擴充 `_CHOICE_LANGS` 的 `decl_re`,落點就要多寫進管選擇點語言表的那一篇,否則兩份宣告判法會散在兩篇的現況裡。我沒有去查那一篇是哪一篇,交編排者確認。

不對齊共 3 條,其中 major 1 條

(另有兩項 ⚠ 交編排者:第 3 問(d)條件鍵表分表與一行一條件的限制、第 4 問符號切法的落點。這兩項沒有計入上面的 3 條。)
