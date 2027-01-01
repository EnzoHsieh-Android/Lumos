severity: major

先講結論:照稿子接上後,新專案的功能分支大致走得通。斷點在既有專案升級、主線直推,以及雲端紅了之後照訊息做的那幾步。

實跑範圍:`--choice-ci` 還沒實作,所以我用小型 C# 專案,直接叫現有的 `_choice_push_round` 模擬雲端。工具庫只取 `configs` 與 `skills`,`LUMOS_HOME` 指過去。中途一個含本機推送的指令被席位掛鉤擋下,改成直接複製專案,沒有做任何推送。

### F1 健檢給的可貼步驟,貼進既有流程跑不起來
severity: major
blocking: 是
引句:「貼的內容跟範本同一份,有測試比對。」
file: `configs/new-project/ci/tail.yml:1`、`configs/new-project/ci/head.yml:41`

- **證據**:尾段各步用的是 `"$FROM..$GITHUB_SHA"`,`$FROM` 只由 head.yml 的「決定從哪一版比起」那步寫進環境。稿子說兩步照尾段其他步驟的寫法,可貼內容又跟範本同一份。
- **實跑**:`$FROM` 空的時候,範圍是 `..<sha>`,結果是「沒查成·環境:範圍 ..f204… 不是 A..B → 照這句修好範圍再推(遠端紀錄舊了就先 git fetch)」。
- **會怎樣**:
  - 不是 `lumos init` 產的流程,沒有 `$FROM`、Python 3.14、`fetch-depth: 0`,貼完一定紅,訊息還叫人 `git fetch`。
  - 舊版 init 產的流程有 `$FROM`,但「決定起點那一步補上遠端預設分支的紀錄」是改在 head,不在貼的內容裡。只讀程式推得:預設分支叫 `develop` 之類時找不到主線,新分支會從空樹掃整個歷史。
- **最小修法**:可貼步驟要自成一段(自己算範圍、補 `origin/HEAD`、寫明 checkout 與 Python 的要求),先例是 `_REVIEW_CI_STEP` 和 `_DRIFT_CI_STEP`(`scripts/lumos:90469-90510`)。S9 加一題:把印出的內容貼進沒有 `$FROM` 的流程也要跑得起來。

### F2 直接推主線時,「沒補會紅」不成立,下一次推送就綠了
severity: major
blocking: 是
引句:「這些沒補會紅;補好、提交、再推就會綠」
file: `scripts/lumos:112163`

- **證據**(只讀程式與稿子規則):主線只看舊值之後的行。略過那次推送會紅,之後任何一次推送的範圍都不含那幾行,什麼都沒補也會綠。新專案範本是 `on: push`,單人直接推 main 是常態。
- **照訊息補也會卡**:在 main 上跑 `lumos choice-kill` 或 `lint-waive choice:` 不帶 `--diff`,`_choice_range` 會回「目前分支 main 就是主線」。稿子沒要求雲端訊息印出 `--diff <舊>..<新>`。
- **會怎樣**:本機訊息說「整條分支」「沒補會紅」,對主線兩句都不對。紅燈被下一個無關提交蓋掉,跟「本機沒查到的一定有地方查到」的目標不合。
- **最小修法**:主線另一套說法(下一次推送不會再看這幾行),兩邊訊息都印帶 `--diff` 的指令。要真的守住,主線的起點得改成不只看這一次舊值,例如從上一次綠的提交算;不做就寫進〈不做〉。

### F3 雲端紅在時間或環境上時,印的出路是本機推送用的,照做沒用
severity: major
blocking: 是
引句:「收尾建議改成雲端的說法:在本機補好、提交、再推;不建議單次略過。」
file: `scripts/lumos:118544`、`scripts/lumos:118464`、`scripts/lumos:118713`

- **證據**(只讀程式):稿子只把六處「走單次略過」收進一支函式。其他只適用本機的句子還在:
  - 「分幾次推(每次只看新推的部分),或等機器閒一點再推」:雲端看整條分支,分幾次推完全沒用;這類又不收逐檔放行,等於沒路走。
  - 「重跑 lumos 的安裝(install.sh)」
  - 「改在終端機推」
  - 「brew install ast-grep」
- **連帶**:兩步「前面紅了也照跑」。拿規則檔那步失敗後,補查會接著紅在「型錄不在,重跑 install.sh」,把真正原因蓋在上一步。
- **最小修法**:出路說法那支函式要涵蓋所有場合相依的句子,不只略過那幾句。「整批時間用完」在雲端要給走得通的出路。補查那步在拿規則檔失敗時不跑,或直接講「看上一步」。加一題:`site="ci"` 的輸出不含「分幾次推」「install.sh」「終端機推」。

