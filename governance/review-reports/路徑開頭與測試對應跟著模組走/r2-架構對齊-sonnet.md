severity: minor

四問都沒找到「第二種做法」或跨層直呼。有幾處跟鄰居不一致,都是結構對、細節不同,另有兩處鄰居本身就不一致、標 ⚠ 交編排者。

## 問 1:分層與依賴方向

**大致對齊。**

- 既有的 `_node_code_ref_tokens(text, top_dirs, …)` 要求呼叫端把 `top_dirs` 當必填參數傳進來,它自己不列目錄。
  - file: `scripts/lumos:48128`
  - 呼叫端各自在入口算一次:`scripts/lumos:48271`(`_refcheck_scan`)、`scripts/lumos:4270`(Check P)、`scripts/lumos:60995`(`_nodehome_top_dirs(side.all_paths)`)。
  - 設計的「入口算一次、當參數往下傳」跟這個一致。
- 三支新函式放在鏡頭那一區(`scripts/lumos:87946` 起),`_spec_path_res` 只吃 `dirs`、不碰檔案系統。接手視圖本來就重用鏡頭的 `_LENS_SPEC_CODE_RE`(file: `scripts/lumos:105710`),所以依賴方向是接手視圖指向鏡頭,沒有反向。
- `_detect_test_dir` 加選填 `near`、`cmd_guard_scaffold` 傳 `about_code`:`about_code` 的路徑本來就相對 `_vault_repo_root(env)`(file: `scripts/lumos:40140`,`_about_code_path_kind` 用的是這一支),設計用的根跟它一樣,對齊。`cmd_guard_scaffold` 內部另用 `_repo_root_from_env(env)` 找平台根(file: `scripts/lumos:30762`),設計把兩個根換算成相對平台根再比,等於兩支根函式並存但各管各的。

**不對齊,見 j1(開頭清單的算法)與 j2(模組怎麼認)。**

## 問 2:命名與錯誤處理

**大致對齊。**

- 兩行訊息放進 `_lens_spec_notes` 回的 `extra` 那一組,跟「只在提交…裡、會談目錄沒有,沒算牽連:」同組(file: `scripts/lumos:88404`)。措辭沿用「沒算牽連:名字…」與既有的「超預算沒算:」。名字都過 `_lens_spec_names_line`,最多 20 個再加「另有 N」,跟 `_LENS_SPEC_MAX_NAMED` 的既有寫法一致(file: `scripts/lumos:88421`)。
- 「印原因、回 None、由呼叫端擋」有先例:`_situation_rule_target` 等也是先印再回 None,`cmd_guard_scaffold` 既有的「猜不到測試專案放哪」就是這樣接手(file: `scripts/lumos:31012`)。

**不對齊:**

- 欄位名 `over_cap_files`、`unknown_prefix_files` 帶 `_files` 尾,既有的 `only_in_commit`、`too_generic` 沒有(file: `scripts/lumos:88617`)。`skipped_files` 本身有 `_files`,所以鄰居自己就不一致。
- 名字長度:設計寫 120 字,既有的「只在提交裡」那行用預設 300 字(file: `scripts/lumos:87998`)。
- 回頭重讀以外的路徑,見 j3。

## 問 3:第二種做法

① **收不收的規則:一致。** `_node_code_ref_tokens` 只看第一段在不在 `top_dirs`,不看副檔名(file: `scripts/lumos:48190`)。設計明寫不另加副檔名條件,對齊。

② **`_spec_path_unknown`:同一套來源,另加過濾。**
- 它重用 `_arch_target_spec_bt_paths`(file: `scripts/lumos:88676`),這一點對齊。
- 但既有的 `_node_code_ref_tokens` 會把 `:12` 這種行號尾巴剝掉再判。`_spec_path_unknown` 的來源函式要求結尾是「點加英數字」,所以 `login/Login.kt:12` 會被漏列。設計在〈實務隱患〉自己承認了這點,屬於同一件事兩個抽取器行為不同,見 j4。

③ **補測試檔第三條路:不算另立一套,是第三種位置比對。**
- 同一個函式裡原本兩條路都是「比位置」(同資料夾、`tests/<X>` 對 `src/<專案>/<X>`)(file: `scripts/lumos:71841`),第三條只是多一種位置規則。
- 其他「測試對應被測檔」的做法:
  - `_testmap_*` 是照檔名剝尾綴加三路訊號建索引(file: `scripts/lumos:82394`,`scripts/lumos:82423`)。
  - 另有 `scripts/lumos:80685` 的同資料夾近似度排序。
  - 設計的「不接 `_testmap`、因為要先建索引」這個理由成立。
- 「測試檔判不判測試」仍走 `_nodehome_is_test`,沒有另立判斷,對齊。

④ **常數改成函式算出再保留舊名:對齊建構寫法,不對齊參數慣例。**
- 「依輸入而變的正規式現編、不快取」跟 `_test_name_boundary_re` 一致(file: `scripts/lumos:7458`)。`_lazy_re` 只收寫死的樣式(file: `scripts/lumos:7714`),設計的歸類正確。
- 不對齊的是參數:既有 `top_dirs` 是必填,設計的 `dirs` 預設回退成固定六種,見 j3。

## 問 4:落點合不合理

**合理,有一處要補字。**

