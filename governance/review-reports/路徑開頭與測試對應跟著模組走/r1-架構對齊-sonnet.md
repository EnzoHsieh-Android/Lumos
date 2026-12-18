severity: major

## 1. 分層與依賴方向

**對齊的部分**
- 「入口算一次、當參數往下傳」跟既有做法一致。
  - `_node_code_ref_tokens(text, top_dirs, …)` 本來就由呼叫端傳入 top_dirs,見 `scripts/lumos:48128`。
  - `_refcheck_scan` 在入口算一次再傳,見 `scripts/lumos:48271`。
- 三支新函式放在鏡頭那一段的模組層、`cmd_*` 往下傳,沒有跨層直呼。

**不對齊的部分**
- 既有「專案根的資料夾當開頭」已經有三種算法:
  - `scripts/lumos:4270` 與 `scripts/lumos:48271` 各自內嵌 `{p.name for p in repo_root.iterdir() if p.is_dir() and not p.name.startswith(".")}`。
  - `_nodehome_top_dirs(all_paths)` 從 git 路徑算,見 `scripts/lumos:60555`。
- 設計的 `_spec_path_dirs` 是第四種:
  - 多了固定六種聯集。
  - 多了 `CODE_SKIP_DIRS` 排除、空白與反引號與 NUL 排除、200 個上限、排序。
  - 見 j6,標 ⚠。
- `_detect_test_dir` 加 `near`,其中「上一層正好叫 `src`」不用既有的模組判斷,是第二種做法,見 j1。
  - `_gradle_module_of` 看建置檔,見 `scripts/lumos:94965`。
  - `_gradle_build_dirs_fs` 看檔案系統,見 `scripts/lumos:95004`。
  - `_gradle_module_candidate(proot, src_abs)` 本來就是「檔案系統上一支檔屬於哪個模組」,見 `scripts/lumos:95024`。
  - `_srcset_hit` 切 `src` 位置,見 `scripts/lumos:94890`。
- 範圍 3 用 `_srcset_hit`,範圍 4 卻自己看 `d.parent.name == "src"`,設計內部兩條路對「模組」的切法也不同。
- 設計在〈不做〉沒有交代為什麼不用 `_gradle_module_of` 或 `_gradle_module_candidate`。

## 2. 命名與錯誤處理

**對齊的部分**
- `over_cap_files`、`unknown_prefix_files` 沿用 snake_case 加 `_files` 的形狀,跟 `skipped_files` 同族,見 `scripts/lumos:88617`。
- 訊息走 `_lens_spec_names_line` 名字出口,措辭跟「只在提交 … 裡、會談目錄沒有,沒算牽連:名字」同型,見 `scripts/lumos:88404`。
- `guard scaffold` 的做法跟既有一致:
  - `_detect_test_dir` 內部印 ⚠ 或原因。
  - 回 None。
  - 呼叫端印「擋下:猜不到測試專案放哪,用 --out 指定輸出目錄」並回 2。
  - 見 `scripts/lumos:31012`、`scripts/lumos:31014`。
- 「只有 `rglob_under == "src"` 才用 `near`」有先例,見 `scripts/lumos:60548`。

**不對齊的部分**
- 兩行新訊息要擺在哪沒寫。既有擺法有兩種:
  - 「超預算沒算」直接接在「程式檔」那一行後面,見 `scripts/lumos:88591`。
  - 「只在提交裡」走 `_lens_spec_notes` 的 extra,見 `scripts/lumos:88404`。
- 「超過 5 支上限」語意跟 `skipped_files`(沒算到)最近,設計另開欄位,卻沒說跟它的分工。
- `_lens_spec_code_files` 回傳值本來是三元組,見 `scripts/lumos:88442`,加第四個要連動所有解包的呼叫端。
- `near` 挑中時那行「合約筆記列管的檔在這個模組…」沒寫輸出到 stdout 還是 stderr。
  - 既有成功路徑印 stdout 的「✓ 已產 stub」。
  - 警告走 stderr,見 `scripts/lumos:30924`。
