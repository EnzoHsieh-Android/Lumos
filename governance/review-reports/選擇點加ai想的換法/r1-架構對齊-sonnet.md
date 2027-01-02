severity: major

## 四問

**① 分層與依賴方向:大致一樣。**
- `scripts/choice_ai.py` 只放純函式,git、寫檔、跑測試留在主程式。這跟 `ef_guard` 的分法一致。
- 載入與指紋核對對得上 `scripts/lumos:124978`(`_sibling_module`)和 `scripts/lumos:76740`。
- 登記進安裝清單也有先例:`scripts/lumos:46951`。
- 排先後要用的風險字判法在主程式(`scripts/lumos:67315`),實作時要由主程式傳進純模組,不能反過來呼叫。計劃沒有寫反,不列為發現。

**② 指令、旗標、命名、輸出:大部分一樣,有幾處不同。**
- `--template`、`--part`、`--list`、位置參數收結果檔,都跟 `choice-layer` 一致(`scripts/lumos:126145-126153`)。
- `--all` 跟 `spec-origin` 一致(`:126071`),`--max-seconds` 跟 `choice-kill` 一致(`:126130`)。
- 缺配套檔回 2 符合慣例。
- 不同的地方見 F1、F4、F6。

**③ 有沒有第二種做法:有三處,見 F1、F2、F3。**

**④ `lands_in`:`Systems/規格閘` 和新開一篇合理,`Systems/guard-kill` 的分法有問題,見 F5。**

## 發現

### F1 「不用管」另開一套放行,沒走現有的放行指令
severity: major
blocking: 是(同一件事「存活的換法我判定不用理」有了第二條路)
引句:「提示 4 個:1 個補測試、1 個改程式、1 個不用管」
敘述:
- 現有做法是 `lumos lint-waive choice:<檔>:<行>`,另有 `choice-clause:`、`choice-file:` 兩個前綴。理由寫在 `--note`,格式是「類別:理由」。
- 這條路有放行清單 `--list`,AI 放的放行會標出來,要人在終端用 `--ack` 看過。
- 計劃改用 `choice-ai --done <編號> --as 不用管`,沒有「AI 放的、人還沒看過」這層。
- 之後要不要改成擋、要不要拿掉,靠的就是處置數。AI 自己標「不用管」也會算進去,而且看不出是誰標的。
- 建議:「不用管」走 `lint-waive` 加一個前綴(例如 `choice-ai:<編號>`);「改程式」可以留在新指令。
file: `scripts/lumos:126590`

### F2 「需求有沒有講」的逐字比對另立第三套正規化
severity: major
blocking: 是(引句核對已經有現成規則,新規則跟它相反)⚠
引句:「逐字比,先去掉空白、標點與全形半形的差別」
敘述:
- `choice-layer` 和情境題用 `_kt_sit_quote_norm`:轉 NFC、空白收成一格,程式註解明寫標點與大小寫照比,下限 10 個實字。
- `spec-origin` 用 `_so_flat`,只去空白。
- 計劃要去掉空白、標點和全半形差別,下限 4 個字。
- 同一句引文,在清單那邊(`spec-origin`)算找不到,在 AI 換法這邊算有講。姊妹計劃會把兩邊合成一張清單,而且說 AI 換法這份「已經逐字核對過」、直接拿來用。
- 預期值表寫了放寬的理由,但沒說明為什麼不沿用現有的函式。要嘛沿用,要嘛寫明為什麼另立。
file: `scripts/lumos:108472`、`scripts/lumos:20963`、`scripts/lumos:22793`

### F3 臨時換法自己判結果,繞過現有的唯一判法
severity: major
blocking: 是(改壞跑測試的判定多出第二套)⚠
引句:「結果六種,分開列,只有第一種算被抓到」
敘述:
- `Systems/guard-kill` 的負責範圍寫明:它是人裁與 `choice-kill` 臨時配方的唯一判法,別人只用選用參數接上。
- `choice-ai --run` 打算自己跑迴圈、自己分六種結果。計劃只說借隔離工作樹、還原和 Gradle 合併指令。
- 已經有的讀結果檔與判定零件沒有提到要不要用:`_choice_merge_facts`、`_choice_merge_classify`、`_cs_trx_run`、`_choice_trx_read`,以及編不過的判法。
- 計劃的理由(不需要知道是哪支測試抓到)說得通為什麼不逐支跑,但沒說為什麼不能接在 `cmd_guard_kill` 上。
- 建議:寫明哪些函式沿用;確定要另開判法的話,同時改 `guard-kill` 那句「唯一判法」。
file: `docs/lumos-toolchain-knowledge/Systems/guard-kill.md:8`、`scripts/lumos:38806`、`scripts/lumos:38899`、`scripts/lumos:37712`、`scripts/lumos:37792`

### F4 開關的設定形狀跟其他開關不一樣
severity: minor
blocking: 否
引句:「開關是 `.lumos/config.json` 的 `choice_ai`」
敘述:
- 現有開關多是物件加 `gate` 鍵:`note_lint.gate`、`node_home.gate`、`ef_guard.gate`、`review_basis.gate`。
- 計劃用裸字串 `"choice_ai": "off"`。
- 照慣例寫 `{"gate": "off"}` 的人,會被當成寫錯而照開。
file: `scripts/lumos:27256`

### F5 `lands_in` 把 C# 改試下一種分到 guard-kill 不太對
severity: minor
blocking: 否
引句:「C# 改試下一種:單獨一個提交,可以單獨還原」
敘述:
- 「挑壞法」和「編不過換同一行下一個候選、跳過集合」寫在 `Systems/規格閘` 的負責範圍裡。
- `guard-kill` 明寫不負責挑哪些行產生壞法,所以範圍 6 和推送前那一行都該落在 `規格閘`。
- `guard-kill` 只有在 F3 改成接它的判法、或改它那句「唯一判法」時,才有東西可寫。
- 新開那篇只管 `choice_ai.py`。指令與跑法在 `scripts/lumos`,它們的說明寫哪一篇,計劃要講清楚。
file: `docs/lumos-toolchain-knowledge/Systems/規格閘.md:6`

### F6 出材料少了 `--branch`,其他回傳碼沒寫
severity: minor
blocking: 否
引句:「印第一份材料,其他份用」
敘述:
- `choice-kill`、`choice-layer`、`choice-points` 的範圍旗標都是 `--diff` 加 `--branch`,`choice-ai` 只有 `--diff`。
- `choice-layer` 收件的回傳碼是:全收 0、部分退 1、一筆沒收 2。計劃只寫了缺配套檔回 2,收件與 `--run` 的回傳碼沒寫,應註明沿用這一套。
file: `scripts/lumos:126147`、`scripts/lumos:118133`

最嚴重的是 major,共 3 條 blocking(F2、F3 標了 ⚠,是判斷題)。沒有跑測試,也沒有改任何檔;清理指令已照字面跑過我自己那一層暫存目錄。

不對齊共 6 條,其中 major 3 條
