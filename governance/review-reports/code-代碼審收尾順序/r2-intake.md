# code-代碼審收尾順序 r2 收貨紀錄

七席全回(正確性、邊界、整合、資源、通才、架構對齊、資安),都是 sonnet,沒派外家席(單家族視角)。審材:r2-snapshot.patch(430c319..8ba1065,16107 行,多數是 r1 卷證);照 r1 拆三包,資安看整份;另附修補差異 r2-repair-review.patch(d44baf4 → 8ba1065)、來源 r2-repair-binding.json、編排者手跑的 r2-impact.txt(派工掛鉤上一輪算鏡頭超時)。報告從逐字稿原樣存檔,七份都已是正規化格式,不用退回。

收貨時發現的事故:通才席自己回報,它建臨時目錄失敗後一串 git 指令落在編排者會談的工作樹(另一個 worktree,分支 EnzoHsieh-Android/lumos-frontier-research-survey),建了四個提交、一條 feat 分支、三個 origin/* ref,並把那個工作樹裡未提交的治理帳改動收進提交;它自己 reset 回原頂端 11952c06f、刪了分支與 ref、把治理帳的兩行未提交改動放回。編排者複驗:那個工作樹 HEAD 在 11952c06f、分支名對、只剩原本就有的 ` M docs/.governance-log.jsonl`(兩行 11-05 的紀錄,跟開場快照一致)、沒有 feat 分支與 origin ref、stash 沒動;被審工作樹 /Users/enzo/harness/lumos-finish-order 沒被動過(reflog 最新仍是 8ba1065)。殘留:那四個提交成了懸空物件、提交掛鉤可能在那個工作樹被忽略的本機帳 docs/.governance-local.jsonl 寫了幾行——都不在版控裡,留給使用者決定要不要清。

quote-check:正確性、整合、通才、架構對齊全數錨定;邊界 F1 的引句不在它那一包(測試包),對整份快照錨得到(`return None, None, why` 在 `_codeloop_default_range`);資源 F2 的引句跨兩行,單行比對錨不到,編排者機械重現:兩行在 scripts/lumos `_codeloop_default_range` 連續出現(HIT)。資安席 clean,沒有引句。refcheck 全部對得上。

本輪發現共 7 條:正1(major)、邊1、整1、源1、源2、通1、架1。

## 機械重現

| id | 重現 | 判定 |
|---|---|---|
| 正1 | 造 git-flow 形狀(feature 從 develop 分出、合過最新的 main,develop --no-ff 合進 feature,推 develop、遠端舊值本機找得到);`lumos push-range` 回主線分岔點..T;`_codeloop_merge_side` 用 舊值..T 認得出兩個母,用 push-range 的範圍回「合併提交的第一個母 … 不是推送範圍起點」 | HIT,採信 |
| 源2 | `grep -n -A1 'if start == _EMPTY_TREE_SHA:' scripts/lumos` → `_codeloop_default_range` 裡下一行就是 `start = _drift_empty_tree(repo_root)` | HIT,採信 |

## 根因分組與處置

本輪有 major 席(正確性):原報 major(正1)折入;原報 minor 照逐條來源放行或折入。

- **G5 合併提交認合進來那一側拿錯起點比第一個母**(正1,major):推送範圍起點改問 push-range 之後,遠端舊值本機找得到、而且合過主線的一般增量推送,會擋的範圍起點是主線分岔點;`_codeloop_merge_side` 要求「第一個母=推送範圍起點」(擋未審分支擺第一個母的假合併),原本一般增量時起點就是遠端舊值,現在不是了,git-flow 推 develop 那種合併被誤擋。推 main 本身不受影響(被推的那條不算主線候選)。→ code-loop check 加選填 `--push-old <遠端舊值>`,只給認合進來那一側用(`_codeloop_merge_range`:遠端舊值不是全零、本機解得出就用 `<遠端舊值>..<範圍終點>`,否則照舊);掛鉤在 lumos 認得這個旗標、遠端舊值不是全零而且本機找得到時才傳。其他會擋的步驟照舊用 push-range 的範圍。折入。
  - 換判準前列舊判準守住的情況:①未審分支擺第一個母的假合併——新判準拿推送前的遠端舊值比,比原本(一般增量時同一個值)不鬆;②新分支首推——全零不傳,照舊走範圍起點(空樹路徑講理由);③遠端舊值本機找不到——不傳,照舊;④手動 check 不帶旗標——照舊;⑤舊版 lumos——掛鉤 grep 不到字樣就不傳,不會讓整道失敗。
- **G6 本機範圍「判不了」那條沒有測試**(邊1):拿掉 `_codeloop_default_range` 的判不了分支,測試照綠,而 `_PUSH_START_UNKNOWN` 會被當提交寫進範圍。→ 補一條測試(把 `_push_range_start` 換成回判不了,看回 (None, None, 原因))。程式不改。折入。
- **放行 整1**(第 5 步回第 3 步、跳過第 2 步):同 r1 整1,已過設計審的計劃原文;漏做第 2 步時推送前 reread-check 擋下會印第 2 步。不修,延後到下一次改收尾順序那份計劃時一起提。
- **放行 源1**(一般增量推送每個 ref 多跑兩次 push-range,單次約 1.2 秒):計劃範圍 1 的設計成本,推一兩個 ref 多約 2.5 秒;一次推幾十個分支很少見。不修。
- **放行 源2、通1**(沒有主線也沒有遠端時本機從空樹算):同 r1 正3,方向變嚴、跟第一次推送一致,r1 已寫進兩份手冊。不修。
- **放行 架1**(carried_from 在三處各自取值):三處讀的是三份不同的資料(判定時的表態項、最後一筆表態紀錄、樣板的舊答案),共同的只有 `.get("carried_from")` 與字串檢查,抽一支輔助函式只包一行;沒有兩套讀法。不修。

## 先查世界

- G5 `PRIOR-ART:` githooks 文件:pre-push 從標準輸入拿到「本地 ref、本地 sha、遠端 ref、遠端 sha」,遠端 sha 就是推送前的那一版,新 ref 是 40 個 0;git-lfs 的 pre-push 只在遠端 sha 本機找得到時才拿它當排除點。採用:「推送前的現況」直接拿掛鉤給的遠端 sha,只在本機找得到、不是全零時用,跟 git-lfs 同一個條件;不從遠端追蹤 ref 猜(可能沒 fetch)。來源:https://git-scm.com/docs/githooks/2.22.0 、 https://docs.rs/crate/git-lfs/0.6.0/source/src/pre_push.rs
- G6 `PRIOR-ART:` 同 r1 G4 的邊界值與變異測試做法(碰得到的分支要有一條案例讓它單獨決定結果),不另查。

## 出處清單(修前先列)

- G5 讀「範圍起點」當第一個母比對基準的地方:`_merge_side_start`(唯一比對點)、它的兩個上游 `_codeloop_merge_side_lookup`(表態那道的 merge_side 回呼、留痕那道的 `_codeloop_review_block`)。同一份 raw_range 另給安全證據與 Android 驗收兩道用——那兩道不比第一個母,不改。掛鉤呼叫 code-loop check 的地方只有一處(逐 ref 迴圈);`_cl_next` 印給人照抄的指令同步帶旗標。說法出處:掛鉤 pp_block_range_for 上方註解、計劃〈做法〉6(不改,計劃鎖定)。反向案例:不帶 --push-old 照舊講「第一個母不是推送範圍起點」(②對照);全零不傳。
- G6 同族:`_codeloop_default_range` 的四條出口(已在主線、判不了、空樹、一般)——前三條在 r1 都有案例,只缺判不了。

## 修前紅、修後綠(原始輸出見 r2-repro.txt)

- G5:新增 t_codeloop_check_push_old_merge_side,修前 ① 紅(check 不認得 --push-old)、② 對照綠;t_prepush_incremental_range_unchanged ③ 修前紅(掛鉤沒傳)。修後兩支綠。副本把掛鉤換回修前版 → ③紅;把 merge_range 改回原範圍 → ①紅。
- G6:t_codeloop_check_local_range_matches_push ⑧ 修後綠;副本拿掉判不了分支 → ⑧紅。
- 保留案例:prepush_merged_main、prepush_incremental_main、prepush_newbranch_tip_on_main、prepush_warns_checkout、codeloop_check_merge_side(既有合併側正反案例)、prepush_cl_reason、prepush_interrupt、blind_judge_follows、kt_sit_carry、finish_order 修後照綠(見 r2-repro.txt)。

## 修補因果核對

上一輪修補 d44baf4 → 8ba1065 動了盲判樣板、pass 訊息、`_codeloop_default_range` 的恆假子句、常數位置與測試。正1 的觸發點在掛鉤的 pp_block_range_for 與 `_merge_side_start`,修補差異沒碰這兩處(兩版的掛鉤與 `_merge_side_start` 相同),是原有漏查,不是修補造成;邊1 的判不了分支在修補前就存在,同樣是原有漏查;其餘五條放行的都是 r1 已在的行為。`--regression-set none`:本輪 7 條全數判過歸因,沒有一條有證據是上一輪修補造成的。