- `Systems/派工鏡頭` 放共用開頭清單:合理。接手視圖的函式說明本來就寫「重用派工鏡頭的路徑正則與過濾」(file: `scripts/lumos:105704`),新增的兩行略過訊息也在鏡頭的 `extra` 組。
- `Systems/lumos-cli-read` 只補一句指路:合理。接手視圖的 KEY 行在那篇(`Systems/lumos-cli-read.md:53-54`),那篇沒寫負責範圍、已 7 萬多字,不適合再收主說明。
- `Systems/筆記內容審` 放補測試檔:合理。它的負責範圍明寫「也管回頭重讀守檔筆記」,但目前沒有任何句子講補測試檔,要新增一段。
- `Systems/test-profile-multiplatform` 放測試骨架挑資料夾:可以,但那篇的負責範圍明寫「不負責認一支檔屬於哪個 Gradle 模組」(`Systems/test-profile-multiplatform.md:8`),而新規則要從 `about_code` 算被測檔的模組。寫進去時要明講這裡只是用 `_srcset_hit` 切位置、模組的主認法在 `Systems/gradle模組認法`,否則範圍會對不上。`_detect_test_dir` 目前沒有任何 Systems 節點點名(只有計劃提過),等於這次才第一次有家講它。
- `Systems/gradle模組認法` 改寫「`_srcset_hit` 不直接給閘用」(`Systems/gradle模組認法.md:58`):合理,計劃已列。

## 不對齊的 finding

### j1(鄰居本身不一致,⚠ 交編排者):頂層資料夾清單多一種算法
severity: minor
blocking: 否

既有算 `top_dirs` 的方式已有三種:
- `{p.name for p in repo_root.iterdir() if p.is_dir() and not startswith(".")}`,不過濾 `CODE_SKIP_DIRS`(file: `scripts/lumos:4270`、`scripts/lumos:48271`)。
- `_nodehome_top_dirs(all_paths)`,從 git 樹取(file: `scripts/lumos:60555`)。
- `scripts/lumos:64097`、`scripts/lumos:76412` 從檔案清單取。

`_spec_path_dirs` 是第四種:加固定六種、略過名單、名字條件、200 上限。設計承認它是前兩處 iterdir 寫法的超集,而且明寫兩處不動。實際差別:`build/x.py` 在筆記認家與 refcheck 那邊算程式路徑,在鏡頭這邊不算。這是刻意的,但鄰居沒有共用函式可借,我判不出該不該順手統一,只能標 ⚠。

### j2(⚠ 交編排者):模組判斷有兩種
severity: minor
blocking: 否

設計用 `_srcset_hit` 切 `src` 的位置當模組,不用 `_gradle_module_of`。這是兩種「檔屬於哪個模組」的答案,但我判為不算第二種做法,理由如下:
- 設計的理由有一半成立:`_gradle_module_of` 明寫「不含根」,單模組專案答不出(file: `scripts/lumos:94965`);也切不出 `src` 之後的套件路徑。
- 同一個補測試檔函式裡呼叫的 `_nodehome_is_test` 用的 `_nodehome_layout`,本來就以 `"/".join(parts[:k+1])`(`src` 之前的路徑)當模組鍵(file: `scripts/lumos:60580` 附近)。所以「以 `src` 位置當模組」在這條呼叫鏈上已有先例,設計是跟它對齊。
- 但專案裡確實並存兩種模組觀:`_gradle_module_of` 靠建置檔,`_nodehome_layout` 與設計靠 `src` 位置。設計承認「模組資料夾裡又放一層沒有建置檔的 `x/src/…`」兩支答案會不同。
- `Systems/gradle模組認法` 的 WHY 寫明「判斷寫兩份會各自漂」(`Systems/gradle模組認法.md:16`)。建議該篇與 `test-profile-multiplatform` 都明記「src 位置法」是供補測試檔與骨架用的第二種、與建置檔法的分歧版型,免得下一個接手的人猜。

### j3:`dirs` 選填參數預設回退成固定六種
severity: minor
blocking: 否

`_node_code_ref_tokens` 的 `top_dirs` 是必填,漏傳會直接報錯。設計讓 `_lens_spec_code_cands`、`_lens_spec_commit_cands`、`_handoff_files`、`_dispatch_lens_spec_arch_text` 的 `dirs` 預設是固定六種。漏傳的呼叫端不會報錯,只會靜默退回舊行為,正是這個議題要修的那種靜默漏。

具體缺口:
- 設計列了要加參數的四支,沒列 `_lens_spec_code_files`,但它內部呼叫 `_lens_spec_code_cands(text)`(file: `scripts/lumos:88457`),必須也收 `dirs` 才能傳下去。
- 既有測試直接呼叫 `_lens_spec_code_files(root, text, None)`(file: `scripts/test_lumos.py:65588`),以後會靜默走舊行為。

另外「至少 N 支」是第三種「沒算完」寫法:既有是「算到一半」那一行加 JSON 的 `scan_truncated`(file: `scripts/lumos:88404`)。設計這裡刻意不設 `truncated` 而另寫「至少 N 支」。這個選擇有理由,但跟既有語意分叉了。

### j4:認不得的抽取器與既有抽取器對行號尾巴的處理不同
severity: minor
blocking: 否

見問 3 ②。`_node_code_ref_tokens` 剝 `:行號` 再判;`_spec_path_unknown` 來源函式要求結尾是點加英數字,帶行號的寫法被丟掉。設計在〈實務隱患〉承認了。同樣是「反引號裡的路徑」,筆記認家與鏡頭對 `` `x/y.kt:12` `` 的處理不一樣。建議在實作紀錄寫明是刻意的,並說明為什麼不先剝行號再判。

## 結論

不對齊共 4 條,其中 major 0 條
