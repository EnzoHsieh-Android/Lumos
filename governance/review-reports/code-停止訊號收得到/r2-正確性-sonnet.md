severity: major

### F1 「試跑只取出一部分」的守衛漏掉寫在 path 前面的 sparse-checkout
severity: major
blocking: 是
引句:「take = flow[flow.index("          path: subject\n"):].split("      - uses:")[0]」
依據:file: `scripts/lumos_tests/test_cloud_run.py:945`。我在臨時複本的 `cloud-run.yml` 裡,把 `sparse-checkout: scripts` 插在 `path: subject` 的上一行,再單獨執行 `t_cloud_run_tools_find_repo_files`,四條全部 ok,包含「被測的提交整份取出,不挑資料夾」。

- **失敗情境**:`with:` 底下的鍵沒有順序之分,這樣寫是合法的流程檔。被測提交只取出 `scripts/`,`configs/ast-grep/VERSION` 和 `.github/actions` 都不在,試跑每一台都裝不起來,考題卻是綠的。
- **和宣稱的落差**:說明寫的翻紅條件包含「試跑改成只取出一部分 → 紅」。
- **建議**:切出整個 checkout 步驟,從它的 `- uses:` 切到下一步,而不是從 `path:` 那行往後切。

### F2 好幾種相對路徑讀法照樣綠
severity: major
blocking: 是
引句:「loose = [w for w in re.findall(r"[\w.-]+(?:/[\w.-]+)+", re.sub(re.escape(home) + r"\S+", "", text)) if w in tracked]」
依據:file: `scripts/lumos_tests/test_cloud_run.py:937`。我在臨時複本的 `action.yml` 末尾各加一個步驟,分別執行該考題:

| 加進去的 `run:` | 結果 |
|---|---|
| `cat LICENSE`(專案根的檔,路徑沒有斜線) | 全 ok |
| `cat ./configs/ast-grep/VERSION` | 全 ok |
| `cd configs/ast-grep && cat VERSION` | 全 ok |
| `cat "$GITHUB_WORKSPACE/configs/ast-grep/VERSION"` | 全 ok |
| `cat configs/ast-grep/VERSION`(對照組) | 紅 |

- **失敗情境**:之後有人在共用動作裡加一步,用上面任一寫法讀專案的檔。雲端試跑把專案放在 `subject/`,這一步找不到檔,整趟裝不起來,正是這次要防的事故,考題卻放行。
- **和宣稱的落差**:檢查名稱寫「沒有相對路徑」。
- **建議**:比對前先去掉開頭的 `./`,單段檔名也要比對追蹤清單,並擋掉 `GITHUB_WORKSPACE` 和 `cd` 進專案資料夾。做不到的話,就把說明收窄成實際抓得到的範圍。

### F3 佇列計數少算,所有考題照綠,而它正好會把兩個舊毛病帶回來
severity: major
blocking: 是
引句:「done, left = queue.SimpleQueue(), len(jobs)」
依據:file: `governance/eval/route-benchmark/reviewer.py:86`。我在臨時複本各做一個改壞,再跑 `selftest.py t_interrupted_review_stops_paying t_one_broken_review_stops_the_rest t_stopping_catches_late_starters t_closing_the_terminal_stops_everything`:
- `len(jobs)` 改成 `1`:輸出「全部通過」。
- `left -= 1` 改成 `pass`:19 條全 ok,「全部通過」。

呼叫 `reviewer.panel` 的自測只有這四支,全部靠例外或訊號離開。`t_measure_compares_like_with_like` 把 `panel` 整個換掉了。所以沒有一支走過「全部做完、正常回傳」。

- **少算的後果**:第一場做完就離開迴圈,剩下的在 `got = {...}` 那行照發出順序、不設時限地 `j.result()`。訊號由別的執行緒收到會停不下來,後面那場先出錯也不會馬上停。這兩件正是筆記裡那條 PITFALL 說已由考題守住的事。
- **沒扣的後果**:付費的審查全部跑完後,主執行緒永遠每半秒空轉一次,結果出不來。
- **現在的程式**:計數本身是對的,0 輪也直接回傳空結果。缺的是考題。
- **建議**:加一支正常跑完的考題,設時限,核對每一格結果。再加一支「先有一場成功,之後訊號落在別的執行緒或後面那場出錯」的考題。

### F4 停止訊號剛好落在登記回呼時,仍會整支卡死
severity: minor
blocking: 否
引句:「j.add_done_callback(done.put)」
依據:file: `governance/eval/route-benchmark/reviewer.py:88`。我做了注入實驗:在主執行緒於 `add_done_callback` 裡拿到 Condition 鎖、`__enter__` 還沒回來時,送一個真的 `SIGTERM`(走 `run.stop_cleanly()` 的處理程式)。12 秒後 `faulthandler` 傾印:
- 工作執行緒卡在 `_base.py` 第 541 行 `set_result` 拿鎖。
- 主執行緒卡在 `reviewer.py` 第 79 行,離開 `with` 時的 `shutdown` → `join`。

- **失敗情境**:例外從 `Condition.__enter__`(Python 寫的函式)裡丟出,鎖不會被釋放。之後的停止訊號已被設成忽略,只能 `kill -9`。
- **限制**:這個時點是我用改寫 `Condition.__enter__` 固定出來的,自然發生的窗口只有登記那一瞬間,我沒有用隨機送訊號重現。`pool.submit` 拿鎖是同類窗口,在這次修補之前就存在。
- **建議**:可以不修。但筆記那句「會卡死」所避開的情況只是縮小了,沒有消失。若要根治,改由工作函式自己在 `finally` 裡 `done.put`,主執行緒就不必登記回呼。

### 其他驗過、沒列為發現的
- **完成回呼**:某場早已完成時會當場呼叫,每場只進佇列一次。兩場同時丟例外時,先進佇列的那場先丟出。取消只發生在收尾路徑,迴圈裡不會遇到。
- **角色卡 be-api-compat、be-authz**:這次沒有新增或改動任何對外端點,不適用。
- **實驗範圍**:沒跑整套,也沒跑 `-k`。考題是在臨時複本裡單獨抽出執行的。複本 `/tmp/lumos-seat-work/code-停止訊號收得到/正確性-sonnet` 已刪除,專案工作目錄沒有改動。
