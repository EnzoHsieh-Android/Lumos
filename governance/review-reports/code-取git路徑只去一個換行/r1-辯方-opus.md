裁決: evidence

**建議嚴重度:minor。** 這條 finding 的事實部分是對的:同一行在五處各寫一份,也沒有逐字比對的守衛。但它算不上專案錨定義的 major,也就是「引入第二種做法,或自創工具函式而鄰居已有同功能」。理由有三。

**反證一:`_hookshared.py` 的範圍只到兩支鉤子,另外三支本來就不接它**
- `scripts/hooks/claude/_hookshared.py:6` 檔頭第一句寫明,它是「收工點名(check-graph-sync.py)與收工寫法檢查(stop-lint-hook.py)兩支共用的那幾段」。
- 用 grep 查,匯入它的只有 `check-graph-sync.py` 和 `stop-lint-hook.py`。`scripts/lumos:37770` 的安裝清單註解也只寫「收工點名與收工寫法檢查共用的程式」。
- lumos-entry-hook、ci-status-hook、impact-hook、_hookevent 都不匯入它。這幾支只在收尾時用 try 匯入 `_hookevent`(`lumos-entry-hook.py:420`、`ci-status-hook.py:278`、`impact-hook.py:852`、`impact-hook.py:1125`)。
- 用 finding 的修法把這一行搬進 `_hookshared`,會讓開場提醒、CI 提醒、影響鏡頭、事件寫入器四支各多一條匯入失敗的路徑。這正是 finding 自己在「另一面」承認的代價。
- `_hookevent.py` 被每支鉤子匯入。它反過來去匯入 `_hookshared`,等於共用模組再接共用模組,架構上比現在更差。
- 規則原文在 `docs/lumos-toolchain-knowledge/Systems/hook信任邊界.md:91`:「只是功能退化的,**可以**走共用模組,但兩條守衛要一起加」。它是「可以」不是「應該」,所以 finding 說「依該規則應放共用模組」是誤讀。

**反證二:`removesuffix` 是標準庫方法,不是自創工具函式,也不是第二種做法**
- `str.removesuffix` 是 Python 內建方法,鄰居裡沒有一支「同功能的工具函式」被繞過。唯一的同功能函式 `_git_line` 在 `scripts/lumos`,鉤子匯入不到。
- 圖譜把「匯入不到」記成既有理由:`Systems/CI回流開場提醒.md:21` 的 RULE 寫 hook 是獨立檔、import 不到主程式。`Systems/掛鉤存活事件.md` 與 `CI回流開場提醒.md:25` 都記了同一根因。
- 先例 `_wt_changed_nofilter` 的處理也一樣。`scripts/lumos:36899` 寫「鉤子匯入不到這支」,做法是複本,不搬進共用模組。
- 這次分支也把那份逐字複本的 `--git-path` 改成同一寫法 `gp.removesuffix(b"\n")`,兩份同步改(`check-graph-sync.py:430`、patch 第 361 行與第 547 行)。
- 改完以後,五支鉤子和主程式複本對 git 路徑輸出只剩一種寫法。這次改動是收斂成一種,沒有引入第二種。

**反證三:「五處寫法不同」不是去尾語意不同,差異在各函式原本的回傳形狀**
- 五處的去尾那一步一模一樣,都是 `r.stdout.removesuffix("\n")`(`lumos-entry-hook.py:27`、`ci-status-hook.py:33`、`_hookevent.py:152`、`check-graph-sync.py:543`、`impact-hook.py:805`)。
- 周邊的寫法不同,是照各函式改動前原本的回傳形狀保留下來的:有的回 `Path` 或 None,有的回字串或 None,有的退回 project_root。patch 第 332、383、411、440、469 行的舊版本來就是這些形狀。
- 這個差異之前就被審過並放行:`check-graph-sync.py:537-540` 記著「那幾支失敗時各有各的退法……只是命名沒對齊,不改名」(代碼審 r6 架構對齊席 F2)。
- 漂移的風險有行為測試擋著。`scripts/test_lumos.py:50829` 的 `t_hooks_git_root_keeps_dir_name_trailing_newline`,在目錄名以換行結尾的 repo 裡真的去跑四支取根函式。任何一支漂成會吃掉目錄名換行的寫法就會紅,不必靠逐字比對。
- 另外,`t_git_toplevel_keeps_dir_name_trailing_newline`(約 `scripts/test_lumos.py:50886`)會用語法樹掃描,擋下 scripts/lumos 與鉤子檔裡用 strip、rstrip、splitlines、split 處理 git 路徑輸出的寫法。

**剩下的真缺口(minor,不構成 major)**
- `impact-hook.py:801-806` 的 `_common`(取 `--git-common-dir`)不在那支四函式的行為測試裡,只有語法樹守衛擋 strip 類。如果它漂成 `[:-1]` 之類,守衛擋不到。
- 修法建議:在 `t_hooks_git_root_keeps_dir_name_trailing_newline` 補一組 impact-hook 的案例,用以換行結尾的裸庫或共同目錄來測。不必搬進共用模組。

我沒有改 repo,也沒有建自己的臨時目錄,所以不需要刪任何東西。
