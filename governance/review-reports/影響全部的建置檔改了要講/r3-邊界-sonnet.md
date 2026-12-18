severity: minor

整份已逐節讀完。我把預期值表新增的列照十步逐列推了一遍。做法是在臨時目錄用 `scripts/lumos` 的 `_gradle_module_of`、`_e2e_uncovered_modules`、`_gradle_dir_prefixes` 搭一份照字面寫的原型。原型的結果是下面幾列答案都和表一致:

- 65 層的 `x.gradle`、70 層的模組檔。
- 設定檔這次才新增或被刪。
- `buildSrc` 沒有建置檔且只刪一支檔。
- `app_dirs` 列了 `buildSrc` 裡一支檔的兩列。
- `platform/` 那列。
- `tools` 與 `tools/gen/` 兩列。
- 只改 git 根 `README.md` 那列。

我也驗了既有測試 `t_e2e_gate_uncovered_module` 的每一列,新規則下結果都沒變,S6 成立。沒找到會漏擋、或表上答案推不出來的 major。以下四條都是實作與測試時會碰到的缺口。

b1 〈推送前判定〉第 3 步:`buildSrc` 的由外到內掃描沒有層數上限
severity: minor
blocking: 否。只有路徑深到幾萬層才會爆,而且深到那種程度的路徑在工作樹裡也建不出來,實作者不會因此做出壞系統。
引句:「對每支在提交裡存在的檔,由外到內看路徑的每一段(最後一段不看),正好叫 `buildSrc` 而且它的上一層是 git 根或已經是建置根」
- 問題:這一步掃路徑「每一段」,沒有套用 `E2E_PATH_DEPTH_MAX`。其他地方(`_gradle_dir_prefixes`、`_e2e_prefixes`)都限制在 64 層,`_e2e_prefixes` 的說明還寫著深一萬層時逐層 join 整串是平方工作量。
- 具體輸入:路徑 `buildSrc/buildSrc/…/X.kt`,`buildSrc` 連續重複 N 層。每層的上一層都已是建置根,所以每層都要組出整串前綴並放進 `roots`。
- 我量到的結果:N=10000 約 1.5 秒,N=20000 約 6 秒,集合裡的字串總長是平方級,N=20000 時約 1.6GB。
- 建議:這一步也只看前 64 段。超過 64 層的建置根反正不會被 `_gradle_root_of` 與 `_gradle_module_of` 比到,限制後答案不變。

b2 預期值表 S2 第 177 列與第 171 列:沒說怎麼量,而且量法跟第 1 步字面對不上
severity: minor
blocking: 否。只是四支新測試的斷言寫不出來,實作本身不會出錯。
引句:「擋;`uncovered_build_files` 有 1201 支;那道裡 `_gradle_tree_present` 只被呼叫一次」
引句:「不擋,不用驗;那道沒有列提交樹」
- 第 1 步寫「路徑是空的直接回空集合、不問 git」,意思是 README 那一列照樣會呼叫 `_gradle_tree_present`,只是傳空清單。
- 所以第 177 列「沒有列提交樹」不能用呼叫次數量,必須量 `_ls_tree_items` 或 git 的呼叫次數。表和〈效能〉都只提了 `_gradle_tree_present` 的呼叫次數,第 177 列的量法沒寫。
- 第 171 列也有同樣問題:`_gradle_tree_present` 只呼叫一次,不等於 `ls-tree` 只跑一次,因為函式內部可能先查候選再列整棵樹。
- 建議:兩列都寫成「`_ls_tree_items` 呼叫次數 = 1」和「= 0」。

b3 〈不做〉第三條與第 10 步、表第 165、172 列互相矛盾
severity: minor
blocking: 否。第 10 步和表的答案是明確的,實作者照它們做就好。
引句:「不管建置類檔名以外、不屬於任何模組的檔(說明檔、CI 設定、`gradlew` 腳本、相依驗證檔):照舊不出聲。」
- 對 `android/` 底下只有設定檔、沒有建置檔的帶 App 建置根,`android/gradlew`、`android/gradle/verification-metadata.xml` 現在歸模組 `android`,會被擋。
- 這和第 10 步以及表第 172 列(`android/README.md` 被擋)是同一種情況。這句「照舊不出聲」只在 git 根成立。
- 建議:這句加上「git 根底下的」。第 10 步與〈回退〉也要一併列出 `gradlew` 與驗證檔。

b4 預期值表:幾個邊界與換成符號連結的行為有寫在規則裡,但表上沒有列
severity: minor
blocking: 否。原型驗過這幾種輸入,規則文字都推得出確定答案;缺的只是釘住答案的測試列。
引句:「由外到內,兩層都是建置根」
- 路徑正好 64 層資料夾(64 個斜線):`_gradle_dir_prefixes` 在這裡從 `pres[:-1]` 換成 `pres`,實測 63、64、65 層各回 63、64、64 個前綴。表上只有 65 與 70 層,實作者在 64 這一格寫錯不會有測試變紅。這一格也剛好是 `_e2e_relpath_err` 拒收 `non_app_dirs` 的起點,所以必須列。
- 設定檔從一般檔變符號連結:只有 `gradle.properties` 有列(第 160 列)。第 3 步寫了「換成符號連結的不算建置根」,但表上沒有設定檔那一列。
- `buildSrc` 是符號連結或子模組:規則上不是建置根、改動會判成不出聲。
- `build-logic/buildSrc/X.kt` 搭配 `non_app_dirs: build-logic`:依「一項只管到下一個模組資料夾」不免除,表上沒有這一列。這個版型很常見,而且是 `non_app_dirs` 寫法的典型陷阱,值得列。
- `buildSrc` 的上一層是不帶 App 的建置根、以及 `a/buildSrc/b/buildSrc/X.kt` 兩種。
- 兩類同時擋下時,「接下來」那段的「主線已經把它列進設定」會不會印兩次:第 203 列只約束了原因句。

**逐類實務隱患**
- 併發:無。判定只讀被推送提交的樹與設定,不依賴工作目錄,也不寫共享狀態。
- 效能:每個資料夾要問的名字從 2 個變 4 個,再加候選檔自己。超過 `GRADLE_SPEC_MAX` 就改列整棵樹,上限寫得清楚,〈效能〉的估算成立。唯一的例外是 b1。
- 資源:同 b1。其餘集合大小受 64 層截斷限制。
- 回滾:無新的資料格式,整個提交 revert 即可。升版後舊分支被多擋一次的副作用〈回退〉已寫。

**固定席逐條判**
- `Systems/gradle模組認法`:`_gradle_module_of` 不改,`_gradle_build_dirs_at` 抽成呼叫 `_gradle_tree_present` 後行為不變。它的另一個呼叫端(新增告警閘摘要)和既有測試的候選數量與逾時斷言都不受影響。這份計劃自己的〈同步清單〉已涵蓋「不解析 settings 檔」那句與「凡有建置檔的資料夾都算模組」那條 WHY 要改的部分,不影響其合約。
- `Systems/android-e2e-acceptance`:第 93 行那條 WHY(沒涵蓋就擋、`non_app_dirs` 一項只管到下一個建置檔資料夾、`non_app_dirs` 不進指紋)全部保留。新增的只是多擋一類,沒有放寬。其「代價」裡 `buildSrc` 的說法要改,計劃已列入同步。
- `Issues/多模組專案設定只列一個模組時別的模組安靜漏掉`:這份計劃補的正是它留下的「根目錄 Gradle 檔改了判不用驗」那一項,方向一致,不影響。

最嚴重 severity 是 minor,blocking 共 0 條。
