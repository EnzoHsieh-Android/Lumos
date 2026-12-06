severity: major

我只讀了被審材料(r2-snapshot.md)和 `/Users/enzo/harness/lumos-csharp-l2` 的程式,沒有改任何檔,也沒有建臨時目錄。

## 問 1 分層與依賴方向

大部分對齊。分流放在六個入口共用的 `_choice_*` 函式裡,不在各入口各做一份,跟現有做法一樣。取改動段落的函式只加一個預設值等於 `_KT_SIT_EXTS` 的副檔名參數,情境題不受影響。
- file: `scripts/lumos:43701`
- 副檔名由 `TEST_PROFILES` 的 `exts` 衍生,沒有另抄一份。file: `scripts/lumos:6304`

有兩處不對齊。

**不對齊 1:合批編譯指令的推法與開跑前檢查,自己切詞、自己判串接記號、自己訂白名單。**
- 現有做法是共用同一個切段器:`_gradle_task_list` 走 `_detekt_walk_segments`,內含續行、`;&|` 分段、剝環境變數與 `sh -c`,再用 `_is_gradle_head` 判指令頭。
- file: `scripts/lumos:81584`、`scripts/lumos:44613`、`scripts/lumos:44608`
- `_choice_compile_cmd` 與 `_choice_task_swap` 就是建在那套上面。file: `scripts/lumos:30206`、`scripts/lumos:30192`
- 同一函式的註解寫明「原本自寫切詞與殘缺選項表」曾被代碼審打回。file: `scripts/lumos:81589`
- 設計另寫一套 shlex 切詞,首詞判 `dotnet`,看到 `&&`、`||`、`;`、`|` 就推不出。這跟共用切段器的行為不同:例如帶環境變數前綴的 `FOO=1 dotnet test` 會被它拒絕。
- 開跑前檢查(`--no-build`、`TreatNoTestsAsError`、`--blame-hang`)也是同一個做法。
- 對照的是 `_choice_kill_precheck` 與 `_situation_rule_android_cmd_problem`,後者同樣建在共用切段器上。file: `scripts/lumos:86533`、`scripts/lumos:81643`
severity: major
- blocking: 是
- 引句:「形狀:第一個詞的檔名是 `dotnet` 或 `dotnet.exe`、第二個詞是 `test`,而且整段沒有 `&&`、`||`、`;`、`|` 這類串接記號;不是這個形狀就推不出。」

