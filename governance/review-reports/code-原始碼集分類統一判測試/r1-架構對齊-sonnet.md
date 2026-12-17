severity: minor

我只看了 patch 和 `scripts/lumos`、`scripts/test_lumos.py` 現況,沒改檔、沒跑測試。鎖檔那段依派工詞略過。

**1. 分層與依賴方向:大致對齊,有三處留下第二套判法**

- 對齊的部分:
  - 新碼放在單檔 `scripts/lumos` 裡,貼著 `_gradle_test_module` / `_gradle_module_parts` 那一帶(`scripts/lumos:94960` 起)。這跟 `_gradle_module_of`(`scripts/lumos:95056`)同一篇筆記管,位置一致。
  - `_scan_test_path` 放在 `_PITFALL_DIFF_TEST_PAT` 旁(`scripts/lumos:50230`),它往後呼叫 `_srcset_is_test_code`。依賴方向是「共用入口 → 名字規則」,同檔內向前引用在本專案是常態。
  - 九個呼叫點確實都改成問 `_scan_test_path`,守衛 `t_srcset_single_source` 用 AST 釘住直接讀字面樣式的函式只剩四支。我用 grep 驗過,剩下的是 `_scan_test_path` 本身、`_arch_code_file:79545`、`_arch_alignment_hints:80795`、`_stack_changed_ok:80904`,跟列名一致。
- 沒收乾淨的部分:
  - 已改接的 `_choice_is_test` 還留著自己的名字判法(`endswith("Test") or startswith("test") or == "sharedTest"`),只是後面多 OR 了 `_srcset_name_kind`(見 j1)。
  - `_choice_skip_dir_ok` 還在自己判 `segs[-1] == "main" or endswith("Main")`(`scripts/lumos:95484`),沒改問 `_srcset_name_kind(...) == _SRCSET_MAIN`(見 j2)。
  - `_e2e_default_excluded` 保留原本 `("test","androidTest")` 的字面比對,再 OR 上 `_srcset_kind`(見 j3)。
  - `_rg_is_test_path`(`scripts/lumos:64933`)和 `_tg_kind`(`scripts/lumos:67985`)是明講不改的,屬刻意不收,見 j4。

**2. 命名與錯誤處理:大致對齊,有兩處小不一致**

- 底線前綴、模組常數大寫(`_SRCSET_*`)、docstring 寫白話繁中加計劃連結,都跟鄰居一樣。
- `_srcset_hit` 回 `(kind, parts, i)` 三元組,沒命中給 `(None, parts, -1)`。這跟 `_e2e_scope_hit` 回 tuple、`_tg_kind` 回字串或 None 的風格同類。
- 不一致處:
  - 函式名 `_scan_test_path` 不照鄰居的 `_<域>_is_test(_path)` 形狀(`_nodehome_is_test`、`_testmap_is_test`、`_rg_is_test_path`、`_choice_is_test`)。
  - 種類值用中文字串常數(`"正式碼"` 等),`_tg_kind` 回的是英文 `'test'|'main'`。不過測試語料本來就用這三個中文字,專案內部其實對齊。(見 j5,我傾向不算)

**3. 第二種做法:沒有自創切路徑工具,但整併後仍有殘留的第二、第三套**

- 新增的 `_srcset_hit` 是原本四處各自內聯的 `parts[i]=="src"` 迴圈的收斂版,不是另起一套。刪掉 `_CHOICE_COV_TEST_SRCSET_RE` 和 `_TEST_PAT` 兩個舊副本,方向對。
- 殘留見 j1 到 j4。
- 測試端:
  - 暫存專案用 `tempfile.TemporaryDirectory(prefix="gctl-…")`,這在 test 檔有 215 處先例。
  - `_e2e_tgit` 在 `scripts/test_lumos.py:20753`,模組層快取也有先例(`:34`、`:11473`)。
  - 開子程序是 `subprocess.run([sys.executable, GRAPHCTL, …])`。
  - `check` 和 `_load_lumos_inproc` 的用法都照既有慣例,沒有另起一套。
  - 唯一偏離:`t_srcset_callers` 為了要真型錄,自己組 `env` 帶 `LUMOS_KT_CATALOG`。檔內註解有說明理由,不算偏離。

