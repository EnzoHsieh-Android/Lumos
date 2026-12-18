severity: minor

整份已讀完,8 條都是同步清單漏列、說法不準或規格留白,全部不阻擋。

**逐節結果**
- 〈名詞〉〈為什麼〉〈需求原話〉〈現況〉:有 finding,見 g2、g7。
- 〈範圍〉〈做法〉(建置類檔名、推送前判定、擋下訊息):有 finding,見 g3、g4、g5、g6、g8。
- 〈不變的幾處〉〈效能〉〈不做〉〈驗收條款〉〈預期值表〉:已讀,無獨立 finding。預期值表 S1 到 S4 的條件逐列對照過現有程式,說得通。〈現況〉說的呼叫順序和「既有測試沒有一列用全域建置檔」也都查證屬實。
- 〈同步清單〉:有 finding,見 g1。
- 〈依據來源〉〈回退〉〈實務隱患〉:有 finding,見 g4、g5。

---

### g1 同步清單漏列:`non_app_dirs` 鍵的語意說明與被推翻的〈不做〉
severity: minor
blocking: 否:漏列的是說明文字,不會讓實作做錯;但三個月後的人讀舊說法會誤判。

- 這份把「`non_app_dirs` 的資料夾項不免除全域建置檔」寫成新語意。
- 引句:「設定步驟與〈實務隱患〉講根目錄 Gradle 檔要人自己列的那幾句改成現況」
- 佐證 file: `docs/lumos-toolchain-knowledge/Projects/Android端到端驗收_計劃.md:58`。
  - 〈設定〉的 `non_app_dirs` 鍵說明把「建置邏輯」列為免除對象。
  - 同一句還寫「一項只管到它底下的下一個有建置檔的資料夾為止」。
  - 它不在〈第一次接入的順序〉也不在〈實務隱患〉(實務隱患在 line 165),清單沒點到。
- 佐證 file: `docs/lumos-toolchain-knowledge/Projects/多模組設定漏列模組要講_計劃.md:〈不做〉`。
  - 有一行「不管不屬於任何模組的檔……照舊不要求」,被這份直接推翻,但清單沒要求加註。
  - 對照 `Systems/android-e2e-acceptance.md:94` 對舊計劃正文的做法:用一行寫明「當時的規格,已被放寬」。
- 佐證 file: `scripts/lumos:59564`。`_e2e_uncovered_modules` 的 docstring 寫「non_app_dirs 的一項只管到……下一個建置檔資料夾為止」,同樣需要補全域建置檔的例外。

### g2 總路線的〈待使用者裁決〉第 2 件與依據表沒列入同步,「效果跟原話相同」說法偏樂觀
severity: minor
blocking: 否:只影響後人讀總路線時的判斷,程式行為不受影響。

- 引句:「效果跟原話相同;差在第一次要多歸類一次」
- 佐證 file: `docs/lumos-toolchain-knowledge/Projects/Android多模組支援總路線_計劃.md:113`。第 2 件寫「建議要……預設要求重驗實機」。
- 佐證 file: `docs/lumos-toolchain-knowledge/Projects/Android多模組支援總路線_計劃.md:129`。依據表寫「不屬於任何模組的檔預設當全部受影響(第四批)」。
- 佐證 file: `docs/lumos-toolchain-knowledge/Projects/Android多模組支援總路線_計劃.md:47`。PRIOR-ART 寫「第四批借前者的安全預設」。
- 這份明說不自動算進指紋,所以上面三處讀起來像「已實作預設重驗」,實際是「擋下要人歸類」。
- 清單只寫「第四批拆前後兩半、前半的做法與上面那條代裁」,沒要求回頭改這三處。
- 「效果相同」只有在檔被列進 `app_dirs` 之後才成立。原決策下,一次性的改動可以用「整套跑過並提交紀錄」處理,不必動設定。這份下每個新全域檔都得先改 `.lumos/macrobench.json`。這個差別應寫進代裁說明。

### g3 模組那一擋的「接下來」提示行沒被明確列為要改
severity: minor
blocking: 否:S4 的測試會逼實作者發現,但規格該寫清楚。

- 引句:「模組那一段的訊息 不應再把建置邏輯跟說明檔並列成不用驗」
- 〈擋下訊息〉第一點只改 `_e2e_gate_modules` 的原因句。
- 第三點只談「結果帶 `uncovered_build_files` 時」的 `_cl_say_e2e_next`。
- 佐證 file: `scripts/lumos:105622`。模組那一支的提示行仍寫「不進 App(效能測試、建置邏輯、說明檔):加進……non_app_dirs」。
- 佐證 file: `skills/lumos-android-evidence/SKILL.md:57`。同一句括號「(效能測試、建置邏輯)」也在。清單只寫「補」,沒說要改舊括號。

### g4 治理帳的擋下代碼不分「兩類同時」與 buildSrc,撤除條件的量測會偏低
severity: minor
blocking: 否:只影響日後回頭看的數字,不影響判定。

