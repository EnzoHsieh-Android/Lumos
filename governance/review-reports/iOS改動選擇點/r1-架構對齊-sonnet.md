severity: major

## F1 建置資料夾改由轉接指令看資料夾長相判斷,沒用既有的傳值做法
severity: major
blocking: 是,跨層猜測另一層的內部結構,而且另立第二種傳值方式
引句:「資料夾結構由 `_isolated_worktree` 旁邊一支小函式判」
- **既有做法:** 每次跑測試的專用暫存夾,由開樹的那一層決定,再用環境變數交給子程序。
  - 語言表的 `run_env` 用值 `None` 表示開跑時填入:file: `scripts/lumos:106492`(`VSTestResultsDirectory`)
  - 填值在 file: `scripts/lumos:36071` 起的 `_cs_trx_run`
  - 暫存夾來自 `wt.scratch`,收尾整個刪:file: `scripts/lumos:35633`、`scripts/lumos:36681`
- **照計劃做的結果:** `cmd_xcodebuild_test` 要反推工作樹的前綴與 `parent/wt` 結構。
  - `_isolated_worktree` 還被別的前綴與呼叫端用。
  - 日後改結構或前綴,這個判斷會悄悄失效,建置資料夾又開始留在使用者目錄。
  - 長得像的一般資料夾也可能被認錯。
- **建議:**
  - 引擎開樹後,經 `_kill_run` 的 `extra_env` 傳一個指向 `wt.scratch` 底下的變數。轉接指令只讀變數,使用者給的 `-derivedDataPath` 仍優先。
  - S11 要涵蓋 guard kill 等所有開隔離樹的路徑,所以傳值要放在共用執行核心,不能只放在選擇點那條。

## F2 壞法時限與只跑一份另寫一套,用平台名與副檔名寫死
severity: major
blocking: 是,同一件事引入第二種做法,且語言差異沒進語言表
引句:「`swift-xctest` 平台再跟同一棵隔離樹量過最久的基準取大。」
- **既有做法:** 時限要把含冷編譯的耗時算進下限,已經有 `_choice_cs_mut_timeout(b_elapsed, floor, warm, remaining)`,file: `scripts/lumos:36291`。
  - 它還會跟剩下的總時限取小,被壓小而逾時的記成沒跑。
- **計劃的做法:** Swift 走 `cr is None` 那條路(file: `scripts/lumos:36774`),在裡面依平台名再疊一套最久基準,也沒有剩餘時限的上限。
- **語言差異:** 既有都寫成語言表欄位,例如 `warmup`、`coverage`、`compile_batch`(file: `scripts/lumos:106493` 一帶)。
  - 計劃的時限用 `swift-xctest` 判。
  - 只跑一份用「有 Swift 壞法」判(S10)。
  - 語言表那一列沒列出這兩個能力。
- **建議:**
  - 語言表加兩欄,例如「時限下限含最久基準」與「不可同時多份」,核心與 `_choice_shard_plan`(file: `scripts/lumos:110495`)只查欄位。
  - 時限沿用同一支算式,把最久基準當作 `warm` 傳入。要不要套剩餘時限,在計劃裡寫明。

## F3 `+=`、`-=` 的字串排除放進規則檔,既有型別前提本來就做得到
severity: major
blocking: 是,同一個型別前提分成語言表與規則檔兩處判
引句:「`+=`、`-=` 右邊直接是字串或陣列字面值的,在規則檔裡排除」
- **既有做法:** `_choice_excluded` 對「運算元是字串」的列,直接檢查命中的 `$A`、`$B`,跟運算子是什麼無關,file: `scripts/lumos:105266`。
  - 只有「串接鏈」那部分(`_choice_str_chains`,file: `scripts/lumos:105291`)限定 `+`。
- **計劃的前提不完整:** 同一節已經決定讓語言表提供字串開頭字元(`#"` 與 `[`)。因此 `+=`、`-=` 那幾列只要在型錄填同一個型別前提,就會被排除。
- **照字面實作:** 字串與陣列字面值的判法有兩份,日後語言表加一種開頭字元,規則檔不會跟著改,`+=` 會挑到編不過的壞法。
- **建議:** 刪掉規則檔排除,改成型錄那一列標「運算元是字串」。

## F4 Swift 編不過樣式沒說放哪,且照抄一份轉接指令的樣式
severity: minor
blocking: 否,行為大致一致,屬落點與一致性
引句:「判法與轉接指令的 `_XCT_COMPILE_RE` 一致」
- **既有位置有兩處:**
  - 全域的 `_KILL_COMPILE_RE`,file: `scripts/lumos:35768`
  - 語言表每列的 `compile_err_re` 與 `keep_re`
- **計劃沒寫:** 加在哪一處,也沒寫 Swift 那一列這兩欄填什麼。
- **兩份會漂:** 轉接指令另外排除 `Package.swift`(file: `scripts/lumos:90197`),只寫「行首路徑.swift:行:欄」會漏掉這條。
- **建議:** 寫明共用同一個樣式常數與 `Package.swift` 排除,並寫明兩欄的值。⚠ 若實作成第二份獨立樣式,應視為更重的問題。

## F5 樣本自檢沒寫沿用既有的自檢程式
severity: minor
blocking: 否,文件精度
引句:「Swift 的壞法表、乾節點表與語法樹規則包,含樣本自檢。」
- **既有做法:** 選擇點讀表與樣本自檢只有一套。Kotlin 以外的語言走 `check.py --choice-pack`,語言的值全由命令列給,file: `configs/ast-grep/kotlin-android/check.py:2360`。
- **建議:** 計劃寫明 Swift 走 `--choice-pack`,並寫出語言表的 `first_cand`、`first_required`、`import_free` 三欄取值。比較列的「先挑邊界」要靠這幾欄。

## 四問

**1. 分層與依賴方向:部分不一致。**
- 語言表加一列、型錄放寫法技能、規則包放 `configs/ast-grep/<語言>-choice/`,都跟 C# 一樣。
- 不一致的是轉接指令自己判斷是否在隔離工作樹(F1),以及殺傷力核心依平台名分支(F2)。

**2. 命名與錯誤處理:一致。**
- `SW-`、`SA-` 前綴對照 `CS-`、`CA-`;`LUMOS_CHOICE_SINCE_SWIFT` 對照 C# 版(file: `scripts/lumos:106436` 起的語言表)。
- 轉接指令紅燈多印一行,跟它綠燈時印支數同一路子(`cmd_xcodebuild_test`,file: `scripts/lumos:90352` 起)。
- 只跑一份並印原因,跟 `_choice_shard_plan` 既有寫法一致。

**3. 有沒有第二種做法:有。**
- 傳值方式(F1)、時限與語言差異寫法(F2)、型別前提(F3)、編譯錯誤樣式(F4)。
- 原地換字做成語言表的編輯參數,自動產生檔沿用 `generated` 欄,都跟既有一致。

**4. `lands_in` 落點:合理,不必另開。**
- 跟 [[Projects/CSharp選擇點回指_計劃]] 的落法相同:引擎落在 規格閘 與 guard-kill,轉接指令有自己那篇。
- `Systems/swift規則包` 的負責範圍目前只寫告警規則包。實作時要擴寫到選擇點型錄與規則包,並把 `configs/ast-grep/swift-choice/` 列進它的 `about_code`。
- 自檢程式仍歸 `Systems/kotlin規則包`。

臨時目錄已刪除;沒有跑 xcodebuild,也沒有改動 repo。

總結:最嚴重等級 major;blocking 3 條(F1、F2、F3),另 2 條 minor。
