severity: major

## 1. 選擇點那格的 `choice.skip_dirs` 另用一條讀法,沒走既有的 `_choice_skip_dirs_at`
severity: major
blocking: 是
引句:「dirs = _choice_skip_dirs_config(cfg)[0]」
佐證:`/Users/enzo/harness/lumos-csharp-port/scripts/lumos:80853`(`_choice_skip_dirs_at(root, rng)`)、`/Users/enzo/harness/lumos-csharp-port/scripts/lumos:80813`(`_choice_skip_dirs_config`)、`/Users/enzo/harness/lumos-csharp-port/scripts/lumos:82855`(`_choice_skip_here`)

專案裡取 `choice.skip_dirs` 只有一條路。`_choice_skip_dirs_at(root, rng)` 讀「範圍起點與主線分叉點」那個可信版本的設定,算不出可信版本就當沒設,警告另外印。`_unseen_prep` 手上已有 `rr` 和 `rng`,卻改讀工作目錄那份 `cfg`(`_unseen_decl_cfg` 解出來的),再自己呼叫 `_choice_skip_dirs_config`。

`_unseen_choice_cell` 的 docstring 聲明「只提醒、沒有繞過的動機」。但接手的人會在兩種讀法之間猜。

- 工作目錄與可信版本的設定不同時,「提醒:這次改到 N 支 .cs 正式碼」的支數,會和 `choice-points` 實際略過的檔對不上。
- 改 `skip_dirs` 的規則時,要記得兩處都動。

⚠ 交編排者:改用 `_choice_skip_dirs_at` 會多一次 git,也會多出警告字串要丟掉或轉印。這是取捨,不是單純的 bug。但依派工詞的錨,「另一種讀設定方式」算第二種做法。

## 2. 「讀設定、套 `load_platforms(cfg=)`、擋 stderr」另寫一份,跟 `_kill_cfg_load` 同形
severity: minor
blocking: 否
引句:「warned = set(_PLATFORM_ROOT_WARNED)」
佐證:`/Users/enzo/harness/lumos-csharp-port/scripts/lumos:27677`(`_kill_cfg_load`)、`/Users/enzo/harness/lumos-csharp-port/scripts/lumos:27704`(`_kill_check_ctx`)、`/Users/enzo/harness/lumos-csharp-port/scripts/lumos:6505`(`load_platforms`)

`_kill_cfg_load` 已經做同一件事:先自己把 `config.json` 當 JSON 解,再 `load_platforms(cfg=)`,並用 `redirect_stderr` 接走警告。`_unseen_decl_cfg` 加 `_unseen_decl` 是第二份。

差別有兩點。新版要判「有沒有宣告」,因為沒設定時 `load_platforms` 會回預設。新版也要還原 `_PLATFORM_ROOT_WARNED`。這是合理的新需求,所以不判 major。但專案現有的 `*_load_config` 讀法有五種(`_lint_load_config`、`_testlayers_load_config`、`_cochange_load_config`、`_impact_load_config`、`_kill_cfg_load`),這是第六種。

⚠ 專案本身就不一致,沒有唯一的既有做法可對。

## 3. `_sc_numstat` 手寫 `subprocess.run` 加逾時,偵測逾時的方式也有兩種
severity: minor
blocking: 否
引句:「left = None if deadline is None else _git_timeout(deadline)」
佐證:`/Users/enzo/harness/lumos-csharp-port/scripts/lumos:73393`(`_lens_git(quote=True, binary=True, timeout=)`)、`/Users/enzo/harness/lumos-csharp-port/scripts/lumos:72936`(`_lens_git_dl`)、`/Users/enzo/harness/lumos-csharp-port/scripts/lumos:51716`(`_nodehome_git`)

專案已有帶 `core.quotePath=false`、位元組輸出、逾時的 git 包裝 `_lens_git`,另有 `_lens_git_dl`(吃 `deadline`)。`_lens_git` 的 docstring 也寫了「不另寫第三個 git 包裝」。

