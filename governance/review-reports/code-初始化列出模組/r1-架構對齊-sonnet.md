severity: major

鎖檔 `…d78d42.json.warming` 不存在(ls 回找不到),沒有可處理的鎖,照派工詞審查。臨時目錄已照指令刪除。

## 問 1 分層與依賴方向:大致對齊,有一處走訪路徑重複

- 對齊:S23 的接法跟 S22 一樣。`run_doctor` 內 `section("S23", …)`、`try/except Exception` 印軟提醒、`warn_soft`、`_vault_repo_root(env)`。對照:`scripts/lumos:3857`、`scripts/lumos:3863`。
- 對齊:判建置檔、設定檔都走既有入口,沒有自己判。用 `_gradle_has_build`(`scripts/lumos:96239`)、`_gradle_has_settings`(`scripts/lumos:96245`)、`_stack_scan_skip`(`scripts/lumos:44735`)、`_android_build_texts`(`scripts/lumos:51193`)、`_platform_decl_cfg`、`load_platforms`、`_module_cmds_error_why`、`_module_cmds_key_issue`、`_e2e_relpath_err`。
- 不對齊:新的 `_gradle_layout_fs` 是專案裡第三套往下找 Gradle 設定檔的走訪(見 A2)。
- 不對齊:新的 `_gradle_nearest_root` 是第三種「一個路徑往上最近的建置根」查法(見 A3)。

## 問 2 命名與錯誤處理:大致對齊

- 對齊:函式名 `_doctor_android_*_lines`、`_init_*`、`_gradle_*` 都跟鄰居前綴一致。S23 的輸出一律 `_esc_clean(…, _DOCTOR_LINE_MAX)`。init 的候選名走 `_kill_esc(...)[:80]`,同 `_init_cs_note`(`scripts/lumos:44946`)。
- 對齊:讀不了設定時的例外只接具體的幾種,外層再接 `Exception`,跟 S22 一樣。
- 不對齊:`_init_skeleton_done_lines` 回傳行再 print,鄰居 `_init_cs_warn`(`scripts/lumos:44952` 附近)是函式內直接 print(見 A5)。
- 不對齊:`_init_module_skeleton` 就地改傳入的 `body`(見 A5)。

## 問 3 第二種做法:有兩處

- `_init_gradle_scan` 回傳「裝六個小函式的 dict」,專案裡沒有先例(見 A1)。
- `_doctor_android_setup_load` 的 `(結果, 早退值)` 二元組(見 A4)。