- `handoff` 有 `--json`(`scripts/lumos:105797`),設計只講接手視圖「多一行」,沒說 JSON 要不要有 `unknown_prefix_files`。鏡頭那邊有。

## 3. 第二種做法

① 副檔名規則
- `_node_code_ref_tokens` 判一個 token 算不算程式路徑,只看「含 `/` 且第一段在 top_dirs」。不看副檔名,見 `scripts/lumos:48128`。
- 「是不是程式檔」由下游 `_nodehome_code_kind` 單獨判,見 `scripts/lumos:60662`。
- 設計把這個判斷塞進抽取,只對新認的開頭生效,固定六種免檢。同一條抽取有兩套收不收的規則。見 j2。

② `_spec_path_unknown`
- 重用 `_arch_target_spec_bt_paths`(`scripts/lumos:88676`)是對的,沒另寫抽取。
- 但它再加的「不是絕對路徑、不含 `..`、不是 `.md`」是第三份同款過濾:
  - `_dispatch_lens_spec_arch_text` 有一份,見 `scripts/lumos:88703`。
  - 另有 `_here` 穿越檢查,見 `scripts/lumos:88442` 一帶。
- `_ARCH_TARGET_SPEC_BT_RE` 是「反引號內無空白」,見 `scripts/lumos:88673`。接手視圖的 `_HANDOFF_TICK_RE` 卻收含空白與中文的路徑,見 `scripts/lumos:105507`。
- 同一個 `_spec_path_unknown` 在接手視圖看不到有空白的路徑,兩處覆蓋範圍不同。
- 設計也沒說掃描要不要套 `_ARCH_TARGET_SPEC_SCAN_MAX`,見 `scripts/lumos:79236`。見 j3。

③ 補測試檔
- 既有 `_note_reread_given` 兩條路都是路徑文字比對:同資料夾,或 `tests/<X>` 對 `src/<專案>/<X>`,見 `scripts/lumos:71814`。第三條沿用同一做法,對得上。
- 但主程式另有一整套「測試對應被測檔」,見 `scripts/lumos:82423` 與 `scripts/lumos:82473` 的 `_testmap_*`:
  - 它用檔名去尾綴比對 stem。
  - 設計〈不做〉明說不比檔名,PRIOR-ART 也沒提 `_testmap`。
- 這邊鄰居本身就不一致(`_note_reread_given` 沒用 `_testmap`),標 ⚠,見 j7。

④ 依專案而變的正規式
- 既有寫法:
  - `_test_name_boundary_re(names)` 每次現編、不快取,見 `scripts/lumos:7458`。
  - `_lazy_re` 的快取說明寫明「只有寫死的幾支 pattern 會進來,快取不會長」,見 `scripts/lumos:7711`。
- 設計的「同一份清單的結果記起來」是第三種:可變鍵的快取。專案裡沒有先例。見 j5。

## 4. 落點合不合理

整體合理。

- 鏡頭的開頭清單、新認開頭只收程式檔、兩行略過訊息、提交寫法的限制,放 `Systems/派工鏡頭`。
  - 這篇的負責範圍明寫「設計審模式讀計劃」。
  - 檔小、有負責範圍。
  - 開頭清單由兩處共用,放這篇合理。
- 接手視圖那段寫進 `Systems/lumos-cli-read`。
  - 該篇現有 `handoff` 說明,見該篇「handoff 接手視圖」那幾行 KEY。
  - 但該篇約 74KB、沒寫負責範圍、已有 24 行 KEY。
  - 建議主說明留在派工鏡頭,這篇只放 `[[Systems/派工鏡頭]]` 連結加一句。
- 補測試檔寫進 `Systems/筆記內容審`。
  - 負責範圍明寫含回頭重讀。
  - 該篇目前沒有補測試檔的句子,新增一段合適。
- 測試骨架找目錄寫進 `Systems/test-profile-multiplatform`。
  - 該篇已有「scaffold 測試目錄偵測跟平台 root 走」,也講 `kotlin-junit` 的 `src/` 下 rglob。
  - 負責範圍沒明寫 `_detect_test_dir`,但這是現成最近的家。