- 引句:「數治理帳裡 `uncovered-build-file` 的擋下筆數」
- 規格第 5 步規定兩類同時擋下時 `gate_code` 記 `uncovered-module`。
- 沒有自己建置檔的 `buildSrc` 也走模組那一擋,同樣記 `uncovered-module`。
- 所以 RETIRE-IF 與 REVISIT 要數的 `uncovered-build-file` 會少算這兩種情形。
- 舊計劃同樣靠 `uncovered-module` 的筆數做撤除判斷,現在會混進 buildSrc 的擋下:
  - `docs/lumos-toolchain-knowledge/Projects/多模組設定漏列模組要講_計劃.md:47`
  - `docs/lumos-toolchain-knowledge/Projects/多模組設定漏列模組要講_計劃.md:222`
  - `docs/lumos-toolchain-knowledge/Issues/多模組專案設定只列一個模組時別的模組安靜漏掉.md:55`
- 佐證 file: `scripts/lumos:104937`。治理帳 extra 只帶 `gate_code`,不帶 `uncovered_*` 欄位。
- 建議給 buildSrc 單獨的代碼,或把清單長度記進 extra。

### g5 升版副作用寫得太窄:整個非 App 的 Gradle 建置沒有一個項目能一次免除,buildSrc 的免除邊界也跟現況說法衝突
severity: minor
blocking: 否:作者已自覺這是代價,但〈回退〉的升版說明漏講兩個受影響的人群。

- 引句:「`non_app_dirs` 的資料夾項不免除全域建置檔」
- 舊訊息明文教人把「建置邏輯、效能測試」資料夾列進 `non_app_dirs`:`scripts/lumos:59605`。
- 同一個 repo 裡若有確定不進 App 的 Gradle 專案(例如 `backend/`、效能測試套件),按舊訊息列了資料夾的專案:
  - 該專案根的 `settings.gradle.kts`、`build.gradle.kts`、`gradle.properties`、版本目錄、wrapper 設定都變成要逐檔列。
  - 其他檔仍可由資料夾項免除。
  - 〈回退〉的升版副作用只提到「Gradle 專案放子資料夾」,沒講這個群。
- 偽模組 `P/buildSrc` 的免除規則「照模組的」。
  - buildSrc 沒有建置檔,而〈現況〉寫的規則是「到下一個建置檔資料夾為止」。
  - 依舊規則,已列 `android` 的專案不該被這條新規則擋下 `android/buildSrc/...`。
  - 實際會被擋。按現有 `_e2e_uncovered_modules`(`scripts/lumos:59570` 到 59575)的 `m == d or _e2e_under(d, m)` 判斷,`d=android`、`m=android/buildSrc` 兩個條件都不成立。
- 〈回退〉的升版副作用沒列這一種。

### g6 預期值表 S4 那列的輸入會讓補法無法照做
severity: minor
blocking: 否:單人使用情境下罕見,但規格自己拿它當測試輸入。

- 引句:「擋下訊息與結果的文字輸出裡沒有原樣的控制字元」
- 這列用檔名帶控制字元的全域建置檔,擋下訊息叫人把它「逐一寫進 `e2e.non_app_dirs`」。
- 佐證 file: `scripts/lumos:57968` 到 57980。`_e2e_relpath_err` 對含控制字元、看不見字元的路徑直接回錯誤。
- 所以這支檔既不能列進 `app_dirs`,也不能列進 `non_app_dirs`,出口只剩改檔名或整道略過。
- 既有的 `_e2e_gate_need` 對這類檔名是明說「先改名再推」(`scripts/lumos:59836` 附近)。建議對應補一句改名提示,或在規格裡宣告此為已知死路。

### g7 拆成前後兩半之後,後半要用的「根」概念沒有對齊;驗收也漏了總路線要求的實驗專案實跑
severity: minor
blocking: 否:後半是另開一份計劃,現在只是留下對接的坑。

- 引句:「後半(驗收素材、截圖基準、Android 偵測、版本目錄以哪個根為準,根因七)另開一份」
- 這份新增「建置根」:git 根,或直接放著設定檔的資料夾,看提交樹推出來。
- 後半的版本目錄、Android 偵測要「以平台根為準」(`Projects/Android多模組支援總路線_計劃.md:98`)。
  - 平台根是設定宣告的,第一批的共用查法已經用它當天花板。
  - 同一批裡會同時有「推出來的建置根」和「宣告的平台根」兩個概念,規格沒說誰對應誰、後半該重用哪個。
  - 實機驗收那道的 `e2e` 段沒有平台根欄位。
- 總路線第零批要求「每批做完在上面實跑那一批的機制」(`Projects/Android多模組支援總路線_計劃.md:90`)。
  - 本機有現成的 `lumos-android-lab-multimodule`,實測檔案清單含 `build-logic/settings.gradle.kts`、`gradle/libs.versions.toml`、`gradle/wrapper/gradle-wrapper.properties`。這個專案正好是預期值表 S2 要覆蓋的版型。
  - S1 到 S6 全是假專案夾具測試,沒有對實驗專案實跑的條款。

### g8 效能說法只有斷言,新逐檔迴圈與多一次提交樹查詢沒有對應的大輸入測試條款
severity: minor
blocking: 否:作者描述的複雜度看起來合理,但缺少對大輸入的驗證。

