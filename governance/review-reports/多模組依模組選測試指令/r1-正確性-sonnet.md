severity: major

## 審查摘要

我逐節讀完整份 spec,並用 `scripts/lumos` 現況核對每個假設。預期值表 S1 到 S6 照〈做法〉推一遍,結果對得上。有兩處照字面實作會得到和表不同的結果。

**附加段的固定席:**
- `Systems/bound-tests-gate` 的合約:設計不影響。「沒 run_cmd 不擋」維持,同名測試合成時取最差,證不出仍然擋。
- `Systems/guard-kill` 的 rc 優先序合約:設計不影響。同名多模組記 error,rc 仍是 2。
- `Systems/guard-kill` 的 `--json` 純度合約:設計不影響,只多一個 `module` 欄。新增的診斷文字要走 stderr,spec 沒寫反例。
- `Systems/lumos-cli-lifecycle`、`Systems/test-profile-multiplatform`、`Systems/gradle模組認法`:設計不影響。前者只被引用作 WHY 線索,後兩者沒有被改寫的合約。

## 逐節

- 名詞、為什麼、範圍、不做、驗收條款、依據來源、回退:已讀,無 finding。
- 設定與載入:已讀,無 finding。
- 共用查法:已讀,無 finding。
- 合約測試閘:已讀,無 finding。
- 外面四處:已讀,無 finding,漏掉的訊息文字見 F4。
- 一般殺傷力驗證:見 F1、F2、F3、F5。
- 設定鍵的印法:見 F4。
- 預期值表:S5 的第 1、4 列和〈做法〉描述的機制對不上,見 F1、F2。
- 實務隱患:成本那條不成立,見 F6。

## F1

severity: major
blocking: 是。照字面實作,S5 第 1 列預期的帳本 `module` 欄寫不進去,平台欄也可能是衍生名。

**位置:** 〈一般殺傷力驗證〉的結果列那一條。

引句:「結果列:平台欄一律是原平台名(衍生平台資料的 `base`),落在衍生平台組的列另加一欄 `module` 記模組資料夾。殺傷力帳本與 `--json` 輸出都是從同一份結果列產生」

**問題:** 這句的前提與程式不符,有兩處。
1. 殺傷力帳本不是結果列直接輸出。`_kill_log_rows` 逐欄列出要寫的欄位(`ts`、`node`、`platform`、`verdict`、`weak`……),沒有 `module`。實作者照 spec 只在結果列加 `module`,`--json` 會有,帳本不會有。S5 第 1 列預期「帳本列……`module` 是 `core/money`」就不成立,而且〈回退〉和〈實務隱患〉還說帳本多一欄。
2. `cmd_guard_kill` 的 `{**r, "platform": plat, ...}` 有二十多處,`plat` 是分組鍵。分組鍵一旦變成衍生名 `android@core/money`,每一列(含 error、abort、drifted)的 `platform` 都會帶衍生名。spec 沒說在哪裡統一改回 `base`。
   - 只改成功路徑的實作,帳本與 `--json` 的平台欄會出現衍生名。
   - 表態背書比的是 `r["platform"] == plat`,衍生名永遠對不上 `[test:android:…]`,背書安靜變成 `none`。這和 spec 想守住的「帳本對既有讀者不變」相反。

**佐證:**
- `scripts/lumos:32009` 到 `32027`:`_kill_log_rows` 是欄位白名單。
- `scripts/lumos:31794`、`31813`、`31896` 等多處:`"platform": plat`。
- `scripts/lumos:31935` 到 `31944`:迴圈後的統一蓋章區,是自然的修正點,但 spec 沒指名。
- `scripts/lumos:100042`:`_contract_backing_one` 以 `r["platform"] == plat` 比對。

## F2

severity: major
blocking: 是。「平台欄手寫衍生名」的行為,spec 的機制說明和預期值表互相矛盾,實作者只能選一邊。

**位置:** 〈一般殺傷力驗證〉的分組鍵與「查平台資料改叫 `_plat_entry`」,對照預期值表 S5 第 4 列。

引句:「配方的平台欄寫的不是設定裡的平台(含有人手寫了衍生平台名)」

引句:「查平台資料改叫 `_plat_entry`,所以衍生平台的組拿到的是換過指令的那份資料」

**問題:** 兩段合起來是矛盾的。
- 輸入:配方 `platform` 欄寫 `android@core/money`,或 CLI 帶 `lumos guard kill --platform android@core/money`。
- 分組鍵取原值 `android@core/money`。
- 進迴圈後,`pentry = plats.get(plat)` 照 spec 改叫 `_plat_entry`,會命中衍生表。於是這條配方照常跑,用模組指令。
- S5 第 4 列預期的是記錯誤「平台不在設定裡」。
- 另外,分組階段呼叫的共用查法 `_module_cmd_targets` 的第一步沒定義「`plat` 本身是衍生名」的行為。按 `pdata["platforms"][plat]` 會 KeyError,按「沒有表」會回一項。

**後果:** spec 在〈名詞〉明說使用者不能寫衍生名,實作卻讓 `--platform`(`gk_platform`)與配方欄都能直接指到衍生平台,繞開同名檢查與重新分組的規則。要補一句:迴圈內查平台只在「分組鍵來自原平台」時才用 `_plat_entry`;或者規定分組前先擋掉含 `@` 且 `platforms` 沒有的鍵。

**佐證:**
- `scripts/lumos:31714` 到 `31716`:`r.get("platform") or platform_override or default_plat`。
- `scripts/lumos:31723` 到 `31725`:`plats.get(plat)` 為 None 才走「平台不在 config」。
- `scripts/lumos:102004`、`102018`:`--platform` 是自由字串。

## F3

severity: minor
blocking: 否。只會多擋或少擋,不會判錯綠。