**不對齊 2:強制環境變數要加進的那個「共用入口」,現況沒有平台資訊,而且不只選擇點在用。**
- `_choice_shard_scrub_env(base=None)` 只做一件事:去掉 `LUMOS_CHOICE_SHARD*`。file: `scripts/lumos:86042`
- 它同時被 `_kill_run` 和新增告警閘的工具啟動共用。file: `scripts/lumos:29168`、`scripts/lumos:46415`
- `_kill_run(cmd, cwd, …)` 也不帶 profile。
- 設計寫「只對 C# 平台」,沒有說平台資訊怎麼傳進去,也沒有說新增告警閘那條路要不要跟著帶。
- 照字面做會有兩種結果:C# 變數漏進其他閘,或實作者自己改一堆簽章。
- 這是把「按平台加變數」這個政策塞進原本只清理的共用函式。
severity: minor
- blocking: 否
- 引句:「(建置、基準、每個壞法都帶;加在現有清理環境變數的那個共用入口,只對 C# 平台)」

**不對齊 3:相依方向反了,而且 Kotlin 與 C# 的「有沒有宣告」判法在同一個函式裡走兩條路。**
- 現有方向是第 0 層(`_unseen_*`)讀選擇點層的東西,例如 `_choice_is_test`、`_choice_skip_dirs_at`、`_KT_SIT_EXTS`。
- 設計讓選擇點的要求判定 `_choice_requirement` 去呼叫第 0 層的 `_unseen_decl_cfg`。
- file: `scripts/lumos:87714`、`scripts/lumos:86626`
- Kotlin 那邊在同一個函式裡仍用 `load_platforms` 看 `profile_name`。
- 重用現成判法是對的,但那支函式放在第 0 層,而且是私有的。選擇點層呼叫它,第 0 層又呼叫選擇點層,兩層互相依賴。
- 較合理的放法是把它放到平台設定那一層,也就是 `load_platforms` 旁邊。
severity: minor
- blocking: 否
- 引句:「(最外層是物件;`platforms` 非空時每個平台的 profile 名都是工具認得的;沒有 `platforms` 時 `test_profile` 是工具認得的名字)」

## 問 2 命名與錯誤處理

命名大致對齊:`csharp-choice/` 對 `kotlin-choice/`、`skills/csharp-idioms/checks-catalog.md` 對 `skills/kotlin-idioms/checks-catalog.md`、測試名 `t_cs_*` 在第 0 層已有先例、開跑前檢查擋下用離開碼 2 對 `_situation_rule_say`。

一處不對齊。

**不對齊 4:暖身建置失敗的記帳方式跟現有的「基準不綠」不同。**
- 現有:基準紅時,每個壞法記一筆 `no_result`,原因「基準不綠沒跑」,統計時排除。file: `scripts/lumos:18588`、`scripts/lumos:31049`
- 設計:暖身失敗時帳上什麼都不記,只印一行並以「算不出來」的離開碼結束,推送前靠「缺紀錄」擋。
- 這是另一條錯誤回報的路:同樣是「建置環境沒就緒」,Kotlin 記進帳的 `no_result`,C# 完全不記。
- 設計有給理由(避免逐個壞法記失敗),結構沒錯,但跟鄰居不一致。
severity: minor
- blocking: 否
- 引句:「帳上不記壞法事件,那些行維持沒跑(推送前照缺紀錄擋,訊息裡本來就有重跑的指令)。」

## 問 3 第二種做法

除不對齊 1 之外,還有一處。

**不對齊 5:C# 的「自動產生的檔」判法,跟既有的 C# 排除清單各寫一份。**
- `_COCHANGE_DEFAULT_EXCLUDE` 已經排除 `**/Migrations/**`、`**/*.g.cs`、`**/*.Designer.cs`。file: `scripts/lumos:68042`
- `_NODEHOME_EXCLUDE_GLOBS` 排除 `bin/`、`obj/`。file: `scripts/lumos:52261`
- 設計另立一組判法,多了 `.g.i.cs`、`.generated.cs`、`ModelSnapshot.cs`、檔頭標記。
- 依據欄寫「本工具既有的排除樣式」,但設計裡沒有說跟這兩處的關係,也沒有說要共用還是刻意分開。
- 結果是同一個概念(C# 自動產生的檔)有兩套定義。
severity: minor
- blocking: 否
- 引句:「檔名以 `.Designer.cs`、`.designer.cs`、`.g.cs`、`.g.i.cs`、`.generated.cs` 結尾或以 `ModelSnapshot.cs` 結尾;」

**⚠ 交編排者(既有做法本身不一致,我不硬判):**
- ⚠1:語言表以「語言」為鍵,現有三張表以「profile 名」為鍵,第四張以副檔名為鍵。
  - 前三張是 `TEST_PROFILES`、`_SKELETON_RUN_CMD`、`_RAN_EVIDENCE`;副檔名那張是 `_ARCH_IDIOM_SKILL`。file: `scripts/lumos:6304`、`scripts/lumos:38507`、`scripts/lumos:78080`、`scripts/lumos:68630`
  - 設計的語言表不重複衍生值,所以不算重疊。但鍵的維度不同,而且型錄所屬的慣例 skill(`csharp-idioms`)可由 `_ARCH_IDIOM_SKILL` 推得,表裡卻另寫路徑。
  - 這是不是「第二種做法」,要由編排者裁。
- ⚠2:C# 型錄的自檢引擎共用 `configs/ast-grep/kotlin-android/check.py`,資料放 `csharp-choice/`。
  - 這不是把 C# 的自檢塞進 kotlin 目錄:既有的 `kotlin-choice/` 本來就由 `kotlin-android/check.py` 的 `choice_tables` 讀。file: `configs/ast-grep/kotlin-android/check.py:1411`、`configs/ast-grep/kotlin-android/check.py:1533`
  - 但載入器仍叫 `_kt_pack_check`,訊息寫「Kotlin 規則包自檢程式」。file: `scripts/lumos:42920`
  - 設計有交代共用的理由,我判結構可接受。要不要改名,請編排者裁。

## 問 4 落點

`lands_in` 列的四篇大致合理:
- `Systems/kotlin規則包` 管 check.py 的參數化。
- `Systems/csharp規則包` 是新開,管 C# 型錄與規則包。
- `Systems/guard-kill` 管環境、歸因、編譯。
- `Systems/規格閘` 管選擇點本體。

`Systems/` 裡沒有選擇點專屬的筆記,選擇點引擎的說明都落在規格閘。

**不對齊 6:改到的檔有幾處不在 `lands_in` 的家裡。**
- 範圍 6 改 `_platform_compile_flag` 預設,屬 `Systems/test-profile-multiplatform`(`load_platforms` 與 `TEST_PROFILES` 的家)。
- 範圍 3 的 `code-loop pass` 預判與範圍 8 改 `skills/lumos-code-loop/SKILL.md`,家是 `Systems/pitfalls-code-loop`。
- 範圍 7 的 `_unseen_*`,第 0 層計劃把它落在 `Systems/test-guard` 與 `Systems/bound-tests-gate`。
- `skills/csharp-idioms/SKILL.md` 要新增〈選擇點〉一節,但 `Systems/` 的 `about_code` 裡沒有任何一篇列它,現況就沒有家。
- 專案規則是改到的每支檔都要先有家。
- 這份計劃沒有說明這幾處怎麼辦。
- `Systems/規格閘` 約 157KB,已掛 48 份計劃,不宜再當收容所,但目前沒有更貼近的現成節點。
severity: minor
- blocking: 否
- 引句:「`skills/lumos-code-loop/SKILL.md`(講選擇點的那一段與講通過前預判的那一段)」

不對齊共 6 條,其中 major 1 條
