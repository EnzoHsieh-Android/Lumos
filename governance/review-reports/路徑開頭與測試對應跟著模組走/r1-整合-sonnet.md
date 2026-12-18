severity: major

整份 spec 已逐節讀完,逐條對照了既有筆記與程式。最重的一個問題在範圍 4(測試骨架找目錄),照字面做,多模組 Android 專案的行為類守衛骨架還是會寫進錯的模組。

### g1 範圍 4:行為類與狀態類先找 `androidTest`,只找到一個時不走 `near`,仍寫錯模組
severity: major
blocking: 是。照字面實作,這個批次要修的「骨架寫進錯模組」在最常見的 Android 多模組版型上照舊發生,不改實作者會做出壞系統。

- spec 位置:〈名詞〉遞迴找模式、〈測試骨架找目錄〉、〈預期值表〉S5。
- 問題:
  - Kotlin 與 Java 的行為類、狀態類,名字清單是 `["androidTest","test"]`,第一個找得到東西的名字就用、不再試下一個。
  - 典型專案只有 `app` 有 `src/androidTest`,`core` 只有 `src/test`。
  - 合約在 `core` 時,`rglob("androidTest")` 只找到 `app/src/androidTest` 一個。
  - spec 規定「找到不只一個才用 `near`」,所以直接回 `app/src/androidTest`,也不擋。
  - 〈不做〉明寫「只找到一個資料夾時不檢查它是不是被測檔的模組」,這裡的「只有一個」是名字優先序造成的,不是專案真的把測試集中放一個模組。
  - S5 九列都沒有行為類或狀態類,沒測到這條路。
- 引句:「設定裡的名字依序試,第一個找得到東西的名字就用、不再往下試。」
- 引句:「只在遞迴找模式、測試平台設定要求路徑有一段叫 `src`(`rglob_under` 是 `src`,也就是 Kotlin 與 Java)、而且找到不只一個資料夾時用到 `near`:」
- file: `scripts/lumos:6798-6799` kotlin-junit 的 `"behavioral": (["androidTest","test"],[])`、`"state"` 同。`java-junit` 在 6812-6813 一樣。
- file: `scripts/lumos:30911-30919` `for p in inc:` 找到非空就 `break`。
- 建議:`near` 要先在所有名字的候選上聯集過濾,或單一候選也要比對模組、不合就擋。S5 補一列「只有 `app/src/androidTest` 與 `core/src/test`、合約在 core、type 是 behavioral」。

### g2 版型語料測試 `t_android_layout_corpus` 的已知答錯清單,改完後永遠不會移除
severity: minor
blocking: 否。不會做出壞系統,但量尺會一直說問題還在,同步清單漏列。

- spec 位置:〈做法〉共用開頭、〈不變的幾處〉第一點與 S1。
- 問題:
  - 該測試用不帶專案根的 `_lens_spec_code_cands(text)` 與模組層常數 `_HANDOFF_TICK_RE.findall(text)`,探六種開頭以外的路徑。
  - spec 保證不帶開頭清單時答案不變,所以這幾格永遠答錯。
  - 「修好了要從 known 移走」那道斷言永遠不會觸發,語料格子數那條也不會動。
  - 改完後基線仍宣稱鏡頭與接手視圖認不得 `core/money/…`、`feature/…`、`payments/…`。
  - 同步清單沒列這支測試、`Systems/gradle模組認法` 的版型語料那條 WHY,也沒列 `Projects/Android多模組版型語料與基線_計劃` 那一行。
- file: `scripts/test_lumos.py:22466-22472` 探針,`scripts/test_lumos.py:22504` `known |= {("筆記裡的路徑", j, p) for j in ("設計審鏡頭", "接手視圖") for p in noted[1:5]}`。
- file: `docs/lumos-toolchain-knowledge/Projects/Android多模組版型語料與基線_計劃.md:35` 寫明這六格丟給 `_lens_spec_code_cands` 與 `_HANDOFF_TICK_RE`。
- file: `docs/lumos-toolchain-knowledge/Systems/gradle模組認法.md:19` 寫「修掉一格就得從清單移走一格」。
- 建議:這支測試改成帶 `_spec_path_dirs(假專案根)` 探,把那八格移出 known、格子數照改。

