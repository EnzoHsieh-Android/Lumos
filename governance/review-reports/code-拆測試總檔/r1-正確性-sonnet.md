severity: major

## F1 一檔一份模式漏掉「hooks 底下多了沒登記的檔」這道檢查
severity: major
blocking: 是
依據: repro: `python3.14 scripts/lumos anchor verify`(在 3f5c3539 的臨時複本新增兩支 hook 檔後執行)
```
$ 新增 scripts/hooks/post-merge 與 scripts/hooks/claude/evil-hook.py
✓ anchor verify — 17 個驗證器檔案都跟各自的簽章一致,沒被動過
rc=0
$ 兩支都提交後再驗
✓ anchor verify — 17 個驗證器檔案都跟各自的簽章一致,沒被動過
rc=0
$ 對照:起點版 837ae9342 放入 scripts/hooks/post-merge
✗ anchor verify 失敗——會自動執行的 hook 檔,登記的名單跟實際檔案對不上:
  scripts/hooks 底下多了 1 支沒登記的檔:scripts/hooks/post-merge
rc=1
```
引句:「mism, more = _anchor_scope_problems(root, scope, good, bad)」

`_anchor_hook_roster` 只剩單檔那條路在呼叫,`_anchor_split_problems`(`scripts/lumos:48000`)完全沒叫它。本 repo 已換成一檔一份,所以加一支沒登記、打開資料夾就自動跑的 hook,推送掛鉤與 CI 的驗簽都是綠的。拆之前會擋,這違反「防竄改不可比拆之前弱」。

`t_tsplit_tamper_each_blocked` 的十四種情境沒有「新增 hook 檔」。原有的名單檢查測試跑的是單檔模式,所以不會紅。

修法:在 `_anchor_split_problems` 裡用有效簽章的鍵跑同一份名單檢查,並補一條一檔一份模式的案例。

