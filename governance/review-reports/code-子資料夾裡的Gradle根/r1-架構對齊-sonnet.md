severity: major

## 三問

1. **分層與依賴方向:對齊。**
   - 新的 `_e2e_wrong_root` 和 `_e2e_wrong_root_blocked` 放在 `_e2e_worktree_e2e` 旁邊,屬於 `_e2e_*` 這一層。
   - 它們只往下呼叫 `_nodehome_git`(`scripts/lumos:61224`)、`_nodehome_show`(`scripts/lumos:61232`)和 `_say_block`(`scripts/lumos:27217`)。這跟 `_e2e_check_cmd`、`_e2e_coverage_input`(`scripts/lumos:60654` 一帶)問 git 的走法一致。
   - 六個子指令各自接一行,沒有放進 `_android_e2e_dispatch`(`scripts/lumos:60754`)。分派那支只拆參數,所以沒有跨層。
   - `_android_build_read` 是從 `_android_build_texts` 拆出來的同層私有函式,依賴方向不變。`_e2e_coverage_print` 也是同樣的拆法,命名跟 `_lint_android_print`、`_macrobench_print` 這類 `*_print` 一致。
   - 唯一不對齊的是「問 git 根」的取值方式,見 A1。

2. **命名與錯誤處理:大致對齊,有兩處小差異。**
   - 擋下訊息用 `_say_block`,回傳碼用 2,跟六個子指令既有的寫法一致(例如 `scripts/lumos:60734` 附近)。
   - git 失敗回 None、當成判不出來,對應 `_nodehome_git` 失敗回 None 的語意。
   - 不一致的地方是 `_e2e_history_cmd` 接的位置(A2),以及 git 路徑去尾的寫法(A1)。

3. **第二種做法:有一個明確的第二種,另有一個可疑的。**
   - 去掉 `rev-parse --show-toplevel` 輸出結尾換行的做法,跟專案統一的 `_git_line` 不同(A1)。
   - 掃描時在檔案系統上認「建置根」是行內自寫,沒有抽成具名函式(A3)。

---

### A1 取 git 根時用 `rstrip("\r\n")`,沒有走 `_git_line`
severity: major
blocking: 是
依據: file: `scripts/lumos:42563`(`_git_line` 的說明:`scripts/lumos` 取 git 路徑一律過這支,不准 strip/rstrip)
引句:「top = Path(os.fsdecode(out).rstrip("\r\n")).resolve()」

`_git_line` 的說明寫明:取 git 路徑一律過它,只去 git 自己加的那一個換行。目錄名可以本身以換行或空白結尾,多吃一個字就會算成另一個目錄。

新碼自己用 `rstrip("\r\n")`,會吃掉多個換行和回車。這是專案裡原本已經統一好的規則,現在多了第二種寫法。

專案自己的結構守衛也會抓到它。我把 `scripts/test_lumos.py:54196` 的 `_git_path_strip_sites` 單獨取出,拿來掃 HEAD 的 `scripts/lumos`。結果恰好點到一條:`lumos:59121: os.fsdecode(out).rstrip("\r\n")`。所以 `t_git_toplevel_keeps_dir_name_trailing_newline` 的③結構守衛應該會變紅。我只跑了守衛函式,沒有跑整支測試。

修法是改成 `_git_line(out)` 再 `os.fsdecode`。

### A2 `_e2e_history_cmd` 的接法位置和另外五支不同
severity: minor
blocking: 否
依據: file: `scripts/lumos:60734`(`_e2e_check_cmd` 先 `root = Path(root).resolve()`,再接擋下一行;`_e2e_select_cmd`、`_e2e_waive_cmd`、`_e2e_coverage_cmd`、`_e2e_judge_cmd` 同樣)
引句:「        _say_block(f"--last 要是正整數(拿到 {last!r})")」

`_e2e_history_cmd` 原本就不先 resolve `root`,新的檢查接在 `--last` 驗證之後、`Path(root).resolve()` 之前(`scripts/lumos:59472`)。差異有兩個:
- 其他五支都是先 resolve 再檢查。
- 派發給它的 `args.e2e_repo` 預設是 `.`,所以訊息會印成「這裡(.)沒有…」,其他五支印的是實際路徑。

結構沒錯,只是跟鄰居的次序和訊息內容不一致。

### A3 掃描時認建置根是行內自寫,沒有具名函式 ⚠ 判不準
severity: minor
blocking: 否
依據: file: `scripts/lumos:95743`(`_gradle_has_build` 的說明:在檔案系統上看一層有沒有建置檔,只有這一支;`_gradle_build_dirs_fs`(`scripts/lumos:95749`)與提交樹版 `_gradle_build_dirs_at` 成對)
引句:「is_root = any(fn in _GRADLE_SETTINGS_NAMES and _os.path.isfile(_os.path.join(dirpath, fn))」

這裡在檔案系統上判「這個資料夾是不是建置根」(設定檔存在、是一般檔、不是符號連結),寫成 `_android_build_texts` 迴圈裡的行內判斷。提交樹那邊另有 `_gradle_build_roots`。專案既有慣例是把檔案系統那一半抽成具名函式,跟提交樹版成對,例如 `_gradle_build_dirs_fs` 對 `_gradle_build_dirs_at`。

我把它標 ⚠ 的理由:
- 這份計劃〈名詞〉明寫了這是有意的:只用「設定檔所在資料夾」這一種,而且要跟提交樹版一致(一般檔、非連結)。
- 鄰居裡「一般檔且非符號連結」本身就不統一:`scripts/lumos:98868` 用 `islink or not isfile`,`scripts/lumos:60340` 用 `lstat` 加 `S_ISREG`,`_gradle_has_build` 只用 `isfile`。所以專案沒有單一的標準做法可對。

是否要抽成具名函式,交編排者裁。

---

不對齊共 3 條,其中重大 1 條

**補充:** 派工詞附的鎖檔 `/Users/enzo/.cache/lumos/dispatch-lens/02e53fbbe68ae8177be5f43a2dcc177aebae74752559c150f9a54eaa6e9355cd.json.warming` 檢查時不存在。我沒有刪任何鎖,也沒有改 repo 內任何檔。

我沒有跑 `rm -rf /tmp/lumos-seat-work/code-子資料夾裡的Gradle根/架構對齊-sonnet`。這次沒有建立過那個臨時目錄,所以沒有需要清掉的東西。