### g3 範圍 3 與範圍 4 各自新寫一套「路徑推出所屬模組」,違反對應 Issue 的第三條
severity: minor
blocking: 否。標準版型下結果相同,但 Issue 第三條在 spec 裡沒有條款接,不能照「逐條對、改狀態」收尾。

- spec 位置:〈範圍〉3 與 4、〈同步清單〉的 Issue 一項、〈驗收條款〉(沒有任何一條處理這件事)。
- 問題:
  - 補測試檔用 `_srcset_hit` 切 `src` 之前當模組。
  - 骨架找目錄用「上一層正好叫 `src`」加路徑前綴比對當模組。
  - 工具裡已有 `_gradle_module_of`(往上找最近的建置檔),`Systems/gradle模組認法` 與兩篇 Issue 都要求共用一支判斷。
  - spec 沒說為什麼這裡不共用,也沒把這條放進 `<不做>`。
- 引句:「這是 [[Projects/Android多模組支援總路線_計劃]] 的第三批。」(spec 自述,對照下面兩條佐證)
- file: `docs/lumos-toolchain-knowledge/Issues/設計審鏡頭與接手視圖只認固定開頭的路徑.md:48` 「跟 [[Issues/多模組專案只能設一條測試指令]] 一起規劃,共用「從路徑推出所屬模組」的判斷。」
- file: `docs/lumos-toolchain-knowledge/Issues/多模組專案只能設一條測試指令.md:57` 「應共用同一支判斷,不要各寫一套。」
- file: `docs/lumos-toolchain-knowledge/Systems/gradle模組認法.md:16` 「判斷寫兩份會各自漂」。
- file: `scripts/lumos:94965-94971` `_gradle_module_of`。
- 建議:明寫「不共用的理由」,例如該函式要 `build_dirs` 且不含根,補測試檔手上沒有建置檔清單。或改成共用,並在 `<不做>` 或條款裡交代。

### g4 兩行新輸出的位置、字數預算與哨兵測試,spec 沒定
severity: minor
blocking: 否。實作者要自己決定位置,選錯的後果是行被截掉而不出聲。

- spec 位置:〈略過的要講〉、〈同步清單〉的派工鏡頭一項、〈驗收條款〉S3。
- 問題一,位置未定:
  - 附加段超過 `_LENS_SPEC_TEXT_MAX` 是從尾端行界截。
  - 現有的 `extra` 類行排在節點之前。
  - 若新行接在節點渲染之後,節點多時會第一個被截掉,又變成靜默。
  - spec 沒指定接在哪、也沒說被截時要怎樣。
- 問題二,每行字數:
  - 每行最多 20 個名字,每個名字最長 300 字,單行可達約 6KB,兩行合計接近 12000 的總上限。
  - `_lens_spec_render_listed` 的 `room` 會被擠成負的,節點內容只剩下限 400 字。
- 問題三,哨兵測試:
  - 派工鏡頭筆記明訂「每個輸出點各放一個哨兵」,新增的兩個名字輸出點沒有列進哨兵測試。
  - 接手視圖那一行直接印原樣檔名,沒有名字出口。
- file: `scripts/lumos:88310-88328` `_lens_spec_cap_lines`。
- file: `scripts/lumos:88635-88639` `room` 的算法。
- file: `docs/lumos-toolchain-knowledge/Systems/派工鏡頭.md:87` 與 `:92` 哨兵測試的規定。
- 建議:指定兩行放在 `extra` 內,每行另設總字數上限。S3 加哨兵測試,並說明接手視圖是否過名字出口。

