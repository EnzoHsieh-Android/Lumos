severity: clean

資安這一席沒有發現可利用的洞。

**走過的輸入與路徑**

①提示注入:已看,無。
- `_say_switched_off` 送進 `systemMessage` 的只有固定字串和固定的開關名,工作階段編號只拿去算雜湊,不會印出來。
- `_env_push_say` 印出和記帳的旋鈕名來自固定名單 `_ENV_KNOB`。
- `LUMOS_TEST_TIMEOUT` 寫錯時用 `ascii(raw)[:40]` 回顯,換行和控制字元進不了輸出。會寫進版控帳的只有「放寬」那一支,內容是解析過的數字。
- 推送掛鉤新增轉印的 `代碼審留痕要求被` 那一行,是固定文字加帳本寫入結果。
- `_hook_off_names` 只取 `LUMOS_[A-Z_]+`。要塞別的字得刻意偽造事件檔,屬範圍外,不列為發現。

②讀寫與執行越界:已看,無。
- 標記檔名是固定的掛鉤名加 sha256,不受工作階段編號的內容影響。
- 我把 `~/.cache/lumos/stop-switch` 換成指向別處的捷徑,實跑 `_say_switched_off` 兩次:兩次都照講,捷徑目標裡沒有任何檔案。標記位置是捷徑時,`O_EXCL` 建檔和 `lstat` 檢查也都不會跟過去。
- 兩支掛鉤的 `_record_off` 把解析後的自身資料夾插在匯入路徑最前面,`PYTHONPATH` 蓋不掉 `_hookevent`。
- 旋鈕的值只轉成浮點數,沒有進到路徑或指令。
- 新測試用 `/bin/sh -c` 拼的尾段是寫死的常數,現場都開在暫存目錄和假家目錄。
- 對新增行搜信箱與常見密鑰樣式,唯一命中是 `@contextlib.contextmanager`。證據包的秘密掃描有一支檔沒看到,這次搜尋涵蓋審材裡全部新增行。

③非刻意就能繞過的守衛:已看,無。
- 主程式 `context`、`search`、`impact --file` 三處分派包了 `_knobs_from_env`。
- 推送掛鉤算波及用的是 `impact --diff`,走不到這三處;掛鉤與主程式裡也沒有別處直接讀旋鈕。
- 改檔前推筆記的掛鉤仍會認旋鈕,但它只是提示,計劃的〈已知限制〉已寫明。
- 規格閘和沒有圖譜時改走的那一步都呼叫 `_env_push_say`,殘留的逾時或旋鈕設定會被點名。

我另外在自己的複本跑了 `-k t_stop_switches_say_so`,結果 62 passed, 0 failed。複本已刪掉。

**圖譜固定席(只從資安角度判)**
- `bound-tests-gate`(合約:固定席綁的測試紅就擋):不影響。逾時改由 `_test_timeout` 讀,放寬會講並記帳,寫錯照 180 秒判。
- `lumos-cli-read`(search 預設排除 superseded):不影響。分派只多包一層旋鈕開關,過濾參數照傳。
- `測試假綠形態`(還原翻紅釘要配前置斷言):不影響資安面。我看到新測試帶有「★前置★」斷言,有沒有殺傷力歸別席。
- `回合結束寫法檢查`、`graph-sync-coverage`、`掛鉤存活事件`:不影響。新增的輸出是固定字串,事件檔仍只由 `_hookevent.py` 寫。
- `code-loop守衛main-direct盲區`:不影響。推送掛鉤只改轉印樣式。
- `測試執行器`:不影響。主程式載不進來時照預設時限,不放寬。
- 其餘超出上限、只列名的節點:沒有逐篇開。這份 diff 對它們沒有我看得出的資安面改動。

相關檔案:
- `/Users/enzo/orca/workspaces/lumos-toolchain/quiet-loosening/governance/review-reports/code-檢查變鬆要講出來-甲/r2-snapshot.patch`
- `/Users/enzo/orca/workspaces/lumos-toolchain/quiet-loosening/scripts/hooks/claude/_hookshared.py`
- `/Users/enzo/orca/workspaces/lumos-toolchain/quiet-loosening/scripts/lumos`
- `/Users/enzo/orca/workspaces/lumos-toolchain/quiet-loosening/scripts/hooks/pre-push`
