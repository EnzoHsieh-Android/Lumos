severity: major

這一席沒找到程式在「只照文件使用」時會算錯的地方。問題集中在兩處:新測試有幾種改壞照樣全綠;旋鈕點名那一行少講了有沒有留下紀錄。

### F1 開關值只測過 `1`,改成「有值就算」照綠,標準輸出會變兩個 JSON
severity: major
blocking: 是
依據: repro: 在複本把 `check-graph-sync.py` 的判斷改成只看有沒有值,跑 `-k t_stop_switches_say_so`,再用 `LUMOS_STOP_BLOCK_OFF=0` 實際收工一次
```
graph_truthy rc 0 GREEN [] 35 passed, 0 failed
lint_truthy  rc 0 GREEN [] 35 passed, 0 failed
改壞後 LUMOS_STOP_BLOCK_OFF=0 的實跑:
stdout JSON lines: 2
{"systemMessage": "lumos:收工時「改了程式、筆記沒動」的擋停被 LUMOS_STOP_BLOCK_OFF=1 關掉了,…"}
{"decision": "block", "reason": "LUMOS-STOP:改了程式碼但知識筆記沒跟著動\n…
```
引句:「if os.environ.get("LUMOS_STOP_BLOCK_OFF") == "1":」

- **輸入:** 開關設成 `0`、`true`、前後帶空白的 `1` 或空字串。
- **現在的程式:** 行為正確。我實跑過,這幾個值都照常擋停,只有一個 JSON。
- **漏洞:** `scripts/hooks/claude/check-graph-sync.py:1111` 改成只看有沒有值,測試全綠,而掛鉤會同時說「關掉了」又擋停,輸出壞掉。
- **同類:** `scripts/hooks/claude/stop-lint-hook.py:430` 的三個開關改成 `if os.environ.get(k)`,也全綠。那樣 `LUMOS_STOP_LINT_OFF=0` 會把檢查整個關掉。
- **補法:** 加一格 `=0` 的案例,斷言照擋停、只有一個 JSON、不講被關掉。

### F2 「輸出失敗就刪標記」只用 `>&-` 測,拿掉 flush 照綠,那句話就永遠沒送到
severity: major
blocking: 是
依據: repro: 拿掉 `_say_switched_off` 裡的 `sys.stdout.buffer.flush()`,跑 `-k t_stop_switches_say_so`;再把標準輸出接到讀端已關的管線收工一次,然後正常收工一次
```
noflush rc 0 GREEN [] 35 passed, 0 failed
original broken-pipe rc 120 | next run stdout: '{"systemMessage": "lumos:收工時…擋停被 LUMOS_STOP_BLOCK'
mutated  broken-pipe rc 120 | next run stdout: ''
```
引句:「_r = run("closed", sw, shell_tail=">&-")」

- **原因:** `>&-` 會讓 `sys.stdout` 是 None,在取 `.buffer` 時就丟例外,根本走不到寫出與 flush(`scripts/lumos_tests/test_loosened.py:364`)。
- **漏掉的情況:** 管線斷掉這種真正的寫出失敗沒有測到。少了 flush,寫入只進緩衝區,標記留著,下一次收工就不講了。
- **被破壞的要求:** 預期值表 S4「第一次輸出寫不出去,再收工一次,第二次照講」。
- **現在的程式:** 行為正確。
- **補法:** 加一格讀端已關的管線。

### F3 另外四種改壞照綠
severity: minor
blocking: 否
依據: repro: 在複本逐個改壞,各跑對應的單支測試
```
ownmark_exists rc 0 GREEN 35 passed  (_own_mark 最後一行改成 return True)
off_nocutoff   rc 0 GREEN 35 passed  (7 天以前的 off 也算進防護狀態)
off_min        rc 0 GREEN 35 passed  (「最近一次」改成取最舊那次)
nonote         rc 0 GREEN 39 passed  (逾時放寬那句拿掉「有沒有留下紀錄」,跑 t_test_timeout_override_visible)
```
引句:「return stat.S_ISREG(st.st_mode) and (not hasattr(os, "getuid") or st.st_uid == os.getuid())」

- **標記:** 沒有任何案例在標記位置放資料夾或連結。現在的程式我實跑過,兩次都講。
- **防護狀態:** 沒有過期的 `off` 事件,也沒有斷言「最近一次」的時間值。
- **逾時那句:** 沒有斷言「已記進治理帳」或「沒有留下紀錄」。

