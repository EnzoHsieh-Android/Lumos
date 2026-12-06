severity: minor

## 不對齊清單

### A1 修補筆記列出的「守衛掃描範圍外取用點」不全,漏了 post-commit
severity: minor
blocking: 否
引句:「shell 掛鉤用 $(git rev-parse --show-toplevel),命令替換會吃掉所有結尾換行,目錄名以換行結尾時取根失敗、cd 不進去就 exit 0 整道閘放行」
- 對照的鄰居:file: `scripts/hooks/post-commit:40`,它的寫法跟 `scripts/hooks/pre-commit:38` 逐字相同,都是 `REPO_ROOT="$(git rev-parse --show-toplevel)"` 接 `cd "$REPO_ROOT" || exit 0`。
- 新 Issue「shell掛鉤取git根吃掉結尾換行」的 about_code 只列 pre-push 和 pre-commit,正文也寫「pre-push、pre-commit」。同樣寫法還有三處沒列:`scripts/hooks/post-commit:40`、`scripts/fetch-notesmd.sh:18`、`scripts/graph-rename.sh:21`。後兩支的寫法是 `|| pwd`。
- 這是筆記的涵蓋範圍沒有跟程式對齊,程式本身沒有第二種做法,所以只判 minor。
- 歸因:有證據的原有漏查。
  - 查證命令是 `grep -rnE 'rev-parse[^|]*--(show-toplevel|...)' scripts/`,不含 test_lumos.py 與 scripts/lumos。
  - 前版 511b8c08 與後版 fcc5be04 的 `scripts/hooks/post-commit:40` 相同,這次程式沒動。
  - 我沒有 clone 前版來逐字比對,「相同」是依據 r3-repair-review.patch 只動三篇筆記、程式未動這一點推得。

### A2 ⚠ 掛鉤各自手寫一行 `removesuffix("\n")`,而 `_hookevent.py` 本來就有共用模組的位置,交編排者判
severity: minor
blocking: 否
引句:「同 scripts/lumos 的 _git_line(掛鉤是獨立檔、匯入不到):只去 git 加的那一個換行,目錄名本身可以以換行或空白結尾」
- 對照的鄰居:file: `scripts/hooks/claude/_hookevent.py:149`。這支被 ci-status-hook、impact-hook、lumos-entry-hook、check-graph-sync 等匯入(例如 `ci-status-hook.py:278`、`impact-hook.py:852`、`lumos-entry-hook.py:420`)。
- 這次同一語意在五處各手寫一份:`_hookevent.py:152`、`ci-status-hook.py:33`、`impact-hook.py:805`、`check-graph-sync.py:543`、`lumos-entry-hook.py:27`。
- 為什麼不判 major:
  - 修前每個掛鉤本來就各自寫一份 `strip()`,這次是把各份的語意對齊,沒有新增一套。
  - `_hookshared.py` 的檔頭規則和 Issue 的「全程 fail-open、不接共用模組」說明了理由:共用模組漏帶會讓掛鉤整支放行。
  - 逐處用註解對照 `_git_line`,再加 ast 守衛 `_git_path_strip_sites` 掃 `scripts/hooks/claude/*.py`,這是有機械防護的複本。
- 要編排者判的是,既有的 `_hookevent._root_from_cwd` 能不能被 ci-status、lumos-entry 的 `_repo_root` 直接呼叫。兩支各自還有逾時預算的差異(`ci-status-hook.py` 用 `_inner_budget`,`_root_from_cwd` 固定 3 秒),這點不能直接算成重複。
- 歸因:未判定,因為這是設計取捨而不是缺陷。

## 三問

1. 分層與依賴方向:對齊。
   - 掛鉤只用標準庫,沒有新增跨層匯入,也沒有反向依賴(`lumos-entry-hook.py:13-17` 的匯入沒變)。
   - `scripts/lumos` 內的取用點都走同層的 `_git_line`(`scripts/lumos:36892`)。我核對過這些路徑取用點:`27841`、`37295`、`41538`、`53836`、`59207`、`60051`、`60870`、`45199-45200`(逐字複本刻意手寫,有 `t_lwt_r3_nofilter_verbatim` 守著),沒有再發現 strip 類。
   - 例外是危險指令確認掛鉤的 `bypass-ask-hook.py:662`(`_git_out`),修補筆記已列為已知,我認同。
   - 測試端的 `_gp_*` 小函式放在被測的 `t_` 函式之前,跟測試檔既有的 helper 位置一致。

2. 命名與錯誤處理:對齊。
   - 新增的 `_git_path_strip_sites`、`_gp_*`、`_GIT_PATH_FLAGS` 都用底線開頭。
   - 測試函式內 `import ast as _ast`,和 `test_lumos.py:9885`、`17514`、`30116`、`42377`、`50669` 起的寫法一致。
   - 紅綠案例用 `check(...)`,跟檔內其他守衛一致。
   - 前置斷言(`★前置★`)也是既有慣例。
   - 掛鉤的 `or None` / `if ... else ""` fail-open 錯誤處理沒變。

3. 第二種做法:沒有 major 級的第二種做法。
   - 只有 A2 那一項(掛鉤複本),已交編排者。
   - 舊的逐行正則守衛被 ast 守衛取代,沒有新舊並存。我確認 `t_git_toplevel_keeps_dir_name_trailing_newline` 已改呼叫 `_git_path_strip_sites_in_repo`。
   - scripts/lumos 這邊沒有 `_git_line` 與 strip 兩套並存的取用點。

## 修補配對案例的證據

- claim:shell 掛鉤的取根在目錄名以換行結尾時會失效。
  - input:`git init` 建名為 `sh` 加一個換行的目錄,在子目錄用 bash 跑 `R="$(git rev-parse --show-toplevel)"; cd "$R" || echo CDFAIL`。
  - expected:`cd` 失敗。
  - case_source:我自己在臨時目錄跑的。
  - after(fcc5be04 的 pre-commit 第 38 行寫法):取到的根少了結尾換行,輸出 `CDFAIL`,症狀與筆記相符。
  - before:程式沒動,行為相同。
  - attribution:有證據的原有漏查,筆記描述屬實。
  - 備註:pre-push 第 38-39 行是 `|| exit 0`,pre-commit 第 38-39 行是 `cd ... || exit 0`,所以「靜默放行」成立。
- 未驗範圍:
  - 我沒有跑掛鉤取根函式的 Python 行為測試,因為指示不跑完整測試。
  - 我沒有 clone 前版 511b8c08 做兩版對照。
  - 筆記列的 `scenario_probe.py:708` 和 `_git_out` 兩處,我只讀碼確認存在,沒有實跑。

不對齊共 2 條,其中 major 0 條
