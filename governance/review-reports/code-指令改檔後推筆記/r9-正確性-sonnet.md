severity: minor

### F1 標準輸出被關掉時,合併器現在直接壞掉,拆機會留下 15 條指向不存在檔案的註冊

severity: minor
blocking: 否
依據: repro: 在實驗複本裡裝好掛鉤與註冊,再以 `>&-` 跑 `_teardown_global_hooks(repo,'claude')`,修前、修後各一次
```
== after: count before teardown: 15
AttributeError: 'NoneType' object has no attribute 'reconfigure'
ret=True
registrations left: 15; hook files left: 0
== before: count before teardown: 15
ret=True
registrations left: 0; hook files left: 0
```
引句:「sys.stdout.reconfigure(encoding="utf-8")      # 接了管線會改用系統碼頁編碼」

- **輸入**:標準輸出被關掉(`>&-`),此時 `sys.stdout` 是 `None`。
- **走到哪**:合併器入口那一行丟 `AttributeError`,離開碼 1,設定完全沒寫。修前同一輸入離開碼 0,照常寫出 `settings.json`。舊 Python 轉手重跑那條路也一樣壞。
- **壞在哪**:
  - `_teardown_global_hooks` 叫 `--prune-only` 時不接管線,子程序繼承關掉的輸出。
  - 掛鉤檔已經先刪掉,剪註冊卻失敗。
  - 這支不看離開碼,照樣回 `True`。
  - 留下的懸空註冊,照計劃筆記的說法會讓之後每條指令與編輯被擋。
- **不受影響**:`_sync_global_hooks` 自己接了管線,走不到這個錯。
- **定級**:後果重,但要有人刻意關掉標準輸出才觸發,我沒找到任何呼叫端會這樣做,所以列 minor。若照「重現得出來就算會做出錯的行為」嚴格判,可升 major。
- **最小改法**:`if sys.stdout is not None: sys.stdout.reconfigure(encoding="utf-8")`。

歸因:有證據的修復回歸。修前腳本取自 `git show 702aa398:scripts/merge-claude-settings.py`,兩版同一套指令,結果如上。直接跑合併器時,修前 rc=0、有 `settings.json`;修後 rc=1、沒有。

### F2 拿掉環境變數後,合併器的錯誤訊息在非 UTF-8 環境導到檔案時變成跳脫碼

severity: minor
blocking: 否
依據: repro: 壞掉的 `settings.json` 加 `PYTHONIOENCODING=ascii python3.14 scripts/merge-claude-settings.py 2>&1`
```
ERROR: …/h3/.claude/settings.json JSON \u640d\u6bc0: Expecting property name enclosed in double quotes: … \u8a2d\u5b9a\u6a94\u58de\u6389 …
rc=1
```
引句:「合併器自己固定印 UTF-8」

- **原因**:修前叫它的那端帶 `PYTHONIOENCODING=utf-8`,標準輸出和標準錯誤都涵蓋。修後合併器只固定標準輸出。
- **場景**:Windows 非 UTF-8 碼頁,把 `lumos install` 的錯誤導到記錄檔,「設定檔壞掉」那句會讀不懂。這是用 ascii 模擬的,沒在 Windows 實跑。
- **最小改法**:入口同時對 `sys.stderr` 做一樣的設定,同樣要先判 `None`。

歸因:未判定。只跑了修後版本;修前帶環境變數應該是中文,但我沒實跑對照。

## 三問

**1. 三支紅修對了嗎?修對了,沒有把考題改鬆。** 在同一份複本切換版本實跑:

| 考題 | 修前 `702aa398` | 修後 `84b2c0b7` | 改壞對應程式 |
|---|---|---|---|
| `t_merge_prune_only` | 1 紅 | 2 過 | 「`--prune-only` 會加回」紅;「預設不加」紅 |
| `t_env_names_registered` | 2 紅 | 22 過 | 拿掉登記名 → 紅 |
| `t_impact_r1_kts_and_once` | 例外 | 11 過 | 拿掉 `and fails` → 紅 |

- `t_merge_prune_only` 抓不到「`--prune-only` 不剪」(仍 2 過),因為它本來就沒放懸空註冊。同一個改壞 `t_teardown_global_claude` 會紅,所以有別支守著。
- 拿掉新加的 `reconfigure` 那行,`t_cmdpush_codex_and_old_installs` 會紅(35 過 1 紅),編碼這件事有考題守。

**2. 有沒有弄壞別的行為?** 有 F1、F2,沒看到夾帶無關改動。
- **ascii 管線**:輸出正常,`掛鉤註冊有增改` 照印,rc=0。
- **舊 Python 轉手**:本機的 `python3` 是 3.14.6,不是舊版。所以我跑的「old python」兩次都沒有走到 `_py_floor_gate` 的重跑分支,上面 F1 裡「重跑那條路也一樣壞」沒有實跑證據。照程式讀,重跑後的子程序同樣會進入口那一行。
- **逐支查的失敗種類**:rc1、讀不懂、空輸出、逾時、叫不起來,`_query_files` 與 `notes_for_changed` 兩端修前修後結果相同。rc3 那組被我的輸出過濾濾掉了,沒看到結果。
- **唯一有差的輸入**:lumos 最後一行印 `null`。`_query_files` 修前丟 `IndexError`,修後安靜沒筆記;`notes_for_changed` 兩版都丟 `IndexError`。正常的 lumos 印不出 `null`,不列發現。`_run_impact` 其他回 `None` 的路徑都有記原因。
- **登記表**:主程式裡 `_ENV_USER` 只有定義那一處,讀它的是考題,執行行為沒有變。

**3. 新函式與同類做法?** 這次沒有新函式。`scripts/test_lumos.py` 第 22 行同樣直接 `reconfigure`,但它是考題入口,沒有「拆機時被繼承關掉的輸出」這條路。

## 固定席筆記

| 筆記 | 判定與理由 |
|---|---|
| `lumos-cli-lifecycle` | re-inject 合約不受影響,沒碰注入段落。安裝與拆除受 F1 影響,只限關掉輸出時 |
| `bound-tests-gate`、`guard-kill`、`lumos-cli-read` | 不影響,`code-loop check`、guard kill、search 的程式都沒改 |
| `測試假綠形態`、`測試執行器` | 不影響。改到的考題有上表的翻紅證據,執行器沒改 |
| `改檔前推播` | 正常路徑不影響,只多一個 `and fails` 判斷 |
| `pitfalls-code-loop` | 不影響,分級與審查邏輯沒改 |
| 只列名的其餘節點 | 這次在 `scripts/lumos` 只動了登記表與 `_sync_global_hooks`;我只看檔名與改動範圍,沒逐篇打開 |

**角色鏡頭**
- **be-api-compat**:合併器的離開碼與「掛鉤註冊有增改」那行照舊。例外是 F1:關掉輸出時回 1,呼叫端會當成設定檔壞掉。
- **be-authz**:這次沒有端點或資料授權,不適用。

## 沒驗的

- Windows 實機、真正的 3.9 直譯器重跑。
- 新版 lumos 叫舊版合併器(例如 `update --source` 指到較舊的來源)在非 UTF-8 環境的情況。
- 全套考題。

實驗資料夾已照指定指令刪除;被審的 repo 沒有追蹤檔變動。

**總結:三支紅修得對;剩兩條 minor,其中 F1 建議順手補一個 `None` 判斷,沒有阻擋項。**
