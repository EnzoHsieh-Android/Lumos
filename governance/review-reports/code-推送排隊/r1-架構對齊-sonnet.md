severity: major
claude-sonnet-5-6

## 發現

### F1 鎖檔的開法另寫了一套,沒用既有的安全開檔函式
severity: major
blocking: 是
引句:「return os.open(p, os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_CLOEXEC", 0), 0o600), None」
file: `scripts/push_queue.py:80`
依據: repro: 在假家目錄的 `.cache/lumos/push-queue.lock` 放一個具名管道,分別呼叫 `push_queue._open_lock(lumos)` 與 `lumos._regular_own_fd(同一路徑, os.O_RDWR|os.O_CREAT, 0o600)`(python3.14,HOME 指到沙盒)
```
push_queue._open_lock -> True None isreg= False
lumos._regular_own_fd -> None
```
1. 專案在家目錄快取開檔寫入時,共用的做法是 `_mkdir_trusted_under_home`、`_trusted_private_dir`,再接 `_regular_own_fd`。`_home_cache_append_line`(`scripts/lumos:93062`)就是這樣寫。
2. `_regular_own_fd`(`scripts/lumos:2019`)會擋符號連結、具名管道、非一般檔和別人的檔,它的說明明寫曾因另抄一份而漏掉擁有者檢查。
3. 新碼只沿用了目錄檢查,開檔自己寫了一份,少了「是不是一般檔」與「是不是自己的」兩項。上面的輸出顯示,管道會被新碼當成鎖檔收下。
4. `_open_lock` 手上已經有載入好的 `lumos` 模組,改叫 `_regular_own_fd` 就能接上。`O_CLOEXEC` 在 Python 是預設行為,不需要另加。
5. 判 major 的理由是它屬於第二種做法。實際資安風險低,因為目錄已驗過是自己的、別人不可寫。

### F2 執行器用字面字串設「已排過」標記,沒用具名常數
severity: minor
blocking: 否
引句:「_os_env.environ["LUMOS_PUSH_QUEUE_HELD"] = "1"」
file: `scripts/test_lumos.py:58757`
依據: file: `scripts/test_lumos.py:58379`
1. 同類的程序間標記在執行器裡用具名常數 `_FANOUT_CHILD_ENV`。
2. 新碼在 `push_queue.py:24` 定義了 `HELD_ENV`,執行器卻另抄一份字面值。掛鉤是 bash,只能寫字面,不算在內。

## 三問

**1. 分層與依賴方向:對齊。**
- `push_queue.py` 放在 `scripts/`,呼叫端是掛鉤與測試執行器,`lumos` 不反向呼叫它。
- 它用 `SourceFileLoader` 載入 `lumos` 借共用判定(`_in_ci`、目錄信任檢查),跟 `scripts/scenario_probe.py:912` 起的 `_load_lumos` 同一做法。
- 掛鉤的 `pp_queue`、`pp_queue_done` 沿用同檔的 `pp_` 前綴,暫存檔放在 `$_PP_TMP`,收尾併進既有的 EXIT trap(跟 `impact_done` 並列)。
- 沒有跨層直呼。

**2. 命名與錯誤處理:大致對齊,F2 一條。**
- `main(argv=None)` 加 `sys.exit(main())`,跟 `scripts/usage_scan.py:230` 起一致。
- 訊息一律印到 stderr;耗時表讀不懂時回 2 並印「擋下:」,跟分片那條路(`scripts/test_lumos.py:58801` 附近)一致。
- 寬接 `except Exception` 後印出型別名,跟 `scenario_probe.py` 的 `_codex_home_dir` 一致。
- 環境變數的數值解析退回預設,跟 `_confirm_tty_timeout` 同一路數。
- 新增到 `ANCHOR_FILES` 的寫法跟鄰近項目一致。

**3. 第二種做法:不對齊,F1 一條。**
- 用 `fcntl.flock` 本身不算第二套:`_ledger_heal_locked` 已在用核心檔案鎖。非阻塞輪詢是因為要印持有者、設上限,計劃也寫了不重用 `_excl_lock_try` 的理由。
- `_holder` 用 `isprintable()` 濾控制字元,鄰居已有多處同樣的行內寫法(`scripts/lumos:54572`、`hooks/claude/_hookshared.py:165`),不算新做法。
- 工具鏈本體的判法:掛鉤與執行器看資料夾,`_is_toolchain_repo` 看 `SKILL.md`。兩種寫法在既有碼裡本來就並存,⚠ 不另開條。

## 圖譜鏡頭(固定席前 8 篇)

| 筆記 | 判定與依據 |
|---|---|
| code-loop 守衛 main-direct 盲區 | 不影響:掛鉤改動只加排隊與子集訊息,`code-loop check` 那段沒動。 |
| bound-tests-gate(★INVARIANT★) | 不影響:合約測試閘本體沒動;排隊在各閘之前,沒拿到鎖也照跑。 |
| pitfalls-code-loop | 不影響分級:只改 `affected_keys` 與子集欄位,`autoloop_full` 仍只吃程式檔關鍵字,筆記已同步改寫。 |
| lumos-cli-read(★INVARIANT★) | 不影響:`search` 路徑沒動。 |
| guard-kill(★INVARIANT★) | 不影響:`guard kill` 沒動。 |
| 測試執行器 | 有改到它負責的入口(排隊、關鍵字子集),新行為已寫回該篇。 |
| loop-convergence-recording | 不影響:沒碰記帳。 |
| lumos-cli-lifecycle(★INVARIANT★) | 不影響:沒碰 re-inject;`CLAUDE.md` 改的是「本 repo 的測試子集」那節,不在注入區塊內。 |

這次沒有附表態記錄或「[目標架構]」段。我沒有跑任何測試,只做了上面那一個小實驗;我自己那層沙盒資料夾已刪除。

不對齊共 2 條,其中 major 1 條。
