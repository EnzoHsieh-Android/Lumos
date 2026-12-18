severity: major

**固定席節點判斷**
- `Systems/派工鏡頭`:不影響既有合約。新增兩行放進 `extra` 組,規則與「只在提交裡」那行一致。哨兵案例已寫入 S3。
- `Systems/lumos-cli-read`:不影響。接手視圖只多開頭清單與一個 JSON 欄位。
- `Systems/筆記內容審`:不影響。第三條補測試檔只在舊版指紋生效,我讀了 `_note_reread_fp_info`,新版指紋與材料範圍不動。
- `Systems/gradle模組認法`:不影響。我只查了該節點第 58 行「`_srcset_hit` 不直接給閘用」,設計審已把它列入同步清單。
- `Systems/test-profile-multiplatform`:會受 z1 牽動,見下。我只讀到 `guard scaffold` 偵測目錄跟平台根走那幾行,沒有讀全篇。

**z1**
severity: major
blocking: 是。照字面實作,先前能正常寫入的單模組專案會被擋下,與〈為什麼〉〈不變的幾處〉所稱單模組行為不變矛盾。
- 位置:〈測試骨架找目錄〉步驟 3。
- 引句:「零個模組(筆記沒有 `about_code`、或列的檔都切不出模組)或不只一個模組 → 擋。」
- 具體輸入:單模組 Android 專案,有 `src/test` 與 `src/androidTest`,行為類合約。合約所在筆記沒有 `about_code`,或只列建置檔、說明檔這類切不出模組的項。
- 改之前:行為類先找 `androidTest`,只有一個命中,靜默回 `src/androidTest`。我用 `_detect_test_dir(kotlin-junit)` 實測:behavioral 回 `src/androidTest`,pure 回 `src/test`。
- 改之後:步驟 1 留下兩個候選,步驟 3 得到零個模組,擋下並要求 `--out`。
- 原因:兩個候選的模組(`src` 之前的路徑)其實是同一個空路徑,沒有歧義,卻被當成需要挑模組。
- 與回退條件的落差:〈回退〉只把「只有一個測試資料夾的專案被擋」當退版徵兆,這個情況有兩個資料夾,不會被抓到。
- 建議:先算候選自己的模組;所有候選同一個模組時,直接照設定名字順序回,不用看 `near`。多模組裡,同一模組同時有 `test` 與 `androidTest`、而 `about_code` 切不出模組時,也是同一個問題。
- 佐證:file: `scripts/lumos:30898-30930` `_detect_test_dir` 現況;file: `scripts/lumos:6795-6802` `kotlin-junit` 行為類名字為 `androidTest`、`test`。

**z2**
severity: minor
blocking: 否。結果是擋下而不是寫錯,但擋的理由和預期值表漏列。
- 位置:〈測試骨架找目錄〉步驟 3,以及 S5 表。
- 引句:「切得出的取 `src` 之前的路徑;切不出的(不在任何原始碼集裡的檔、只寫到模組資料夾的項、萬用樣式停在 `src` 之前的項)不算。」
- 問題一:模組為空路徑(專案根本身就是模組)時,這句沒有明說「空字串是有效模組」。S5 沒有「單模組 + `src/test` + `src/androidTest` + `about_code` 是 `src/main/java/A.kt`」這一列。實作若用真值判斷,例如 `if not module`,就會把它當成切不出而擋下。S4 有根模組那列,S5 沒有。
- 問題二:`_srcset_hit` 只認 `main`、`*Main`、`test*`、`androidTest*`、`*Test`。`app/src/debug/java/A.kt` 與 `app/src/demo/kotlin/A.kt` 這類變體、風味原始碼集會回 `None`。我實測 `_srcset_hit` 對 `app/src/main/**` 等路徑有答案,對 `debug`、`demo` 名字依 `_srcset_name_kind` 的正規式不認。這些是常見的 `about_code` 內容,卻被說成「不在任何原始碼集裡」,訊息會誤導。
- 佐證:file: `scripts/lumos:94872-94878` 原始碼集名正規式;file: `scripts/lumos:94890-94900` `_srcset_hit`。

