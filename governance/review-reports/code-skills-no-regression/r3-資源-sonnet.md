severity: major

**F1:判分指令逾時後要收程序,這一步沒有任何測試守著**

severity: major
blocking: 是
位置:`governance/eval/skills-no-regression/tasks.py:36-41`(`Run.sub`)
引句:「out, err = p.communicate(timeout=limit)」
- **場景**:`dotnet msbuild`(上限 300 秒)或 `lumos`(120 秒)卡住時,`communicate` 丟出逾時例外,靠 `finally` 裡的 `terminate_group(p)` 收掉判分指令。
- **改壞方式**:拿掉那一行,整套自測仍然全過,逾時的判分指令留在背景繼續跑。
- **和修補的關係**:修前用 `subprocess.run`,逾時會自動殺掉直接子程序。修補改成 `Popen` 後,清理變成手寫,但沒有補逾時案例。目前程式行為是對的,缺的是守衛。
- **建議**:加一條 `sub(..., limit=1)` 的案例,斷言子程序已經不在。
歸因:有證據的修復回歸(缺口隨修補出現)。修前寫法查證:`git show 402de1354:…/tasks.py`,`sub` 只有一行 `subprocess.run(..., timeout=limit)`。
依據: repro: 在臨時副本刪掉 `tasks.py` `finally` 裡的 `terminate_group(p)`,跑 `python3.14 -B probe.py <副本>`(呼叫 `sub("sh","-c","echo $$ > a.pid; exec sleep 20",limit=1)` 後查該 pid),再跑 `python3.14 -B selftest.py`
```
== 原版
判分指令仍活著: False
== 改壞1:sub 拿掉收程序
判分逾時: TimeoutExpired
判分指令仍活著: True
0 個沒過
```

**F2:受測會談正常結束後清掉背景子程序,這一步也沒有測試守著**

severity: major
blocking: 是
位置:`run.py:235-236`;`selftest.py:700`(`t_background_grandchild_does_not_hold_the_run`)
引句:「自成一組跑。逾時或中斷都先請它收尾、過幾秒再整組強制收掉,免得受測者開的子程序留著。」
- **改壞方式**:把 `finally` 的 `terminate_group(p)` 改成只在逾時或中斷時才收(正常結束只 `p.wait()`)。自測全過。
- **結果**:受測者在同一程序群組開的背景程序,每一場都會留下。整批兩百多場會一直累積。
- **原因**:那條背景子程序案例只斷言「沒被卡住」和錯誤尾巴,沒檢查背景的 `sleep` 是否已經死掉。
- **建議**:在那條案例記下 `$!`,斷言它已經不在。
歸因:有證據的原有漏查。同一個改壞套在修前 `402de1354`(用修前自測),結果同樣是 `0 個沒過`。
依據: repro: 臨時副本做上述改壞,跑 `probe.py`(`run_group(["sh","-c","sleep 20 & echo $! > b.pid; exit 0"],10)` 後查該 pid),再跑 `selftest.py`
```
== 改壞2:run_group 只在逾時/中斷時收整組
正常結束後背景子程序仍活著: True
0 個沒過
(原版:正常結束後背景子程序仍活著: False)
```

**F3:`--regrade` 途中關掉終端機或收到 SIGTERM,判分指令變成沒人管**

severity: minor
blocking: 否
位置:`tasks.py:34-35`;`run.py:345`(`regrade` 沒掛訊號處理)
引句:「# 另開程序群組:終端機的 Ctrl-C 會打到整個前景群組,判分指令被打斷會變成錯的分數」
- **場景**:`regrade` 不經過 `run_jobs`,SIGHUP、SIGTERM 走系統預設,父程序直接死掉,`finally` 不會跑。
- **結果**:判分指令在自己的程序群組裡收不到訊號,逾時上限也跟著父程序消失。修前它在前景群組,會一起被收掉。
- **範圍**:Ctrl-C 不受影響,`KeyboardInterrupt` 會走 `finally`。判分指令多半自己會結束,所以列低。
歸因:有證據的修復回歸。
依據: repro: 兩版各開一個程序呼叫 `T.Run(...).sub('sh','-c','echo $$ > pid; exec sleep 30', limit=5)`,對父程序群組送 SIGHUP,7 秒後查 pid
```
修前 父 rc -1 判分指令過了 5 秒上限後還活著: False
修後 父 rc -1 判分指令過了 5 秒上限後還活著: True
```

**F4:重判材料只剩一部分時,原分數會被改寫**

severity: minor
blocking: 否
位置:`run.py` 的 `regrade`
引句:「if not (own / ".claude/skills").is_dir() or not raw.is_file():」
- **場景**:只檢查手冊資料夾和事件流在不在。資料夾還在、裡面的檔沒了,有效場次會被改寫成作廢,回傳碼仍是 0,也沒有備份。這和函式說明「材料不在的場次原樣不動,並回 1」不符。
- **怎麼會發生**:工作目錄放在 `/private/tmp`。本機的 `/usr/libexec/tmp_cleaner` 會逐檔刪掉 `/tmp` 下三天沒碰的檔。我沒有實測清理程式實際會留下哪種殘缺組合。
歸因:未判定。修前原始碼是同一個判斷,但沒在修前跑。
依據: repro: 造一場 `invalid: []` 的紀錄,刪掉 `own/.claude/skills/lumos-code-loop/SKILL.md`(資料夾保留),呼叫 `run.regrade`
```
r [] ['跑的途中手冊被改'] 
A rc 0 ['跑的途中手冊被改'] {'觸發判對': True}
```