- `Systems/gradle模組認法` 的 `_srcset_hit` 改寫合理,該篇現寫「不直接給閘用」。
- 若 j1 改成用既有模組判斷,模組那一半的說明該回 `Systems/gradle模組認法`。

## Findings

**j1 `near` 用「上一層正好叫 src」自己判模組,是第二種做法**
severity: major
- blocking: 是
- 引句:「只在遞迴找模式、測試平台設定要求路徑有一段叫 `src`」
- 佐證:
  - `scripts/lumos:94965`、`scripts/lumos:95004`、`scripts/lumos:95024` 已有「路徑屬於哪個模組」的三支共用判斷。
  - `scripts/lumos:94890` 的 `_srcset_hit` 已有 src 位置切法。
  - 設計自己的範圍 3 用 `_srcset_hit`,範圍 4 又另寫一套,理由沒交代。
- 建議:改用既有判斷,或在〈不做〉寫明不用的理由。

**j2 新認的開頭只收程式副檔名,固定六種照舊全收,同一條抽取兩套規則**
severity: major
- blocking: 是
- 引句:「新認的開頭只收程式檔:候選的開頭在固定六種裡的照舊什麼副檔名都收」
- 佐證:
  - `scripts/lumos:48128`:既有抽取只看首段在 top_dirs,不看副檔名。
  - `scripts/lumos:60662`:「是不是程式檔」由 `_nodehome_code_kind` 在下游單獨判。
- 建議:至少寫明為何不把副檔名過濾放在候選之後的共同一道。

**j3 `_spec_path_unknown` 重複過濾邏輯,且與接手視圖的反引號規則不同**
severity: minor
- blocking: 否
- 佐證:
  - `scripts/lumos:88703` 已有「絕對路徑、`..`、`.md`」過濾。
  - `scripts/lumos:88673` 的 `_ARCH_TARGET_SPEC_BT_RE` 不收空白。
  - `scripts/lumos:105507` 的 `_HANDOFF_TICK_RE` 收空白。
  - 設計沒說要不要套 `_ARCH_TARGET_SPEC_SCAN_MAX`。

**j4 欄位與訊息的擺法、回傳值、stream、handoff JSON 沒跟鄰居對齊**
severity: minor
- blocking: 否
- 佐證:
  - `scripts/lumos:88591`:「超預算沒算」接在程式檔那一行。
  - `scripts/lumos:88404`:只在提交裡的檔走 extra。
  - `scripts/lumos:88442`:三元組回傳值。
  - `scripts/lumos:30924`:既有警告走 stderr。
  - `scripts/lumos:105797`:handoff 有 `--json`。

**j5 依清單而變的正規式快取,專案沒有先例**
severity: minor
- blocking: 否
- 佐證:
  - `scripts/lumos:7458`:`_test_name_boundary_re` 不快取。
  - `scripts/lumos:7711`:`_lazy_re` 的說明限定固定 pattern。
- 建議:寫明快取的上限與鍵,或不快取。

**j6 ⚠ 第四種「專案根頂層資料夾」算法(交編排者)**
severity: minor
- blocking: 否
- 佐證:
  - `scripts/lumos:4270` 與 `scripts/lumos:48271` 已各自內嵌同一句,`scripts/lumos:60555` 是第三種。
  - 鄰居本身就不一致,不硬判。
  - 建議至少讓 `_spec_path_dirs` 的內核與前兩處共用,或在計劃註明它是三者的超集。

**j7 ⚠ 補測試檔的對應不提既有的 `_testmap` 那一套(交編排者)**
severity: minor
- blocking: 否
- 佐證:`scripts/lumos:82423`、`scripts/lumos:82473` 的 `_testmap_*` 用檔名去尾綴比對。
- 設計〈不做〉明說不比檔名,PRIOR-ART 沒提 `_testmap`。
- 鄰居 `_note_reread_given` 本來也沒用它,所以標 ⚠ 不硬判。

不對齊共 7 條,其中 major 2 條
