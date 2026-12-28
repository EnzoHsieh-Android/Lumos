# r1 收貨紀錄

## 首輪前掃

preflight-4: ran

前掃由沒參與的 claude-sonnet-5-6 做,編排者逐條開檔或實跑核對過。語意類命中(修改前→修改後):

1. 原:「單一程序與切片彙總兩處共用同一段話」(寫得像現況)→ 改:「現在各有一段不同的話,改成共用同一段」。核對:scripts/test_lumos.py 的 `_fanout_report` 與 main 尾段。HIT
2. 原:「挑揀、還原、變基各有自己的開頭,它們本來就不跑提交前檢查,不記」→ 改:只有沒衝突的不記;衝突後自己 `git commit` 收尾的是 commit 開頭、會跑提交前檢查。核對:拋棄式 repo 實跑,`cherry-pick --continue` 印 `commit (cherry-pick): p`、提交前掛鉤有被叫。HIT
3. 原:「操作紀錄被關掉時是空的」→ 改:「從沒開過時是空的」。HIT
4. 原:「推送被跳過後 git 不會再叫任何掛鉤」→ 改:「沒有適合拿來記這件事的掛鉤」。HIT

設計洞(動到做法,交席位審,可推翻):

5. 原:找到 3.14 時清記號,兩條執行路徑各清一次 → 改:提交前掛鉤一開始就清。原因:空提交在找 3.14 之前就 `exit 0`(pre-commit 的 `[[ -z "$STAGED" ]]`),記號清不掉會誤記正常提交。
6. 原:只有找不到 3.14 那道寫記號 → 改:「改程式沒動圖譜」那道也寫,它同樣印「跳過會留下紀錄」,第一個提交、合併收尾、修改上一筆時實際沒記。
7. 原:原因接在標題後面 → 改:放前面。`cmd_gov` 只印說明前 50 個字。

## 收貨

六席(claude-sonnet-5-6)全到齊後才寫入;引句全部錨定,refcheck 全對,seat-check 的 unreported 只是報告沒寫出材料檔名。repo 沒被審查席動過(git status、reflog 核對)。

編號:c=正確性、b=邊界、i=整合、p=併發、k=回滾、a=架構對齊,數字照各報告。

| id | 等級 | 根因組 | 重現 | 去向 |
|---|---|---|---|---|
| c1 | major | 只認真的提交 | HIT:拋棄式 repo 裝現行提交後掛鉤,只有程式的提交 `git cherry-pick b`、`git revert --no-edit HEAD` 各印一次「記下了」 | 折 |
| p1 | major | 記號何時清 | 採信:報告附實跑輸出 NOT RECORDED;讀 pre-commit 結構確認清除在檢查之前就會如此 | 折,改成放行才清 |
| i1 | major | 連帶測試 | HIT:t_r6sh_path_verbatim 的條件是 `0 < i < s.find("# ── python-launcher begin")`,刪掉後 find 回 -1 恆假 | 折 |
| c2 b3 k5 | minor | 壞位元組 | HIT:/bin/bash 加 ERR 陷阱,`tr -d "[:cntrl:]"` 印 Illegal byte sequence 後「陷阱離開」;加 LC_ALL=C 走到後面 | 折 |
| p4 | minor | 跳脫太慢 | HIT:函式內 local LC_ALL=C 的 bash 取代,18000 位元組仍 2.558 秒 | 折,改用 sed(不照席位建議) |
| c3 | minor | 推送看得到 | HIT:pre-push 的摘要是 `grep -h "✗ " "$_TESTS_LOG"` | 折 |
| b1 p2 | minor | 帳尾沒換行 | 採信:兩席各自實跑 | 折 |
| b2 | minor | 讀操作紀錄 | 採信:報告附輸出 | 折;GIT_REFLOG_ACTION 列已知限制 |
| b4 | minor | 第一個提交列檔 | HIT:前掃已證 diff-tree 對第一個提交輸出空 | 折 |
| b5 | minor | 記號內容 | 採信 | 折 |
| b6 | minor | 時間格式 | HIT:先前原型已知 date 只給 +0800 | 折 |
| p3 | minor | 陷阱吞失敗 | HIT:同 c2 的實跑 | 折 |
| i2 | minor | 說明過時 | 採信:逐處有檔與行 | 折 |
| i3 a2 | minor | 落點 | 採信 | 折 |
| k1 k3 | minor | 回退說太滿 | 採信:讀設計即可推得 | 折 |
| k2 k4 | minor | 已知限制 | 採信 | 折成已知限制 |
| a1 | minor | 新做法要寫理由 | 採信 | 折 |

## 先查世界

- PRIOR-ART:只認真的提交——git 開發者討論過 post-commit 在變基、挑揀該不該跑,各版本行為變過,官方只說它供通知(https://git-scm.com/docs/githooks 、https://lore.kernel.org/git/6c413abc-f48d-5a02-ac8b-09a0fa80b98d@gmail.com/ )。所以不靠「有沒有被叫」,靠操作紀錄的開頭。沒查到公認的分辨法。
- PRIOR-ART:記號與偵測跳過——git 不記錄有沒有用 --no-verify(https://lore.kernel.org/git/20191018001934.cq2bqcron32ql2ux@camp.crustytoothpaste.net/T/ );Perl 的 App::GitHooks 有偵測外掛,在提交後重跑檢查(https://metacpan.org/pod/App::GitHooks::Plugin::DetectCommitNoVerify )。不採:每次提交多花檢查時間,計劃〈不做〉已寫。
- PRIOR-ART:中斷不能當成功——GNU Make 收到中斷會刪掉寫到一半的產物,不讓它被當成完成(https://gnu.org/software/make/manual/html_node/Interrupts.html )。方向相同:只有走完才改狀態。「失敗記號只在成功時清」的現成說法沒查到(查了 stamp file、lastfailed)。
- PRIOR-ART:壞位元組——MacPorts 討論:Mac 的 tr 認語系,固定 C 語系即可(https://lists.macosforge.org/pipermail/macports-users/2010-April/019644.html )。採用。
- PRIOR-ART:帳尾沒換行——grex 先檢查尾端再接(https://docs.rs/crate/grex-core/1.2.5/source/src/manifest/append.rs )。它會截掉半截;我們只補換行、不刪內容,讀帳端本來就略過壞行。
