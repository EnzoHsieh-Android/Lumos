severity: minor

這一席讀完整份凍結審材(r2-snapshot.md)。〈名詞〉三條建置根的判法、〈推送前判定〉九步、S2、S3、S7 都對著 `scripts/lumos` 與測試總檔逐步走過。核心判法我沒找到會做出錯行為的洞。找到的都是同步清單、測試相容、精度與可量測性的問題。

### g1 同步清單的「七處」數錯
severity: minor
blocking: 否。數字不影響實作做什麼,只影響 S5 逐項核對時會少核一處。
- 位置:預期值表 S5 那列,與〈同步清單〉。
- 引句:「逐項打開〈同步清單〉列的七處」
- 問題:〈同步清單〉實際列了八項:android-e2e-acceptance、gradle模組認法、Issue、Android端到端驗收_計劃、多模組設定漏列模組要講_計劃、總路線、skill、指令參考與 README。
- 佐證:機械檢查只查引用存在性與模糊措辭,查不到數字對不對。

### g2 同步清單的 README 搜尋詞找不到英文版
severity: minor
blocking: 否。實作者會看到清單寫了 README,只是搜尋詞漏掉英文那份。
- 位置:〈同步清單〉最後一項。
- 引句:「指令參考與 README 裡講這個缺口的句子」
- 問題:清單教人搜「根目錄」「non_app_dirs」「建置邏輯」三個詞,中文詞搜不到 README.en.md。
- 佐證:
  - file: `README.md:547` 寫「還漏的是不屬於任何模組的檔(專案根目錄的 Gradle 檔)…改了照樣判成不用驗、不出聲」,做完會變錯。
  - file: `README.en.md:547` 是同一句的英文版(「files that belong to no module (Gradle files in the project root)…silently」),也會變錯。
  - 建議清單直接點名這兩處。

### g3 既有測試最後一列會被新判定繞過,與 S6 的 [keeps] 衝突
severity: minor
blocking: 否。照字面實作的結果是測試紅,不是壞行為,但清單與 S6 都沒提。
- 位置:〈推送前判定〉第 1 步,與 S6。
- 問題:第 1 步用新的 `_gradle_tree_present` 取代原本那次查詢,閘不再呼叫 `_gradle_build_dirs_at`。
- 佐證:
  - file: `scripts/test_lumos.py:24237` 的最後一列把 `m2._gradle_build_dirs_at` 換成回 None 的函式,預期擋下且原因含「建置檔」。
  - 新閘不呼叫那支函式,那一列會改走真的 git,擋下的原因句變成模組那一段,不含「建置檔」,測試轉紅。
  - S6 要求 `t_e2e_gate_uncovered_module` 結果不變,卻沒說要改這一列的替身目標。
  - 該列要改成替身 `_gradle_tree_present` 或 `_ls_tree_items`,spec 該寫明。

### g4 `_gradle_tree_present` 沒交代候選為空時不問 git
severity: minor
blocking: 否。只影響只改了專案根層非建置檔的推送(例如 `README.md`),後果是多列一次整棵樹,不是判錯。
- 位置:〈推送前判定〉第 1 步。
- 問題:第 1 步說把「候選不多只查候選、太多列整棵樹」那一段搬進新函式,也說「資料夾不是空的才收」不帶,沒提「候選為空不問 git」。
- 佐證:
  - file: `scripts/lumos:95462` 與 `scripts/lumos:58394`:現有 `_gradle_build_dirs_at` 開頭 `if not dirs: return set()`,理由是空清單交給 `_ls_tree_items` 會列整棵樹(`if spec` 為假就不帶 pathspec)。
  - file: `scripts/test_lumos.py:22353` 守著「候選是空的不問 git」,但只守包裝函式。
  - 新閘的候選 = 上層資料夾 × 名字 + 建置類或 buildSrc 的檔自己。只改 `README.md` 時兩項都空,新函式若沒帶這道守門,閘會直接列整棵樹。
  - 建議在第 1 步補一句,並讓測試也守新函式。

### g5 候選數變兩倍、門檻沒動,〈效能〉節沒講
severity: minor
blocking: 否。
- 位置:〈效能〉與〈推送前判定〉第 1 步。
- 問題:每個資料夾要問的名字從 2 個(建置檔)變成 4 個(加兩個設定檔名),`GRADLE_SPEC_MAX = 1000` 不變。
- 佐證:
  - file: `scripts/lumos:95439` 與 `scripts/lumos:95468`。
  - 一次推送碰到約 250 個資料夾就會走列整棵樹,原本要約 500 個。
  - 列整棵樹的成本跟專案檔數成正比,吃 `_secev_git_left` 的截止時間;大 monorepo 逾時就擋,原因句沒有下一步。
  - 〈效能〉只寫「照既有規則」,沒講門檻實質減半。要不要同步調 `GRADLE_SPEC_MAX`,該寫一句。

