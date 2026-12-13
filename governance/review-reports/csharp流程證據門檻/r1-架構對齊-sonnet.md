severity: minor

整體結構對得上既有做法:四題與新旗標都放在 `_STACK_QUESTION_SPECS["cs"]`,沿用 `shape_only`、`when_raw`,讀側仍走 `_one`。沒有看到跨層直呼或另起一套證據驗證。不對齊處是兩條命名與呼叫點的小偏差,外加一個要註明的重疊。

**1. 分層與依賴方向**

- 四題放進 `"cs"` 組,用 `shape_only: True` 加 `when_raw` 放字串內的 `Idempotency-Key`。這跟 `kt-springdata`、`kt-springhttp` 的寫法一致:`scripts/lumos:44543`、`scripts/lumos:44549`。外部回應碼題也是這樣用:`scripts/lumos:44743-44744`。
- 旗標由題目表定義,誰需要就用 `_stack_spec_by_id(qid)` 取規格再讀。例子是讀 `needs_backing` 的 `scripts/lumos:95836` 和 `scripts/lumos:80446`。
- 計劃在「範圍 2」只寫「題目規格或這個旗標」,沒指定取法。照既有慣例要用 `_stack_spec_by_id`,別在 `_one` 裡另寫迴圈查表。
- 要多收參數的 `_disp_satisfied_shape`(`scripts/lumos:86081`)與 `_dispositions_tension_shape`(`scripts/lumos:86374`),目前都不認題號。
- 既有「某題的形狀特別」是在 `_dispositions_validate` 迴圈裡依題號分流:`kt-situation` 在 `scripts/lumos:86108-86110` 走自己的形狀函式。
- 計劃選的是改兩支形狀函式的簽名。結構沒錯,但跟既有的「在迴圈裡分流」不同。這點見下面第 2 條發現,標 ⚠。

**2. 命名與錯誤處理**

- 題號:`cs-async`、`cs-data`、`cs-cache`、`cs-linq`、`cs-connection` 都是 `cs-` 加一個詞(`scripts/lumos:44552-44560`)。`kt-springdata` 是最長的一類。新題 `cs-flow-compensate-rerun`、`cs-flow-timeout-unknown` 有三段、約 21 字,比鄰居長。前綴與語意方向是對的,只有長度偏離,不影響行為。
- 旗標:既有旗標有 `shape_only`、`needs_backing`、`android_only`、`min_lines`。`test_evidence` 沒有照它們的動詞或形容詞慣例,看名字讀不出是「只收測試」。`棧別提問表態閘.md:176` 白紙黑字寫「命名照 `needs_backing` 的慣例」。
- 錯誤句:既有的是「satisfied 要附 evidence(path:line 或 test:<名>)」(`scripts/lumos:86088`)。寫側由 `_dispositions_validate` 加上 `qid:` 前綴,讀側由 `_ev_msg` 加。計劃的「這題要指到一支測試(test:<名>)…」風格相近,可以留。
- 發現 A,呼叫點偏離:計劃選了改兩支形狀函式的簽名,而不是在 `_dispositions_validate` 迴圈裡用已有的 `spec` 直接判。tension 的讀側還得在 `_one` 另補一條判斷,因為形狀函式在那裡是 `check_evidence=False`。
引句:「兩支目前都不知道是哪一題,要多收一個參數:題目規格或這個旗標,呼叫點在 `_dispositions_validate` 的迴圈裡、手上有題號」
severity: minor
blocking: 否

**3. 第二種做法**

- 沒有另寫證據驗證:`test:` 的判斷仍走 `_ev` 與 `_dispositions_split_test`,寫讀兩側共用一支小函式。
- 發現 B,限制證據種類的機制重疊:既有的 `needs_backing` 已經有「證據不是 `test:` 就不算數」的邏輯,見 `scripts/lumos:97049`。它回 `{"status":"none","reason":"讀程式碼不算行為證據"}`,表態寫入時只提醒、不擋。
- 計劃新增 `test_evidence` 做同樣意圖的硬擋,等於並存兩個限制證據種類的旗標。
- 計劃在〈不做〉有寫 `needs_backing` 這一版不加,所以不是不知道。但沒交代為什麼不把「證據只收測試」併進 `needs_backing` 的語意,或至少寫清兩旗標的分工。
- 這也是為什麼 `棧別提問表態閘.md:49` 寫「刻意偏離寫入只驗形狀」。建議在計劃補一句:`test_evidence` 管硬擋證據種類,`needs_backing` 管變異背書,兩者互相獨立。
- 判不準是否算「第二種做法」,標 ⚠,先列 minor。
引句:「要機械驗得另做「破壞測試背書」(題目旗標 `needs_backing`:寫表態時在本機用變異測試確認那支測試真的會被改壞的程式打紅,沒有背書只提醒),這一版不加。」
severity: minor
blocking: 否

**4. 落點**

- `Systems/效能檢核目錄`:全表題數那串與〈題目 id 對照〉(`效能檢核目錄.md:216`、`效能檢核目錄.md:222`)本來就是「題目內容源」的負責範圍,加四列和把 cs 從 6 改 10 放對了。
- 同一檔的 `效能檢核目錄.md:317` 已有一節專記 `kt-springdata`、`kt-springhttp` 兩題的 `shape_only`,這份可以仿它寫。目前掛 0 份計劃、326 行,容量沒問題。
- `Systems/棧別提問表態閘`:負責範圍是表態與推送前核對(`棧別提問表態閘.md:7` 的 `responsibility`)。補 `test_evidence` 的旗標說明放對,仿 `棧別提問表態閘.md:176` 與 `棧別提問表態閘.md:196` 的旗標寫法。它 215 行、13 行 KEY,再補一行可接受。
- `Systems/csharp規則包`:`responsibility` 管型錄 `checks-catalog.md` 的內容與列號,「情境決策表」開頭說明改寫算它的範圍。但它的 `about_code` 全是 ast-grep 規則與技能檔,沒有提問表態,四題本身別往這裡寫。
- 前一份 `kt-springdata`、`kt-springhttp` 的計劃 `lands_in` 是 `效能檢核目錄` 等四篇,沒掛 `csharp規則包`,這份多掛一篇但範圍窄,可以接受。
- 三篇都沒有掛其他計劃,不需要另開新節點。這一問沒有發現不對齊。

不對齊共 2 條,其中 major 0 條
最高等級:minor
