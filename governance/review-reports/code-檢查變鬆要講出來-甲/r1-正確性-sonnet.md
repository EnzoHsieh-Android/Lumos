severity: major

### F1 新閘名 `env-setting` 沒登記進專案總表,既有測試紅
severity: major
blocking: 是
依據: repro: `python3.14 scripts/test_lumos.py -k t_newproj_table_covers_everything`(在 b801a14df 的複本上跑)
```
  ✓ S6 ★前置★ 抽得到東西(四類都有)
  ✗ S6 全部有著落  沒登記:['known:env-setting'];到 scripts/new_project.py 的 ITEMS 或 NOT_LISTED 補
  ✓ S6 不列的每一組都有理由
  ✗ S6 假加的五種都抓得到  {'key:fake_three', 'known:env-setting', 'gate:fakefive', 'file:fake-two.json', 'known:假閘一', 'key:fake_four'}
  ✗ FAILED t_newproj_table_covers_everything(2 條斷言)
```
引句:「# 2026-12-30 推送時環境設定讓檢查變鬆、或設了沒有作用(Projects/檢查變鬆要講出來_計劃)」

這次把 `env-setting` 加進 `_KNOWN_GATES`,但 `scripts/new_project.py` 的 `ITEMS` 與 `NOT_LISTED` 都沒有 `known:env-setting`。守衛要求每個閘名都要在兩者之一,所以這支測試在本分支是紅的,PR 的 CI 全套過不了。

### F2 共用掛鉤模組匯入了同資料夾的 `_hookevent`,「只用標準庫」守衛紅
severity: major
blocking: 是
依據: repro: `python3.14 scripts/test_lumos.py -k t_hookshared_move_keeps_graph_sync`
```
  ✗ S14 共用模組只用標準庫  {'_hookevent'}
  ✗ FAILED t_hookshared_move_keeps_graph_sync(1 條斷言)
25 passed, 1 failed
```
引句:「from _hookevent import record_off」

`_say_switched_off` 放在 `_hookshared.py`,裡面匯入 `_hookevent`。這支模組的檔頭寫明「只用標準庫」,`test_098_csharp_idioms.py` 用 AST 掃全部匯入(函式內的也算),所以測試紅,CI 一樣過不了。修法是讓呼叫端把記帳函式傳進來,或依設計改守衛,並同步改檔頭那句話。

### F3 「標記位置不是自己的一般檔就照講」沒有測試守
severity: minor
blocking: 否
依據: file: `scripts/hooks/claude/_hookshared.py:199`
引句:「標記目錄可信,而且那個名字真的是自己的一般檔(連結、資料夾、別人的檔都不算講過)。」

實跑改壞:在 `_own_mark` 通過 `_stop_dir_ok` 之後直接 `return True`,再跑 `-k t_stop_switches_say_so`,結果是 `35 passed, 0 failed`。

原因是「標記寫不進去」那一案用的是假家目錄的 `.cache` 是檔案,在 `_stop_dir_ok` 那一步就返回了,走不到 `lstat` 這段。
- 被這個改壞放過的輸入:標記目錄可信,但 `O_EXCL` 建檔失敗、而且標記不存在(例如磁碟滿)。
- 改壞後的行為:收工檢查被關掉卻一句話都不講。

計劃〈做法〉寫明「佔不到標記而且那裡沒有一個自己的一般檔,都照講」。

### 看過但沒問題的

**旋鈕**
- `_knobs_from_env` 只包指令分派的 `impact --file` 與 `search`。這兩條裡面沒有推送、派審、批次或掛鉤的判定。
- `cmd_impact_diff`、批次查詢、`home check`、派工鏡頭都在開關外,拿到的是內建值。
- `governance/eval/` 走子程序叫 `search` 與 `impact --file`(`retrieval_eval.py`、`build_goldset.py`、`retrieval_eval_multiword.py`)。
- 什麼都沒設時,`_impact_knob` 回 `float(default)`,跟舊行為相同。

**收工掛鉤**
- 寫法檢查講完就返回。筆記同步檢查在 `LUMOS_STOP_BLOCK_OFF=1` 時不會擋停,其他輸出都走 stderr,所以標準輸出不會有兩個 JSON。
- `guard` 記過 `off` 後,例外與逾時照樣另記一筆。
- 舊版主程式讀到 `off` 會略過,不當掉。
- 掛鉤檔只更新一部分時,例如新的 `check-graph-sync.py` 配舊的 `_hookshared.py`,匯入失敗會讓整支靜默不做。這跟原本一起匯入的其他名字是同一種行為,我沒有列成發現。
- 標記的 `unlink` 只刪本次自己用 `O_EXCL` 建的檔。

**測試逾時**
- 空字串、0、負數、`nan`、`inf`、超大值、小數照計劃表走。
- `setitimer` 給 `1e-9` 實測仍會觸發,不會變成不限時。
- `_os_timeout` 移除後沒有別處引用。

**其他跑過的子集**
- `t_gov`:286 過。
- `enforcement`:87 過。
- `t_stop_`:132 過。
- `t_doctor_about`:13 過。
- `t_handoff_hook`:4 過。
- `t_env`:55 過、1 個逾時;`-k hook` 也有同一支逾時:`t_suite_strips_git_env_from_hook_invocation` 超過 360 秒。當時機器負載約 107,我沒有在基準提交上對照,不判定是不是本次造成。
- `-k hook` 的輸出我只留了紅與逾時的行。
- 整套沒跑,所以 F1、F2 之外可能還有沒抓到的紅。

**圖譜固定席逐條**
- `bound-tests-gate`(合約:受波及合約測試紅、懸空、證不出跑過就擋):不破壞。旋鈕改回內建值只會更嚴;逾時寫錯改成照 180 秒判。
- `lumos-cli-read`(合約:`search` 預設排除 superseded):不影響,只在外面包了一層 `with`。
- `測試假綠形態`(合約:還原翻紅要配前置斷言):新測試有前置與對照斷言;缺口只有 F3。
- `graph-sync-coverage`:點名邏輯沒動,只多一句「擋停被關掉」。
- `回合結束寫法檢查`:擋停條件沒變;它用的共用模組守衛紅了,見 F2。
- `測試執行器`:沒設時行為相同。
- `掛鉤存活事件`:多一種 `off`,兩處讀法都有跟上。
- `code-loop守衛main-direct盲區`:`pre-push` 只改了轉印樣式,不影響。
- 只列名的其他節點:沒有逐篇讀。

**角色鏡頭**
- be-api-compat:事件種類與閘名只增不改,舊讀者會略過。`gov --stats` 的掛鉤那行多一欄「被關掉」。
- be-authz:沒有端點,不適用。

自己的臨時目錄 `/tmp/lumos-seat-work/code-檢查變鬆要講出來-甲/正確性-sonnet` 已刪除。
