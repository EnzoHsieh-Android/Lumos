severity: major

這份計劃整體沿用 Kotlin 的骨架。分級目錄、`sgconfig*.yml`、`samples/bad|good/<規則>/`、`lint.json` 白名單接法、`MSG_MAX=120` 都照既有做法。但有一處「第二種做法」(Q3 第 1 條)。另有四處命名或輸出寫法不一致。

**Q1 分層與依賴方向:大致對齊,未見跨層直呼**
- 新 `csharp/check.py` 只讀型錄檔與 `SKILL.md`,只經測試被呼叫。這跟 Kotlin 的自檢程式一樣,Kotlin 的 check.py 也不被 lumos 指令或 CI 直接呼叫。
  - file: `configs/ast-grep/kotlin-android/check.py:21`、`configs/ast-grep/kotlin-android/check.py:2272`
- 回合結束的接法不改鉤子與白名單,只在消費專案的 `lint.json` 加 `cs` 鍵。這跟 Android 同一條路,沒有新增 lumos 內部函式,也沒有跨層。
  - file: `scripts/lumos:46191`(`_lint_wt_allow`)、`scripts/lumos:46275`(`_lint_wt_cfg_inside`)
- 計劃新增的 `skill_problems` 會讓 `check.py` 去讀 `SKILL.md`,Kotlin 的 `check.py` 不讀技能檔(grep `SKILL.md` 零筆)。這是新的資料依賴,但只讀、方向跟型錄一致,我不算它是跨層。
- 樣本排除沿用 `_RULEPACK_SAMPLE_RE`,計劃不再改它,只加守衛測試。
  - file: `scripts/lumos:84516`(`_choice_lang_exts`)

**Q2 命名與錯誤處理:大致對齊,有兩處不對齊**
- 對齊的部分:id 前綴、`[型錄代號]` 開頭、`MSG_MAX=120`、沒裝 ast-grep 時非零結束,都跟 Kotlin 同一型。
  - file: `configs/ast-grep/kotlin-android/check.py:2028-2040`
- 不對齊一:`message_problems` 少了「目錄對應嚴重度」這道檢查,Kotlin 有。
  - file: `configs/ast-grep/kotlin-android/check.py:30` 的 `_DIR_SEVERITY`
  - file: `configs/ast-grep/kotlin-android/check.py:2032-2033`
  - 計劃的 PRIOR-ART 只說明了分號與「改用/改成」兩處刻意不同,這一道沒提。
  - Kotlin 規則包筆記寫了「rules/ 的 warning 也會擋,推送前擋不擋看目錄不看等級」。C# 包沒有這道檢查,`rules-review/` 放進 `warning` 級規則不會被自檢攔下。
- 不對齊二:型錄代號分成兩個系統,而且都不是 Kotlin 的主題前綴。
  - file: `skills/kotlin-idioms/checks-catalog.md:152`(`## API ...`)、`skills/kotlin-idioms/checks-catalog.md:278`(`## CO ...`)
  - Kotlin 用主題前綴,如 `[API-12]`。
  - C# 的選擇點用 `CS-n`,告警用新的 `SGC-n`。
  - 計劃已在範圍 2 說明理由(避開 `CS-`、`CA-`),結構上算對,我只當命名差異,不獨立列。

**Q3 第二種做法:有一條 major,兩條 minor**
- 另寫一支 C# 專屬的 `check.py`:計劃另立 `configs/ast-grep/csharp/check.py`,自帶 `message_problems`、`MSG_MAX`、樣本好壞例檢查、型錄比對。
  - 既有的 C# 做法是共用 `kotlin-android/check.py`,用 `--choice-pack` 把 C# 的資料從命令列傳進去。
    - file: `configs/ast-grep/kotlin-android/check.py:2272`
    - file: `configs/ast-grep/kotlin-android/check.py:2288-2290`
  - 家筆記更明寫否決過另寫:`WHY:...[不選:替 C# 另寫一支自檢程式;...]`,原因是詞表兩語言共用,另抄一份會變成兩套實作。
    - file: `docs/lumos-toolchain-knowledge/Systems/csharp規則包.md:34`
  - 新 `check.py` 又去讀同一份 `skills/csharp-idioms/checks-catalog.md`,另長一套〈告警型錄〉的讀法。於是同一支型錄檔有兩支程式、兩種節格式在驗。
  - 計劃的 PRIOR-ART 列了三處「刻意不同」,沒有一條講為什麼不擴充現有 `check.py` 的參數模式。
  - 「零依賴」不構成理由,Kotlin 的自檢也零依賴。
  - 判 major:之後接手的人要在「C# 自檢走共用 `--choice-pack`」與「C# 自檢走自己的 `check.py`」之間猜。
