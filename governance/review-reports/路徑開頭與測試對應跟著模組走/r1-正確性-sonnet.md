severity: major

整份 spec 逐節讀完,交叉引用的節點與檔案都存在。我用 python3.14 載入 `scripts/lumos` 實測了 `_srcset_hit`、`_nodehome_is_test`、`_arch_target_spec_bt_paths`、`_detect_test_dir`,並用 AST 掃描驗證 S6。

## Findings

### z1
severity: major
blocking: 是。照字面實作,`behavioral` 與 `state` 兩類骨架在常見版型會靜默寫進別的模組,範圍 4 要解的問題沒解掉。
- spec 位置:〈測試骨架找目錄〉第二點(只在「找到不只一個資料夾」時用 `near`)、〈不做〉最後第二條(只找到一個時不檢查)、〈名詞〉遞迴找模式(第一個找得到的名字就用)。
- 問題:kotlin-junit 與 java-junit 的 `behavioral`、`state` 要找 `["androidTest", "test"]`,`_detect_test_dir` 在第一個有命中的名字就停。專案常見版型是只有 `app` 有 `androidTest`,函式庫模組只有 `src/test`。這時 `rglob("androidTest")` 只找到一個,`near` 完全不會被用到。合約筆記列管 `core/src/main/java/M.kt` 時,骨架仍靜默寫進 `app/src/androidTest`,正是 spec 要消除的錯放。〈不做〉那條的理由是「分不出放錯與本來就集中」,但這裡的「只有一個」是 `androidTest` 蓋住了 `core/src/test`,不是測試集中。
- 佐證:file: `scripts/lumos:30909-30918` 的 `for p in inc: ... if found: hit = found; break`。file: `scripts/lumos:6797-6800` 的 `behavioral`、`state` 設定是 `["androidTest", "test"]`。實測:臨時專案有 `app/src/androidTest`、`core/src/test`、`core/src/main`,`_detect_test_dir(root,"pure")` 回 `core/src/test`,`"behavioral"` 回 `app/src/androidTest`。
- 建議:S5 要補一列「`app/src/androidTest` 加 `core/src/test`、type 為 behavioral、`about_code` 在 core」。`near` 要對所有 include 名字的候選合起來判,不能在第一個名字停。

### z2
severity: minor
blocking: 否。後果是原本寫得對的情況被擋下,不會寫錯地方,多打一個 `--out`。
- spec 位置:〈測試骨架找目錄〉第二點、〈不變的幾處〉第五點。
- 問題:篩選條件把「上一層叫 `src`」和「`near` 有檔落在那個 `src` 下」放在同一步。單模組專案常有套件叫 `test`(例如 `src/main/java/org/acme/test`),`rglob("test")` 會找到 2 個資料夾,其中 `src/test` 才是真的。此時合約筆記的 `about_code` 若是 `[]`,或列的檔不在 `src/` 下,篩完是零個,骨架回 2。改版前這是警告後取第一個,取到的 `src/test` 恰好正確。這違反〈不變的幾處〉「只有一個測試資料夾時不動」的精神。
- 建議:先用「上一層叫 `src`」篩;篩完剩一個就直接回,仍多於一個才用 `near`。
- 次要點:`about_code` 若寫資料夾項(`core/`)或萬用樣式(`core/**/*.kt`),它們是 `core/src` 的祖先,前綴比對永遠不成立,會被當成「不在任何模組」。
- 佐證:file: `scripts/lumos:30910-30914`(`under in d.parts` 只看路徑裡有沒有 `src`)。

### z3
severity: minor
blocking: 否。實作者要自己補洞,但不會做出壞系統。
- spec 位置:〈略過的要講〉第一點(`_lens_spec_code_files` 收滿 5 支後繼續看)。
- 問題:現在迴圈在收滿 5 支時 `break`,所以收滿之後永遠走不到時間預算檢查。改成繼續看之後,`truncated` 在 5 支都已齊全時也可能被設成真,輸出「程式檔…只算到一半」,而原本不會。spec 沒說兩種情況:
  - 超過上限之後,只在提交裡有的候選(提交寫法)要不要進 `only`。現行 `only` 的條件是 `len(only) < 5`,而且收滿後根本沒看。
  - 預算用完時該不該為了 `over_cap_files` 而設旗標。
- 佐證:file: `scripts/lumos:88456-88467`。呼叫端與測試不會壞:`cmd_dispatch_lens_spec` 是唯一解 3 個值的地方,測試都用 `[0]`(file: `scripts/test_lumos.py:65588`)。

