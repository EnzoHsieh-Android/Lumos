severity: minor

## H1 剝除不分可見與否,辨認只讀可見,兩邊口徑不一
severity: minor
blocking: 否 只影響條款裡刻意引用 `[scope:…]` 字樣的少數條款,條款綁定與指紋仍自洽。
引句:「辨認與剝除共用同一支寬鬆形狀」

1. 〈用詞〉說辨認只讀看得見的文字(反引號不算),但範圍 1 讓 `_clause_body_of` 對原行整行剝 `_SCOPE_TAG_RE`。我用現行程式驗過,`_clause_body_of(keep_code=False)` 剝完後 `_strip_inline_markup` 的結果沒問題。
2. `keep_code=True` 是 `_clause_sha`、人裁引句出處(`scripts/lumos:77115`)與寫帳(`scripts/lumos:78464`)共用的路徑。原本反引號裡的字要逐字保留,現在 `` `[scope:2]` `` 會被剝成 ``` `` ```。
3. 本計劃的 S1、S3、S8、S14 正好都有反引號包的 `[scope:…]`。照字面實作後,對這幾條做人裁引句時,引句裡的原文錨不到剝掉後的 `body`。
4. 建議:剝除也只剝可見位置,或在〈用詞〉明講 `keep_code=True` 路徑連反引號裡的也剝,並在預期值表補一列。

## H2 撤除條件要讀的帳,本計劃自己不寫
severity: minor
blocking: 否 不影響行為,但撤除條件事後判不出來。
引句:「不寫治理帳(`_spec_gate_push_sources` 擋下時寫帳的那段不照抄)」

1. RETIRE-IF 寫「讀治理帳:新計劃的範圍覆蓋檢查一次都沒擋過……選擇點提示在人裁處置紀錄裡一次都沒被引用」。
2. 但範圍 2、3、5 與〈回退〉都明講規格閘的範圍覆蓋擋下、推送前擋下、選擇點提示全都不寫帳。「一次都沒擋過」因此在帳上永遠成立,「人裁紀錄沒引用提示」也沒有欄位可查。
3. 結果是撤除條件永遠判成立,或永遠判不出來。要嘛擋下時寫一筆(`sources-missing` 那樣的事件),要嘛把撤除條件改成別的可量測量。

## H3 推送前標題在混合擋下時會講錯
severity: minor
blocking: 否 只影響訊息措辭,擋不擋是對的。
引句:「只對這次推送改到的計劃檔本身重算範圍覆蓋;新計劃不合就擋」

1. 新計劃通常同時缺〈依據來源〉和範圍覆蓋,兩個標記會一起進 `bad`。
2. 現行 `_spec_gate_push_bad_head`(`scripts/lumos:17409`)的 `src` 分支,在 `src != len(bad)` 時印「{len(bad)} 項沒過(新計劃的〈依據來源〉{src} 份;另有風險低計劃的留痕與測試……)」。範圍覆蓋那幾條會被算成「風險低計劃的留痕」。
3. 範圍 3 只寫了只有範圍覆蓋時的標題,沒寫它跟 `_SOURCES_PUSH_TAG`、`_EXPECTED_PUSH_TAG`、`_CHOICE_PUSH_TAG` 混在一起時的標題。S6 的測試與預期值表也沒有混合列。

## H4 計劃說「同其他推送前檢查的 fail-open」,最近的兩個鄰居其實是擋
severity: minor
blocking: 否 不影響多數情境。
引句:「讀不到計劃文字時放行並印一行」

1. 範圍 3 說比照 `_spec_gate_push_sources`,但那支讀不到計劃文字時是 `bad.append(...判不了〈依據來源〉)`,也就是擋(`scripts/lumos:17361`)。`_expected_push_one` 同樣回擋下原因(`scripts/lumos:17420` 前後)。
2. 範圍 3 寫成放行,又說這是同類慣例,事實不符。照字面做出來的行為跟它自己模仿的函式相反。
3. 要放行就改措辭,講成刻意偏離並寫理由;要擋就照鄰居改。

## H5 範圍 5 路二的「候選計劃」沒定義
severity: minor
blocking: 否 提示是附屬的,不改擋不擋。
引句:「比對候選計劃各範圍項整項文字(含子項)裡的」

1. 全文沒有定義「候選計劃」。可能是 `guard["live"]`(碰到的進行中計劃),也可能是被讀版本樹上全部計劃。
2. 後者在本 repo 的 390 份計劃上,加上 56 篇家節點共用 `scripts/lumos`,會對幾乎每個存活行都印滿 3 項,等於噪音。
3. S9 的測試與預期值表沒有釘住「只比對哪些計劃」。
4. 「整項文字」比對 `[[Systems/…]]` 時,沒說只看可見文字,還是連反引號裡的也算。本計劃範圍 6 那一行就有反引號包的 `[[Systems/<家>]]`。

## H6 路一只查條款編號「仍存在」,條款改號後會指錯範圍項
severity: minor
blocking: 否 只是提示,指錯項。
引句:「路一(優先):覆蓋分類有效而且是經過條款時」

1. 覆蓋是否有效只看 `cov_sha`(守的測試雜湊加 blob,`scripts/lumos:80991`),不含條款編號或原文。
2. 帳上的 `reach_clauses` 是 `計劃#S3`。之後計劃把條款重新編號,測試仍綁著且雜湊不變,`reach` 仍有效,但新的 S3 是別條帶 `[scope:7]`,提示就指到第 7 項。
3. 預期值表 S8 第二列只擋「被讀版本沒有 S3」,擋不到「S3 還在但已是別條」。要擋就把條款原文雜湊一起記進 reach,或在〈天花板〉承認。

