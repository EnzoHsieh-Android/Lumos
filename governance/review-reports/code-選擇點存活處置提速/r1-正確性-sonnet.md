severity: major

## C1 `--only` 多行先全驗放過乾節點、沒有壞法、沒有可用壞法的行,靜默不跑還回 rc 0
severity: major
blocking: 是(計劃 S3 與〈做法〉2 寫「不是選擇點行就列出、rc 2、不跑任何壞法」,實作對這三種行沒做到;補測試代理拿 rc 0 當驗過)
引句:「    have = {(x["file"], x["line"]) for x in res["lines"]}」

1. 輸入是 `choice-kill --only A.kt:10 --only A.kt:11`,其中 A.kt:11 在 `res["lines"]` 裡,但 status 是 `arid`(乾節點,例如 log)、`none` 或 `exhausted`。
2. `_choice_only_problems` 只拿 `res["lines"]` 的 `(file, line)` 當「有」。`_choice_file_points` 對有命中的行一律放進 `lines`,status 可以是 arid、none、exhausted,mutant 都是 None。所以這些行過了先全驗。
3. 往下走 `_choice_kill_pick`,第一個 `continue` 是 `status not in ("mutant","not_unique")`,這些行沒進 `todo`。沒有任何訊息說這行沒跑。
4. 若這就是唯一的行,或其餘行都已處置,`todo` 為空。`_choice_kill_report` 最後一行在沒存活、沒 unrun 時回 0。手冊寫 rc 0 是「全處置」。
5. 手冊的反證流程(第 4 層先反證)與補測試批次驗證,都是靠「--only 一次驗幾行」。代理列了 5 行、其中一行跑不出壞法,收到的是 rc 0 加「有效處置 N 行」,不會知道那一行沒驗。批量用法下比單行更容易漏看。
6. 重現(在複本裡直接呼叫,已跑過):`m._choice_only_problems({"unverified":[],"skipped":[],"lines":[{"file":"a.kt","line":3,"status":"arid"},{"file":"a.kt","line":4,"status":"none"},{"file":"a.kt","line":5,"status":"exhausted"}]}, {("a.kt",3),("a.kt",4),("a.kt",5)})` 回 `[]`。同一份輸入給 `_choice_kill_pick` 回 `([], {}, 0, [])`,三行都沒跑也沒報。
7. 為什麼現有測試抓不到:`t_choice_kill_only_multi` 的壞行用 `{_CHOICE_MAIN}:1`、`:2`。這兩行根本不是改到的行,不在 `res["lines"]`,只走得到「不是這次範圍裡有選擇點的改到的行」那一支。arid、none、exhausted 三種都沒測。翻紅測試:造一個 `status:"arid"` 的行(或 fake ast-grep 讓某行全落在乾節點裡)給 `--only`,預期 rc 2 並列出那行,現在 rc 0。
8. 修法方向:`have` 只收 `status in ("mutant","not_unique")` 的行,其餘(arid、none、exhausted)各給一句原因。

## C2 「略過 N 支檔」的計數與 `--only` 的略過訊息,算的是「有增行的 .kt」不是「真的少挑了選擇點的檔」
severity: minor
blocking: 否(行為沒挑錯,只是顯示的數字與訊息偏大)
引句:「    skipped = [rel for rel in todo if _choice_skip_hit(rel, skip_dirs)]」

1. `todo` 是 `any(adds ...)` 的檔,還沒過後面的 import/package 行與只改空白的過濾(`_kt_sit_hits`)。
2. 除錯版資料夾裡只加了一行 import 的檔,統計行與推送前那一行都會算成「略過 1 支檔」,但它本來就不會挑出任何選擇點。
3. `--only X.kt:99` 指到這支略過檔裡一個本來就不是選擇點的行時,訊息寫「被 choice.skip_dirs 略過」,會讓人誤以為改了設定就會挑到。
4. 重現:`app/src/debug/B.kt` 只加 `import x.y`,主線設 `app/src/debug`,跑 `choice-points`,統計行印「略過…1 支檔」。
5. 可以把 `skipped` 改成「略過後仍有選擇點命中」的檔,或在文件裡明講這個數字是上限。