## 發現

### j1 `_choice_is_test` 在已改接的函式裡仍內聯一套名字判法
引句:「if ss.endswith("Test") or ss.startswith("test") or ss == "sharedTest" or _srcset_name_kind(ss) in _SRCSET_TEST_KINDS:」

舊的 `endswith/startswith` 判法跟新增的 `_srcset_name_kind` 並排。新規則已認得 `testX`、`xxxTest`、`androidTestX`,所以舊兩條幾乎被包含,只有 `startswith("test")` 接小寫(如 `testing`)這類才多認。這是在同一個函式裡留了兩套名字規則,與「收成一套」的目的相反。

severity: minor
blocking: 否
依據: file: `scripts/lumos:95452`

### j2 `_choice_skip_dir_ok` 仍用自己的 main 判法,沒改問共用的 `_srcset_name_kind`
引句:「(KMP 的 commonMain、androidMain、jvmMain 等同正式碼)」

這段說明文字出自被審的 patch 周邊。實作上 `_choice_skip_dir_ok` 仍是 `segs[-1] == "main" or segs[-1].endswith("Main")`。新增了 `_SRCSET_MAIN_NAME_RE` 和 `_SRCSET_MAIN`,卻沒讓它接上,是留下的第二套。patch 同時把 `_nodehome_layout` 改成問 `_SRCSET_MAIN`,兩處對 main 的認法因此不一致,例如 `Main` 開頭大寫會被舊法認、新法不認。

severity: minor
blocking: 否
依據: file: `scripts/lumos:95484`

### j3 `_e2e_default_excluded` 保留舊字面比對,與新分類重疊
引句:「return (any(parts[i] == "src" and parts[i + 1] in ("test", "androidTest") for i in range(len(parts) - 2))」

`_srcset_kind(p) in _SRCSET_TEST_KINDS` 已涵蓋 `test` 與 `androidTest`。舊那一行純屬冗餘。不過兩者「認到就停」的語意不同:舊的掃全部位置,`_srcset_hit` 停在第一個認得的名字。路徑如 `app/src/main/java/a/src/test/X.kt` 舊法判排除、新法判正式碼。這個行為差異沒被任何測試點名,只在 `_srcset_kind` 的路徑測試裡間接出現。

severity: minor
blocking: 否
依據: file: `scripts/lumos:58145`

### j4 ⚠ `_rg_is_test_path` 與 `_tg_kind` 是刻意保留的第三套,守衛只比單向
引句:「check("S6 共用分類說是測試碼的,回頭重讀與測試防竄改也說是", not out, str(out))」

`_rg_is_test_path` 還是 `startswith(("test","androidTest")) or endswith("Test")` 的獨立名字規則。守衛只檢查「新規則說是,舊兩支也說是」這一個方向。反方向,例如舊規則認得 `testing/`、新規則不認,沒有釘住。作者已在 `_scan_test_path` 與 `_TEST_INFRA_PATH_RE` 旁的註解寫明刻意不改,也明講理由,所以歸成「專案已有的取捨」,不硬判成 major。這是否算「收完又留第二套」交給編排者裁。

severity: minor
blocking: 否
依據: file: `scripts/lumos:64933`

### j5 函式命名與鄰居的 `_is_test` 形狀不同
引句:「def _scan_test_path(rel):」

鄰居都是 `_<域>_is_test*`,這支改叫 `_scan_test_path`。它的 docstring 也說是「風險掃描那一家提問類共用的判定」。傳回 `bool` 這點一致,只有命名形狀不同。純命名偏好,標記備查,不要求改。

severity: minor
blocking: 否
依據: file: `scripts/lumos:64933`

不對齊共 5 條,其中 major 0 條
