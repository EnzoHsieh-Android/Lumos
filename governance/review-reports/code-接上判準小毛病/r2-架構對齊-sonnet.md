severity: clean

審查依據是 r2-snapshot.patch 與 r2-repair-review.patch,另對照 repo 內既有程式。

**1. 分層與依賴方向:對齊**
- `_git_line` 是 `scripts/lumos` 裡的純字串小函式,放在 `_project_wire_cmd` 前面(`scripts/lumos:36679` 附近)。它不呼叫別的函式。
- 呼叫它的有 `_install_project_hint`(`scripts/lumos:36713`)、`_kill_plat_top`、`_git_toplevel`(`scripts/lumos:45028`),都在同一支檔案內,沒有跨層直呼。
- `_project_wire_cmd` 多判 `scripts/hooks`,走的是 install 提示、enforcement、bootstrap 本來就共用的那一個判準(`scripts/lumos:41943`、`39472`),沒有另開一份。
- `lumos-entry-hook.py` 只改了提醒字樣,依賴方向沒動。
- 掛鉤檔匯入不到主程式,所以 `_wt_changed_nofilter` 保留手寫去尾,符合掛鉤獨立檔的分層。

**2. 命名與錯誤處理:對齊**
- 命名:`_git_line` 與鄰居 `_git_toplevel`、`_lens_git`、`_lint_wt_git`、`_testmap_git` 同樣是底線開頭的 git 小工具。
- 錯誤處理:`cmd_enforcement` 用 `try/except OSError` 包住判準呼叫,退回 `(None, "")`,跟 `_install_project_hint`(`scripts/lumos:36728`)的包法同形。只是一個回 `None`、一個退回一般建議,兩處的收尾本來就不同。
- 日誌:新增的碼沒有新的輸出管道。

**3. 第二種做法:沒有引入,對齊**
- `_git_line` 取代的是各處散落的 `.strip()`。我 grep `"--show-toplevel"` 往後 6 行,`scripts/lumos` 裡已找不到 `.strip()`,沒有兩套並存。
- 「主程式一個小函式、逐字複本留手寫」跟專案既有做法一致。專案本來就是「複製加守衛」,不抽共用模組。例子:
  - `scripts/test_lumos.py:21727`:`_e2e_ai_pending_one` 是主程式同名函式的逐字複本,有守衛比對。
  - `scripts/test_lumos.py:29216`:三支掛鉤的解析函式逐字相同,有守衛比對。
  - `scripts/test_lumos.py:29495`:各掛鉤的複本逐字相同,有守衛比對。
  - `scripts/test_lumos.py:142432`:`t_lwt_r3_nofilter_verbatim` 比對 `_wt_changed_nofilter` 全文。
- 例外已寫進 `_git_line` 說明(`scripts/lumos:36680` 附近)與筆記(`Systems/lumos-cli-lifecycle` 的 PITFALL 行)。
- 掛鉤檔與三處 git 路徑旗標仍用 strip,這是修補前就有的舊寫法,已用 Issue `Issues/取git路徑去尾寫法剩餘不一致` 登記延後,不是這次新引入的。

A1(說明用,不計入不對齊)
severity: clean
blocking: 否
引句:「兩份都留同語意的手寫去尾(只去一個換行),不改走這支。」

不對齊共 0 條,其中 major 0 條
