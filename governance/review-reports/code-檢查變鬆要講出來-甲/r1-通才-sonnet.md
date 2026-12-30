severity: major

兩條既有測試在 b801a14df 上是紅的。全套由 PR 的 CI 跑,CI 過不了就合不了。另有一條措辭小問題。

### F1 新閘名 `env-setting` 沒進專案總表,總表守衛測試紅
severity: major
blocking: 是
依據: repro: `python3.14 scripts/test_lumos.py -k t_newproj_table_covers_everything`(在 b801a14df 的複本跑)
```
  ✓ S6 ★前置★ 抽得到東西(四類都有)
  ✗ S6 全部有著落  沒登記:['known:env-setting'];到 scripts/new_project.py 的 ITEMS 或 NOT_LISTED 補
  ✓ S6 不列的每一組都有理由
  ✗ S6 假加的五種都抓得到  {'gate:fakefive', 'known:假閘一', 'key:fake_three', 'key:fake_four', 'known:env-setting', 'file:fake-two.json'}
  ✗ FAILED t_newproj_table_covers_everything(2 條斷言)
2 passed, 2 failed
```
引句:「# 2026-12-30 推送時環境設定讓檢查變鬆、或設了沒有作用(Projects/檢查變鬆要講出來_計劃)」

`_KNOWN_GATES` 多了 `env-setting`,但 `scripts/new_project.py` 的 `ITEMS` 與 `NOT_LISTED` 都沒有 `known:env-setting`(grep 0 筆)。

### F2 共用掛鉤模組匯入 `_hookevent`,破壞「只用標準庫」守衛
severity: major
blocking: 是
依據: repro: `python3.14 scripts/test_lumos.py -k t_hook`
```
  ✗ S14 共用模組只用標準庫  {'_hookevent'}
  ✗ FAILED t_hookshared_move_keeps_graph_sync(1 條斷言)
687 passed, 1 failed
```
引句:「from _hookevent import record_off」

`_say_switched_off` 放在 `_hookshared.py`,在函式裡匯入同層的 `_hookevent`。守衛在 file: `scripts/lumos_tests/test_098_csharp_idioms.py:1480`,它要求這支模組匯入的名字全在標準庫內。修法要在兩者間選:由呼叫端把 `record_off` 傳進來,或明確放寬守衛並寫理由。

### F3 兩個開關同時設時,那句話讀不通
severity: minor
blocking: 否
依據: file: `scripts/hooks/claude/stop-lint-hook.py:430`
引句:「said = f"lumos:{what}被 {switch}=1 關掉了,這次收工沒有做。要恢復就拿掉這個環境變數。"」

收工寫法檢查把多個開關用「、」接成一個字串。同時設 `LUMOS_STOP_LINT_OFF` 與 `LUMOS_SKIP_LINT_NEW` 時,畫面是「被 LUMOS_STOP_LINT_OFF、LUMOS_SKIP_LINT_NEW=1 關掉了……拿掉這個環境變數」。使用者照做只拿掉一個,檢查仍然關著,下一個工作階段才會再被點名。

### 看過但沒問題的

**推送路徑與旋鈕**
- `scripts/lumos` 裡的旋鈕讀取都經 `_impact_knob`。
- 打開開關的只有 `impact --file` 與 `search` 兩處分派。掛鉤裡叫 `impact --file` 的是改檔前提示,不是閘。
- `governance/eval/retrieval_eval.py` 走子程序指令,旋鈕照樣有效。

**什麼都沒設的專案**
- 旋鈕回內建值,跟原本相同。
- 單支逾時仍是 180 秒。
- `_env_push_notice` 不印、不記。

**收工掛鉤的標準輸出**
- `check-graph-sync.py` 講完「被關掉」後,擋停那支函式看同一個開關,回不擋。
- `stop-lint-hook.py` 講完直接返回。
- 兩支都沒有第二個 JSON。

**實跑過的子集(全過)**
`t_impact`(719)、`t_stop`(219)、`t_stop_switches`、`t_tuning`、`t_env_names`、`t_enforcement`、`t_gov`、`t_skip_once`、`t_since_five`、`t_cloud`、`t_test_timeout`、`t_search`、`t_tsplit`。

**沒跑完或沒跑的**
- `-k t_newproj` 整組超過我設的 590 秒被砍,沒有結果;F1 那支我單獨跑過。被砍的那輪可能在 `$TMPDIR` 留下一個 `gctl-run-*`。裡面分不出是誰的,我沒刪。
- 沒跑全套。
- `lumos anchor verify` 目前不過(改過的測試檔與新檔 `test_loosened.py` 還沒簽)。這是推送前的既定步驟,需要使用者核可,我沒列為發現。

我開的臨時目錄 `/tmp/lumos-seat-work/code-檢查變鬆要講出來-甲/通才-sonnet` 已刪。

### 圖譜固定席逐條

**帶合約的三篇**
- `bound-tests-gate`(合約測試紅、懸空、證不出就擋):不影響判定。改的只是逾時讀法與旋鈕不認;空字串與寫錯的值現在照 180 秒判,不再不限時或當掉。
- `lumos-cli-read`(search 排除 superseded):不影響。只在分派外層包了旋鈕開關,過濾邏輯沒改。
- `測試假綠形態`(還原翻紅釘要配前置斷言):不影響。新測試多數有「★前置★」斷言。

**事故與其他固定席**
- `code-loop守衛main-direct盲區`:不影響。`pre-push` 只多一個轉印樣式。
- `graph-sync-coverage`、`回合結束寫法檢查`、`掛鉤存活事件`:行為照計劃改了;受影響的是 F2、F3。
- `測試執行器`:逾時改收小數,相關子集過。
- 只列名的其餘節點:除 F1 牽到的專案總表外,沒看到這份改動碰到它們宣稱的行為。這一組我沒有逐篇打開讀。