- 引句:「候選只有這次改到、檔名是建置類或路徑帶 `buildSrc` 的檔,通常個位數」
- 典型的大改動(匯入一整棵範例專案、一次改上千個 `.gradle`)會讓候選超過上限,改走整棵樹列表。
- 佐證 file: `scripts/lumos:95439`、95440。上限是 `GRADLE_SPEC_MAX = 1000`、`GRADLE_SPEC_BYTES_MAX = 100000`。
- 規格沒有在驗收條款裡要求量測。
- 另有實作陷阱:`scripts/lumos:95460` 起的 `_gradle_build_dirs_at` 收尾判斷是 `if d and p in want`,會排除根目錄層的檔。
  - 抽出共用的 `_gradle_tree_present` 時不能帶這個 `d and`。
  - 否則 git 根的 `settings.gradle.kts` 永遠不會出現在「在提交裡存在」的集合。
  - S2 第一列會抓到,但規格沒點明。

---

### 固定席與既有筆記的逐條判定
- `Systems/android-e2e-acceptance`:0 條合約行,不破壞任何合約。
  - 第 93 行的 WHY 會被改寫,這是計劃內的。
  - 第 17 行與第 61 行講「`non_app_dirs` 只宣告不進 App、不縮小要驗的範圍」,檔級免除仍成立,不衝突。
  - 第 93 行「代價」那句寫「buildSrc 第一次改到會被擋一次」,對照目前程式(沒有建置檔的 buildSrc 不出聲)本來就不準,這份順便修正。
- `Systems/gradle模組認法`:不影響。
  - 抬頭寫「不解析 settings 檔」,這份只看設定檔在不在,不讀內容,相容。
  - 〈認「檔屬於哪個模組」有兩種方式〉那節會多出「建置根」「buildSrc 偽模組」,同步時要一併處理,清單已涵蓋此篇。
- `Issues/多模組專案設定只列一個模組時別的模組安靜漏掉`:會被改寫(清單已列)。
  - 第 51 行「根目錄的 Gradle 檔……照樣判不用驗」改成現況。
  - 「整個模組被刪或建置檔被刪」那項要保留。
  - 這份的〈不做〉第 4 條說「留在 Issue」。該 Issue 目前只寫「整個模組被刪」,沒寫「單支全域建置檔被刪」,這一項要新增。
- `Projects/多模組設定漏列模組要講_計劃`:〈不做〉被推翻,見 g1。
- `Projects/Android端到端驗收_計劃`:第 56 行 `app_dirs` 的範例早就列了版本目錄與 `settings.gradle.kts`,與新規則一致;第 58 行要改,見 g1。
- 引用核對:
  - 這份引的〈不做〉那一句「不把沒涵蓋的檔算進指紋:靠擋下逼人列進設定」逐字存在。
  - 引用的〈名詞〉、〈實務隱患〉都存在,沒有斷章取義。

### 範本腳本與 skill 教學步驟
- `scripts/templates/android-e2e-run.sh`:沒有引用 gradle 或 settings 的邏輯,新規則下不會帶人走錯。
- 全域建置檔列進 `app_dirs` 後,按功能判會「對不到任何功能」而要求整套。規格〈不變的幾處〉已講,但擋下訊息只寫「之後每次改都要驗」,沒說是整套。
- `skills/lumos-android-evidence/SKILL.md:57`:除 g3 的括號外,還要補新擋下原因的辨識字樣。

### 消費專案升版後第一次推送
- 沒有 e2e 段的專案:判定在這一擋之前就回傳,不受影響。
- `app_dirs` 已列全域建置檔的專案:不被擋。
- 已把 `android` 或 `build-logic` 列進 `non_app_dirs` 的專案:改到那一層的建置檔會被擋。訊息有點名檔、並說資料夾不算、要逐檔寫,夠用。
- 把版本目錄列進 `app_dirs` 的專案:不被擋。
- 分支上已改過但舊版放行過的全域建置檔,下次推送(即使只動別的檔)會被擋。這條屬預期,但沒寫在回退或升級說明裡。

### 實務隱患逐類
- 升級順序(新舊工具混用):
  - 只多擋、不改設定格式、不改紀錄格式。
  - 新版 CI 略過這道。
  - 隱患無,除上面「分支上已改過」那條。
- 回滾路徑:
  - 退版後,消費專案為過關寫進 `app_dirs`、`non_app_dirs` 的項目仍合法。
  - `uncovered-build-file` 代碼沒有其他程式讀它。已核對 `scripts/lumos` 與 `docs` 裡 `uncovered-module` 的消費者,只有寫入端(`scripts/lumos:59606`)。
  - 隱患無。
- 外來文字(檔名)進輸出:
  - `_e2e_gate_out` 會統一清控制字元(`scripts/lumos:59409`)。
  - 隱患無,但見 g6 的補法無法照做。
- 金流、對外送出、不可逆:規格的排除理由成立,無。
- 守衛面:沒有放寬。逐列對照舊行為,沒有任何原本擋下的情形變成放行。

最嚴重 severity 是 minor,blocking 共 0 條。