**位置:** 〈一般殺傷力驗證〉的適用範圍。

引句:「適用範圍:筆記登記的配方(一般殺傷力驗證)與人裁借它跑的那一筆。」

**問題:** 人裁在進 `cmd_guard_kill` 之前有兩道預檢,只看平台的 `run_cmd`,spec 沒改。
- 平台只寫表、沒寫 `run_cmd`(S3 明說支援這種設定):`_situation_rule_platform_for` 先回「專案沒有宣告測試平台(run_cmd)」。人裁永遠到不了重新分組。
- 平台 `run_cmd` 含被擋的 Android `test` 任務,但各模組指令是好的:`_situation_rule_android_cmd_problem` 照樣擋人裁。反過來,模組指令本身有被擋的任務,預檢看不到。

驗收條款 S9 只測合約測試閘與一般殺傷力驗證,沒測人裁。

**佐證:**
- `scripts/lumos:90831`:`if not pentry.get("run_cmd")` 直接拒絕。
- `scripts/lumos:91502`:預檢只讀 `pentry.get("run_cmd")`。

## F4

severity: minor
blocking: 否。只是誤導訊息,判定不受影響。

**位置:** 範圍 6「設定鍵的印法」與範圍 4。

引句:「這份計劃只換掉合約測試閘與 `cmd_guard_kill` 裡的拼法」

**問題:** 這句的盤點不完整,而且和範圍 4 自相矛盾。
- 範圍 4 要求規格閘的提示字串也改用共用函式,這句沒列。
- 修正關卡的 `run_cmd 沒有 {method}` 失敗訊息也寫死 run_cmd,沒列。
- 合約測試閘「證不出」時,通用的一行「設定檔在 test.run_cmd(多平台在 platforms.<平台>.run_cmd)」也沒列。模組指令探不過或證不出時,這行會把人指到錯的設定鍵。

**佐證:**
- `scripts/lumos:88342`、`100776`:寫死 `test.run_cmd`。
- `scripts/lumos:26369`:修正關卡的訊息寫死 `run_cmd`。
- `scripts/lumos:17262`:規格閘的訊息寫死 `test.run_cmd`。

## F5

severity: minor
blocking: 否。不會判錯,但白做工。

**位置:** 〈一般殺傷力驗證〉的組處理。

引句:「每一組一棵隔離工作樹是既有行為;組數變多時依序跑、跑完一組就拆掉那棵樹」

**問題:** spec 沒處理「原平台沒寫 `run_cmd`、表有列」時,原平台那一組的行為。
- 這種設定是 S3 明說支援的。
- 輸入:同一批兩條配方,一條綁在表內模組的測試,一條綁在表外模組的測試。
- 現況 `run_cmd` 為空的組直接 `return 2`,沒有記錯誤列,也不寫殺傷力帳本(帳本寫在迴圈之後)。
- 原本這個 `return` 在第一組就觸發。現在表內那一組可能已經跑完幾分鐘的冷編譯,才輪到原平台組 `return 2`。結果和帳本全丟,「其他配方照跑」的承諾沒兌現。
- 兩種組的先後順序又取決於配方順序,spec 沒定義。

**佐證:**
- `scripts/lumos:31727` 到 `31731`:沒有 `run_cmd` 時直接 `return 2`。
- `scripts/lumos:31953` 到 `31965`:帳本寫在迴圈外。

## F6

severity: minor
blocking: 否。只是成本宣稱與實作不符。

**位置:** 〈實務隱患〉的成本。

引句:「一次執行一個平台只建一次;沒有表的平台不付這個成本」

**問題:** 這一條與簽名約束矛盾。
- 索引快取是 `_module_cmd_targets` 的參數,每個呼叫端各自建。
- `_run_bound_tests` 簽名不動,探針、`_bound_tests_split_by_filterable`、`_spec_gate_runnable`、`cmd_loop_fix_check` 都是獨立入口,拿不到同一份快取。
- 低風險推送一次執行就會建三份(split、run、probe),另外 `_platform_test_index` 還會再掃一遍所有測試檔。
- 大型 Android 專案每份索引都讀全部 `.kt` 測試檔。要嘛把「只建一次」改成「每個入口各一次」,要嘛規定快取掛在 `pdata` 上。

**佐證:**
- `scripts/lumos:87669`:`_run_bound_tests` 簽名固定。
- `scripts/lumos:88086`、`88097`、`88154`:同一次檢查內 split、run、probe 各自是獨立呼叫。
- `scripts/lumos:34399` 到 `34412`:`_platform_name_files` 全樹掃檔。

## 實務隱患鏡頭

- **守衛假綠(同名測試):** 逐支核對沒有新入口。同名測試取最差(紅、證不出、沒指令、綠),探針跟著換指令。
- **守衛假綠(沒列的模組):** 沒列的模組落回平台 `run_cmd`,找不到時是紅,不會安靜過。
- **設定錯誤變成安靜不跑:**
  - `module_cmds` 格式不合時 `load_platforms` 會丟錯。
  - `_run_bound_tests` 和 `_bound_tests_for_diff` 把這個錯當成 `no-config`,該閘不擋。
  - 這跟既有的設定錯誤同一條路,spec 已明說「設定錯誤處理」。
  - 但新增的檢查項讓這個失效面更大,建議在〈實務隱患〉明寫「表壞掉時整道合約測試閘暫時不擋,輸出會有 no-config」。這條沒有具體新增的錯判,不列 finding。
- **帳本相容:** 見 F1。
- **資安與金流:** 無。指令是使用者自己寫在設定、本機執行,沿用既有的 `_run_cmd_expand` 轉義。
- **併發與資源:** 隔離樹仍是一次一棵,見 F5、F6。

最嚴重等級:major;blocking 共 2 條(F1、F2)。
