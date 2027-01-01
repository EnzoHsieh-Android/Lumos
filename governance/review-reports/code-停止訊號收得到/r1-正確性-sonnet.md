severity: minor

### F1 只有主執行緒正在等的那一場丟例外才會馬上停,排在後面的場出事照樣要等
severity: minor
blocking: 否
引句:「for k, j in jobs.items():  # 逐場等,不等全部:有一場被中斷就要馬上停掉其他的」
依據:file: `governance/eval/route-benchmark/reviewer.py:85-88`。實驗在臨時複本進行:`ask` 換成假的,第 4 場在 0.2 秒丟 `RuntimeError`,其他場睡 6 秒。輸出:`stop_live 在第 6.0 秒才呼叫`、`丟出 第 4 場壞了`。

- **失敗情境**:`ask` 只接 `StackError`。如果第 4 場丟出別的例外,而主執行緒還在等第 1 場(上限 900 秒),其他付費審查不會停,第 4、5、6 個空位還會繼續發新的。
- **跟改動前的關係**:舊的 `{k: j.result() ...}` 也是這個順序,所以不是這次弄壞的。但新註解,以及 `Systems/從零專案考題.md` 新增 PITFALL 的「修法」,都把它寫成已經保證的事。
- **建議**:改成等任一場完成,例如 `cf.wait(pending, timeout=0.5, return_when=cf.FIRST_COMPLETED)`,完成一場就呼叫一次 `result()`。不然就把註解和筆記改成只講「按停」。

### F2 每半秒重進一次 cf.wait,訊號剛好落在它拿鎖的空檔會卡死
severity: minor
blocking: 否
引句:「while cf.wait([j], timeout=0.5).not_done:  # 等短一點,主執行緒才輪得到處理訊號」
依據:標準庫 `concurrent/futures/_base.py:141-143` 的 `_AcquireFutures.__enter__` 逐一 `future._condition.acquire()`,沒有例外保護。

實驗是注入式的,不是自然撞到:在臨時複本讓 `__enter__` 拿到鎖後立刻 `signal.raise_signal(SIGTERM)`,並掛上 `run.stop_cleanly()`。8 秒後 faulthandler 倒出兩條卡住的堆疊:
- 工作執行緒停在 `_base.py` line 541 `set_result`,等 `threading.py` 的 `__enter__`。
- 主執行緒停在 `reviewer.py` line 77,經 `__exit__`、`shutdown`、`join`。

- **失敗情境**:停止處理程式在「鎖已拿到、還沒進 `with` 區塊」時丟出 `SystemExit` 或 `KeyboardInterrupt`,那把鎖就永遠不放。該場的工作執行緒卡在 `set_result`,`with` 收尾的 `join` 跟著卡住。後續的停止訊號已被設成忽略,只剩 `kill -9`。
- **機率**:很低。空檔是每 500 毫秒裡的幾十微秒,這是我的估計,沒量過。訊號在主執行緒睡著時到達不會中招。舊寫法每場只進一次,新寫法最長 900 秒裡反覆進入,暴露次數變多。
- **建議**:改用不經 `_AcquireFutures` 的等法,例如 `while not j.done(): time.sleep(0.5)`。這只是把空檔縮小,不是完全消除。不改的話,在筆記記下這個殘餘風險。

### 其他查過、沒列成發現的
- **考題修前紅、修後綠**:在臨時複本跑 `selftest.py t_closing_the_terminal_stops_everything`。修後 14 項全過,約 7 秒。把等待段還原成舊的一行後,只有新項目紅:`(6, True, '30 秒還沒停')`,約 42 秒。
- **假綠**:新項目要求 `(0, False, 143)`。子程序自己崩掉會是別的離開碼,外層也沒有送任何訊號,我沒找到假綠的路徑。
- **考題有人跑**:`t_route_benchmark_broken_is_not_clean` 那一組確實包含這支自測,筆記的 `[test:]` 指得到。
- **第二個停止訊號**:第一個處理完後,其餘訊號都被忽略,這段沒有改。
- **所有場早已完成**:`cf.wait` 立刻返回,沒問題。
- **某一場被取消**:取消只發生在 `except` 收尾裡,等待迴圈走不到。
- **資料夾裡其他主執行緒的等待**:建置段的 `stacks.finish` 執行時,考題程式沒有別的工作執行緒(審查用的執行緒池已收掉),這是讀程式得出的,沒另外實跑。
- **裝工具那一行**:舊寫法從別的資料夾跑,會印 `No such file or directory`,裝成空版本 `ast-grep-cli==`,離開碼仍是 0。新考題檢查版本與 stderr,抓得到。新路徑往上三層對 `ci.yml` 和 `cloud-run.yml` 兩種擺法都成立(讀程式判斷,沒在 GitHub 上實跑)。
- **角色卡**:`be-api-compat` 和 `be-authz` 不適用,這次沒動對外 API 或端點。

沒跑整套測試,也沒跑任何 `-k` 測試(派工規則禁止),所以 `t_choice_ci_wired` 本身沒有實跑。我沒改專案裡的任何檔。臨時目錄 `/private/tmp/lumos-seat-work/code-停止訊號收得到/正確性-sonnet` 已刪。
