severity: minor

三問的結果是 3 條不對齊,全部 minor,沒有 major。其中兩條我判不準嚴重度,標 ⚠ 交編排者。

### A1 掛斷信號(SIGHUP)原本被忽略時,這支照樣接手,跟主程式的慣例相反
severity: minor
blocking: 否
引句:「# 被叫停也要走完收尾,暫存才清得掉」
file: `scripts/merge_pr.py:628`
依據: file: `scripts/lumos:54989`、`scripts/lumos:55001`、`scripts/lumos:56355`、`scripts/lumos:107316`
repro: 在自己的臨時目錄跑小程式:先把 SIGHUP 設成忽略(等同 `nohup` 起),把 `m.git` 換成丟 `Stop`,再呼叫 `m.main(["7"])`。
```
判不出,沒有合:到此為止
before 1
rc 2
after <function _interrupted at 0x109b0f690>
```
敘述:主程式好幾處都寫明「進來前就設成忽略的 SIGHUP 不接,那是使用者要它活過斷線」。`main()` 對三個信號無條件裝處理器。所以用 `nohup python3.14 scripts/merge_pr.py 438` 起、之後終端機關掉,這支會被中斷,鄰居的指令則會跑完。

SIGINT 刻意蓋掉「忽略」是有理由的(背景起的程序收不到 Ctrl-C,有測試守著)。SIGHUP 沒看到對應的理由。

### A2 主線紅不紅自己另判一套,跟主程式的綠、紅、未定三分類不一樣
severity: minor
blocking: 否 · ⚠ 交編排者
引句:「elif runs[0].get("conclusion") != "success":」
file: `scripts/merge_pr.py:450`(`main_status`)
依據: file: `scripts/lumos:94616`、`scripts/lumos:94617`、`scripts/lumos:94654`、`scripts/lumos:94836`
repro: 把 `m.cloud_run._gh_json` 換成回一筆已完成的紀錄,分別給三種結論,再呼叫 `m.main_status`。
```
cancelled -> 提醒:主線 aaaaaaaaa 現在是紅的:u。這筆不是來修主線的話,先等主線恢復
neutral -> 提醒:主線 aaaaaaaaa 現在是紅的:u。這筆不是來修主線的話,先等主線恢復
skipped -> 提醒:主線 aaaaaaaaa 現在是紅的:u。這筆不是來修主線的話,先等主線恢復
```
敘述:主程式已有 `_CI_GREEN`(success、neutral、skipped)與 `_CI_RED`(failure、timed_out、startup_failure),其他結論算「未定」。查紀錄也有現成的 `_ci_list_runs`。

這支自己下 `gh run list`,把不是 success 的全部叫紅。主線那趟被取消時,`lumos ci-wait` 說「未定」,合併指令說「現在是紅的,先等主線恢復」。同一支檔的 `_check_green` 又把 SUCCESS、NEUTRAL、SKIPPED 當綠,連檔內兩處的口徑都不同。

它只提醒、不擋,所以我判 minor。編排者若認定這是「第二套 CI 判定」,就該升級。

### A3 起程序那一小段的防中斷,另寫了第三種寫法
severity: minor
blocking: 否 · ⚠ 交編排者
引句:「這一小段先記著停止信號,做完才停。」
file: `scripts/merge_pr.py:251`(`_no_stop`)
依據: file: `scripts/lumos:59652`(`_lint_spawn_mask`)、`scripts/lumos:72752`
敘述:「起好程序到登記完之間被信號打斷,那支就沒人收」這個問題,主程式已經解過:用 `pthread_sigmask` 擋信號,子程序那側再解除。秘密掃描那支也共用同一段,註明「不另抄一份」。這裡改用「換掉處理器、記下來、做完再丟」。

現成那支只在工作樹模式(`_LINT_WT_REG`)下有作用,又是私有函式,不能原樣呼叫。「記下來晚點再處理」在主程式的 `_situation_rule_signals` 也有類似做法。所以我不判成引入全新做法。

另外,上一輪設計審的收貨紀錄寫這一段「沒找到現成解法,自己做」,這句跟 repo 實況不符。

## 三問

**1. 分層與依賴方向:對齊(除上一輪已放行的一項)**
- `scripts/merge_pr.py` 放在 `scripts/`,由人直接執行,只給工具鏈本體用,跟 `scripts/cloud_run.py` 同型。
- 跑 git 與 gh、收程序、切流程檔工作、清控制字元都借既有函式。開暫存目錄有走 `_mkdir_trusted_under_home`,跟 `scripts/push_queue.py:90` 起的做法一致。
- 流程檔另寫讀法(`scripts/merge_pr.py:80` 起)有理由:鄰居的 `_ci_workflow_texts`(`scripts/lumos:89097`)會刪掉 `#` 開頭的行,步驟原文會走樣。它仍沿用 `_ci_strip_comment` 與 `_ci_split_jobs`。
- `sys.path.insert` 匯入鄰居並呼叫底線私有函式,是上一輪的 a1,已附理由放行,不再重報。
- `scripts/hooks/pre-push`、技能手冊那一列、測試分檔的檔頭與 `_need_src` 略過,都照鄰居的寫法。

**2. 命名與錯誤處理:大致對齊,一處不對齊(A1)**
- `argparse`、`main(argv)`、`raise SystemExit(main())`、離開碼、外來文字過 `_out_clean`、擋下與判不出印到錯誤輸出,都跟 `scripts/cloud_run.py:876-901` 一致。
- `Stop` 在這裡意思是「判不出」,跟 `cloud_run` 的「擋下」相反。這是上一輪的 a2,程式裡已註明,不再重報。

**3. 第二種做法:兩處(A2、A3),都標 ⚠**
- 沒領測試名額(a3)與沒列進要簽名的清單(a5),上一輪已附理由放行。

**表態記錄核對(`py-parallel` 的 tension)**:四欄查起來屬實。`governance/eval/pr-gate-replay/replay.py` 尾段確實是逐筆依序重放。`replay_merge_pr.py` 實際用了有上限的 `ThreadPoolExecutor`,數量由命令列給,每個重放各用一間暫存,跟選擇的 `suggested` 一致。

我沒跑測試總檔,沒動 repo 裡的檔,自己那層臨時目錄已用指定指令刪掉。

不對齊共 3 條,其中 major 0 條