## H7 範圍 5 的 choice-kill 存活清單那一路沒有條款也沒有預期值列
severity: minor
blocking: 否 〈天花板〉第 1 點承認過這類缺口,但這條是整條獨立輸出路徑。
引句:「choice-kill 結尾的存活清單(`_choice_kill_survivor_list`,每個存活一行、多收 `env` 參數)在那一行底下縮排另印同一行」

1. S8、S9 的測試都是 choice-points。
2. 範圍 5 的 choice-kill 清單、`_choice_kill_survivor_list` 多收 `env` 的簽名改動、縮排層級,以及範圍 3 的「讀不到計劃文字」處理,都沒有任何 `[test:]` 或預期值列。
3. 照字面漏做 choice-kill 那一路,14 條條款全綠、範圍覆蓋也 ✓,正是本計劃想擋的「範圍有寫、條款沒驗」。
4. 縮排只寫「縮排另印同一行」。choice-points 那行是 4 格,choice-kill 清單每行本來也是 4 格,沒說要縮幾格。依 `t_choice_kill_survivor_list_swapped` 的前綴 `"    "` 篩法,若縮成同樣 4 格,可能被誤認成存活行。

## H8 S14 說的「合約指紋」沒有被它綁的測試驗到
severity: minor
blocking: 否 防回歸本身有效,只是條款字面宣稱得多。
引句:「合約比對與合約指紋 應 跟改之前相同」

1. 綁的 `t_drift_code_review_r2_regressions`,在 `scripts/test_lumos.py:88137` 只驗 `_guard_formal_line(...) is None`。它沒驗任何合約指紋。
2. 那支測試在實作前就是綠的,變異(把 `scope` 加進 `INV_TAG_RE`)才會翻紅。這對本條是對的,但條款文字要改成只講 `_guard_formal_line`,或另補指紋斷言。

## H9 `[scope: 2]`(冒號後空白)到底合不合格沒講
severity: minor
blocking: 否 措辭精度。
引句:「裡面的值合格的條件是 1 到 6 位的正整數、以半形或全形逗號分隔、逗號前後可有空白」

1. 「逗號前後可有空白」沒涵蓋冒號後與首尾的空白。字面讀 `[scope: 2]` 是寫錯。
2. 既有 `[test: x]`、`[manual: x]` 都容許冒號後空白,作者很容易照習慣寫,會被規格閘列為「寫錯」。
3. 預期值表 S10 沒有 `[scope: 2]` 這一列,也沒有全形逗號 `[scope:1，3]` 那一列。

## H10 範圍 6 要作者在範圍項補 `[[Systems/<家>]]`,但這會動門判定與留痕指紋
severity: minor
blocking: 否 行為本身符合門的既有設計,只是跟範圍 1 的「補標不動指紋」承諾矛盾。
引句:「範圍項可帶 `[[Systems/<家>]]` 讓選擇點能指回」

1. `_door_linked_signals`(`scripts/lumos:14154`)與 `_clause_block_sha` 的 `link|…` 都吃正文所有 `[[連結]]`。
2. 對已有風險低留痕的計劃,在範圍項補一個連到有 ★IRREVERSIBLE★、★CHECKPOINT★ 或 `risk/` 標籤的 Systems 節點,門會判成風險高,留痕指紋也會變。
3. 〈做法〉與〈用詞〉只保證補 `[scope:]`、`[noclause:]` 不影響,沒提補連結的後果。要在 commands 補寫法時一併講。

## 自驗:本計劃自己的 `[scope:]`
- 我用現行程式跑 `_plan_sources_uncomment`、`_h2_section_lines`(heads 為 `[60]`)和 `clause_bindings` 驗過。
- 取到 `## 範圍`:頂層編號行 1 到 6 共 6 行,頂層非空行也是 6 行,沒有註解、沒有重複編號。
- 範圍項 6 的 `[noclause:只改系統筆記與技能說明的措辭]` 在看得見的文字裡,理由 14 字。
- 範圍項 1 到 5 都被覆蓋:S1、S13、S14 指到 1;S2 到 S5、S10 到 S12 指到 2;S6 指到 3;S7 指到 4;S8、S9 指到 5。
- S1、S3、S8、S14 反引號裡的 `[scope:…]` 照規則不讀;只剩真標記,沒有寫錯的。
- 本計劃建立於 2026-12-01,早於預設生效日 2026-12-15,所以是舊計劃,即使有缺也只會 ⚠,不會 ✗。

## 其餘已讀,無 finding
- 指紋剝除:`_clause_block_sha` 比照 `_KEEPS_RE`,只剝可見字、壓空白,條款區塊指紋與 `INV_TAG_RE` 的分工。
- `_plan_sources_is_new` 加選填 `since` 與生效日函式。
- 範圍覆蓋放在 `_spec_gate_clause_part` 之前(`scripts/lumos:16255`)。
- 範圍節取第一個有頂層編號項的節。我拿 repo 的 390 份計劃量過,沒有「第一個有編號項的節不過半、後一個節才過」的案例,所以沒有讓另一節補位的需要。
- `_choice_plan_view` 與 `_choice_plan_sections` 的剝除位置、`clause_bindings` 四種結果的 `scope` 欄、spec-trace JSON 的 `b.get("scope", [])`。
- 〈天花板〉與〈不做〉的數字:存量 390 份計劃裡頂層編號的範圍節 96 份、Systems 111 篇裡 56 篇家是 `scripts/lumos`,都對得上。

我建的暫存目錄 `/tmp/lumos-seat-work/scope-dr2/通才-sonnet` 已用字面絕對路徑刪除。
