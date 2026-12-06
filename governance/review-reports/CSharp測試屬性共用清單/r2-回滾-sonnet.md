severity: major

我只讀了 spec 和修正差異,沒跑任何程式,正則也沒另外驗。對照的程式是主線(`/Users/enzo/harness/lumos-csharp-l3`)和選擇點那批 cdd0f361d。

1. 〈回退〉第 2 步無條件刪 S5 那支測試,但第 1 步和 RETIRE-IF 都說常數可能還在用
severity: major
blocking: 是 — 照第 2 步做,比對那份還在讀的 `_CS_TEST_ATTR_NAMES` 會失去唯一的單一來源守衛,實作者會做出沒人守的共用常數。
引句:「`_CS_TEST_ATTR_NAMES` 與 S5 那支測試在比對那半還從它組正則時留著」
- RETIRE-IF 和第 1 步都寫:比對那半還用常數時,常數與 S5 測試留著。
- 第 2 步卻把 `t_bound_tests_cs_attr_names_single_source` 與其餘四支一併列為「刪掉」,沒有「比對那半還在用就留」的但書。
- 這支測試在比對那份落地時還會被補上比對那邊的斷言,所以刪掉它的風險比其他四支高。
- 兄弟計劃(`CSharp測試比對_計劃.md`、`CSharp綁定測試讀結果檔_計劃.md`)沒有任何一條綁這支測試名,所以〈反方向〉那段「引用 `_CS_TEST_ATTR_NAMES` 與 S1 的地方」也攔不住它。

2. 情境②(選擇點那批也被撤回)沒寫反向順序,與「保留」的理由互相打架
severity: minor
blocking: 否 — 〈落地順序〉只寫了正向順序,實作者做反向時得自己推;推錯也有第 1 步的但書擋著常數,不會直接做出壞系統。
引句:「②選擇點那批也被撤回 → 改回主線舊版(方法名只認 ASCII 開頭),並照〈落地順序〉兄弟兩份一起處理。」
- 〈落地順序〉只給正向的「選擇點 → 這份 → 兩份兄弟」。「兄弟兩份一起處理」沒說退的順序。
- 綁定測試讀結果檔那份用的是選擇點那批的 `_choice_cs_bound_hit`(它 S1 條款寫的)。選擇點先退,兄弟會留著指向不存在函式的程式。
- 情境②把 `TEST_METHOD_RE` 退成只認 ASCII,所有非 ASCII 方法名與 NUnit、MSTest 綁定一律懸空。這正是〈回退〉「保留」一條說要避免的壞狀態,但情境②沒承認這是刻意接受的。

3. 「說明字樣」節說 `attr_hint` 會印在懸空訊息裡,程式只在「偽證據」那支印
severity: minor
blocking: 否 — S2 預期的懸空與這句說法不衝突,但實作者會用錯的訊息去驗,退回後的指引也會指到不存在的地方。
引句:「(懸空訊息會印它,順便點出自訂屬性的出口)」
- file: `scripts/lumos:2499` 的 `_attr = ...["attr_hint"]` 是全檔唯一讀取處,它只用在 `fake.append(... 在程式碼出現,但不是 {_attr} 測試方法)`。
- 真正的懸空(`在程式碼中找不到`)那行沒有 `_attr`。
- NUnit、MSTest 測試名在原始碼裡找得到,所以現況走的是「偽證據」那支。
- 回退第 1 步把 `attr_hint` 改回只列 xunit 三個,等於把使用者被擋時唯一看得到的自設 `test.method_regex` 出口拿掉,只剩第 4 步的發布說明。說明字樣一節與〈實務隱患〉都該改成「偽證據訊息」。

4. 現有測試 `t_comment_strip_keeps_strings_all_c_style` 的第③項限定剝法值,新值 `csharp+strings` 會讓它變紅,同步清單與回退都沒提
severity: minor
blocking: 否 — 跑相關測試就會看到紅,實作者能自己修,但這份號稱列了讀 `comment_strip` 的所有地方。
引句:「`TEST_PROFILES["csharp-xunit"]` 的 `comment_strip` 設新值 `csharp+strings`」
- file: `scripts/test_lumos.py:113166` 斷言所有 profile 的剝法集合包含於 `{"c-style","c-style+strings","none"}`。
- 選擇點那批的 `scripts/test_lumos.py:166` 附近有同一斷言,主線也有。
- 範圍 2 要改這支測試,而且改它要先 `lumos anchor approve`。
- 只退剝法時它會自己變回綠,所以〈回退〉不用改;缺的是範圍 2 的同步清單。

5. 〈回退〉第 3 步用刪掉 `WHY:` 行收尾,不留作廢紀錄;「已排除:不可逆」的理由也漏了發版線
severity: minor
blocking: 否 — 退得掉,但之後的 session 查不到「這個決定做過又收回」,實作者也可能低估退回的代價。
引句:「`Systems/test-profile-multiplatform` 講 `csharp-xunit` 的那一行改回,刪掉這份新增的那行 `WHY:`。」
- 專案規矩是作廢用 `[status:superseded]` 加 `[被取代:]`。
- 第十一、十八兩項代裁只存在總綱,圖譜節點裡刪掉 `WHY:` 就沒有任何痕跡,而 r1 設計審組六又明令不寫 `decision-add`。
- 〈實務隱患〉的「已排除:不可逆……還原提交就回原樣」只對 main 成立。`RELEASING.md` 寫明 release 線只前滾、不改寫,已升級的消費專案要等下一版才拿到回退,期間不會變懸空。回退那一版一發,所有綁 NUnit、MSTest 的專案立刻被擋。
- file: `RELEASING.md:3-8`。

RETIRE-IF 判得出來:它只讀 `TEST_PROFILES["csharp-xunit"]["method_re"]` 指向誰,機械可判。但它只管機制何時過時,沒有任何度量去判「擴充該不該退」。這份沒給出具體失敗場景,所以我沒另標一條。

逐節結果:
- 摘要、白話、為什麼、PRIOR-ART、現況、範圍 1、範圍 3:已讀,無 finding。
- 落地順序:REVISIT 的 `when-file` 目標只在選擇點那批有,主線尚無,符合「那批合進主線才開工」。其餘見 finding 2。
- 不做、用詞與出處、依據來源、驗收條款、預期值表:已讀,無 finding。
- 實務隱患:見 finding 3 與 5。

風險類:
- 金流:無,只改測試名認法。
- 對外送出:無,不呼叫外部。
- 不可逆:有,見 finding 5。
- 守衛面(綁定測試閘):退回後綁了 NUnit、MSTest 的專案被擋(`blocked=True rc1`),已被第 4 步和 finding 3 涵蓋。

圖譜鏡頭:
- `Systems/bound-tests-gate` 的 INVARIANT 說任一紅、懸空、偽證據、不合法方法名、證不出跑過就擋。這份只放寬哪些屬性算測試,沒動閘的判定與擋下規則,不影響該合約。
- `Systems/test-profile-multiplatform` 是落點,不是被破壞的合約。

最嚴重 severity:major;blocking 共 1 條(finding 1)。