### F4 旋鈕點名那一行不講有沒有留下紀錄,跟計劃寫的不同
severity: minor
blocking: 否
依據: repro: 在沒有 `docs/` 的資料夾直接呼叫 `_env_push_notice`,同時設 `LUMOS_IMPACT_PIN_HOP=0` 與 `LUMOS_TEST_TIMEOUT=600`
```
[spec-gate 推送前] ⚠ 環境裡設了調參旋鈕 LUMOS_IMPACT_PIN_HOP:推送的檢查不認,照內建值算(只有 lumos impact --file 與 lumos search 認)
[spec-gate 推送前] ⚠ LUMOS_TEST_TIMEOUT=600:單支測試的時限比預設的 180 秒寬(沒有留下紀錄:這個專案沒有治理帳)
```
引句:「_gate_event_or_warn(repo_root, "env-setting", "ignored", "推送的檢查不認:" + " ".join(knobs))」

計劃的已知限制寫:「專案沒有 `docs/` 資料夾時沒有帳可寫:照樣點名,並照寫帳函式回的結果講有沒有留下紀錄」。旋鈕那一支丟掉了回傳值,只有逾時那一支有講。

## 看過但沒問題的

**逾時字串(直接呼叫 `_test_timeout`)**
- 空的、只有空白、`\n600\n`、`600\r`、控制字元、`0x10`、`600s`、超長數字、`Infinity`、`-nan`:照預期,不當掉。
- `86400` 收,`86400.000001` 與 `86401` 照預設。
- 全形 `６００` 當 600,`1_0` 當 10,兩者都會講出來。
- 極小值 `1e-300`、`1e-7` 在 `setitimer` 與 subprocess 都照樣逾時,不會變成不限時。
- `-0` 與 `-1e-400` 會被當成 0,也就是不限時。這種寫法太刻意,不列發現;它仍會講並記帳。

**收工兩支掛鉤(實跑)**
- `session_id` 是數字、清單、物件、代理字元、含換行與空字元、十萬字、只有空白:第一次講、第二次不講,不當掉。
- `session_id` 是 0 或 None:每次都講。
- 標記位置是資料夾、連結、懸空連結:每次都講,沒有跟著連結寫出去。
- 事件檔是資料夾,或事件檔與目錄唯讀(內含不是物件的行與壞位元組):每次都講。
- 標準輸出讀端已關:下一次照講,但離開碼是 120,並印 `Exception ignored … BrokenPipeError`。標準錯誤讀端已關也是 120。`off` 已記下,收工掛鉤的非 2 離開碼不擋人,所以不列發現。
- `2>&-` 與兩個輸出都關:離開碼 0。

**旋鈕與推送路徑**
- 打開開關的只有 `impact --file` 與 `search` 兩處分派。
- 批次那條與 `impact --diff` 沒有包進去。
- 什麼都沒設時,`_impact_knob` 回 `float(default)`,跟原本相同。
- 規格閘的輸出經 `tee` 全印,只問選擇點那條直接進 stderr,點名不會被掛鉤的轉印樣式濾掉。
- 逾時那句用 `ascii()` 轉過,不會冒充「改動風險分級:light」。
- 寫帳失敗不影響 `_UNDONE` 計數。

**改壞(會紅的)**
- 標記名拿掉掛鉤名稱:紅,由 `closed` 那一格抓到。

## 圖譜固定席逐條
- **bound-tests-gate(★INVARIANT★):** 不影響。改的是逾時讀法,紅與懸空照擋;旋鈕不再影響推送時選到哪些測試。
- **lumos-cli-read(★INVARIANT★,search 排除 superseded):** 不影響。`cmd_search` 只是外面多包一層開關,參數原樣。
- **測試假綠形態(★INVARIANT★,還原翻紅要有前置斷言):** 不違反,新測試有前置斷言。缺的是上面 F1 到 F3 的輸入格。
- **回合結束寫法檢查、graph-sync-coverage、掛鉤存活事件:** 實跑行為符合,缺口在測試。
- **code-loop 守衛 main-direct 盲區、測試執行器:** 不影響。轉印樣式只多一段;執行器沒設逾時時仍是 180 秒。
- **其餘只列名的節點:** 沒逐篇讀,不下判定。

我沒跑整套,只跑了 `t_stop_switches_say_so` 與 `t_test_timeout_override_visible`。實驗都在自己的複本做,`/tmp/lumos-seat-work/code-檢查變鬆要講出來-甲/邊界-sonnet` 已刪,repo 沒動。