- 好例已知誤報的檔名前綴:計劃另立 `known-fp-`(語意是「一定被停放級命中」)。
  - Kotlin 已有同概念的 `review-fp-`,註解明寫涵蓋「語意覆核級或不接閘規則已知會誤報」,不接閘就是停放級。
    - file: `configs/ast-grep/kotlin-android/check.py:32`
    - file: `configs/ast-grep/kotlin-android/check.py:2143`、`configs/ast-grep/kotlin-android/check.py:2210`
  - 計劃有給理由(誤報修好了要叫人改名),所以只判 minor。
  - 同一個概念在兩個包用兩個前綴,是詞彙分叉。
- 規則檔粒度:C# 包「一條規則一個檔、id 等於檔名」。
  - Kotlin 的 `rules/` 與 `rules-unwired/` 都按主題分檔(`api.yml`、`coroutines.yml` 等)。
  - 同語言的第 2 層 `csharp-choice/rules-choice` 也是按主題分檔(`aor.yml`、`api.yml`)。
  - 計劃已披露並給理由(好比對、好改壞),所以只判 minor。
  - 同一個 C# 之下有兩種檔案粒度。
- 與 `lint.json` 或 `lint-project.json` 的接法:沒有重疊。`lint.json` 的 `cs` 是「只收到改動檔」的命令,`lint-project.json` 是整專案建置。計劃在範圍 5 已寫明「不是下一節那支 `lint-project.json`」,對齊既有分工。
  - file: `skills/csharp-idioms/SKILL.md:125`、`skills/csharp-idioms/SKILL.md:157`

**Q4 落點:大致合理,有一處責任範圍沒跟著改**
- 寫進既有的 `Systems/csharp規則包`,不另開節點,這跟 Kotlin 一篇管選擇點加告警的前例一致,合理。
- `Systems/csharp規則包` 的 `responsibility` 寫的是「負責 C# 選擇點的 ast-grep 規則包…;不負責型錄自檢程式本身(在 kotlin規則包)」。計劃卻要把告警規則、新的 `check.py` 與三份設定檔 append 進它的 `about_code`,範圍 6 沒提更新 `responsibility`。
  - file: `docs/lumos-toolchain-knowledge/Systems/csharp規則包.md:6`
  - file: `docs/lumos-toolchain-knowledge/Systems/kotlin規則包.md:6`
  - 結果是一篇節點宣稱「不負責自檢程式」,卻掛了另一支 C# 自檢程式。
- 其他落點:
  - `回合結束寫法檢查` 加一行 SEE,對這篇(管 2 支檔、有負責範圍)合理。
  - `kotlin規則包` 改一行過時描述,合理。
  - `linter精選目錄` 加一行 C# 範本,比照 Kotlin 範本所在的那篇,合理。它沒寫負責範圍是既有狀態,不是這份計劃造成的。
    - file: `docs/lumos-toolchain-knowledge/Systems/linter精選目錄.md:212`
- 派工詞附的「落點現況」說會談目錄還沒有 `Systems/csharp規則包`。我讀的 l4 repo 裡已經有這篇(`status: doing`),所以按已存在判。

severity: major
blocking: 是
引句:「蓋 `configs/ast-grep/csharp`(新增)(告警規則、自己的 `check.py`)」
(Q3 第 1 條:另寫 C# 專屬自檢程式,與既有共用做法並存,且沒說理由。)

severity: minor
blocking: 否
引句:「這裡用 `known-fp-` 並要求一定被停放級命中」
(Q3 第 2 條:同概念在 Kotlin 已有 `review-fp-`,另立前綴。)

severity: minor
blocking: 否
引句:「這裡一條規則一個檔、id 等於檔名」
(Q3 第 3 條:規則檔粒度與 Kotlin 包和同語言的 `csharp-choice` 都不同,已披露。)

severity: minor
blocking: 否
引句:「補丁 `check.py` 的 `message_problems` 只查 id 唯一、前綴 `cs-`、檔名等於 id、開頭有型錄代號、長度」
(Q2 不對齊一:缺 Kotlin 的目錄與嚴重度對應檢查,PRIOR-ART 沒披露。)

severity: minor
blocking: 否
引句:「用 `lumos append` 把第 4 層的新檔加進 `about_code`」
(Q4:追加進 `Systems/csharp規則包`,但範圍 6 沒同步更新它「不負責自檢程式」的 `responsibility`。)

不對齊共 5 條,其中 major 1 條

未標 ⚠ 的理由:第 1 條 major 有明確對照。既有的 C# 慣例(共用 `--choice-pack`)與 Kotlin 告警包自帶 `check.py` 這兩種做法確實並存。但計劃沒有講為什麼選後者,所以我不當成「既有做法本身不一致」,直接判 major。編排者若認為 Kotlin 前例本身就允許每個語言的告警包各帶一支 `check.py`,可以改裁成 minor。

沒有建立或刪除任何臨時目錄,也沒有動 repo 裡的檔案。