## C3 形狀檢查擋掉 `main` 與測試 source set,放過 KMP 的 `commonMain`、`androidMain`、`jvmMain` 等等同於 main 的 source set
severity: minor
blocking: 否(計劃〈實務隱患〉已承認 `prod` 這類 flavor 擋不住,而且設定要進主線過審)
引句:「    if len(segs) < 3 or any(x in ("", ".", "..") for x in segs) or segs[-2] != "src" or segs[-1] == "main":」

1. 已用程式實測:`_choice_skip_dir_ok("shared/src/commonMain")` 回 `('shared','src','commonMain')`,`app/src/release`、`app/src/prod` 也收。
2. `commonMain` 在 KMP 專案是整個模組的正式碼,寫進去等於整個共用模組不挑選擇點。`main` 為什麼要擋就是怕吃掉整個模組,`commonMain` 是同一個道理,但擋的字串只有 `main`。
3. 實際是否致錯要看專案。這是計劃已承認的缺口往 KMP 多開一個口,推送前那一行會印出被略過的檔,所以只列 minor。可以考慮把 `*Main` 結尾也擋掉,或在計劃〈實務隱患〉補上 KMP。

## C4 讀不到可信版本的提醒,連沒有設定 `choice.skip_dirs` 的專案也會印
severity: minor
blocking: 否
引句:「    ref, note = _trusted_decl_ref(root, base, no_mainline_reads_base=False, why_text=_TRUSTED_REF_WHY_SKIP)」

1. 淺層 clone(CI 沒設 fetch-depth 0)或和主線沒有共同祖先時,`merge-base` 回 1,`_choice_skip_dirs_at` 在還沒讀設定檔之前就回 `[note]`。`_choice_changed` 把它當警告印到標準錯誤。
2. 結果是沒用這個功能的專案,每次 choice-points、choice-kill、推送前也多一行「這次不讀 choice.skip_dirs」。
3. 比 `_arch_targets_at` 更吵,因為架構對齊鏡頭只在專案有宣告時才走到這裡。
4. 這同時說明:淺層 CI 讀不到設定,本機略過、CI 全挑,兩邊結果會不同。訊息有講,但不會擋。

## 已讀,無 finding
- 資料狀態①新舊互讀:`_choice_changed` 與 `_choice_changed_cached` 的所有呼叫端(`_choice_compute`、`_choice_requirement`、測試兩處)都已改成解三值。`_choice_kill_base` 收字串或清單,`cmd_choice_kill` 與 `_choice_reach_only_clash` 對 `only is not None` 的語意沒變。舊設定沒有 `choice` 鍵回 `([], [])`,不出聲。
- 資料狀態②寫一半:設定讀不懂只在原文提到 `skip_dirs` 才警告,git 失敗與讀不出整個鍵不用、全挑。
- 設定的讀法與信任:`_choice_skip_dirs_at` 讀範圍起點與主線的分叉點(`_trusted_decl_ref`),不讀被審分支。增量推送(起點在分支上)、`--diff` 起點在分支上、合併提交,`merge-base(起點, 主線)` 都會退到分叉點或更新的主線版本。新分支首推(全零或空樹)、沒有主線、沒有共同祖先、git 失敗全部當沒設。被審分支沒有任何一步能讓自己的設定生效。
- 三處判法是否一致:choice-points、choice-kill、推送前那道都經過 `_choice_changed`,同一個起點算法,同一個快取鍵。已讀,無不一致。
- 資料狀態⑤不可逆:治理帳照舊只追加,這次改動只動讀取與篩選。
- `--only` 其他下游:`_choice_kill_pick`、`_choice_kill_precheck`(已放行的行逐行印)、`_choice_kill_add_todo`(超過上限印截掉幾個)、`_choice_reach_only_clash` 的語意都和計劃一致。
- 反證流程照字面做:`git worktree add -b`、暫用條款、`choice-kill --only … --only …`、`choice-layer --template --redo`(`_choice_layer_want` 收 redo 行,`_choice_layer_record` 沒有「已有判讀就拒收」)、`lint-waive choice:… --note "等價:反證未果:…"` 都做得出來。要注意記帳寫在暫用工作樹的治理帳,殺掉的測試帶回主工作目錄後還要重跑 `choice-kill`。手冊寫的是「照補測試的流程走」,沒有直接講,不算錯。
- 表態記錄的 py-* 題:同步命令列流程,沒有 async 與並行,沒看到矛盾。
- 這次新增的殘留題:本次沒有附。

最嚴重:major
blocking 條數:1
