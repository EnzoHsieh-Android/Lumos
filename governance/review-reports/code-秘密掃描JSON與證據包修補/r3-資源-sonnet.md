severity: minor

## Finding 1:放行命中與還沒放行的命中共用 2000 筆上限,放行的會把該逐條回答的真命中擠掉
severity: minor
blocking: 否
引句:「    for head, group, fp in ((_LENS_EVIDENCE_MUST, sec, False), (_LENS_EVIDENCE_WAIVED, waived, True)):」
這條的實際行為在 `_evidence_pack_items` 與 `_evidence_cap_secrets`(`scripts/lumos`)。
- 這一輪新增的 `waived: true` 條目,跟還沒放行的命中放在同一個 `secret-scan` 來源。
- `_evidence_cap_secrets` 先照檔名排序,再把第 2000 筆之後的整筆刪掉,不分有沒有放行。
- 修補前放行的命中根本不進包,所以不會擠掉真命中。現在排序靠前的放行命中會先佔滿名額。

**失敗場景**
- 範圍內有 2100 筆已放行的命中,檔名在 `a/` 底下。
- 另有 5 筆真命中,檔名在 `z/` 底下。
- 結果:真命中全被刪,派工詞不會出現「逐條必答」那一節。
- 只剩狀態列的「另有 N 筆沒寫進來」提示這件事。

**重現(同一案例,兩版)**
- case_source:我自己造的輸入。
- input:2100 筆放行加 5 筆真命中,直接呼叫 `m._evidence_pack_build`,共用腳本是 `exp/crowd.py`。
- expected:5 筆真命中都留在包裡。
- 修後 9234b8737:`items 2000 unwaived kept 0 omitted 105`。
- 修前 e583c8c64:`items 2000 unwaived kept 2000 omitted 105`。這一版沒有 `waived` 旗標,5 筆真命中跟其他條目一起被當成未放行計入,結果沒有比較意義。
- comparison:修前路徑裡放行命中根本不進包,所以不會擠掉真命中。修後路徑會,不過觸發要求單一範圍有 2000 筆以上放行命中,所以降為 minor。
- 歸因:有證據的修復回歸。「修補前放行命中不進包」是從讀程式與修前的行為推出來的,不是跑修前版量到的。

## 資源鏡頭的正向主張(都附同一案例證據)

1. **Ctrl-C 一次、Ctrl-C 兩次(連送、間隔 1.5 秒)、SIGTERM、SIGHUP:gitleaks 群組與 `lumos-secret-scan-*` 暫存資料夾都被收乾淨,離開碼 130。**
   - case_source:自造專案,PATH 前面放一支「`version` 回 8.30.0、其餘 `exec sleep 120`」的假 gitleaks。
   - input:`lumos evidence-pack e9cfcc3..d4cf364 --out …`,用 `exp/drive.py` 在 gitleaks 啟動後送訊號。
   - expected:程序消失、暫存資料夾消失。
   - 修後:每種情況都是 `gitleaks(sleep) alive: False`、`tmp left: []`。連送兩次的情況另外在乾淨的 TMPDIR 下重跑 8 次,全部乾淨。
   - 修前版沒有跑。`borrowed_dirs` 這一格是這一輪新增的,修前路徑沒有 `lumos-secret-scan-*` 的收尾。
   - 歸因:修後正常。是否為修復的功勞(修前會殘留)沒有跑修前版,標未判定。
2. **逾時路徑:** `budget_sec=2` 配上睡著的 gitleaks,`secret-scan --json` 約 3.8 秒回 `{"status": "timeout", …}`,離開碼 0,程序與暫存目錄都沒有殘留。
3. **preexec_fn 的訊號遮罩解除:** 我把 `_lint_spawn_preexec` 裡的 `SIG_UNBLOCK` 改成 `pass`、把 `_ss_touched` 的 `preexec_fn` 改成 `None`,各跑一次,`t_lint_spawn_child_mask_clean` 與 `-k touched` 都翻紅。這兩處的測試抓得到。
   - 每次變異前我清過 `__pycache__`,事後用 `git checkout` 還原。
   - 這一項的輸出是併在背景作業的 tail 裡讀到的,第一個變異的結果判讀沒有第二個那麼確定。
