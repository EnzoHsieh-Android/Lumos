severity: major

**1. 分層與依賴方向:對齊**

- 拿掉 `_spec_gate_push_one` 與 `_spec_gate_push_scan` 裡的輕量審分支,保留讀帳索引容器與 `_design_loop_cmd`,沒有新增層次,也沒有跨層直呼。
- 對照:file: `scripts/lumos:18922`、file: `scripts/lumos:19055`、file: `scripts/lumos:17302`、file: `scripts/lumos:18619`。
- 指紋參數拿掉後,舊紀錄算出的值不變,跟 `_clause_block_sha` 現有的「非空才併入」一致:file: `scripts/lumos:15624`。
- 處置閘的共用入口不動,也跟既有分層一致。

**2. 命名與錯誤處理:對齊**

- 規則版本加一、舊版留痕的說明句補一段,跟既有做法相同:file: `scripts/lumos:15337`、file: `scripts/lumos:18548`。
- 沒有別人用的函式才刪、還有人用的改成中性名,沒有跟鄰居不同的地方。
- 用測試確認舊說法一處不留,專案裡有先例:file: `scripts/test_lumos.py:5057`。

**3. 第二種做法:不對齊**

**不對齊 1:收舊規則的方式跟專案撤規則的慣例不同**

severity: major
blocking: 是
引句:「不改歷史計劃、審查卷證與治理帳的舊紀錄。」

專案最近一次撤相容分支時,會回頭把舊筆記與舊計劃標成作廢:

- Systems 裡講舊行為的行標 `[status:superseded]`,加 `[被取代:]`。
- 舊計劃中不再成立的條款,綁定改寫成 `[manual:已撤除,…]`。
- 指到已刪測試的行改成 `[test-gone:]`。
- 對照:file: `docs/lumos-toolchain-knowledge/Projects/拆掉推送掛鉤配舊版lumos的相容_計劃.md:84`、同檔 `:89`、`:256`。
- `[manual:已撤除,見 …]` 是撤除後的正式寫法:file: `docs/lumos-toolchain-knowledge/Projects/撤除候選也看manual條款_計劃.md:25`。

本計劃的〈不做〉寫明不改歷史計劃,範圍與做法也沒有任何一條處理下列舊帳:

- 原計劃的決策 d1(推送前要輕量審)仍是 `valid: true`,沒有要用 `decision-supersede` 翻案:file: `docs/lumos-toolchain-knowledge/Projects/規格閘不把不做節的詞算進風險_計劃.md:15`。
- 原計劃有七十多條條款綁著測試,其中只守這條規則的測試會被刪:file: 同檔 `:102` 到 `:174`。
- 原計劃的兩條 RETIRE-IF 與 `REVISIT:2027-03-15` 還開著。那條 REVISIT 要人去數以後不會再發生的 `nogo-light-review-missing` 事件:file: 同檔 `:38`、`:41`、`:184`、`:185`。
- `Systems/規格閘` 的〈不做清單不算進關鍵字〉整段、WHY、多條 PITFALL 綁著要刪或要改名的測試:file: `docs/lumos-toolchain-knowledge/Systems/規格閘.md:261`、`:263`、`:265`、`:267`。
- `Systems/design-loop` 有兩行還在講輕量審與 -std 出口:file: `docs/lumos-toolchain-knowledge/Systems/design-loop.md:50`、`:209`。

建議:範圍加一條「筆記收尾」,照上面的既有寫法處理。〈不做〉那句改成只指審查卷證與治理帳。

**不對齊 2:對 d3 用「補註記」收舊決策**

severity: minor
blocking: 否
引句:「實作時在那條決策補註記」

- 專案收舊決策只有兩條指令路:已推上去的決策用 `decision-supersede` 翻案;`decision-amend` 只准改還沒推上去的。
- 對照:file: `scripts/lumos:113075`、file: `scripts/lumos:113081`。
- d3 是已推上去的決策,「補註記」沒有對應指令,照字面做只能手改開頭欄位。
- ⚠ d3 只有半句作廢,要整條翻案再重記新的一條,還是只在正文與摘要標註,交編排者決定。計劃應寫明用哪一個指令。

**4. 落點:大致合理,有一處漏列**

`Systems/規格閘` 管這條規則,`Systems/design-loop` 管輕量審與 -std 出口。兩篇都寫進既有的,不用另開。

**不對齊 3:漏了第三篇寫著這條規則連動做法的筆記**

severity: minor
blocking: 否
引句:「紀律區塊的範本與兩份專案說明檔、設計審手冊與範本、代碼審手冊」

- `Systems/lumos-cli-read` 有一行 WHY,寫的是「改到 `_visible_lines` 就要照不做清單判斷邏輯升版」,還綁著 `t_nogo_skip_logic_version_pin`:file: `docs/lumos-toolchain-knowledge/Systems/lumos-cli-read.md:32`。
- 版本號與釘值測試拿掉後,這條連動做法就不存在了。範圍的說明文字清單與 lands_in 都沒列到這篇。
- 不必把它加進 lands_in,照拆相容那次的做法,在筆記收尾裡點名標作廢即可。

我只讀了 repo,沒有建立任何臨時目錄,也沒有跑測試。

不對齊共 3 條,其中 major 1 條。