### g6 沒有建置檔的 buildSrc 被部分刪檔時不出聲,〈不做〉只講了整個刪掉
severity: minor
blocking: 否。與既有「整個模組被刪認不出」同族,但範圍比〈不做〉寫的大。
- 位置:〈推送前判定〉第 3 步、S3 倒數第二列、〈不做〉第四條。
- 問題:buildSrc 是不是建置根,只看「提交裡存在的、這次被判到的檔」。只刪掉 buildSrc 裡一支原始碼(其他檔還在)時,被刪的檔不在 present,這個 buildSrc 不成為建置根,也沒有模組,所以不出聲。同一個 buildSrc 改任何一支檔卻會擋,兩者不一致。
- 佐證:
  - 〈不做〉只寫「整個被刪掉的模組或 `buildSrc`」,S3 只有「全部刪掉」那列。
  - 刪一支共用建置外掛的原始碼,實際上會讓每個模組的建置結果都變,這種部分刪檔該另記一筆缺口或在 Issue 寫明。

### g7 治理帳欄位命名與回頭條件的可量測性
severity: minor
blocking: 否。
- 位置:〈名詞〉判定結果的欄位、〈推送前判定〉第 8 步、RETIRE-IF、REVISIT。
- 問題一:既有「多類同時擋下」的欄位叫 `accept_classes`,新增的叫 `gate_classes`,兩個欄位並存,spec 沒說為什麼不共用或統一。
  - file: `scripts/lumos:104939` 只把 `accept_classes` 寫進治理帳。
  - 做法來源〈UI流程驗收句與檢查對照_計劃〉〈做法〉第 5 條確實存在,措辭是新增 `accept_classes`。
- 問題二:RETIRE-IF 與 REVISIT 都只數 `gate_code` 是 `uncovered-build-file` 的筆數,兩類同時擋下時 `gate_code` 記 `uncovered-module`,會少算,要改成也看 `gate_classes`。
- 問題三:RETIRE-IF 第二半(誤擋:擋下後被歸進免除清單的,連三個月多過歸進要驗的)沒有任何帳可算。`_codeloop_e2e_step` 只記指紋、提交、情境、`gate_code`,不記歸類結果。

### g8 S7 的前置條件與實驗專案現況對不上
severity: minor
blocking: 否。
- 位置:S7 條款與預期值表 S7 那列。
- 問題:S7 寫「那個專案的 `non_app_dirs` 已列 `build-logic` 時是不擋」,好像實驗專案已有 e2e 設定。
- 佐證:
  - file: `/Users/enzo/harness/lumos-android-lab-multimodule` 沒有 `.lumos/` 目錄,沒有 `macrobench.json`,沒有 e2e 段。
  - `…-s9` 副本只有 `.lumos/config.json`。
  - 結構上三支檔都在(`build-logic/settings.gradle.kts`、`gradle/libs.versions.toml`、`gradle/wrapper/gradle-wrapper.properties`),但跑 `android-e2e check` 前要先在暫時分支補一份 e2e 設定(`app_dirs`、`flows`、`apk` 等),spec 沒寫怎麼補。

### g9 同步清單沒列到、做完會變成過時說法的既有句子
severity: minor
blocking: 否。這些都是「凡有建置檔的資料夾才算模組」的說法,新規則只是讓閘看到的模組資料夾多了一類,不是讓它們變成錯的判斷。
- file: `docs/lumos-toolchain-knowledge/Systems/gradle模組認法.md:15`,WHY 的〔代價〕寫「凡有建置檔的資料夾都算模組,含 buildSrc…」。
- file: `docs/lumos-toolchain-knowledge/Systems/gradle模組認法.md:17`,WHY 寫「候選是空的不問 git…候選超過 1000 個或總長超過 100000 位元組才列整棵樹」,綁 `t_gradle_module_of`。〈同步清單〉只說「補」新函式,沒說改這兩行既有句。
- file: `docs/lumos-toolchain-knowledge/Projects/多模組設定漏列模組要講_計劃.md:86` 與 `:212`,「凡是有建置檔的資料夾都算模組」。清單只列了〈不做〉、守衛面第 ② 項和撤除條件,沒列這兩處。
- file: `scripts/lumos:55858`,新增告警閘的 `report_only_modules` 用 `_gradle_build_dirs_at` 認模組。沒有建置檔的 buildSrc 在那邊沒有模組,在實機驗收那邊算模組。spec 也沒說兩處口徑不同是否可以。
- 〈名詞〉的「模組」定義是「自己有建置檔的資料夾」,S3 卻有 `uncovered_modules` 含沒有建置檔的 `buildSrc`,字面上互相矛盾(〈名詞〉另有「模組資料夾」一詞)。

### g10 同步清單裡兩處說法對不上原文
severity: minor
blocking: 否。
- file: `docs/lumos-toolchain-knowledge/Issues/多模組專案設定只列一個模組時別的模組安靜漏掉.md:55`。清單說 Issue「撤除條件裡數 `uncovered-module` 筆數的那句」,但這篇沒有撤除條件,只有一行 `REVISIT:2027-03-15`,提到「治理帳的 uncovered-module 擋下次數」。
- file: `docs/lumos-toolchain-knowledge/Projects/Android端到端驗收_計劃.md:165`。這句同時講「專案根目錄的 gradle 檔、版本目錄檔、根目錄的混淆設定」。改成現況時,gradle 檔與版本目錄檔要拿掉,混淆設定要留著(〈不做〉第三條照舊不管),清單沒提醒。