### g5 超過 5 支上限的「只在提交裡」檔仍靜默丟棄,Issue 第二條只接住一半
severity: minor
blocking: 否。

- spec 位置:〈範圍〉2。
- 問題:
  - 範圍 2 只讓「會談目錄裡存在、超過 5 支」的檔列名。
  - `len(only) < _LENS_SPEC_MAX_FILES` 讓第 6 支以後「只在那個提交裡有」的檔照舊不出聲。
  - 既有測試還釘著這個靜默丟棄的行為。
- 引句:「鏡頭對「存在但超過 5 支上限」的檔列出名字;」(Issue 第二條要求「有路徑因為上限或認不得而被略過時,輸出明講略過了幾支、是哪幾支」)
- file: `scripts/lumos:88464` `len(only) < _LENS_SPEC_MAX_FILES`。
- file: `scripts/test_lumos.py:64330-64341` `t_dispatch_lens_spec_commit_only_in_commit_cap` 斷言 `"src/only5.py" not in line`。
- 建議:一併處理,或在 `<不做>` 寫明理由。

### g6 同步清單漏列:印出字串與說明字串寫死舊說法
severity: minor
blocking: 否。

- spec 位置:〈同步清單〉最後一項「程式註解」,只列函式說明與註解,沒有列使用者看得到的輸出文字與 argparse 說明。
- 漏列一,接手視圖找不到檔時印的句子:
  - 寫死「scripts/ governance/ src/ … 這幾種路徑一個都沒有」,改完後這句不準。
  - file: `scripts/lumos:105840`。
- 漏列二,`guard scaffold --out` 的說明:
  - 寫著「測試專案目錄(預設自動偵測 *Tests / *IntegrationTests)」。
  - 這句對 Kotlin 與 Java 早已不實,改完後更不準。
  - file: `scripts/lumos:106650`。
- 漏列三,指令速查表:
  - 同步清單只列 `reference.md`。
  - `commands/06-代碼審與推送.md:37` 還有 `guard scaffold` 的速查列,多模組要給 `--out` 要寫在這。
  - `reference.md:1179` 合約候選升格流程裡的 `guard scaffold` 教學步驟,spec 的回退段沒提到會改變(多模組從照寫變成可能擋下)。

### g7 認不得開頭那一行的誤報類別,與接手視圖既有「反引號不限字元」承諾不一致
severity: minor
blocking: 否。

- spec 位置:〈略過的要講〉第二點、預期值表 S3。
- 問題一,誤報:
  - 來源是 `_arch_target_spec_bt_paths`,它的反引號路徑不能含空白。
  - 隱藏資料夾(`.github/x.py`)與略過名單資料夾(`build/gen/A.kt`)的第一段不在 `dirs`,也會印成「開頭不是專案頂層資料夾」,但它們真的是頂層資料夾。
  - `~/…`、`$HOME/…` 這類家目錄與變數寫法也會被列為認不得。S3 只涵蓋五種輸入。
- 問題二,漏報:
  - 接手視圖既有的「反引號裡不限字元」承諾,在認不得那一行不成立,含空白或中文空格的路徑會靜默。
  - 兩處的檔案存在性判斷也不同。
- 引句:「留下副檔名在程式副檔名清單裡、第一段不在 `dirs` 裡、不是絕對路徑、不含 `..` 段、不含 `://`、不是 `.md` 的;NFC 去重、照出現順序、最多記 200 個。」
- file: `docs/lumos-toolchain-knowledge/Projects/接手視圖_計劃.md:22` 「★包在反引號裡的不限字元★」。
- 建議:措辭改成「不在可抽取開頭內」或把這兩類另列。

### g8 上一批留下的事項:原始碼集分類那份計劃延後給第三批的「測試骨架用三分法」沒有接,也沒進〈不做〉
severity: minor
blocking: 否。