`_sc_numstat` 沿用原函式的手寫 `subprocess.run`,又自己加了 `except subprocess.TimeoutExpired`。截止時間的算法已改用既有的 `_git_timeout`,這部分對齊。

同一份 diff 裡,逾時有兩種判法:

- `_sc_numstat` 靠例外。
- `_unseen_prep` 的 `_nodehome_list` 那段,事後看 `_git_timeout(deadline) <= 0` 推斷。

另外 `None if deadline is None` 這個特例,是因為 `_git_timeout(None)` 回的是 cap 20 而不是「不設限」。

結構大致對,所以判 minor。

## 4. 新的「提醒:」行輸出管道跟 `choice-points` 鄰居不同
severity: minor
blocking: 否
引句:「print(ln, flush=True)」
佐證:`/Users/enzo/harness/lumos-csharp-port/scripts/lumos:81776`(型錄缺檔的「提醒:…」走 stderr)、`/Users/enzo/harness/lumos-csharp-port/scripts/lumos:81784`(「沒檢查到:…」走 stderr)、`/Users/enzo/harness/lumos-csharp-port/scripts/lumos:58209`(`cmd_test_guard` 的訊息分 stderr 與 stdout)

`cmd_choice_points` 裡所有「沒檢查到」與「提醒」都印 stderr,只有統計與清單印 stdout。新的沒看提醒行印 stdout,而且排在標題「改動選擇點」之前。

test-guard 的候選清單本來就印 stdout,那邊沒有不一致。

## 三問

1. **分層與依賴方向:對齊。**
   - 共用判斷 `_unseen_files` 放在 code-loop 區塊(`scripts/lumos:86492`),`cmd_choice_points` 與 `cmd_test_guard` 往後呼叫它。
   - 同樣的方向已有先例:盲判區 `scripts/lumos:79575` 呼叫 `_codeloop_disp_range`。
   - 範圍走 `_codeloop_disp_range`(`scripts/lumos:79327`)、終點清單走 `_nodehome_list`(`scripts/lumos:51733`)、工具副本走 `_vendored_skip`、測試檔判法走 `_choice_is_test`,都沒有另寫。
   - 收尾掛勾放進 `_CodeloopKg.fin`,`arm_unseen` 與 `disarm_unseen` 成對,沒有直接改 `on_ok`。
   - 唯一的偏離是 finding 1。

2. **命名與錯誤處理:大致對齊,有一處不一致。**
   - 命名上,`_UNSEEN_*` 常數、`_cl_say_unseen`(同 `_cl_say_lint_ok`)、`last_unseen`(同 `last_arch`)都跟鄰居一致。
   - 錯誤處理與 `last_arch`(`scripts/lumos:86905`)一致:任何例外只記成文字,不寫治理帳、不改 rc。
   - 檔名與副檔名輸出用 `_kill_esc`,同 `choice-points` 的 `_kill_esc(rel)`。
   - 不一致的是 finding 4 的輸出管道。

3. **第二種做法:兩處(finding 1、2),其餘對齊。**
   - **memo dict 參數對齊。** 專案已有同類寫法:
     - `_count_actual(tree, pr, memo)` 用 `if key not in memo` 的懶算法,在 `scripts/lumos:63555`。
     - `_tg_next_nonspace(stripped, k, memo)` 在 `scripts/lumos:56638`。
     - `_kill_check_ctx(repo_root, pdata=None)`:一次判定共用的狀態 dict,可預先放好設定,在 `scripts/lumos:27704`。
     - 判定函式自己的 `merge_cache = {}`,在 `scripts/lumos:86795` 附近。
   - **截止時間對齊。** `_UNSEEN_BUDGET = 20.0` 同 `_DISP_BUDGET`(`scripts/lumos:77889`)的寫法,r3 已改用既有 `_git_timeout`(`scripts/lumos:72928`),沒有第二種截止時間寫法。
   - **兩處偏離。** 一是 `skip_dirs` 另一條讀法(finding 1),二是 `load_platforms` 外殼第六份(finding 2)。

總結:不對齊共 4 條,其中 major 1 條
