severity: minor

## 核對過的主張

- 引句:「top_exts, main_exts = layout[0], layout[1]」與「kmp_exts = layout[2] if len(layout) > 2 else {}」:`_nodehome_layout` 改回三格之後,生產路徑的呼叫端都只把整包版面傳給 `_nodehome_is_test` 或 `_choice_is_test`,沒有人自己拆格子。
  - 依據: file: `scripts/lumos:61080`、`61423`、`61445`、`71945`、`74422`、`95641`、`103918`,都是整包傳遞。
  - 依據: file: `scripts/lumos:74680` 的 `tb.layout != tt.layout` 是整包比較,第三格多了只會更保守。
  - 用 grep 查 `= layout`、`layout[` 與 `top_exts` 後,只剩 `_nodehome_in_stack_test_dir` 一處拆格子。
- 引句:「允許直接用字面樣式的函式由 t_srcset_single_source 列名釘住。」:程式裡讀 `_PITFALL_DIFF_TEST_PAT` 的函式,實際上就是 `_scan_test_path`、`_arch_code_file`、`_arch_alignment_hints`、`_stack_changed_ok` 這四支。
  - 依據: file: `scripts/lumos:50246`、`79570`、`80820`、`80929`。
  - 這跟測試裡的 allowed 集合一致。
- 引句:「★選哪一種判法的準則(新呼叫點照這條選)★」逐支對照函式本體:
  - `_arch_code_file`(file: `scripts/lumos:79570`)用字面樣式,說明寫的一致。
  - `_arch_alignment_hints` 找同層鄰居時用 `_PITFALL_DIFF_TEST_PAT.search(p.name)`(file: `scripts/lumos:80820`),說明寫的一致。
  - `_stack_changed_ok`(file: `scripts/lumos:80929`)只用字面樣式,說明寫的一致。
  - `_e2e_default_excluded` 只問 `_srcset_sure_test`,另保留舊的任一位置 `src/test` 比對,說明寫的一致。
  - `_nodehome_in_stack_test_dir` 的 `_SRCSET_SURE_TEST_NAME_RE.fullmatch(parts[i]) or ext in kmp_exts.get(src, ())` 分兩種旁證,說明寫的一致。
  - `_rg_is_test_path`(file: `scripts/lumos:64958`)接受 `test*`、`androidTest*`、`*Test`,比名字規則寬。
  - `_tg_kind`(file: `scripts/lumos:68010`)除了 `_rg_is_test_path` 之外,還加一條 `Tests?\.(kt|java)$`,也比名字規則寬。
  - `_choice_is_test` 的行內條件 `endswith("Test") or startswith("test")` 同樣比名字規則寬。
  - 這三支「改之前就比名字規則寬」的說法與程式相符。
- 引句:「if _KT_DT_ERR or _scan_test_path(rel_file) or _stack_key_for_file(rel_file, repo_root) != "kt":」:所有改問 `_scan_test_path` 的呼叫點,都是說明所列的「認錯只會少掉提問或提示」那一類。我查了 `_pitfall_tier` 前 90 行,沒看到棧別題參與分級。
- 修補鏡頭①(行為證據):我在 `/tmp` 的暫存目錄各載入一次修前版與修後版,分別跑了配對案例 G1。
  - `_nodehome_is_test("app/src/abTest/kotlin/a/Pay.kt", layout([它, app/src/main/...A.kt]))`:修前 True,修後 False。
  - `svc/src/integrationTest/java/a/IT.java` 配 `svc/src/main/java/a/S.java`:修前 True,修後 False。
  - 與案例檔 G1 的 repair 兩條一致。
  - 暫存目錄已用 `rm -rf` 字面路徑刪掉。
- 修補鏡頭②(相鄰路徑):
  - 跨平台 `shared/src/androidUnitTest/.../T.kt` 配 `commonMain/.../C.kt`,在 `t_srcset_callers` 裡是 True。我沒另外跑,只讀測試內容與程式邏輯,未獨立重跑。
  - 只給兩格的舊形狀,以 Test 結尾的名字回 False,`test` 開頭的名字回 True。我實跑 `lay2[:2]` 驗證了前者。
- 修補鏡頭③:新發現見 j1、j2,兩者在修前都有對應狀態,見各條歸因。

