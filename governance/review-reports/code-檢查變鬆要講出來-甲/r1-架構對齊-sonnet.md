severity: minor

### F1 掛鉤事件多了一條回報路,和 `record` 寫明的回傳值約定不一致
severity: minor
blocking: 否
依據: file: `scripts/hooks/claude/_hookevent.py:52`
引句:「記過之後 guard 正常收尾就不再記 ok——關掉還記 ok,看起來就像檢查有在做。」

鄰居的做法是:掛鉤要告訴 `guard`「這次不算 ok」,一律呼叫 `mark(kind, note)`(`_hookevent.py:160`),由 `guard` 收尾時寫帳。新的 `record_off` 當場自己寫帳,另外用一份模組狀態 `_RUN` 和既有的 `_MARKED` 並存。`KINDS` 加了 `off` 之後,`mark("off", …)` 也會被接受,所以同一件事有兩種講法。

`record` 的說明寫「回傳 True/False 只是給測試看的;呼叫端不該因為它改變行為」。`record_off` 把這個值傳給 `_say_switched_off`,用它決定要不要佔標記、要不要每次都講。

拿回傳值有正當理由(計劃要「帳寫不進去就每次講」),結構也沒跨層,所以列 minor。要修的是讓 `record` 的說明承認這個例外,或在 `mark` 旁寫明 `off` 只走 `record_off`。

### F2 `_env_push_notice` 沿用 `_notice` 的名字,行為和同族那支不同
severity: minor
blocking: 否
依據: file: `scripts/lumos:3331`
引句:「def _env_push_notice(repo_root, prefix):」

旁邊的 `_env_test_only_notice(prefix)` 只回傳要印的行,由呼叫端印。新的 `_env_push_notice` 自己印,還會寫兩種治理帳,名字看不出它有寫帳的副作用。專案裡自己印出來的多用 `_say` 字尾,例如 `_situation_rule_say`、`_secgap_say`。兩個呼叫點都已改叫它,分層沒問題。

### F3 測試裡又寫了一支暫換環境變數的工具
severity: minor
blocking: 否
依據: file: `scripts/lumos_tests/test_070_events_reader.py:257`
引句:「暫時改環境變數(值 None=拿掉),離開時還原。」

`_lsn_env` 手刻了「存舊值、改、還原」。鄰居測試普遍用 `unittest.mock.patch.dict(os.environ, …)`(test_067、test_037、test_test_slots 等),test_070 的 `_with_env` 也註明那是慣用寫法。`_lsn_env` 多出的只有「None 代表拿掉」,可以包在 `patch.dict` 裡面做。

## 第 1 問:分層與依賴方向
大致一致,沒有跨層直呼。

- **旋鈕**:`_knobs_from_env` 只包在指令分派層,底層只經 `_impact_knob` 讀。暫開全域旗標再用 `finally` 還原,和 `_ss_json_run` 處理 `_SS_QUIET` 的做法相同(`scripts/lumos`,`_ss_json_run`)。
- **推送點名**:規格閘與只問選擇點兩條路都叫同一支,寫帳走既有的 `_gate_event_or_warn` 與 `_skip_env_note`(`scripts/lumos:3253`)。新閘名也登記進 `_KNOWN_GATES` 和 `_GOV_LOCAL_PAIRS`。
- **掛鉤**:`_hookshared` 新增對 `_hookevent` 的依賴。它用函式內匯入加 `try`,和各掛鉤 `_mark_event` 的寫法一致(`scripts/hooks/claude/stop-lint-hook.py:207`)。`systemMessage` 用 `sys.stdout.buffer.write` 輸出,和 `check-graph-sync.py`、`deploy-verify-hook.py` 一致。
- **測試執行器**:它載入主程式取 `_test_timeout`,走既有的 `_load_lumos_inproc`(`scripts/test_lumos.py:420`)。

## 第 2 問:命名與錯誤處理
不一致的是 F1(回傳值約定)和 F2(命名)。其餘跟鄰居一致:

- 寫帳失敗不改判定。
- 掛鉤輸出失敗時刪掉剛佔的標記,和 `check-graph-sync.py` 擋停那段相同。
- `_test_timeout` 對讀不懂的值退回預設,和 `_confirm_tty_timeout` 同型(`scripts/lumos`,該函式)。
- 雲端變數的守衛是擴充既有的 `_ckd_env_scan`,沒有另寫掃描器。

## 第 3 問:第二種做法
沒有到 major 的。F1 是同一機制旁的第二條回報路,F3 是測試工具重複。

⚠ 標記檔名這一項鄰居本身不一致,不硬判。`_say_switched_off` 用 sha256 而不是 `_mark_name`(`scripts/hooks/claude/_hookshared.py:140`),但 `impact-hook.py` 的 `_ttl_marker_path` 本來就用雜湊當檔名,新碼也寫了理由。佔名額仍走共用的 `_claim_mark`,目錄仍走 `_cache_dir_under_home`。`_own_mark` 在掛鉤共用層找不到同功能的現成函式。

**不對齊共 3 條,其中 major 0 條。**

## 看過但沒問題的
以下只憑讀 diff 和鄰居原始碼判斷,沒有跑任何測試;行為對錯由別席查。

固定席節點我沒有逐篇打開筆記,只依派工詞附的摘要判:

- **bound-tests-gate 的合約**:`_run_bound_tests` 只改了時限的讀法,判紅與擋下的結構沒動。
- **lumos-cli-read 的合約**(search 預設排除 superseded):分派層只多包一層 `with`,傳給 `cmd_search` 的參數不變。
- **測試假綠形態的合約**(還原翻紅要配前置斷言):新測試多處有「★前置★」「★對照★」斷言,寫法對得上。是否真的翻紅沒有驗。
- **掛鉤存活事件、回合結束寫法檢查、graph-sync-coverage**:介面上的變動即 F1;沒看到其他分層問題。
- **其餘只列名的節點**:沒有打開,不下判斷。

我沒有建立任何臨時檔或臨時 repo,所以沒有執行刪除指令,repo 也沒有改動。