### A1 回傳裝小函式的 dict 的快取物件
severity: major
blocking: 是
依據: file: `scripts/lumos:45046`
引句:「return {"plat_dir": plat_dir, "layout_of": layout_of, "gradle_root": gradle_root,」
- 既有的「第一次叫才掃」快取只有一種形狀:回傳一支不帶參數的函式,內部用 `seen = []` 記結果。`_init_android_probe`(`scripts/lumos:45046`)和 `_init_cs_probe`(`scripts/lumos:44935`)都是這樣。
- 新的 `_init_gradle_scan` 改成回傳 dict,裡面裝六個閉包(`plat_dir`、`layout_of`、`gradle_root`、`android`、`root_for`、`scanned`)。三份快取各用不同形狀:`layouts` 是 dict、`groot` 是 list、`probes` 是 dict。
- 我用 AST 掃過整份 `scripts/lumos`,回傳值含巢狀函式或 lambda 的 dict 的函式只有這一支,沒有第二個先例。
- 呼叫端也因此多了一種用法:`scan["layout_of"](rel)`、`scan["gradle_root"]()`,跟鄰居 `android()`、`cs_ambig()` 直接呼叫的寫法並存。
- 接手的人要在「單一閉包探針」和「閉包 dict」之間猜該用哪一種。
- 這支還把 Android 探針包在裡面(`probes[rel] = _init_android_probe(…)`),所以 `_init_config_skeleton` 裡原本的 `android = _init_android_probe(root)` 變成 `scan["android"]`。
- 要對齊,可以沿用單一閉包:`_init_gradle_root` 與 `_init_android_probe` 各自一支探針,共用的版面快取放在其中一支,或改成一個小 class。

### A2 第三套往下走 Gradle 樹的 os.walk
severity: minor
blocking: 否
依據: file: `scripts/lumos:51193`
引句:「for dirpath, dirnames, filenames in os.walk(base, followlinks=False):」
- 既有的 `_android_build_texts(nested_roots=True)`(`scripts/lumos:51193`)已經在往下走、用 `_gradle_has_settings` 認建置根、用 `_stack_scan_skip` 加「點開頭不進」剪枝。
- 新的 `_gradle_layout_fs`(`scripts/lumos:96263`)又寫了一份走訪,剪枝條件相同,另加 `d != "buildSrc"`。兩者的層數規則不同:前者 `max_depth=3`(`nested_roots` 時另有 2 倍的總上限),後者 `max_depth=6`。
- 同一個 repo 的 init 會用兩套不同的深度看同一棵 Gradle 樹:`_init_android_probe` 讀內容是 3 層,版面是 6 層。
- 新函式的 docstring 有講為什麼分開(列版面 vs 讀內容),也有點出只共用兩支判斷函式,所以結構上算有交代,我判 minor。
- 不確定:這是「同功能第二份」還是「不同功能」,要編排者裁。我偏向後者,所以不判 major。

### A3 第三種往上找最近建置根的寫法
severity: minor
blocking: 否
依據: file: `scripts/lumos:96225`
引句:「def _gradle_nearest_root(roots, rel):」
- 既有 `_gradle_root_of(roots, rel)`(`scripts/lumos:96225`)與 `_gradle_module_of`(`scripts/lumos:96157`)都是「一個路徑往上最近的建置根或模組」,靠 `_gradle_dir_prefixes` 逐層查集合。
- 新的 `_gradle_nearest_root` 用線性掃描加字串前綴比較,回傳 `None` 而不是 `""`。
- 新函式的 docstring 和 `_gradle_layout_fs` 的 docstring 都把空字串根說成「同 `_gradle_root_of` 的寫法」,但實作沒有共用。
- `_gradle_dir_prefixes` 有 `E2E_PATH_DEPTH_MAX = 64` 的層數上限(`scripts/lumos:58468`),而 `max_depth=6` 遠低於它,所以直接用 `_gradle_root_of` 應該行得通,只是要處理「root 自己是空字串」這個邊界。
- 這是第三個同義查法,但差異小。

### A4 `(結果, 早退值)` 二元組的第二格雙重語意
severity: minor
blocking: 否
依據: file: `scripts/lumos:44935`(專案內二元組的先例是 `(值, 錯誤說明)`,例 `scripts/lumos:143`、`scripts/lumos:12973`)
引句:「return None, ["設定檔的測試平台宣告不成立(最外層不是物件,或 profile 名字不認得),這段沒查"]」
- 既有的二元組先例都是 `(值, None)` 或 `(None, 失敗說明字串)`。
- 新的 `_doctor_android_setup_load` 第二格同時承載三種意思:`None`(段不適用)、行清單(要印的提醒)、成功時也是 `None`。呼叫端靠 `pdata is None` 之後直接 `return early` 才分得開。
- 結構是對的,但呼叫端要記得「兩格都 `None` 是不適用」。
- 同一個函式在 `_doctor_android_setup_lines` 裡 `None`=不適用、`[]`=沒漏寫、list=有問題,三態,而鄰居 `_doctor_*_lines` 一律回 list(空 list 就是沒事)。
- 這個三態加上 `run_doctor` 裡的 `if _as23 is None / elif not _as23` 分支,是新的形狀。不確定要不要算第二種做法,我判 minor,交編排者定奪。

### A5 init 終端輸出與 body 就地修改的小差異
severity: minor
blocking: 否
依據: file: `scripts/lumos:44952`
引句:「print("\n".join(_init_skeleton_done_lines(cfg_path, mod_n, mod_note, roots_note, scan)))」
- 鄰居 `_init_cs_warn(cs_note, cfg_path)` 與 `_init_choice_preview(body)` 都在函式內直接 print,新增的 `_init_skeleton_done_lines` 改成回傳 list 再由呼叫端 print。
- `_init_module_skeleton` 的 docstring 寫「就地寫進 body」,也就是就地修改傳入的 dict。同族的 `_init_cs_note(body, …)` 與 `_init_choice_preview(body)` 都只讀 body。
- `_init_gradle_subdir_body` 則是回傳新 dict。同一份 diff 內兩個函式處理 body 的方式不一致。
- 兩者都不影響正確性,只是讀的人要記得哪個會改、哪個不會。

不對齊共 5 條,其中 major 1 條