### z4
severity: minor
blocking: 否。
- spec 位置:〈共用的開頭與正規式〉第四、五點、〈略過的要講〉第二點。
- 問題:
  1. 「新認的開頭只收程式副檔名」只在〈共用的開頭與正規式〉裡以候選為單位描述,但 `_handoff_files` 與 `_dispatch_lens_spec_arch_text`(它直接拿正規式結果,不經 `_lens_spec_code_cands`)各自抽路徑。spec 沒說這兩處要不要套同一個副檔名過濾。不套的話,`docs/x.json` 這類裸路徑會進目標架構段候選,吃掉 `_ARCH_TARGET_LENS_FILES_MAX` 的名額。接手視圖也會列出非程式檔,跟鏡頭不一致。
  2. 「認不得」的那一行放哪沒寫。鏡頭 `lines` 只有在 `code_files and not listed`、`listed`、`landing or full or extra` 三個分支才輸出(file: `scripts/lumos:88579-88606`)。新行若不放進 `extra`,計劃只有認不得的路徑時整段不會印,S3 第二列會答錯。放進 `extra` 則會多印一整段只有標頭的輸出。
  3. 接手視圖的 `--json` 沒有對應 `unknown_prefix_files` 欄位,只有文字多一行。
  4. 認不得的名字是計劃作者寫的任意非空白字串(可含控制字元)。spec 只要求超過上限那行過名字出口,沒要求這行也過。

### z5
severity: minor
blocking: 否。這些是已經知道的「靜默掉檔」,spec 的〈實務隱患〉沒涵蓋,但後果只是少列。
- spec 位置:〈共用的開頭與正規式〉第四點、〈實務隱患〉。
- 問題:新認的頂層資料夾底下,下列三種情況都靜默掉檔,而且不會進「開頭認不得」那一行(因為開頭是認得的):
  - 大寫副檔名,例如 `core/Foo.JAVA`。`_nodehome_code_kind` 區分大小寫(file: `scripts/lumos:60662-60670`)。
  - 頂層資料夾是指到專案外的符號連結。穿越檢查會丟掉它,spec 說穿越檢查不動。
  - 名字有 NFC 與 NFD 差異。磁碟資料夾名是 NFD 而計劃寫 NFC 時,`re.escape` 的開頭比不到,`_spec_path_unknown` 還會誤報「開頭不是頂層資料夾」。
- 另有一個正規式現況:前置斷言 `(?<![\w/])` 不排除 `.`,`x.core/y.kt` 會抽出 `core/y.kt`。開頭只有固定六種時影響小,開頭變成任意資料夾名後更常見,但仍要檔真的存在才會列。

### z6
severity: minor
blocking: 否。
- spec 位置:〈測試骨架找目錄〉第一點(`_vault_repo_root(env)`「`about_code` 路徑本來就相對它」)。
- 問題:`_vault_repo_root` 找不到 `.git` 時退回 `env.vault.parent.resolve()`。在 `docs/<slug>-knowledge` 布局下那是 `docs/`,不是 repo 根,而 `_repo_root_from_env` 會取 `docs` 的上一層。沒有 `.git` 的假 vault(多數單元測試的做法)裡,`near` 接到錯的根,S5 第一列在測試裡會回 2。真實專案都有 `.git`,所以只影響測試怎麼造專案。
- 佐證:file: `scripts/lumos:23998-24008` 對照 file: `scripts/lumos:30762-30767`。

## 各節與固定席結論

- 已讀無 finding:〈共用的開頭與正規式〉的正規式本身。選項順序不會讓 `app` 吃掉 `app-benchmark/…`,因為後面緊接 `/`,不符就回溯(實測 `app-benchmark/src/A.kt`、`core.ui/x.kt` 都抓得到)。每個開頭都 `re.escape`,`aXb/x.kt` 不會被 `a.b` 抓到。
- 已讀無 finding:S1 每列我都推過。`.jsonl`、`.txt`、`.json` 不在副檔名清單,`lib/data.json`、`app/x.txt` 靠固定六種放行,結果與預期值表一致。
- 已讀無 finding:S3 的來源函式。`_arch_target_spec_bt_paths` 對那五種輸入確實全回(含 `https://…`、`../x/y.py`、`/abs/y.py`、`misc/notes.txt`),留下的過濾條件能濾成只剩 `login/Login.kt`。
- 已讀無 finding:S4 的路徑切法。我實測了 `_srcset_hit`,每列的模組、原始碼集、套件路徑切得出來。S4 第三列(`androidTest`)依賴 `_nodehome_is_test` 的版面旁證:`scan["layout"]` 為空時它回 False,測試要帶真實 layout,不能用預設的空 layout。
- 已讀無 finding:S6。把 `_nodehome_mark_note_content` 加進名單後,AST 掃描除了既有的豁免項 `("_nodehome_route_tests","_nodehome_required")` 外沒有新的漏傳,函式本身已有 `route_srcset_decl` 參數。
- 已讀無 finding:〈效能〉、〈回退〉、〈實務隱患〉的併發與資源。只讀檔案系統,沒有長駐程序。
- 固定席 `Systems/派工鏡頭`:會被改動,但 spec 同步清單已涵蓋;z3、z4、z5 是會影響它行為的細節。
- 固定席 `Systems/lumos-cli-read`:接手視圖的路徑抽取會改,同步清單已列;INVARIANT(search 排除 superseded)不受影響,因為完全不碰搜尋。
- 固定席 `Systems/筆記內容審`:補測試檔只在舊版指紋走,spec 已寫明,不影響新版;不影響。
- 固定席 `Systems/test-profile-multiplatform`:受 z1、z2 影響。
- 固定席 `Systems/gradle模組認法`:只新增 `_srcset_hit` 的呼叫端,不影響既有六道檢查。

最嚴重 severity 是 major,blocking 共 1 條(z1)。
