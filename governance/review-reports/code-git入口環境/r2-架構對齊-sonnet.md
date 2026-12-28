severity: minor

### 1. doctor 新增的那句提醒沒照 doctor 的提醒排版

severity: minor

blocking: 否

引句:「print("  這個資料夾如果是別人整包給你的:lumos 還沒防它 git 設定裡的內容過濾器」

依據: file: `scripts/lumos:5713`

doctor 的提醒行用 `⚠` 開頭(鄰居如 `scripts/lumos:3337`、`:3341`),要敲的指令獨立一行。同一段上方 `_soft_tail` 的註解(`scripts/lumos:5705` 一帶)也寫明這是該檔既有慣例。這句是沒有標記的裸 `print`,插在結論分隔線前,不走 `warn_soft`,也不算進「另有幾段提醒」。不印成告警可能是刻意的(它每次都出現),這一點標 ⚠ 交編排者。

歸因:有證據的修復回歸。`git show "<版本>:scripts/lumos" | grep -n '這個資料夾如果是別人整包給你的'`:5458bd4d 沒有命中,6ee44bb 命中第 5713 行。

### 2. 「會執行專案程式」的提醒有兩種寫法:新表一套,guard kill 另外手寫一套

severity: minor

blocking: 否

引句:「綁定測試必須翻紅(會執行這個專案自己的測試與設定,只對信任的專案用)」

依據: file: `scripts/lumos:122188`

這次新增了 `RUNS_PROJECT` 表加 `RUNS_PROJECT_NOTE`,由 `_fill_help_when` 統一灌到 epilog(`scripts/lumos:121246`)。`guard kill` 已經在表裡,又在 `help=` 裡手寫了一句措辭不同的版本。實跑結果:
- `guard kill --help` 末尾印的是統一那句。
- `guard --help` 的清單印的是手寫那句。
- 表裡其他指令的 `help=` 我沒有逐支核對。守衛是否涵蓋這句手寫字串,我也沒有查。⚠

改措辭時要改兩處。要讓上層清單也看得到,應由 `_fill_help_when` 照同一張表處理。

歸因:有證據的修復回歸。`git show "<版本>:scripts/lumos" | grep -n '會執行這個專案自己的測試與設定'`:5458bd4d 沒有命中,6ee44bb 命中第 122188 行。

### 3. 索引複本用 atexit 收尾,是主程式裡唯一一處(⚠)

severity: minor

blocking: 否

引句:「atexit.register(lambda: os.getpid() == me and shutil.rmtree(box, ignore_errors=True))」

依據: file: `scripts/lumos:98808`

鄰居的暫存資料夾收法是呼叫端 `try/finally`(`_dotnet_child_tmp` 配 `_dotnet_child_tmp_drop`)、`_LINT_WT_REG["borrowed_dirs"]` 登記、開跑前掃殘骸。`grep -n atexit scripts/lumos` 只有這一處。

新碼沿用了登記格與時限常數 `_LINT_NEW_STALE_SEC`,docstring 也寫了理由(整個行程共用一份複本,而且提交檢查會 fork)。結構對得上,只有收尾掛點是新的。要不要算「第二種做法」升 major,交編排者裁。

掃殘骸那段迴圈跟 `_lint_new_clean_stale`、`_isolated_worktree_sweep` 形狀相近。前者寫在函式內、只掃檔案,後者綁工作樹,都不能直接拿來用,所以不另列。

歸因:有證據的原有漏查。同樣的 grep,5458bd4d 已有 `atexit`(第 98790、98808 行),6ee44bb 仍有。

---

## 鏡頭三問

**1. 分層與依賴方向:對齊。**
- `_git_custom_merge`(`scripts/lumos:67821`)走 `_lens_git`,`_nodehome_merge_own_changes` 與 `_codeloop_own_changes` 共用它。
- `_git_diff_env`(`:98814`)由 `_lens_git`(`:98846`)與 `_testmap_git`(`:95115`)自動套上。原本就直接呼叫 `subprocess` 的地方只多傳 `env=`,沒有新增跨層。`_nodehome_git`(`:67434`)仍經 `_lens_git`。
- `test_quality.py` 不反向匯入主程式,改由入口把環境放在 `args.user_env` 交過去。
- 鉤子不匯入主程式,`memory-sweep.py` 經 `_hookshared._harden_git_env`,跟 `check-graph-sync.py:1019` 同一個入口。

**2. 命名與錯誤處理:大致對齊。**
- `_git_entry_env`、`_git_user_env`、`_git_hook_env` 沿用 `_git_*` 命名。
- `_git_diff_env` 失敗時原樣回 `env`;`_git_custom_merge` 判不了算「有」,呼叫端回 `None` 或哨兵值,跟鄰居一樣。
- `RUNS_PROJECT` 跟 `HELP_WHEN`、`EVIDENCE_NEEDS` 放在一起,命名一致。
- `memory-sweep.py` 的防護設不上就不清掃,跟 `check-graph-sync.py` 的 `_SHARED_OK` 一致。

**3. 第二種做法:見發現 2、3。**
- git 防護現在有三份清單:入口的 `_GIT_ENTRY_CONFIG`、不信任目錄的 `_GIT_UNTRUSTED_FIXED`、鉤子的 `_GIT_UNSAFE_CONFIG`。分工寫在註解裡,不列為不對齊。
- `_git_user_env` 跟既有的 `_git_foreign_env`、`_choice_shard_scrub_env` 用途不同,而且是串接使用。
- `memory-sweep.py` 用整份 `os.environ` 複本還原,主程式是逐變數還原。鉤子不能匯入主程式,不列。

## 固定席與 pitfalls
- 固定席:這次沒有附(鏡頭計算超時),不判。
- pitfalls 唯一的風險型樣(`scripts/lumos` 98838 附近開檔):用 `with open(..., "x")`,會關檔,不影響。

## 修訂輪三問
1. **原問題的修復有什麼行為證據?** 未判定。我跑了 `TMPDIR=<臨時目錄> timeout 100 python3.14 scripts/test_lumos.py -k t_git_entry_env`,它一直在排隊(前面有別的測試程序),到時限還沒開跑。
2. **修補處的正常、錯誤與相鄰路徑還成立嗎?** 未判定。行為上只跑了 `guard kill --help` 與 `guard --help`,兩個都正常印出。
3. **新發現的同一案例,修前、修後各是什麼?** 發現 1、2 在修前(5458bd4d)沒有,修後(6ee44bb)有。發現 3 修前修後都有。

臨時目錄裡的程式副本 `r` 已刪。

不對齊共 3 條,其中 major 0 條。