4. **二分截斷成本:** 條目數對時間、記憶體、整份序列化次數如下。
   | 條目數 | 時間 | 序列化次數 | 峰值記憶體 |
   |---|---|---|---|
   | 2 萬 | 3.2 秒 | 17 | 14 MB |
   | 10 萬 | 7.2 秒 | 19 | 61 MB |
   | 30 萬 | 21.2 秒 | 20 | 182 MB |
   - 次數是 log N 級,沒有二次方。
   - 修前版 e583c8c64 已經是同一個二分演算法,10 萬筆 11.5 秒,所以不是這一輪才引入的。
5. **`preexec_fn` 的安全性:**
   - 閉包裡不做 import,只呼叫 `pthread_sigmask`。
   - 搭配的 `_lint_wt_fsize_cap` 的 `resource` 是在建立閉包時先 import 好的。
   - `_ss_touched` 的 Timer 執行緒是 Popen 之後才啟動,spawn 當下沒有其他執行緒。
   - 未驗:preexec 在子程序內失敗會變成 `SubprocessError`(不是 `OSError`),不會被 `except OSError` 接住,只會走到外層的 error 分類。我沒有造出能讓它失敗的輸入。
6. **lumos-lintproj 殘骸清掃(`_isolated_worktree_sweep`):**
   - 只掃系統暫存區裡 `lumos-lintproj-*` 前綴、父目錄 mtime 超過 86400 秒、且沒有 keep 標記的資料夾。
   - 父目錄 mtime 就是建立時間,所以只有跑超過一天的工作樹才會被別的程序誤掃。
   - 這段程式碼不在這份 diff 裡,只有測試新增。

## 未驗範圍
- `_dispatch_lens_evidence` 新增的 `_lens_full_sha`、`_mainline_ref`、merge-base、`cat-file` 等 git 呼叫都沒帶 deadline,每次預設上限 20 秒。
- 我沒有在卡住的 git 下實測,所以無法確認派工掛鉤 45 秒內層上限加舊版退路重叫會不會超出,只能標未判定。
- 第一個訊號落在 `mkdtemp` 回傳與 `_ss_tmp_register` 之間的極小空窗,理論上會漏一個暫存資料夾。
- 沒有跑任何不帶 `-k` 的全套。

## manifest 判定
1 條併發類(threading / global)claims 依指示判範圍外、標誤報。

## 圖譜固定席逐條答
- guard-kill:不影響。這份 diff 沒碰 guard kill 的 rc 優先序,也沒碰它的 `--json` 輸出。
- pitfalls-code-loop 與 loop-convergence-recording:不影響。這份 diff 沒改這兩個系統的檔,只有 `secret-scan` 與證據包路徑。
- lumos-cli-read(search 不排除 stale):不影響。
- bound-tests-gate:不影響。
- lumos-cli-lifecycle(re-inject 只覆蓋 sentinel 之間):不影響。
- 測試假綠形態(還原翻紅釘要配前置斷言):守住。`t_evidence_pack_secret_tmp_on_force` 有「`before` 暫存資料夾當時存在」這個前置斷言,我也實際翻紅驗過 preexec 那兩處。
- design-loop(設計審處置閘):不影響。
- 其餘「超出上限只列名」的節點:不是這份 diff 的牽連範圍,沒有逐條判。
- 「這次新增的殘留算不出來」那題:答「無」。編排者已查 `git diff --stat a71be7b83..HEAD -- governance/residual-index.json` 為空,所以沒有新增殘留的問答可重問。

## 三問
1. **原問題修復效果的行為證據:** 第 1 點與第 2 點。真實訊號加真實子程序,收尾乾淨。
2. **修補處的正常、錯誤與相鄰路徑是否仍成立:** 二分截斷的正常路徑成立,逾時成立,連送兩次中斷成立。唯一找到的退化是 Finding 1,而且只在放行命中很多時才會發生。
3. **新發現同一案例修前、修後各是什麼結果:** 只有 Finding 1,兩版都已列出。

## 清理
我的臨時目錄 `/tmp/lumos-seat-work/code-秘密掃描JSON與證據包修補/資源-sonnet` 已刪。其他席的目錄沒碰,背景作業完成後也沒有我的程序殘留。

最高嚴重度:minor
