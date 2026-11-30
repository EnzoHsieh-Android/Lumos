severity: minor

**1. 分層與依賴方向:對齊。**
- `_situation_rule_import_path` 放在 `scripts/lumos:78585`,緊接 `_situation_rule_header_imports`(同檔 78580 附近),又在 `_situation_rule_has_import`(78592)之前。這個位置跟既有 `_situation_rule_*` 小函式一樣,都在 import 解析那一組裡。
- 呼叫者是 `_situation_rule_has_import` 和 `_choice_also`(`scripts/lumos:79530`)。`_choice_also` 本來就直接呼叫 `_situation_rule_header_scan`、`_situation_rule_header_imports`、`_situation_rule_imports_problem`,所以選擇點呼叫 `_situation_rule_*` 不是這輪新開的跨層。
- 原本 `_situation_rule_has_import` 裡內嵌的拆法被抽成這一支,兩處共用。這是合併成一份,不是第二套做法。

**2. 命名與錯誤處理:大致對齊,有兩處小不一致。**
- 近似名稱的寫法對齊。`…X` 和 `My…` 與第三批 `choice-batch3.kt:65-68`(`singleX`、`firstOrNullX`、`mapLatestBy`)、`choice-batch3.kt:31`(`mySupervisorScope`)、`choice-batch3.kt:98`(`MyOverflow`)是同一種。`doWorkHelper` 對應 `choice-batch3.kt:134-135`(`retryX`、完整套件名 Result)的「名字頭尾不同」思路。
- 差異一:第三批的近似行只靠樣本檔裡的 MISS 標記,`_CB3_S5_MARKS`(`scripts/test_lumos.py:149241`)裡沒有任何近似名稱條目,我 grep `singleX`、`MyOverflow`、`retryX` 在 `test_lumos.py` 都是 0 筆。第五批把近似名稱也補進 `_CB5_S5_MARKS` 的「必須留在樣本裡」清單。結構上是同一種機制(樣本 MISS 加標記清單)的小擴充,所以只算 minor。
- 差異二:第五批的近似名稱註解不統一。`choice-batch5.kt` 的 21、41、80、112 行寫「名稱錨定 ^…$ 被改鬆時這幾行會中」,137 行只寫「近似名稱(代碼審 r2 e1)」。第三批用的是描述性短註解(`choice-batch3.kt:64`「沒有呼叫的屬性存取、名字頭尾不同的不收」)。帶審查輪次標籤這點,batch2 和 batch3 的樣本檔也有(`choice-batch3.kt` 有 2 處),所以標籤本身不算不一致。
- 差異三:`_CB5_S5_MARKS` 末尾註解「近似名稱…要中的那幾行」下面混了一筆 `("HIT","C-56","rememberSaveable(k1 == 0) {")`。這是命中而不是近似名稱,放在這個註解底下標籤對不上。
- 補法與註解:`_CB5_S5_MARKS` 沿用 `_CB3_S5_MARKS` 的形狀 `(HIT|MISS, 列號, 片段)`,並照前例用「自我改壞時補的不命中」那種分段註解補在尾端。
- 測試 docstring:`t_choice_rule_shape_batch5`(snapshot 1451 行)照 `t_choice_rule_shape_batch3`(`test_lumos.py:149810`)的格式寫了判準來源和翻紅釘。前例用「[第三批 S11]」,這裡用「[第五批 S10]」,是對應各批計劃的條款編號,不算不一致。

severity: minor
blocking: 否
引句:「    # 近似名稱(代碼審 r2 e1):名稱錨定 ^…$ 被改鬆時要中的那幾行,樣本裡要留著」

severity: minor
blocking: 否
引句:「        // 近似名稱(代碼審 r2 e1)」

severity: minor
blocking: 否
引句:「("MISS", "C-56", "rememberSaveableX { mutableStateOf(\"\") }"), ("HIT", "C-56", "rememberSaveable(k1 == 0) {"))」

**3. 第二種做法:沒有。**
- 守名稱錨定的方式,前幾批是 `api.yml` 的 `regex: '^…$'` 錨定(`api.yml:8`、`303` 等),再加樣本檔 MISS 行加 `choice_sample_problems` 真規則核對。第五批這輪補的還是樣本裡加 MISS 行、由 `t_choice_samples_batch5` 用同一個 `kp.choice_sample_problems(sg, tables)` 核對,同一種。
- 補 import 的拆法是共用 `_situation_rule_import_path`,沒有另寫第二份。計劃筆記也寫明「不選:兩處各寫一份拆法(第二份做法)」。
- `_cb5_s5_filter` 對應 `_CB3_S5_MARKS` 旁的第三批篩選函式(`test_lumos.py:149322` 一帶),是同一模式。
- `_choice_also` 新增的 `lower` 判斷沿用既有的 header_imports 與 `_situation_rule_imports_problem`,沒有另立原寫法套件表。

不對齊共 3 條,其中 major 0 條