- spec 位置:〈範圍〉5 只接了專案宣告那份計劃的兩件(`_nodehome_mark_note_content` 名單與 `t_srcset_decl_wiring` 綁條款),這兩件確實已接住。
- 問題:
  - `原始碼集分類統一判測試_計劃` 寫明「判『骨架寫到哪』:照舊只看對照表(第三批才動)」與「第三批(測試骨架)…才用」三分法。
  - spec 的 `_detect_test_dir` 仍只認 `test` 與 `androidTest`,KMP 的 `commonTest`、`jvmTest` 與變體資料夾找不到(找不到就回 None 要 `--out`),spec 既沒接也沒說不做。
- file: `docs/lumos-toolchain-knowledge/Projects/原始碼集分類統一判測試_計劃.md:126` 與 `:203`。
- 建議:在〈不做〉明寫延後或不做的理由,並更新那兩處的指向。

### g9 補測試檔新規則只在舊指紋退回路徑生效,條款只測函式本身
severity: minor
blocking: 否。

- spec 位置:〈補測試檔〉、S4。
- 問題:
  - spec 自己承認「實際補到的次數可能很少」。
  - S4 直接呼叫 `_note_reread_given`,沒有一條驗證進 `reread-prepare` 後材料真的多出這支測試。
  - 本批的目的是讓多模組補得到,沒有端到端條款,效果沒人量。
- file: `scripts/lumos:71919-71923` v2 路徑不呼叫 `_note_reread_given`。
- file: `scripts/test_lumos.py:98404-98405` 既有的端到端斷言「另加同套件目錄裡沒有家的測試檔」只覆蓋單層。
- 建議:S4 加一條走 prepare 的案例。

### 固定席與逐節結論
- 逐固定席判定:
  - `Systems/lumos-cli-read`:不影響。該篇的 ★INVARIANT★ 只管 search 的 superseded 篩選,新增行與開頭清單不碰它。
  - `Systems/筆記內容審`:不影響。對照指紋不變,只有材料指紋跟著補測試檔變,spec 已寫。
  - `Systems/派工鏡頭`:會受到影響。新輸出點要補哨兵測試(g4)。
  - `Systems/test-profile-multiplatform`:會受到影響,要處理 g1。
  - `Systems/gradle模組認法`:`_srcset_hit` 多一個呼叫端,同步清單已列;模組判斷重複的問題見 g3。
  - `Issues/設計審鏡頭與接手視圖只認固定開頭的路徑`:第一與第四條接住,第二條只接住一半(g5、g7),第三條沒接(g3)。
- 逐節:
  - 〈名詞〉〈為什麼〉〈需求原話〉〈現況〉〈依據來源〉已讀,無 finding。
  - 〈做法〉共用開頭與正規式已讀,無 finding。`_node_code_ref_tokens_all` 的 PRIOR-ART 說法屬實。專案根的頂層資料夾也確實已有另兩處寫法在 `scripts/lumos:4270` 與 `:48271`,spec 沒提要不要共用,不列為 finding。
  - 〈不變的幾處〉〈效能〉已讀,無 finding。
  - 〈回退〉〈實務隱患〉:
    - 升降級順序:掛鉤只讀 `text`,新舊工具與掛鉤混用無影響,無風險。
    - `guard scaffold` 由照寫變擋下:有寫,但同步的說明文件列不全,見 g6。
    - 回退後無殘留。
  - 舊否決:`python3.14 -B scripts/lumos rejections` 唯讀列出,沒有撞到鏡頭、接手視圖、測試骨架、補測試、回頭重讀相關的否決。
  - 既有測試:
    - `t_handoff_view` 漂移守衛會被刪常數打紅,spec 已列要改。
    - `t_android_layout_corpus` 見 g2。
    - `_SRCD_CARRIERS` 加 `_nodehome_mark_note_content` 可行,該函式有參數 `route_srcset_decl`,呼叫端已傳。
    - `_lens_spec_code_files` 回傳多一格,既有呼叫只取 `[0]`,不受影響。

最嚴重的是 major,blocking 共 1 條(g1)。
