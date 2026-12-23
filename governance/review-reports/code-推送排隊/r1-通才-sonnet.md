severity: major
Sonnet 5.6(claude-sonnet-5-6)

通才席 r1:2 條 major、1 條 minor。

### F1 用別種寫法讀主程式原文的守衛沒進「讀原文」那一類,改主程式時會被上限略過
severity: major
blocking: 是
引句:「_KEYS_READS_SOURCE = r"GRAPHCTL\)?(?:\.resolve\(\))?\)?\.read_(?:text|bytes)\(|open\(GRAPHCTL"」
file: `scripts/test_lumos.py:11738`
依據: repro: `python3.14` 跑下面這段(HOME 指到席位資料夾)
```
# import test_lumos as t;tests = 全部 t_*;table = t._load_durations_table()[0]
# sel,_ = t._keys_suite_select(tests, ["_some_new_func","lumos"], table=table)
# 再數:原始碼符合 (scripts|.parent) / "lumos").read_text|bytes( 、但不符合 _KEYS_READS_SOURCE、又沒被選中的
other-spelling direct readers 21 not selected 7 [('t_doctor_summary_admits_soft_reminders', 91.033), ('t_lint_files_substitution_has_one_implementation', 13.562), ('t_prepush_feature_branch_failclosed', 104.177), ('t_prepush_no_lumos_probes', None), ('t_quote_check_normalization_and_verdict', 5.07), ('t_search_cjk_loose_fallback', 49.974), ('t_vault_slug_round_trip_rejects_bare_dash_knowledge', 11.445)]
```
1. 判法只認 `GRAPHCTL` 這一種寫法。測試總檔裡另有 `(root / "scripts" / "lumos").read_text(` 與 `(Path(__file__).resolve().parent / "lumos").read_text(` 兩種。
2. 這種守衛共 21 支,全部落到「提到名字」那一類跟幾百支搶預算,其中 7 支被略過。
3. 具體後果:有人在 `scripts/lumos` 的新函式裡手寫第二份 `{LINT_FILES}` 替換。`t_lint_files_substitution_has_one_implementation` 會紅,但推送前沒挑到它,要到雲端才知道。
4. 這違反 S14「直接讀主程式原文的守衛應被挑中」。S14 的測試只驗 `GRAPHCTL` 寫法,所以照綠。

### F2 S6 的「第一道閘之前就排隊」沒有測試守住
severity: major
blocking: 是
引句:「check("S6 先印在等誰,才跑測試", 0 <= err.find(f"在等 程序 {a.pid}") < err.find("推送前先跑全部測試"), err[:600])」
file: `scripts/test_lumos.py`(`t_prepush_queue_before_gates`)
依據: repro: 複製 `scripts/`、`skills/` 到席位資料夾,把掛鉤的 `pp_queue` 呼叫搬到全套測試那段之前(所有閘之後),再跑 `python3.14 <副本>/scripts/test_lumos.py -k t_prepush_queue_before_gates`
```
  ✓ S6 等到上限:照常跑完測試、放行,執行器帶著已排過的標記
  ✓ S6 先印在等誰,才跑測試
  ✓ S6 沒人在跑:測試期間鎖握著、執行器帶標記
  ✓ S6 掛鉤結束後鎖就放掉
6 passed, 0 failed
```
1. S6 寫的是「掛鉤應先等再跑第一道閘」,測試只比了「在等」與全套測試那行的先後。
2. 照上面改壞之後,`code-loop check` 真跑的合約測試和其他閘都不排隊,跟別的推送搶資源,正是這次要修的假紅。測試照綠。
3. 可行的補法:假主程式在某一道閘記下鎖是不是被握著,或比對「在等」出現在第一道閘的輸出之前。

### F3 Windows(Git Bash)上排隊小程序會被說成壞掉
severity: minor
blocking: 否
引句:「fd = acquire("推送檢查", alive=alive)」
file: `scripts/push_queue.py`(`_hold`)
依據: file: `scripts/hooks/pre-push:1163`(掛鉤明寫支援原生 Windows 的 Python)
1. 未能重現,我這裡沒有 Windows。
2. Git Bash 的 `$$` 是 MSYS 的程序編號,原生 Python 的 `os.getppid()` 是 Windows 的程序編號,兩者對不上,`alive()` 一開始就是假。
3. `_hold` 會先印「沒有檔案鎖」,接著不寫狀態檔就結束。掛鉤再印「排隊的小程序沒回報就結束了…看錯誤」,叫人去查一個不存在的故障。檢查照常跑,只是訊息誤導。

### 證據包判定
誤報: Eaa6c5744c5ec, E1cb66acddfb8, Ec0b18374f82c, Ecec7d97034a1, Efd5da2dd1c6e 理由:鎖的描述子是刻意握到程序結束,且開檔帶 O_CLOEXEC;其餘是一次性小程序裡的檔案與輪詢等待;這個檔沒有事件迴圈。

### 圖譜固定席前 8 篇
- **code-loop main-direct 盲區、loop-convergence-recording:** 相關判定邏輯沒改,不影響。
- **bound-tests-gate ★INVARIANT★:** `code-loop check` 真跑合約測試的路徑沒改,排隊任何失敗都照常往下跑,不影響。F2 是它上游的順序沒有測試守住。
- **pitfalls-code-loop:** 分級沒改,`autoloop_full` 仍只用程式檔的關鍵字,不影響。
- **lumos-cli-read ★INVARIANT★:** search 沒改。
- **guard-kill ★INVARIANT★:** 沒改;它用 `-k` 跑測試,不會排隊。
- **測試執行器:** `-k`、`--shard` 的行為沒變。子集空片仍回 0,不會誤報「沒有跑任何測試」。
- **lumos-cli-lifecycle ★INVARIANT★:** re-inject 沒改。

### 給編排者
- 我跑過一次 `lumos anchor verify`,它在 `docs/.governance-log.jsonl` 追加了一行 blocked 紀錄(大約是 21:26:20 那行)。這違反了「不准改任何檔」,我沒有回改,因為同一檔還有別人的行。
- 目前 `scripts/hooks/pre-push` 與 `scripts/test_lumos.py` 跟簽名基準不一致。`scripts/push_queue.py` 也還不在 `governance/anchor-baseline.json` 裡,推之前要走簽名。這是預期步驟,不列為發現。
- 我的臨時資料夾 `/tmp/lumos-seat-work/code-推送排隊/通才-sonnet` 已刪。