**F5:用 `nohup` 放背景跑整批,關終端機還是會停**

severity: minor
blocking: 否
位置:`run.py` 的 `run_jobs`
引句:「old = {s: signal.signal(s, on_signal) for s in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP)}」
- **場景**:`nohup` 把 SIGHUP 設成忽略,這裡又蓋上處理函式。幾小時的批次收到 SIGHUP 就收尾停掉,跑到一半的場次作廢,花掉的額度要重跑。
- **建議**:原本是 `SIG_IGN` 就不要蓋。
歸因:未判定。修前同一行已含 SIGHUP,但沒在修前跑。
依據: repro: `nohup python3.14 -B hup.py <副本>`(`run_jobs` 跑三個 `run_group` 的 `sleep 4`),2 秒後 `kill -HUP`
```
rc=1
收尾中,正在停掉跑到一半的場次;再按一次強制結束
1 完
中途停止
```

**證據包逐筆判定**

誤報: E72a2fe1ee26f 理由:`fixtures.py:94` 一帶用 `with open` 讀檔,是題目用的自製小專案內容。

誤報: E91f3b7940b61, Ea5c9fdd1beef 理由:兩行只是建立跨執行緒的停止旗標,沒有鎖順序問題。

誤報: E5432acb41fa0, E414ccf025b79 理由:兩處都用 `with`,例外時會關閉。

誤報: Ed5b93b1fc8fe, E5a56e46e55d3 理由:測試裡有 60 秒期限的輪詢和固定 0.5 秒間隔。

棧別題:
- **Efd5da2dd1c6e(事件迴圈)**:不適用,沒有 asyncio。
- **E876b46d7022a(外呼)**:子程序都有時間上限。實測場次最長,觸發題 201 秒(上限 240)、規則題 404 秒(上限 1500)。上限的清理守衛缺口見 F1。
- **Ef346573f6e5f(熱路徑)**、**Eec3e726527a6(記憶體)**:看不到實際問題。事件流與匯出的壓縮包整份讀進記憶體,量級是 MB。
- **Ec13ee3166176(平行)**:寬度上限 3。清理守衛缺口見 F2。

**圖譜鏡頭**
- **`Systems/測試假綠形態`、`test-quality-handbook`、`測試執行器`、`bound-tests-gate`**:牽連只來自 `test_lumos.py` 新增一支呼叫自測的案例,不改執行器或閘的行為。F1、F2 屬假綠型缺口,但不破壞這幾篇的合約。
- **`授權與歸屬`**:沒動 `_VENDORED_TOOLKIT`,也沒動 `scripts/lumos` 檔頭,不影響。
- **`canary-audit`、`guard-kill`**:沒動對應程式,不影響。
- **其餘只列名的節點**:沒動 `scripts/lumos` 或掛鉤,不影響。
- **新增殘留**:沒有。`governance/residual-index.json` 在審查範圍內沒有差異,治理帳差異裡 `residual-ask` 是 0 筆,所以沒有問答換號或改字重問的情形。

**三問**

1. **原問題的修復有沒有行為證據**
   - **背景子程序握住輸出導致卡住**:有。修後版的自測套在修前 `run.py`,`t_background_grandchild_does_not_hold_the_run` 紅(回「逾時」),修後綠。
   - **強制結束時收掉判分指令(G1)**:修後版改壞(拿掉 `sub` 的 `start_new_session`)時,兩次 SIGINT 後判分指令仍活著;原版不會。
     - `t_second_signal_also_kills_grading_command` 在修前也是綠的,因為修前子程序不是群組長,存活檢查恆為假。它不能當修前修後的證據。
     - 拿掉另開群組這件事,有另一條 `t_killed_grading_command_is_not_a_score` 會紅。
2. **正常、錯誤與相鄰路徑**
   - 中斷、頑固子程序、逾時連孫程序這三條,修前修後都綠。
   - 整套自測在臨時副本全過(含沙盒那條)。
   - `--regrade` 的訊號路徑退步見 F3。
3. **新發現在修前修後的結果**
   - F1:缺口隨修補出現。
   - F2:兩版都有。
   - F3:修前不留程序,修後會留。
   - F4、F5:修前沒跑,未判定。

**未驗範圍**
- 沒呼叫 `claude`,所以受測會談另開程序群組後是否會留下程序,沒有驗。
- 沒跑 `dotnet` 判分,也沒跑 `test_lumos.py`。
- G2 到 G7 不在本席鏡頭,未判定。
- 實驗目錄已用指定的整行指令刪除。
- 中途我在 repo 裡下過一次 `cp -R`,來源和目的地是同一個資料夾。這違反「不在 repo 根跑會改檔的指令」;事後 `git status` 列出的項目和開始時相同。

總結:本席最高等級 major,共 2 條 major、3 條 minor。
