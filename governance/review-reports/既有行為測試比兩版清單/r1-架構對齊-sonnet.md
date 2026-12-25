severity: major

以下路徑都相對於 `/Users/enzo/harness/lumos-toolchain-keeps-list`。我只讀程式和凍結版 spec,沒有跑實驗,也沒有改任何檔。

## 四問

**1. 分層與依賴方向:大致對齊。**
- 規格閘那一處放在預期值表檢查之後、`--no-run` 返回之前,與鄰居的串法一致。file: `scripts/lumos:18913`
- 名字清單由 `_platform_test_index` 這一層提供,名字比對走 `_test_ref_hit`,方向正確。file: `scripts/lumos:32500`、file: `scripts/lumos:33945`
- 推送前那一處掛在 `_spec_gate_push_scan` 逐份查簽核的那一圈。file: `scripts/lumos:19728`、file: `scripts/lumos:19828`
- 沒有跨層直呼。

**2. 命名與錯誤處理:有兩處沒交代(發現 3、4)。**
- 「判不出」與「沒有」分開,跟本檔既有的三態做法一致。file: `scripts/lumos:63802`(讀不到不等於沒有)
- 生效日用常數加環境變數覆寫,形狀同 `_expected_since`。file: `scripts/lumos:16828`
- 淺複製沿用 `_plan_first_days` 那一條,底下是 `_plan_head`,沒有另判。file: `scripts/lumos:16750`

**3. 第二種做法:有兩處(發現 1、2)。**
- 暫存資料夾:`_lint_new_extract` 是逐檔 `git show` 寫檔,批次讀較合適,不算問題。file: `scripts/lumos:59312`
- 列某一版的測試:修正關卡是建隔離工作樹再呼叫 `_platform_test_index`。spec 不建工作樹,有寫理由,不算問題。file: `scripts/lumos:30652`、file: `scripts/lumos:30672`
- 生效日與判淺複製:沒有另寫一套。

**4. 落點:`lands_in` 只列 `Systems/規格閘` 合理,0 條。**
- 兩個驗證點、推送前判定與訊息都歸這篇。`Systems/bound-tests-gate` 只管掛鉤怎麼接,本案不改掛鉤。file: `docs/lumos-toolchain-knowledge/Systems/bound-tests-gate.md:37`
- spec 只呼叫 `_walk_test_files` 與 `discover_test_methods`,沒改它們,所以 `Systems/test-profile-multiplatform` 不必列。

## 發現

### 1. 舊版本的列樹與批次讀取,沒指定用既有的那一套
severity: major
blocking: 是。照字面實作會長出又一份 ls-tree 與 cat-file 解析。

引句:「用 `git ls-tree` 列出平台根以下的檔,取這個平台副檔名的一般檔」

1. 列樹已有 `_nodehome_list(repo_root, where, oids=, modes=)`,一次給出一般檔、內容編號,以及符號連結與子模組的模式。正是 spec 要分的幾類。file: `scripts/lumos:65505`
2. 批次讀取已有 `_nodehome_cat_blobs`,以及帶大小上限與總量上限的 `_nodehome_cat_blobs_capped`。file: `scripts/lumos:65941`、file: `scripts/lumos:65975`
3. `_secinv_snapshot_tree` 是同型先例(把提交樹讀成快照),註解寫明不另寫 ls-tree 與 cat-file 解析。它的大小寫與正規化碰撞、單檔上限都有現成處理。file: `scripts/lumos:12409`
4. spec 只寫了 git 指令,沒寫函式名,也沒寫大小上限。實作者照做就是直呼 git 自己解析。
5. 建議改成:「列樹走 `_nodehome_list`,讀內容走 `_nodehome_cat_blobs_capped`(傳編號),不另寫解析」,並寫明超過上限時算「判不出」。

### 2. C# 的類別對方法,另寫了一條較粗的規則
severity: major
blocking: 是。專案已有按大括號認類別歸屬的 C# 解析。

引句:「舊版本裡有這個方法的檔,去掉註解與字串之後有沒有用 `class`、`record`、`struct` 宣告那個名字」

1. `_tg_cs_types` 與 `_tg_cs_type_head` 已能認 `class`、`struct`、`record` 與巢狀類別路徑。`_tg_cs_functions` 回「類別路徑.函式」為鍵的表,並附判不判得了的旗標。file: `scripts/lumos:74826`、file: `scripts/lumos:75736`
2. spec 的規則只看「同一支檔有這個方法,也宣告了那個類別」。一支檔裡有 `PayTests` 與 `OrderTests`、方法只在後者時,會判「早就有」;既有解析能分出來。
3. 建議改成用 `_tg_cs_functions` 的鍵比類別段,它回判不了時算「判不出」。若刻意只做檔案層級,要在 spec 寫明為什麼不用它,並把這個天花板寫進實務隱患。
4. 「這個方法在哪幾支檔」也已有 `_platform_name_files`(名字對所在檔,與 `discover_test_methods` 走同一批檔)。spec 應點名重用,免得再寫一份掃描。file: `scripts/lumos:39416`

### 3. 推送前的新擋下原因,沒交代治理帳事件與原因標籤
severity: minor
blocking: 否。結構正確,只是記錄與標題會跟鄰居不一致。

引句:「推送前:放在逐份查預期值表簽核的那一步」

1. 鄰居在推送前擋下時都寫治理帳,例如 `expected-unsigned` 用 `hard=True` 帶 plan。file: `scripts/lumos:19858`
2. 鄰居每種原因有自己的前綴標籤,`_spec_gate_push_bad_head` 與 `_spec_gate_push_bad_tail` 靠它選標題與建議。file: `scripts/lumos:19863`、file: `scripts/lumos:19898`
3. 沒有標籤的原因會落到最後一句「份風險低計劃沒過」,尾段還會叫人「把條款的測試做綠」。這次擋的是風險高計劃的 `[keeps]`,兩句都不對。
4. 建議 spec 補上事件名、標籤常數,以及標題與尾段各一支分支。

### 4. 新生效日常數沒交代測試總開關
severity: minor
blocking: 否。只是跟鄰居的測試接法沒對齊。

引句:「生效日是新的常數與新的測試用環境變數,不共用預期值表的那一個」

1. 鄰居的做法是在測試總檔開頭把覆寫變數預設成 9999,讓既有測試停在生效前。file: `scripts/test_lumos.py:256`、file: `scripts/lumos:16828`
2. spec 只說有新變數。漏了這一步,生效日一到,既有的風險高規格閘測試會吃到新檢查。
3. 建議補一句「測試總檔照鄰居預設 9999,新測試自己改」。

不對齊共 4 條,其中 major 2 條。