### F4 本機訊息叫人去看健檢,有些專案健檢什麼都不印
severity: major
blocking: 是
引句:「「這個專案的雲端沒接這一道,不會替你擋」,並指到健檢。」
file: `scripts/lumos:90524`

- **證據**:S9 的條件是「宣告了平台、有流程檔而沒有補查」。沒有任何流程檔的既有專案、用非 GitHub 雲端的專案,健檢都不印。現有同型函式 `_codeloop_ci_doctor_lines` 也是沒 yml 就回空。
- **會怎樣**:使用者照訊息跑 `lumos doctor`,找不到任何相關行。〈不做〉說「非 GitHub 的雲端平台只給指令」,但稿子沒寫這個指令印在哪。
- **最小修法**:沒接的訊息直接附那一行指令;健檢在宣告了平台、沒有 GitHub 流程檔時也印一行指令。

### F5 檢查總表不知道有補查這一步
severity: minor
blocking: 否
引句:「既有專案由健檢給可以貼的步驟。」
file: `scripts/new_project.py:497`

`_CI_STEPS` 只有五步,`_ci_state` 靠它判「雲端檔缺哪幾步」。不加的話,宣告了平台卻沒接補查的專案,`lumos enforcement` 照樣列不出缺這一步(只讀程式)。最小修法:有宣告平台時把 `--choice-ci` 併進比對,家是 [[Systems/專案檢查總表]]。

### F6 會過期但稿子沒列的說明
severity: minor
blocking: 否
引句:「開頭那句「只在本機查」的清單跟著改」
file: `README.en.md:407`

- `README.en.md:407` 寫「CI does not run this check」;中文 README 對應段落要一起看(我沒找到對應句)。
- `skills/lumos-project-notes/commands/07-安裝維運.md:8` 寫「`tail` 是五道檢查」。
- `skills/lumos-project-notes/commands/06-代碼審與推送.md:33`、`skills/csharp-idioms/choice-points.md:72`、`skills/swift-idioms/choice-points.md:70`、`skills/lumos-code-loop/choice-points.md` 寫略過後「本機之後不會再看」,沒提雲端。
- `docs/指令參考.md` 要確認有沒有 `code-loop check` 的旗標清單要補。
- `scripts/lumos_tests/test_choice_checked.py:675,687` 釘著舊句「雲端這道還沒接上」。實作時會紅,要改預期值,稿子宜寫明。

最小修法:在〈接線〉列出這份清單。

### F7 流程檔比 lumos 新時,紅的訊息沒講要 `lumos update`
severity: minor
blocking: 否
引句:「專案的 lumos 比流程檔舊時不認得新旗標,那一步紅;先 `lumos update`。」
file: `scripts/lumos:64594`

實跑現在這一版:`code-loop check --choice-ci` 印「擋下:不認得這幾個參數:--choice-ci。看用法: lumos --help」,沒提更新。舊 lumos 改不了,只能由流程步驟自己判。最小修法:拿規則檔那步先確認專案的 `scripts/lumos` 認得 `--choice-ci`,不認得就印「先 lumos update」。

## 看過沒問題的
- **只取 `configs` 與 `skills` 夠不夠**:實跑走過型錄、規則包、對照樣本與掃描,停在預期的「帳不在」,沒有缺檔。
- **專案裡的 lumos 會不會忽略 `LUMOS_HOME`**:裝進專案的檔沒有 `skills/lumos-project-notes`,`_kt_toolchain_root` 會走 `LUMOS_HOME`。
- **功能分支紅了,本機補得到嗎**:`choice-kill` 與放行的預設範圍是從主線分岔點算,已推過的行仍在範圍內(只讀程式)。
- **`scripts/merge_pr.py`**:它重跑 gates 工作的原文。Lumos 自己沒宣告這三種平台,新步驟只要照現有的 `env:` 寫法、不用新的現成動作就相容(只讀程式)。
- **CI 總結 `all-green`**:加的是 gates 工作裡的一步,不是新工作,總結名單不用改。
- **合併請求與標籤的範圍**:沿用 `_push_range_start` 和標籤判法,我沒找到另一個斷點(只讀程式)。
- **`git status` 多出的檔**:我的模擬用推送場合跑,才寫了帳,不代表稿子的雲端場合會寫。
- **[[Systems/規格閘]]**:「查不成就擋、只讀被推版本」那幾條合約,稿子沿用同一支判定,不牴觸。回報上限抽法的事故也有稿子〈實務隱患〉交代。其餘事故(參數化測試、共用索引解構、語法樹挑壞法)不受影響。
- **[[Systems/專案檢查總表]]**:「不說已生效」那條規則不受影響;要改的只有 F5 的步驟比對。

我沒改 repo 的任何檔,也沒讀別席報告或前掃紀錄。自己的暫存目錄 `/tmp/lumos-seat-work/選擇點雲端補查/整合-sonnet` 已刪。
