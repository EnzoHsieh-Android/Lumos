severity: minor

開場總結:觸發字比對、預期值表、寫側與讀側的判斷位置都做得出來,我在程序內載入 `scripts/lumos`、補上四題後逐列實測,結果與 spec 一致。找到的是 `fmt` 往下傳那一段的幾個細節,都不會讓行為整個做錯。派工時 hook 沒有附上任何節點,所以固定席的逐條判斷無從做起。

**實測結果**
- 〈預期值表〉S1、S2 全部 12 列都成立。
  - 消費者、流程、重試、冪等鍵四類輸入的亮題結果,與表中預期一致。
  - 400 行 `var x = 1;` 時四題不亮。
  - cs 現有 6 題,其中只有 `cs-extcode` 帶 `shape_only`,所以 400 行時「其餘五題因門檻亮」成立。加四題後是 10 題,與範圍 3 寫的「cs 改 10」一致。
- 〈實務隱患〉的註解剝除描述屬實。`var a = 1;// Saga` 與 `var a = 1; //Saga` 實測仍會亮,`"Saga"` 字串與 `/* Saga */` 不亮。
- `.cs` 測試專案不被排除也屬實。`file: scripts/lumos:45999` 的 `_PITFALL_DIFF_TEST_PAT` 不會命中 `Orders.Tests/OrderTests.cs`。

**Finding 1:`_disp_type_err` 的預設參數照字面寫會在載入時 NameError**

- 段落:範圍 2 提示文字那條(「`_disp_type_err`、`_disp_satisfied_shape`、`_dispositions_tension_shape` 各加一個選填參數 `fmt`,預設 `_DISP_EVIDENCE_FMT`」)。
- 問題:`_disp_type_err` 定義在 `scripts/lumos:86061`,`_DISP_EVIDENCE_FMT` 定義在 `scripts/lumos:86069`。預設參數在 `def` 執行時求值,照字面把 `fmt=_DISP_EVIDENCE_FMT` 寫進 `_disp_type_err` 簽名,整支 `scripts/lumos` 一載入就 NameError。另外兩支函式定義在常數之後,不受影響。
- 修法:spec 要寫明把兩個常數搬到 `_disp_type_err` 之前,或改用 `fmt=None` 再在函式內補預設值。
- 實作第一次跑就會炸,不會悄悄做錯。

引句:「`_disp_type_err`、`_disp_satisfied_shape`、`_dispositions_tension_shape` 各加一個選填參數 `fmt`,預設 `_DISP_EVIDENCE_FMT`、行為照舊」

severity: minor
blocking: 否(第一次載入就紅,且改法一步到位)

**Finding 2:tension 缺證據句改用 `fmt[0]` 組句,與「行為照舊」「預設不變」互相矛盾**

- 段落:範圍 2 同一條。
- 問題:現行 tension 缺證據的句子是「chosen=suggested 要附 evidence(這次改動裡採新做法的那一行 path:line,或 test:<名>)」,見 `file: scripts/lumos:86412`。預設 `fmt[0]` 是「path:line 或 test:<名>」(`file: scripts/lumos:86069`)。
  - 若把句子直接改成「…那一行 {fmt[0]}」,預設情境的標點與措辭會變,帶旗標時更會變成「採新做法的那一行 test:<名>」,語意不通。
  - spec 沒規定怎麼組句。照字面實作會讓預設行為變動。
- 建議:寫明句型。例如保留前綴「這次改動裡採新做法的那一行」,再按 fmt 接「證據(path:line 或 test:<名>)」,並列出預設情境逐字不變的預期。
- 目前 `file: scripts/test_lumos.py` 只有一處斷言碰到「要附 evidence」(`:117001`,只驗不出現該句),所以不會被測試攔下。

引句:「`_dispositions_tension_shape` 的「chosen=suggested 要附 evidence(…)」)都改用 `fmt[0]` 組句」

severity: minor
blocking: 否(措辭層級,不影響擋或放)

**Finding 3:`_DISP_TEST_EVIDENCE_FMT` 只講了第一格**

- 段落:範圍 2。
- 問題:`fmt` 是兩格 tuple,第二格是句尾補充,現值為「;多個證據挑最直接的一個,其餘寫進 reason」(`file: scripts/lumos:86069`)。spec 只說「格式說明寫 test:<名>」,沒定第二格。實作者可能照抄舊補充、留空或另寫,型別錯的錯誤句會因此分歧。
- 同時,範圍 3 對外的規則行文字只補了「帶 test_evidence_only 的題只收 test:」,沒說這一格的內容。

引句:「新增常數 `_DISP_TEST_EVIDENCE_FMT`(格式說明寫「test:<名>」)」

severity: minor
blocking: 否

**Finding 4:寫側證據格式壞掉時同一題會出兩句錯**

- 段落:範圍 2 的「共用函式只判字串」那條。
- 問題:spec 只保證 evidence 為非字串、null 或空字串時不出兩句。evidence 若是 `foo` 這種既不是 `test:` 開頭、也切不開 `path:line` 的字串,`_disp_satisfied_shape` 先回「evidence 'foo' 切不開」(`file: scripts/lumos:86094`),共用函式又回「這題要指到一支測試」,同一題出兩句。
- 這不影響擋或放,只是與同一段「同一題不出兩句錯誤」的意圖不一致。可以規定只在形狀函式回空時才呼叫共用函式。

引句:「evidence 不是字串、是 null 或空字串時回空,讓位給既有的型別錯與「要附 evidence」兩句,同一題不出兩句錯誤」

severity: minor
blocking: 否

**各節已讀,無 finding**
- 摘要、為什麼、用詞、四題原文、不做、照實講的限制:已讀,無 finding。
- 範圍 1:觸發字與共用常數做得出來,`_STACK_TRIGGERS` 重建後與預期一致。`_STACK_TRIGGERS` 在 `file: scripts/lumos:44871` 以載入時編譯建表,流程常數須定義在題目表之前,「比照 `_EXTCODE_WHEN`」已涵蓋。
- 範圍 2 的寫側與讀側位置:行得通。
  - 寫側「形狀函式之後、迴圈內分流」可行,`kt-situation` 有先例(`file: scripts/lumos:86107`)。
  - 讀側「在共用 `_ev` 之前」位置正確。tension 的 `existing` 驗過才到 `_ev`(`file: scripts/lumos:95887-95902`)。
  - `check_evidence=False` 與「existing 不經 `_ev`」兩句描述屬實。
- 範圍 3:引用的節點與檔案都存在。型錄 D-2、D-3、D-10、D-11、D-14 的語意與 spec 敘述相符。`t_cs_skill_points_to_catalog` 與 `t_cs_situations_content_only` 釘的是 SKILL.md 開頭的「審查」「不接閘」、觸發字「(無)」與 16 列,spec 的補句方式不會踩到。
- 驗收條款、預期值表、回退、要人裁、審計修正紀錄、依據來源:已讀,無 finding。

**實務隱患鏡頭**
- 資安、資料遷移、不可逆操作:無。只改題目表與形狀驗證,不寫檔、不連網;新觸發字是字面量或單一 `\s*`,實測沒有巢狀量詞。
- 效能與記憶體:無。四題加上約 40 條 regex,每條改動行最多多做一輪線性比對。
- 向後相容(新舊版本錯開):已在 spec 以 RULE 處理,我沒有新發現。

blocking 共 0 條。
最高等級:minor
