severity: minor

複看結果:待驗的 7 項裡,我實跑或看 diff 沒發現修補弄壞別的地方。第 5 項沒有修完整,另有一條新分支沒有測試守著,兩條都是 minor。

### F1 單次略過那支測試的執行緒池裡,還有一個子程序沒帶時限
severity: minor
blocking: 否
依據: file: `scripts/lumos_tests/test_058_note_audit.py:31`
引句:「r = sp.run([sys.executable, GRAPHCTL, "note-audit", *args, "--repo", str(root)], capture_output=True, timeout=150, text=True, env=e)」

- **缺口**:修補替 `_na`、`_ns`、`_dr`、`_rg`、`_fc_lum` 補了 150 秒時限。但 `reread` 那個現場走的是 `_rrb_check` → `_rr(..., env=env)`,`_rr` 預設 `timeout=None`,而且它在 `apart` 清單裡,由執行緒池跑。
- **實測**:我在複本裡替 `subprocess.run` 掛探針,記下非主執行緒叫 lumos 時帶的時限,再跑 `-k t_skip_once_all_say_and_log`。結果 74 綠,探針輸出:
  ```
  8 150 ['code-loop', 'check']
  2 600 ['secret-scan', '--diff']
  2 None ['note-audit', 'reread-check']
  (其餘 fix-check、drift、note-audit check、note-shape、room-guard 都是 150)
  ```
- **後果**:這一段是從程式行為推論,沒有實際讓它卡住。`reread-check` 若卡住,主執行緒丟出 `TestTimeout`,但離開 `with ThreadPoolExecutor` 仍要等那個執行緒結束,整支會一直掛著。`secret-scan` 那兩次帶的是 600 秒,也比這支的 360 秒上限長,最多多等到 600 秒。
- **修法**:`_rrb_check` 傳 `timeout=150` 給 `_rr`。
- **歸因**:有證據的原有漏查。
  - 修前:`git show b801a14df:scripts/lumos_tests/test_058_note_audit.py` 的 `_rr` 同樣是 `timeout=None`,同版 `test_loosened.py` 第 617–619 行同樣用執行緒池。
  - 修後:即上面的探針結果。

### F2 「記不到 off 就每次都講」的例外分支,改壞了測試照綠
severity: minor
blocking: 否
依據: repro: 把兩支鉤子 `_record_off` 的 `except` 改成回 True,再跑 `python3.14 scripts/test_lumos.py -k t_stop_switches_say_so`
```
scripts/hooks/claude/stop-lint-hook.py 1
scripts/hooks/claude/check-graph-sync.py 1
62 passed, 0 failed
```
引句:「檢查被開關關掉:請寫掛鉤事件的那支當場記一筆 off,回有沒有記成。記不到回 False,那句話就每次都講。」

- **缺口**:匯入寫事件那支失敗,或 `record_off` 丟例外時,改壞後會回 True。結果是佔了標記,同一工作階段第二次就不講,事件檔裡也沒有 `off`。現有測試只做了「事件檔寫不進去」(回傳 False)這一種。
- **實際風險**:要走到這個分支,得是安裝缺檔這類情況,所以列 minor。
- **歸因**:有證據的原有漏查。修前 `b801a14df` 把 `_hookshared.py` 裡的 `except Exception: logged = False` 改成 `True`,同一支測試也是 35 passed、0 failed。

### 七項待驗的結果

1. **`env-setting` 沒登記**:已修好。`t_newproj_table_covers_everything` 修前紅(沒登記 `known:env-setting`),修後 4 綠。
2. **共用模組匯入 `_hookevent`**:已修好。`t_hookshared_move_keeps_graph_sync` 修前紅(`{'_hookevent'}`),修後 26 綠。
3. **改壞照綠的那批**:修後 `t_stop_switches_say_so` 62 綠。我另外讓兩支鉤子丟掉 `record_off` 的回傳值,會紅 2 條。逾時留痕、過期事件等其他改壞,我沒有逐一重做。
4. **兩個開關的句子與旋鈕行**:句子由上面那支測試涵蓋。把旋鈕行改成永遠說「已記進本機帳」,`t_tuning_knobs_named_on_push` 紅 1 條。
5. **測試時限**:兩支已給 360 秒。負載約 150 時,單次略過那支跑了 116 秒。子程序時限還漏一處,見 F1。
6. **`context --recommend` 漏接旋鈕**:已修好。把 `_knobs_from_env()` 從 `context` 分派拿掉,`t_tuning_knobs_work_offline` 紅(分數 `[0.84] [0.84]`)。
7. **命名與暫換環境變數**:`_env_push_notice` 已沒有殘留引用,兩個呼叫端都改成 `_env_push_say`。`_lsn_env` 改用 `mock.patch.dict`;它離開時會整份重建環境變數,目前的用法沒有跟執行緒池重疊。

### 看過但沒問題的

- **兩支鉤子**:由 `guard` 帶起來時,`_record_off` 匯入到的是同一個 `_hookevent` 模組。直接呼叫、沒有 `guard` 時回 False,所以每次都講。兩份 `_record_off` 逐字相同。
- **接主線後的合併**:`check-graph-sync.py` 的匯入清單同時保留了 `_say_switched_off` 和 `run_fed`。
- **什麼環境變數都沒設時**:`context` 不帶 `--recommend` 走不到任何旋鈕讀取點(依 grep 與讀碼判斷,沒有逐位元比對輸出)。`search`、`impact --file` 的分派這次沒動。
- **推送掛鉤**:`spec-gate --push-check` 的輸出整份 `tee` 出來,加長的旋鈕行不會被濾掉。
- **角色卡 be-api-compat**:`_say_switched_off` 多了第一個參數,兩個呼叫端都改了。指令介面與 JSON 欄位沒有改名或刪除。
- **角色卡 be-authz**:沒有新增端點或資料存取,不適用。
- **證據包**:E 類項目是空的。`secret-scan` 有 1 支太大或讀不到的檔沒看到,我也沒有另外掃。

### 圖譜固定席

- **`bound-tests-gate` 的 INVARIANT**:不影響。這次修補沒改合約測試的挑選與判定,只改旋鈕提示的措辭與寫帳順序。
- **`lumos-cli-read` 的 search 排除 superseded**:不影響。`search` 分派與濾網沒動。
- **`測試假綠形態` 的前置斷言要求**:新增的標記位置案例有前置斷言(「講過之後多一個標記檔」)。
- **回合結束寫法檢查、graph-sync-coverage、掛鉤存活事件**:行為由 `t_stop_switches_say_so` 與共用模組守衛跑過。
- **其餘只列名的節點**:沒有逐篇開。

我沒有跑整套測試,也沒有讀 `r1-*.md`。實驗都在自己的複本裡做,結束後我的臨時目錄已整層刪除。
