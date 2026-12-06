severity: major

**第 1 問 分層與依賴方向:不對齊(一條 major、一條 minor)**

- 範圍 2 把選擇點六個入口的分流放在共用的讀表與計算函式裡,不放在各入口。這跟既有做法一致。file: `scripts/lumos:81902`(`_choice_tables`)、file: `scripts/lumos:82937`、file: `scripts/lumos:87919`(各入口共用同一組 `_unseen_files`)。
- 範圍 6 把平台編譯旗標的預設改查語言表。既有的 `_platform_compile_flag` 直接寫死 `("kotlin-junit", "java-junit")`,所以這處是把寫死的清單換成查表,方向一致。file: `scripts/lumos:6508`。
- 開跑前檢查沿用 `_choice_kill_precheck` 的形狀(回 rc 2、印原因)。計劃沒指明 C# 的兩道檢查掛在哪個函式,只能類推,不算違反。file: `scripts/lumos:86533`。
- 不對齊 A(major):語言表的「副檔名、profile 名」兩欄,跟既有的資料來源並存。
  - 副檔名已經在 `TEST_PROFILES["csharp-xunit"]["exts"]`,`_unseen_decl` 就是靠 `TEST_PROFILES` 取副檔名。file: `scripts/lumos:6305`、file: `scripts/lumos:87730`。
  - 副檔名也在 `_KT_SIT_EXTS`。計劃明寫這個常數不動,所以 Kotlin 的 `.kt` 會同時存在於常數和新表。file: `scripts/lumos:43701`。
  - 型錄所屬的 skill 已有 `_ARCH_IDIOM_SKILL["cs"]` 這類語言鍵對照。file: `scripts/lumos:68630`。
  - 既有的做法是以 profile 名為鍵(`TEST_PROFILES`、`_SKELETON_RUN_CMD`、`_RAN_EVIDENCE`),不是以語言為鍵。語言表新增另一個鍵,又不取代舊來源。
  - 這個重疊放到第 3 問一併列為 major。
- 不對齊 B(minor):誠實層(範圍 7)只寫「兩處都不再列它」,沒寫 `seen_exts` 怎麼隨「有宣告 C# 平台」才加入 `.cs`。
  - 現況是兩個呼叫端直接傳常數 `_KT_SIT_EXTS`。file: `scripts/lumos:82937`、file: `scripts/lumos:87919`。
  - 新增「依宣告條件變動」的接線,計劃卻沒說放哪一層。

**第 2 問 命名與錯誤處理:對齊(僅有小處留白)**

- 新常數與函式命名沿用既有風格:`_` 開頭、底線分隔、中文 docstring 附計劃節點。
- 列號前綴 `CS-`、`CA-` 與 `C-`、`A-` 的區分方式符合 `check.py` 現有的 `C-`、`A-` 慣例。file: `configs/ast-grep/kotlin-android/check.py:1424`。
- 表壞時整張不用、回「問題清單」,沿用 `choice_tables` 的回傳形狀。file: `configs/ast-grep/kotlin-android/check.py:1533`、file: `scripts/lumos:81902`。
- 開跑前檢查擋下用 rc 2 並印原因,與 `_choice_kill_precheck` 一致。file: `scripts/lumos:86533`。
- 合批編譯的 `_choice_compile_cmd(run_cmd)` 目前只收 `run_cmd`。C# 分流需要語言或 profile,計劃沒寫簽名怎麼改。這一點只留白,結構沒有衝突。file: `scripts/lumos:30206`。

**第 3 問 第二種做法:不對齊(兩條 major)**

- 不對齊 A(major,承上):新增一張以語言為鍵、帶副檔名與 profile 名的「語言表」,跟 `TEST_PROFILES` 的 `exts`、`_KT_SIT_EXTS`、`_ARCH_IDIOM_SKILL` 並存。
  - 這是 `_unseen_decl` 之外另一條判「這個副檔名屬於哪個宣告平台」的路。
  - 既有做法不是單一來源,而是散落在幾張表。所以我判 major,也請編排者確認「語言表是否應取代 `_KT_SIT_EXTS`、並由 `TEST_PROFILES` 衍生副檔名」。⚠ 這句交編排者。
  - 引句:「工具裡散落各處的「只看 `.kt`」「只認 Kotlin 測試平台」收成一張語言表,Kotlin 一列、C# 一列」