## F2 carry 遇到沒有切檔檔頭的主線分檔,會把整個原檔重寫兩份,還回報成功
severity: major
blocking: 是
依據: repro: `python3.14 s1.py c1`(小型 repo:主線切檔後把 t_a 搬到手寫的 test_pay.py,舊分支改 t_a,合併後跑 carry,再跑 carry --check)
```
$ ('carry',) rc 0
✓ 搬進 scripts/lumos_tests/test_pay.py
✓ 測試 2 支,等於主線加上這條分支的增減。
---- test_pay.py ----
# 手寫的主題分檔
def t_a():
    ...
    y = 1
# ── 以下照原樣搬自測試總檔 ──
# 手寫的主題分檔
def t_a():
    ...
    y = 2
$ ('carry', '--check') rc 0
✓ 測試 2 支,等於主線加上這條分支的增減。
```
引句:「heads = {f: _git(root, "show", f"MERGE_HEAD:{PARTS}/{f}").stdout.decode("utf-8").split(HEADER_END, 1)[0] + HEADER_END」

位置在 `scripts/suite_split.py:306`。分檔裡沒有 `HEADER_END` 時,`split(...)[0]` 就是整個檔,寫出來是「主線原檔 + 標記 + 合併結果」。留衝突時的三個暫存版本也用同一個 `heads`。

`_carry_problems` 比的是沒加檔頭的 `result`,`--check` 讀檔時又用 `strip_header` 切掉第一段,兩道都看不到多出來的那份。照程式讀,入口載入時的同名檢查之後才會擋下(這一步我沒實跑)。

這個情境很常見:手冊與核可提醒都要人手開 `test_<主題>.py`,或把超過 5,000 行的分檔搬一部分出去,這些新檔不會帶那行標記。

修法:檔裡沒有 `HEADER_END` 時,檔頭用空字串。

## F3 整個刪掉一個分檔並核可後,小改動閘不再把它點名為裁判檔
severity: major
blocking: 是
依據: repro: `_sc_judge(Path('.'), [(rel,"D",0,100,rel)])`(切檔並簽好的臨時複本,rel=scripts/lumos_tests/test_001_about_code.py)
```
改分檔(簽章還在): ['歷史:碰到裁判檔(hook/錨點):scripts/lumos_tests/test_001_about_code.py']
刪分檔且核可後: []
```
引句:「return {k: v for k, v in _anchor_sigs(root)[0].items() if v is not None}」

核可刪檔會留墓碑,`_anchor_registered`(`scripts/lumos:47890`)把墓碑濾掉。`_sc_judge`(`scripts/lumos:19440`)只看現在的名單,被刪的分檔就不在裡面。

拆之前,刪任何一段測試都是改 `scripts/test_lumos.py`,一定被點名。`_sc_judge` 的說明也寫「刪掉、改名搬走(看舊路徑)的…錨點檔…照舊點名」。拆之後,刪整個分檔反而不點名,改一行卻會。

修法:`_sc_judge` 把墓碑的鍵也算進去,或凡是 `scripts/lumos_tests/` 底下的路徑一律算裁判檔。

## F4 刪掉整個簽章資料夾、清單改回版本 1,驗簽退回單檔模式,分檔全部不再把關
severity: minor
blocking: 否
依據: repro: `git rm -r governance/anchors` 後寫版本 1 清單、刪一個分檔、提交,再跑 `lumos anchor verify --base HEAD~1`
```
deleted scripts/lumos_tests/test_001_about_code.py
這個專案是單檔清單,用不到 --base,略過
✓ anchor verify — 17 個驗證器檔案都跟基準線一致,沒被動過
rc=0
```
引句:「if os.path.lexists(Path(root) / _ANCHOR_DIR_REL) and _is_toolchain_repo(root):」

是否一檔一份只看現在的工作目錄。舊提交明明有簽章資料夾,也不比對。要做到需要刻意兩步(刪資料夾、改清單),所以列 minor。修法:工具鏈 repo 的比對點裡有 `governance/anchors/` 而現在沒有時,照一檔一份模式驗。

## F5 carry 把分支新加、緊鄰入口函式的測試放進入口,仍回報成功
severity: minor
blocking: 否
依據: repro: `python3.14 s2.py c2`(分支在入口的輔助函式 mkvault 後面加一支 t_near_helper)
```
$ ('carry',) rc 0
✓ 測試 3 支,等於主線加上這條分支的增減。
入口含測試: True
```
引句:「f = cur = owner.get(u.keys[0], cur) if u.keys else cur」

`cmd_split` 會擋「測試落在入口」,carry 不擋。之後要等 `t_tsplit_growth_reminders` 的「有分檔時入口不放測試」才紅。修法:`_carry_problems` 加同一條檢查。

## F6 py-hotpath 的表態背書沒有守住它說的事
severity: minor
blocking: 否
依據: E f346573f6e5f
引句:「切成頂層單位。先粗切成約 chunk 行再解析:整份 17MB 一次解析要半分鐘(時間隨長度平方成長)。」

表態寫 `satisfied — test:t_tsplit_split_and_verify`。這支測試用的是幾十行的小總檔,遠小於 `chunk=2000`,只解析一塊,也不量時間。把分塊拿掉(`chunk` 設成無限大),它照樣綠。

## 查過、沒有發現問題的部分
在 3f5c3539 的臨時複本實際切檔:
- 切出 142 個分檔、5,253 支測試,`verify` 通過。
- 切檔前後 `--list` 輸出逐行相同。
- 單檔包編得過。
- 核可後驗簽 159 個檔通過。
- 切檔後跑了 `t_tsplit_suite_text_sees_all`、`t_tsplit_growth_reminders`、`t_tsplit_loader_runs_parts`、`t_tsplit_no_undefined_names`,都綠。`t_anchor_files_match_baseline` 核可前紅(應該紅),核可後綠。

沒有跑整套測試。`suite_split.py split` 之後的全套是否全綠,我沒驗。

其他棧別題(eventloop、external、memory、parallel)的表態,我沒找到可反駁處。

## 固定席
- **Systems/anchor-integrity**:受影響。hook 名單檢查在本 repo 失效(F1),分檔刪除不再被小改動閘點名(F3)。其餘指紋比對與簽章消失比對照宣稱運作。
- **Systems/lumos-cli-lifecycle**:re-inject 那條合約不受影響,diff 沒碰 `_reinject_*`。工具安裝改成裝單檔包,組不起來時在寫任何檔之前中止,符合「不留半套」。
- **Systems/測試執行器**:受影響處是入口載入分檔。實測切檔前後 `--list` 相同。
- **Systems/bound-tests-gate**:`-k <方法名>` 仍走入口的命名空間,分檔裡的函式找得到,不影響。
- **Systems/guard-kill**:diff 沒動離開碼優先序與 `--json` 輸出,不影響。
- **Systems/lumos-cli-read**:沒碰 search 的濾網,不影響。
- **Systems/pitfalls-code-loop**:簽章資料夾列進簿記清單,所以代碼審通過後只改簽章不會讓留痕失效。刪檔本身是程式改動,仍會失效,我沒找到可利用的具體情境。
- **Issues/code-loop守衛main-direct盲區**:`pre-push` 只改了簽章提示與「簽章沒提交」的判法,沒碰 code-loop 守衛,不影響。
- **只列名的其餘節點**:沒有逐篇讀。
- **新增殘留**:`git diff 837ae9342..3f5c3539` 裡 `governance/residual-index.json` 沒有變動,`docs/.ledger` 的新增行沒有 `residual-ask`。所以沒有換編號或改字重問的問答,也沒有第二代理問答可比。

我的臨時目錄 `/tmp/lumos-seat-work/code-拆測試總檔/正確性-sonnet` 已照指定指令刪除,repo 沒有改動。

最高 severity:major