### j1 版面第三格靠長度判斷相容,三處呼叫端預設值仍是兩格
severity: minor
blocking: 否
引句:「kmp_exts = layout[2] if len(layout) > 2 else {}」
說明:`_nodehome_layout` 改回三格,可是 `_nodehome_is_test(path, layout=({}, {}))`、`_choice_is_test(p, ({}, {}), ...)` 與 `layout = ... else ({}, {})` 三處預設值還是兩格,所以 `_nodehome_in_stack_test_dir` 才得用 `len(layout) > 2` 兜底。同檔裡版面形狀的做法,是呼叫端與預設值都用同一種形狀,沒有「依長度分支」這種寫法。整個生產路徑裡能傳進兩格版面的,只有這三個預設值。把這三處預設改成三格,就不用兜底分支。形狀有兩種,是每個新接手的人要多猜的地方。
歸因:有證據的修復回歸。修前沒有 `len(layout)` 分支(`git show fd39e07...:scripts/lumos` 搜 `len(layout)` 沒有結果),是修補新增的。
依據: file: `scripts/lumos:60785`(預設值 `({}, {})`)、`scripts/lumos:20276`、`scripts/lumos:95634`。
兩版查證:修前 `grep -n "len(layout)"` 無輸出;修後在 `scripts/lumos:60761` 命中。

### j2 「認到就停」的語意在判測試的各處不一致,每支檔有家與選擇點是「任一位置」
severity: minor
blocking: 否
引句:「一條路徑裡每個「src 加正式碼名」的位置都記、不提前停(只認 main 而且認到就停的舊寫法記得到的,這裡一格不少)。」
說明:`_srcset_hit` 與 `_scan_test_path`、`_e2e_default_excluded` 是由左到右認到第一個原始碼集就停,測試與註解都寫明。`_nodehome_in_stack_test_dir` 的迴圈與 `_choice_is_test` 則是逐個位置都看,說明沒有提它跟共用分類的取捨不同。我實跑:路徑 `app/src/main/java/a/src/testDebug/kotlin/X.kt`,另有 `app/src/main/java/a/src/main/kotlin/Z.kt` 時,`_nodehome_is_test` 回 True,`_scan_test_path` 與 `_e2e_default_excluded` 回 False。這只發生在路徑裡又出現巢狀 `src` 的怪路徑,實際影響很小。但同一族共用分類內有兩種停法,又沒在 `_scan_test_path` 的準則裡交代,因此降為 minor,交編排者決定要不要補一句說明。
歸因:未判定,偏原有行為。每支檔有家的「任一位置」迴圈是修前就有的寫法,這次只是把它沿用進新規則,我沒有逐一比對修前版。
依據: repro: `python3.14 -B` 載入修後的 `scripts/lumos`,執行 `m._nodehome_is_test(p, m._nodehome_layout([p, "app/src/main/java/a/src/main/kotlin/Z.kt", "app/src/main/kotlin/A.kt"]))`,輸出 `nodehome True scan False e2e False`。

## ⚠ 交編排者
- `_choice_is_test` 同時保留行內條件(`endswith("Test")`、`startswith("test")`、`sharedTest`),又新增 `_srcset_name_kind(ss) in _SRCSET_TEST_KINDS`。新增的那一條實際只多認 `androidTest*` 變體,其餘已被行內條件涵蓋,屬於同一函式內兩套判法並存。`_scan_test_path` 的準則有一句「不在這條準則內、改之前就比名字規則寬」帶過,但 `_choice_is_test` 自己的說明沒寫「行內條件是刻意保留的超集」。我判不準這算說明不全(minor)還是意圖已寫明,所以不列 finding。
- 沒附「[目標架構]」段,全部以同檔鄰居對照。

## 三問

1. 分層與依賴方向:對齊。
   - 新碼 `_srcset_*` 放在 `_gradle_*` 附近,呼叫端往下問它,沒有反向依賴;`_scan_test_path` 放在 `_TEST_INFRA_PATH_RE` 旁,跟 `_arch_code_file`、`_stack_changed_ok` 等同層。
   - `_nodehome_layout` 三格的消費端都只整包傳遞(file: `scripts/lumos:61080`、`61423`、`71945`、`95641`、`103918`),沒有人自己取格子。
   - 唯一拆格子的地方 `_nodehome_in_stack_test_dir` 在檔內,但它靠 `len(layout)` 兜底,見 j1。
2. 命名與錯誤處理:對齊,只有 j1、j2 兩條 minor。
   - 命名沿用 `_nodehome_*`、`_choice_*`、`_srcset_*` 前綴與全形中文說明風格。
   - 新函式回 `None` 或 `False`,不拋例外,跟 `_testmap_is_test`、`_nodehome_is_test` 一樣。
   - `kmp_exts` 是檔內第一個用縮寫命名的版面格,但說明裡寫明形狀。
   - `_scan_test_path` 的準則逐支對過,沒有說錯的地方。
3. 第二種做法:大致沒有。
   - 同一檔裡並存的幾種測試判法(字面樣式、`_srcset_sure_test`、`_srcset_is_test_code`、`_choice_is_test` 行內條件)都在 `_scan_test_path` 的準則裡寫明理由,並由 `t_srcset_single_source` 釘住。
   - 準則之外的差異就是 j2(停法不同)與 ⚠ 那一項。

不對齊共 2 條,其中 major 0 條