severity: major
  - blocking: 是
- 不對齊 B(major):C# 的型錄自檢塞進 `kotlin-android/check.py`,讀它的載入點還叫 `_KT_PACK_CHECK_REL`。
  - 既有慣例是一個語言一個目錄:`kotlin-android`、`kotlin-choice`,計劃也新開 `configs/ast-grep/csharp-choice/`。
  - 但自檢程式不跟著自己的規則包走,而是讓 C# 借用名字叫 kotlin 的檔,靠 `choice_tables` 加語言參數、並在同一檔再放一份 C# 的「排第一」對照表。file: `configs/ast-grep/kotlin-android/check.py:1424`、file: `configs/ast-grep/kotlin-android/check.py:1533`。
  - 載入點也是 Kotlin 專屬命名。file: `scripts/lumos:42890`、file: `scripts/lumos:42920`、file: `scripts/lumos:81902`。
  - 同一支 `check.py` 還讓 Kotlin 的情境決策表載入,所以計劃自己也承認載入出錯會連累情境題。
  - 引句:「型錄自檢程式(現在跟 Kotlin 規則包放在一起的那一支)的讀表函式加語言參數」
severity: major
  - blocking: 是
- 編譯指令推導:計劃是在 `_choice_compile_cmd` 內加 dotnet 分支,不另立一套。這跟 `_choice_merge_shape`、`_choice_task_swap` 同一路,對齊。file: `scripts/lumos:30206`。

**第 4 問 落點:不對齊(一條 minor)**

- `Systems/kotlin規則包` 現有 43 項 `about_code`、28 份計劃指向它。管 C# 型錄與 `csharp-choice` 目錄的新開 `Systems/csharp規則包` 合理,對齊「一個語言一個家」。
- `Systems/guard-kill` 現有 22 項、47 份計劃指向它。放跑壞法與開跑前檢查合理。
- 不對齊(minor):`lands_in` 漏了 `Systems/規格閘`。
  - 本計劃要改的 `_choice_requirement`、推送那一圈總開關、誠實層的 `_unseen_*`、`_KT_SIT_EXTS`,現況都記在規格閘。file: `scripts/lumos:86618`、file: `scripts/lumos:87730`、file: `scripts/lumos:43701`。
  - 前例「選擇點存活回指條款」的 `lands_in` 就是 `guard-kill` 加 `規格閘`。見 file: `docs/lumos-toolchain-knowledge/Projects/選擇點存活回指條款_計劃.md:10`。
  - 誠實層計劃自己也寫了「`_KT_SIT_EXTS` 寫進規格閘」。
  - 引句:「新開守檔筆記 `Systems/csharp規則包`(管 C# 型錄的選擇點兩節與 `configs/ast-grep/csharp-choice/` 底下的檔)。」
severity: minor
  - blocking: 否

**不對齊條目逐條(格式)**

1. 語言表與既有副檔名、profile 來源並存
severity: major
   - blocking: 是
   - 引句:「工具裡散落各處的「只看 `.kt`」「只認 Kotlin 測試平台」收成一張語言表,Kotlin 一列、C# 一列」
2. C# 自檢塞進 kotlin-android 的 `check.py`
severity: major
   - blocking: 是
   - 引句:「型錄自檢程式(現在跟 Kotlin 規則包放在一起的那一支)的讀表函式加語言參數」
3. 誠實層的 `seen_exts` 接線沒寫
severity: minor
   - blocking: 否
   - 引句:「這一層之後:專案宣告了 C# 測試平台時,`.cs` 正式碼已經被選擇點看了,兩處都不再列它。」
4. `lands_in` 漏掉 `Systems/規格閘`
severity: minor
   - blocking: 否
   - 引句:「新開守檔筆記 `Systems/csharp規則包`(管 C# 型錄的選擇點兩節與 `configs/ast-grep/csharp-choice/` 底下的檔)。」

不對齊共 4 條,其中 major 2 條

⚠ 交編排者:語言表本身是否算「第二種做法」,我判不準。專案原本沒有以語言為鍵的單一來源,只有散落的幾張表,所以「收成一張」方向合理。我把 major 限定在「新表跟舊來源並存、不取代也不衍生」這一點,是否維持 major 請你裁。
