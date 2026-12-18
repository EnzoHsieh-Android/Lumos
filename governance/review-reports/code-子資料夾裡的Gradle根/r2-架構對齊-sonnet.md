severity: clean

我讀完了 r2-repair.patch 全文,也讀了 r2-snapshot.patch 裡 `scripts/lumos` 的全部 hunk。鄰居是對照 `scripts/lumos` 現行檔查證的,沒有查到跟既有做法不一樣的地方,所以沒有發現項目。

**1. 分層與依賴方向:對齊**
- `_gradle_has_settings` 放在 `_gradle_has_build` 旁邊(`scripts/lumos:95742`)。它呼叫 `_GRADLE_SETTINGS_NAMES` 和 `os.path`,跟鄰居同一層。
  - 它是「在檔案系統上看一層有沒有設定檔」的唯一一支。`_GRADLE_SETTINGS_NAMES` 在提交樹那邊只被 `_e2e_gate_tree`(`scripts/lumos:59710`)用,檔案系統上沒有現成的對應函式。
  - 它多收 `filenames` 參數,是因為用在 `os.walk` 迴圈裡。修補把原本內聯的 `is_root` 判斷搬進來,方向跟 `_gradle_has_build` 一致,也是修補把鄰居已有的做法收攏的一步。
- `_android_build_texts` 拆出 `_android_build_read` 後,仍是同一層的私有函式。`_android_build_texts` 的其他呼叫點(`_gradle_blocked_tasks`,`scripts/lumos:95660` 附近)沒帶新參數,行為不變。
- `_e2e_wrong_root` 用 `_nodehome_git`(`scripts/lumos:61223`)問 git 根。`_e2e_coverage_input` 也是這樣問 git(`scripts/lumos:60653` 附近)。它沒有自己開 subprocess,也沒有跨層直呼。
- `_e2e_wrong_root_blocked` 放在 `_e2e_worktree_e2e` 與 `_e2e_select_cmd` 之間,六個子指令直接呼叫,層次跟既有的 `_e2e_precheck` 一樣。

**2. 命名與錯誤處理:對齊**
- 命名:`_e2e_*` 前綴、`_gradle_has_*` 前綴都沿用鄰居。`_e2e_coverage_print` 對應 `_e2e_coverage_cmd`,跟 `_e2e_waive_list` 這類「子指令拆輸出」的寫法一致。
- 修補把 `os.fsdecode(out).rstrip("\r\n")` 改成 `os.fsdecode(_git_line(out))`,跟 `_git_line` 的其他呼叫點寫法一樣(`scripts/lumos:51587`、`scripts/lumos:51625`)。這是修補把手寫去尾收回到全專案統一的做法。
- 擋下訊息用 `_say_block`(`scripts/lumos:27217`),擋下時回 2,跟六個子指令原有的 `_say_block(...); return 2` 同一套。
- `.lumos/macrobench.json` 的路徑寫法(`here / ".lumos" / "macrobench.json"`)跟 `scripts/lumos:4686` 和 `scripts/lumos:56601` 一樣,都是內聯組路徑。
- `_e2e_history_cmd` 的修補(先 `root = Path(root).resolve()`,再 `_e2e_wrong_root_blocked`,再用 `root / E2E_HISTORY_REL`)跟其他五個子指令的 `root = Path(root).resolve()` 開頭一致。

**3. 第二種做法:沒有**
- 認建置根:原本內聯在 `_android_build_texts` 裡的 `is_root` 判斷,修補後收進 `_gradle_has_settings`。檔案系統上認建置根現在只有這一種寫法。
- 認 git 根:`_e2e_wrong_root` 的用途(問出 git 根並比對設定檔)在專案裡原本沒有現成函式。`_lens_repo_root`(`scripts/lumos:71015`)走 `_lens_git`、一律回 git 印的根。`_lint_wt_toplevel` 一帶(`scripts/lumos:51575` 附近)是給收工路徑在不信任目錄上用的。兩支語意跟這裡不同。這裡用 `_nodehome_git` 再 `_git_line`,是 e2e 區既有的問法。
- ⚠ 判不準、僅供編排者知悉(不算不對齊):`_e2e_wrong_root_blocked` 的訊息用 `_nodehome_show` 顯示路徑,e2e 區其他輸出多用 `_esc_clean`。`_say_block` 本身已過 `_out_clean`,而且 `_e2e_precheck` 也有直接把路徑放進訊息的先例(`scripts/lumos:58981`),所以我不列為發現。

不對齊共 0 條,其中重大 0 條
