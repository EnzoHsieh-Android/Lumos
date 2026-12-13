severity: minor

整份設計大致照鄰居的做法走。沒有第二種做法,也沒有跨層直呼。有兩處落差,都不擋。我沒有跑測試,下面的判斷都是讀程式比對出來的。

**對齊的部分**
- 新旗標 `test_evidence_only` 的命名,跟 `shape_only`、`android_only` 一致。
- 四題的 id 是 `cs-` 加一個詞,跟 `cs-async`、`cs-data` 同形。
- 規格一律用 `_stack_spec_by_id` 取,沒有另寫迴圈。這跟 `scripts/lumos:45904` 的 `_stack_spec_by_id` 和 `_backing_warn` 相同。
- 寫側在 `_dispositions_validate` 的迴圈裡依題號分流,比照 `kt-situation` 的做法(`scripts/lumos:86096` 一帶)。兩支形狀函式的簽名不動。
- 讀側把判斷放在 `_one` 裡、`_ev` 之前,理由成立:`scripts/lumos:95889` 的 tension 形狀函式帶 `check_evidence=False`,判斷放進去會失效。
- 題數也對得上:cs 目前 6 題加 4 題是 10,kt 現有 11。`needs_backing` 是管證據強度,`test_evidence_only` 是管證據種類,分工清楚。
- 落點 `lands_in` 三篇都放對。

**不對齊處**

1. 分題提示文字的做法跟簽名不改的承諾互相矛盾,而且很可能走回已被否決的事後改句子。
   - spec 段落:範圍 2 的「提示文字分題」。
   - 既有做法:缺 evidence 的那句「path:line 或 test:<名>」寫死在 `_disp_satisfied_shape` 裡,見 `scripts/lumos:86088`。這支函式拿不到題號,範圍 2 又明講不改它的簽名。
   - `_DISP_EVIDENCE_FMT` 是模組常數,`_disp_value_type_err` 用 `fmt=` 參數接它,見 `scripts/lumos:86069`。`scripts/lumos:86073` 的註解寫明:代碼審 r1 架構 2 否決過「事後 .replace 改句子」,改成讓各欄位自己傳 `fmt`。
   - 照 spec 現在的寫法,要嘛偷偷改簽名,要嘛事後取代字串。建議在 spec 裡講明走 `fmt=` 往下傳的路。
   - 佐證:`scripts/lumos:86069`、`scripts/lumos:86073`、`scripts/lumos:86088`
   引句:「與 `_DISP_EVIDENCE_FMT` 對帶旗標的題改印」
severity: minor
   blocking: 否

2. 改寫 csharp規則包的既有決策,沒有走翻案紀錄。
   - spec 段落:範圍 3 的 C# 型錄、`skills/csharp-idioms/SKILL.md` 與 csharp規則包那一條。
   - 既有做法:Systems/csharp規則包有一條 WHY,寫「情境決策表只給審查參考、不接閘」,並附 `[不選:…]`。專案規則是,有出處的決策被推翻要走 `lumos decision-add` 或標 `[status:superseded]` 加 `[被取代:]`。
   - spec 寫的是「照同一句改」,等於悄悄覆寫那條決策。
   - 建議補一句:該 WHY 要標被取代,並指向這份計劃。
   - 佐證:`docs/lumos-toolchain-knowledge/Systems/csharp規則包.md:62`
   引句:「D-3、D-11、D-14 的情境由這四題在推送前問」
severity: minor
   blocking: 否

**固定席節點**:派工尾端沒有看到附上的節點。我自己讀了棧別提問表態閘、效能檢核目錄、csharp規則包三篇,結論如下。
- 棧別提問表態閘:不影響。新旗標跟 `needs_backing`、`shape_only` 正交,寫側與讀側共用同一支判斷,不破壞該節點的合約。
- 效能檢核目錄:不影響。spec 只補列題目 id 對照和題數,「單源是題目表」的做法沒變。
- csharp規則包:除了上面第 2 條,不影響。型錄表本身仍不出題。

不對齊共 2 條
最高等級:minor