**z3**
severity: minor
blocking: 否。行為與〈不做〉自洽,但與步驟 3 的標準不一致。
- 位置:步驟 2 與〈不做〉第 8 條。
- 引句:「候選正好一個 → 回它(跟改之前一樣不檢查模組)。」
- 輸入:行為類合約,只有 `app/src/androidTest` 一個候選,被測檔在沒有任何測試資料夾的 `core`。照字面回 0,寫進 `app/src/androidTest`。
- 不一致處:S5 倒數幾列在有兩個候選、模組沒測試資料夾時回 2。同一個專案多加任何一個別模組的測試資料夾,結果就從「寫進別的模組」翻成「擋下」。
- 說明:〈不做〉的理由(測試集中放一個模組)站得住腳。但上述翻轉行為沒有寫進〈實務隱患〉。

**z4**
severity: minor
blocking: 否。措辭模糊,實作者可能做出兩種結果。
- 位置:〈略過的要講〉第一點。
- 引句:「照舊最多列 5 支、第 6 支以後不列(見〈不做〉)。」
- 問題:現行 `_lens_spec_code_files` 收滿 5 支就 `break`,所以收滿之後的「只在提交裡」候選不會進 `only`。
- 新寫法要求收滿後繼續看。若實作者只是拿掉 `break`,`elif commit … cidx.get(key)` 那支會在收滿之後繼續累積 `only`。例如候選順序 `f1..f5`(存在)、`new4`(只在提交裡),舊版 `only` 為空,新版會多一支。
- 影響:S3 與既有的「最多列 5 支」測試是否被破壞,字面看不出。
- 建議:寫明「繼續看的那一段只記會談目錄存在的,不動 `only`」。
- 佐證:file: `scripts/lumos:88442-88475` `_lens_spec_code_files`。

**z5**
severity: minor
blocking: 否。精度問題,有兩處。
- 位置:〈共用的開頭與正規式〉第一點與〈略過的要講〉第三點。
- 引句:「固定六種不占這 200 個(所以最多 206 個)。」
- 問題一:專案根真的有 `app`、`src` 這些與固定六種同名的資料夾時,它們算不算「符合條件的實際資料夾」並占掉 200 個名額,沒寫。S1 的 201 個那列刻意避開固定六種名字,測不出這個差別。
- 問題二:略過名單 `CODE_SKIP_DIRS` 含 `bin`、`obj`、`dist`、`vendor`。專案根真有 `bin/` 或 `vendor/` 放程式時,計劃提到的檔會繼續靜默消失,與這份要消除的「不出聲」同類,而〈略過的要講〉明寫「不算認不得」。
- 引句:「隱藏資料夾與略過名單裡的資料夾是刻意不認,不算認不得」
- 佐證:file: `scripts/lumos:6614-6615` `CODE_SKIP_DIRS`。

**逐節檢查**
- 〈共用的開頭與正規式〉:已讀。我實際呼叫 `_arch_target_spec_bt_paths`,結果與 S3 預期一致(12 種輸入留下 `login/Login.kt`、`misc/notes.txt`)。`_HANDOFF_TICK_PREFIXES` 只在 `scripts/lumos:105506` 與 `scripts/test_lumos.py:72870` 兩處使用,spec 已涵蓋。另有 finding z5。
- 〈略過的要講〉:已讀。三句合起來輸出說得清,只有 z4 的歧義。「只有這兩行也照印」做得到,`elif landing or full or extra` 那支會印。另有 z5。
- 〈補測試檔〉:已讀,S4 各列用 `_srcset_hit` 手推都對。端到端那列可穩定造出:無遠端主線時走 `無遠端主線` 退回舊版指紋。實作須讓筆記在範圍內被碰過(`homed & touched_rel`),表格沒寫,但屬於實作細節。無 finding。
- 〈測試骨架找目錄〉:已讀,見 z1 到 z3。S5 其他列手推都對;「一個都沒留下就照舊」與〈不變的幾處〉最後一點一致。
- 〈效能〉〈回退〉〈實務隱患〉:已讀。併發、資源、回滾這幾類都是只讀、不留暫存、整個 revert,無新隱患;效能只多一次列舉與編三條正規式,沒有新的巢狀量詞。

最嚴重 severity 是 major,blocking 共 1 條(z1)。
