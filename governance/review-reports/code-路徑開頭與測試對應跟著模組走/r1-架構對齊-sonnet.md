severity: minor

## F1 新寫的兩處直接呼叫 `unicodedata.normalize("NFC", …)`,專案另有共用的 `nfc()`
severity: minor
blocking: 否 因為只是寫法不一致,行為與 `nfc()` 完全相同。
- 位置:`scripts/lumos` 的 `_nfc_rel_under` 與 `_spec_path_unknown`。
- 問題:專案在檔案開頭有共用的 `nfc(s)`(`scripts/lumos:454`,它就是 `unicodedata.normalize("NFC", s)`),全檔用它約 255 次,直接寫 `unicodedata.normalize("NFC"` 的只剩零星舊處。這次新寫的兩處走了少數寫法。
- 重現:`grep -c "[^_a-z]nfc(" scripts/lumos` 得 255,`grep -c "unicodedata.normalize(" scripts/lumos` 得 20。
引句:「return unicodedata.normalize("NFC", p.resolve().relative_to(root_r).as_posix())」
引句:「key = unicodedata.normalize("NFC", body)」
file: `scripts/lumos:454` 共用的 `nfc()`。

## F2 目標架構那條路徑會算兩次開頭清單,鄰居是「算一次、往下傳」
severity: minor
blocking: 否 因為結果相同,只多一次列資料夾。
- 位置:`_dispatch_lens_spec_with_arch` 與 `cmd_dispatch_lens_spec`。
- 問題:`_dispatch_lens_spec_with_arch` 為了不重讀計劃,把 `read=rd` 傳進 `cmd_dispatch_lens_spec`(同一份計劃只讀一次的既有做法)。開頭清單卻沒跟著傳。`cmd_dispatch_lens_spec` 內部自己算一次 `_spec_path_dirs(root)`,外層又為目標架構段再算一次。`--arch-target` 走一次指令就對同一個專案根列兩次資料夾。
- 計劃與 Systems 說的是「兩個入口各自算一次」,在 `--arch-target` 這條路上實際是鏡頭入口自己加外層共兩次。
- 對照:`cidx`、`deadline`、`read` 在這一段都是算一次往下傳。
引句:「arch_text = _dispatch_lens_spec_arch_text(rd["root"], rd["vault_rel"], rd["text"], dirs=_spec_path_dirs(rd["root"]))」
引句:「dirs = _spec_path_dirs(root)」
file: `docs/lumos-toolchain-knowledge/Systems/派工鏡頭.md:110` 寫「兩個入口各自算一次專案的清單往下傳」。

## F3 同一種「用 `_srcset_hit` 切模組」在兩處各留一個形狀,程式內沒說明
severity: minor
blocking: 否 因為標準版型答案相同,而且 `t_guard_scaffold_module_dir` 有一組對照釘住。
- 位置:`_note_reread_srcset_cuts` 與 `_srcset_test_dir_cands` / `_srcset_near_mods`。
- 問題:兩處都用 `_srcset_hit` 切 `src` 的位置,但回的形狀不同。回頭重讀那邊的模組鍵是 `parts[:i]`,含 `src` 這一段。測試骨架那邊是 `parts[:i-1]`,不含 `src` 的字串。沒有共用的小函式,以後兩邊的切法可能各自漂移。
- 不用 `_gradle_module_of` 的理由只寫在計劃〈測試骨架找目錄〉倒數第二點與 `Systems/gradle模組認法` 的〈認「檔屬於哪個模組」有兩種方式〉。新函式的 docstring 只講「用 `_srcset_hit` 切」,沒提為什麼不用 `_gradle_module_of`。`gradle模組認法` 的 WHY 另有一條寫「判斷寫兩份會各自漂」。
- 理由本身站得住:單模組答不出、切不出套件路徑,而且每支檔有家本來就拿 `src` 之前當模組。
引句:「cuts.add((tuple(parts[:i]), parts[i], tuple(parts[i + 2:-1])))」
引句:「cands.append((k, "/".join(parts[:i - 1]), d))」
file: `docs/lumos-toolchain-knowledge/Systems/gradle模組認法.md:95` 兩種認模組方式的說明。