## 逐節結果
- 〈需求原話〉:已讀,無 finding。
  - 使用者 12-15 原話與授權原話,在 `Projects/選擇點與人裁依模組換指令_計劃.md:62` 等處逐字相同。
  - 總路線 `Projects/Android多模組支援總路線_計劃.md:28` 與 `:113` 的〈待使用者裁決〉第 2 件,跟差別說明對得上。
  - 差別說明沒有斷章,「擋下要人歸類」與「預設要求重驗」的差異講得準。
- 〈名詞〉、〈為什麼〉、〈現況〉:已讀,現況描述與 `scripts/lumos:59579` 的 `_e2e_gate_modules`、`scripts/lumos:59776` 的 `_e2e_gate_fps` 順序一致。扣掉 g9 的措辭矛盾,無其他 finding。
- 〈範圍〉、〈做法〉:已讀。
  - 〈做法〉第 1 到 9 步我對照 S2、S3 逐列走過,結論都跟表一致,沒有找到照字面實作會輸出錯誤行為的列。
  - 驗證過的幾列:`android/` 只有設定檔、`buildSrc/buildSrc`、`tools/buildSrc`、刪除/符號連結、`non_app_dirs` 逐檔與資料夾項。
  - 〈做法〉本體只有 g3、g4、g5、g6 這幾個精度問題。
- 〈擋下訊息〉:已讀。
  - 現有 `_cl_say_e2e_block` 與 `_cl_say_e2e_next`(`scripts/lumos:105593` 與 `:105620`)確實是互斥的 elif 鏈,spec 說要改成可同時印是對的。
  - 現有原因句不含「建置檔」三個字(見 g3)。
- 〈不變的幾處〉、〈效能〉、〈回退〉:已讀。扣掉 g5,無其他 finding。
- 〈實務隱患〉:已讀。扣掉 g7,無其他 finding。
- 〈不做〉:已讀。扣掉 g6,無其他 finding。
- 〈依據來源〉:已讀,無 finding。

## 實務隱患鏡頭
- 回滾路徑:無隱患。spec 的〈回退〉寫得完整。
  - 治理帳多出的擋下代碼 `uncovered-build-file`,退版後沒有程式讀它,我查過 `scripts/lumos` 裡讀 `gate_code` 的地方只有寫入。
  - 消費專案為了過關加進 `app_dirs`、`non_app_dirs` 的項目,退版後合法。
- 升級順序:無新隱患。
  - 判定不存狀態,新舊工具混用只會讓同一個推送在不同機器上有的放行、有的擋下。
  - 先前沒補歸類的分支,升版後第一次推送會擋一次,spec 已寫。
  - 擋下訊息有兩種補法、改檔名、合主線三條出路,足夠讓人知道下一步。
- 已把 `android`、`build-logic` 列進 `non_app_dirs` 的專案:升版後 `android/` 底下的全域建置檔改了會擋。
  - 訊息明寫「資料夾不算,要逐檔」,夠用。
  - `build-logic` 照舊只要資料夾一行。
- 把版本目錄資料夾列進 `app_dirs` 的專案:被 `_e2e_scope_hit` 先濾掉,不受影響。
- 沒有 e2e 段的專案:在 `_e2e_gate_fps` 的 `if pushed[1]:` 之前就回傳,不受影響。
- 範本腳本 `scripts/templates/android-e2e-run.sh` 沒有任何跟建置檔、`app_dirs` 相關的步驟,不會帶人走錯。
- skill `skills/lumos-android-evidence/SKILL.md:57` 的辨識字樣只認「這次改到的檔在這幾個模組裡、驗收設定沒涵蓋」,spec 已列要補新原因句的辨識字樣,否則新的擋下會被 skill 當成可以重跑解決的類型。
- 其他風險類:金流、對外送出、不可逆,spec 已排除且理由屬實(只改推送前判定、只多一種擋下代碼)。
- 檔名進訊息:`_e2e_gate_out` 統一清控制字元,我核對過函式,屬實。

## 固定席節點
- ‹Issues/多模組專案設定只列一個模組時別的模組安靜漏掉›:不衝突,屬於補上它「留著開的原因」第一項。同步項要照 g10 修正。
- ‹Systems/gradle模組認法›:沒有合約行,不衝突。影響到的是第 15、17 行 WHY 和抬頭「不解析 settings 檔」(後者清單已列),見 g9。
- ‹Systems/android-e2e-acceptance›:沒有合約行,不衝突。第 93 行 WHY 的「代價」已列要改,綁定測試要新增。

## 總路線第四批後半
- 前後拆開之後,後半沒有因此變難。
- 「建置根」現在由提交樹推出,跟設定宣告的平台根是兩回事,spec 已寫明由後半決定怎麼對。
- `_GRADLE_SETTINGS_NAMES` 由 `_ANDROID_SCAN_NAMES` 共用,後半改 Android 偵測的根時不會多出一份名單。

最嚴重 severity 是 minor,blocking 共 0 條。
