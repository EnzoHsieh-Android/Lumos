severity: major

**F1. `push_queue.py` 壞掉時,綁定測試與殺傷力驗證直接當掉,即使上層已經領過名額**
severity: major
blocking: 是
依據: repro: 把沙盒副本的 `scripts/push_queue.py` 換成語法錯,設 `LUMOS_PUSH_QUEUE_HELD=1`,呼叫 `_run_bound_tests`
```
--- 正常
['green'] None
rc=0
--- push_queue.py 語法錯 + 上層已領
  File ".../copy/scripts/push_queue.py", line 1
    def (:
        ^
SyntaxError: invalid syntax
rc=1
```
引句:「spec = importlib.util.spec_from_file_location("push_queue", prog)」

- **路徑:** `_TestSlot.__init__` 對工具鏈本體先 `exec_module(q)`,之後才在 `q.queue()` 裡看 `HELD`。整段沒有 `try`。執行器的 `_full_suite_queue` 有包,這裡沒有。
- **失敗場景:** 分支上的 `push_queue.py` 有語法錯(掛鉤註解明寫「可能有語法錯」)。掛鉤印「照常跑」並 export `HELD`。
  - 高風險那條的 `code-loop check` 走到 `_run_bound_tests`,以未接住的例外收場,離開碼是 1。掛鉤把 rc1 當成擋下。
  - 互動時的 `guard kill` 與 `spec-gate` 也一樣當掉。
- **違反:** 「排隊壞掉不能擋推送」(`[[Systems/推送排隊]]`,S17)。現有的 S17 測試用假的執行器,走不到這條路。
- **修法方向:** 先看 `HELD`,載入與 `queue()` 都包起來,失敗就用原本的 `want`。

**F2. 名額上限與歸還這兩行拿掉,測試照樣全綠**
severity: major
blocking: 是
依據: repro: 在沙盒副本同時刪掉 `_TestSlot.close` 裡的 `self._grant.close()` 與 `workers = min(workers, max(1, slot.n))`,跑 `python3.14 scripts/test_lumos.py -k t_slots_other_projects`
```
  ✓ S10 還了之後環境沒有殘留
  ✓ S10 上層領過:不領,標記留著
5 passed, 0 failed
```
引句:「workers = min(workers, max(1, slot.n))」

- **刪掉 `workers` 那行:** 只領到 1 張名額時,仍照設定同時跑 4 支,超過名額上限。S10 只看 `slot.n`,不看 `_run_bound_tests` 有沒有照它跑。
- **刪掉 `grant.close()`:** `spec-gate` 在同一個程序裡連續呼叫 `_run_bound_tests`。第一次的鎖沒放,`HELD` 卻已拿掉,第二次會排在自己後面,最多等 50 分鐘。S10 只驗環境變數有清掉,沒驗名額真的放了。
- **其他 slots 測試:** S9 兩個案例都只有 1 支、單次呼叫。靜態判斷抓不到這兩個改壞,我只實跑了上面那一支。
- **要補的測試:** 一支 `close()` 之後另開程序能立刻領滿的斷言;一支名額只剩 1 張、多支綁定測試確實串行的斷言。

**F3. 被暫停的排隊者會擋住後面所有人,即使名額是空的**
severity: minor
blocking: 否
依據: file: `scripts/push_queue.py:265`
引句:「if line.ahead():」

- **輸入:** 排隊中的程序 A 被 Ctrl-Z 或 `SIGSTOP`。它的票鎖還握著,所以算「活著」。
- **結果:** 之後佔名額的人都還了,後面的 B 仍因 `ahead() > 0` 不去試鎖,一路等到 50 分鐘上限才無名額開跑。
- **跟改前比:** 原本單純輪詢鎖,暫停的等待者不會擋別人。
- **驗證狀態:** 只讀程式判斷,未能重現。

**F4. 兩支排隊測試靠固定秒數的計時器,忙碌機器上可能假紅**
severity: minor
blocking: 否
依據: file: `scripts/lumos_tests/test_test_slots.py:338`
引句:「timer = _th.Timer(25, lambda: [_slot_done(p) for p in held])」

- **輸入:** 計時器在啟動 `lumos bound-tests` 之前就開始倒數。若主程式載入加算波及超過 20 秒,`waited[0] >= 5` 的前置不成立。超過 25 秒則根本沒排到隊。
- **同類:** S9 那支的 `Timer(15, …)` 也一樣,主程式超過 15 秒才走到排隊,「真的排過隊」就紅。
- **旁證:** 本機跑單支 S10 就花了 12.6 秒。
- **驗證狀態:** 未能重現假紅。
- **修法方向:** 看到子程序印出「在等」之後再開始倒數。

**其他鏡頭**
- **別的專案與 CI:** 沒找到行為反例。消費專案沒有 `push_queue.py` 或沒有 skills 目錄,`workers` 的算式結果跟改前相同。唯一差異是機讀摘要多一個 `no_slot` 欄。
- **角色卡:** `be-api-compat` 只有上面那個新增欄位,舊讀者會忽略。`be-authz` 沒有端點,不適用。

**固定席逐條**
- `bound-tests-gate`(合約):沒找到會讓紅燈或懸空測試被放行的路。F1 是往「多擋」的方向壞。
- `guard-kill`(兩條合約):不影響。rc 優先序沒改;排隊訊息走 stderr,`--json` 的 stdout 不受污染。
- `推送排隊`:F1 違反「排隊不是檢查」。
- `測試執行器`:沒找到少跑測試的路。0 支與 `--list` 不排,等到上限照跑。
- `測試假綠形態`:F2 是新行為缺少會翻紅的測試。
- `lumos-cli-read`、`lumos-cli-lifecycle`:不影響,search 濾網與 re-inject 沒被改到。
- `pitfalls-code-loop`:不影響,分級與派席邏輯沒改。
- 其餘超出上限只列名的節點,我沒有逐篇讀。

實驗只放在指定的臨時目錄,做完已刪;repo 沒有改動。

最高 severity:major;共 4 條(major 2、minor 2)。