## 對齊
所有項目都在我讀到的範圍內,沒有重造輪子。

## 四問

1. 開頭清單與正規式(對照 `scripts/lumos:4270`、`scripts/lumos:48378`、`scripts/lumos:84111`):這一支是第三種「列專案根第一層」的寫法,而且合理。健檢與引用核對各自寫的是 `{p.name for p in repo_root.iterdir() if p.is_dir() and not p.name.startswith(".")}`,沒有略過名單與上限。`_spec_path_dirs` 是它們的超集,多了固定六種、`CODE_SKIP_DIRS`、空白與反引號條件、200 上限。計劃〈實務隱患〉第 285 行明說刻意不合併、那兩處不動。在 `rglob`、符號連結與 `sorted` 這幾個地方行為一致。`_spec_path_res` 模組層預編三條的做法,有 `t_lumos_module_level_regex_loads_on_old_python` 的②「拼接出來的正規式」守住。`_HANDOFF_TICK_PREFIXES` 拿掉後,漂移守衛改成比對同一支函式產出的三條正規式,仍會在兩邊分岔時翻紅。對齊。

2. 略過兩行與選填參數傳遞(對照 `_lens_spec_names_line`、`_LENS_SPEC_MAX_NAMED`、`_arch_target_spec_bt_paths`):名字一律過 `_lens_spec_names_line`,上限重用 `_LENS_SPEC_MAX_NAMED` 與 `_LENS_SPEC_MAX_FILES`,`_spec_path_unknown` 重用不回溯的 `_arch_target_spec_bt_paths` 並更新了它的 docstring。`dirs=None` 一律加在參數尾端、預設等於改前行為,跟 `cidx`、`deadline` 同形。`_lens_spec_code_files` 回五格,跟 `_lens_spec_linked` 回五格同形。不對齊只有 F2。

3. 認模組與測試骨架(對照 `scripts/lumos:95134`、`scripts/lumos:95209`、`scripts/lumos:70764`):`_DETECT_TEST_DIR_OLD = object()` 哨兵跟 `_RETRO_NO_BAD`、`_CHOICE_MERGE_NO_FILES` 等同一慣例。`rglob_under == "src"` 的判斷跟 `scripts/lumos:60655` 一致。擋下訊息「⚠ 偵測到多個測試目錄 …」沿用舊警告句式,接著由 `cmd_guard_scaffold` 既有的「擋下:猜不到測試專案放哪,用 --out 指定輸出目錄」收尾。`_nfc_rel_under` 算的是相對路徑,正好落在 `_path_resolves_in_root` docstring 所說「各處 `resolve().relative_to(...)` 是在算相對路徑」的例外,不算重造那道守衛。兩種認模組並存的理由在計劃與 Systems 都寫了,但不對齊的是 F3(切法形狀不同、程式內沒指路),以及 F1(NFC 寫法)。

4. 測試輔助(對照 `_nh_repo`、`_lr_repo`、`_lr_write`、`_rr_*`):新測試重用了 `_nh_repo`、`_nh_file`、`_nh_commit`、`_nh_node`、`_lr_repo`、`_lr_lens`、`_lr_write`、`_rr_touch`、`_rr_prepare`、`_na_head`。自己新增的 `_spd_root`(純資料夾與空檔)與 `_gsm_repo`(帶合約筆記與 Kotlin 設定的假專案)在同檔找不到現成的。既有的 guard scaffold 測試(約 `scripts/test_lumos.py:8172` 與 `:8530` 一帶)都是各自內嵌建專案,沒有可重用的輔助,所以沒有重造。暫存目錄、`try/finally` 加 `shutil.rmtree`,以及改 `time.monotonic` 後復原,都跟同檔慣例一致。對齊。

不對齊共 3 條,其中 major 0 條。

最嚴重等級:minor;blocking 共 0 條。
