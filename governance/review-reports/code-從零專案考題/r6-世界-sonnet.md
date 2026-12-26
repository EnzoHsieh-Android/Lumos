severity: minor

兩條發現都是修補前就有的行為,不是這次三條小修補造成的。三條修補本身,照 Python 官方文件的做法對,沒看到弄壞東西。

### F1 保留題:紀錄檔寫不進去時,題目錯誤原文仍會整段印出
severity: minor

引句:「raise KeyboardInterrupt from None  # 不帶前一個錯誤:保留題的錯誤原文不能印出來」

位置:`/Users/enzo/orca/workspaces/lumos-toolchain/route-benchmark/governance/eval/route-benchmark/run.py`,`score_holdout` 的 `except Exception as e:` 區塊裡呼叫 `log_use` 那行(約第 223 行)。

外面的做法:官方文件 https://docs.python.org/3/library/exceptions.html 原文:「When raising a new exception while another exception is already being handled, the new exception's `__context__` attribute is automatically set to the handled exception.」沒寫 `from None` 時,印錯誤會把前一個一起印出來。這次只在按停那條路加了 `from None`。同一個 `except` 區塊裡,記帳本身丟出的錯沒有擋。

失敗場景:
- 量到一半出錯(錯誤訊息帶題號與檔案行號)。
- 接著第二筆紀錄寫不進去,例如磁碟滿(很可能就是量不成的同一個原因),或紀錄檔權限被改。
- `OSError` 沒人接,Python 先印 `StackError` 原文,再印 `OSError`。
- 這違反 README 的「出錯也只講一句固定的話」。需要兩件事同時發生,所以列低。

歸因:有證據的原有漏查。用子程序跑修前 `b024fd162` 與修後 `4ce051608`,「磁碟滿」與「紀錄檔唯讀」兩種輸入,兩版都印出原文。

依據: repro: 在 `governance/eval/route-benchmark/` 用 `python3.14 -B -c`,借 `selftest._main` 走保留題流程;`measure` 丟 `StackError("FAKE-CASE-x.cs:3")`,`log_use` 在非「開跑」那筆丟 `OSError(28)`,輸出用 `grep -E "StackError:|During handling|OSError:"` 過濾
```
stacks.StackError: FAKE-CASE-x.cs:3
During handling of the above exception, another exception occurred:
OSError: [Errno 28] No space left on device
```

### F2 使用紀錄的版本只記提交編號,量的是改過沒提交的 lumos 也看不出來(與這次修補無關)
severity: minor

引句:「version = tool_version(a.tool)  # 先查好:審到一半停下來之後,不再開任何程序」

位置:`run.py` 的 `tool_version`(約第 69–71 行)與 `score_holdout`。

外面的做法:pytest-benchmark 的版本資訊除了提交編號,還帶「工作目錄有沒有改過」。它自己的測試 https://raw.githubusercontent.com/ionelmc/pytest-benchmark/master/tests/test_utils.py 在改檔後斷言 `assert out.get('dirty') is True`。

失敗場景:改了 `scripts/lumos` 還沒提交就跑保留題。紀錄的「lumos 版本」是舊提交,實際量的是改過的程式,事後分數對不回版本。「開跑前查一次、之後沿用」本身沒問題。

歸因:有證據的原有漏查。`tool_version` 這次沒改。實測修後版:臨時 repo 裡 `git status --porcelain` 印 `M f`,`tool_version` 回的值仍與 `git log -1 --format=%H` 完全相同。修前版沒另跑,是讀同一段碼判斷。

依據: file: `governance/eval/route-benchmark/run.py:69`

### 對外面做法的其他比對(不是發現)
- **按停時的 `from None`**:合乎文件。文件原文:「using `raise new_exc from None` effectively replaces the old exception with the new one for display purposes」。實測在 `finally`、`with` 的 `__exit__`、執行緒池結果的 `except` 三種位置按停,前一個例外的訊息都沒印出。
- **訊號處理函式丟例外**:https://docs.python.org/3/library/signal.html 原文建議要求高可靠的程式「should avoid raising exceptions from signal handlers」,理由是例外可能落在任何一個指令之後。我沒有這次修補造成問題的重現,只屬推論,不列發現。
- **停下來後拒開程序**:https://docs.python.org/3/library/concurrent.futures.html 對關閉後再送工作的做法同樣是丟錯(「will raise `RuntimeError`」)。這裡是先開、再查旗標、整組收掉,用來補同一刻的競爭。提示詞要到 `communicate` 才送出,所以不會發出付費請求(讀碼判斷)。

### 上一輪三條修補的複看
1. **修復效果**
   - 按停不帶原文:同一輸入(記「沒量成」那一刻送 SIGINT),修前輸出有假題目字串,修後沒有;兩版離開碼都是 130。SIGTERM 兩版都沒印,離開碼 143。
   - 停下後版本紀錄:修後自測「審到一半壞掉,紀錄照樣有版本」通過。修前行為沒跑,未判定。
   - 停下後開程序要丟錯:修後自測「停下來之後不再開」通過。修前沒跑;讀舊碼是收掉後照常回傳。
2. **正常、錯誤與相鄰路徑**:`python3.14 -B selftest.py` 回傳 0、全部通過。`finish` 的呼叫端裡,`reviewer.ask` 接得住 `StackError`。`prove_cases` 收尾的 `stacks.finish(stack.stop)` 那條路不會立旗標(只有 `reviewer.panel` 呼叫 `stop_live`),不受影響(讀碼)。
3. **新發現修前修後**:F1 兩版都重現。F2 的函式沒改。

### 固定席筆記與證據包
- **固定席節點**:本次修補只動 `run.py`、`stacks.py`、`selftest.py`、README 與 `Systems/從零專案考題`。沒碰 search 預設、re-inject、design-loop 處置閘,也沒新增檔案或改授權白名單,所以授權與歸屬、lumos-cli-read、lumos-cli-lifecycle、design-loop 的合約不受影響。測試假綠形態那條:新增的三個案例都會真的走到被測分支(讀碼判斷,沒做改壞驗證)。其餘只列名的節點沒逐篇讀。
- `誤報: E88f65b972569, E28c5262d1a5b, E8b5ca9053d99 理由:是自測裡換掉停止旗標與借主流程的單執行緒寫法,沒有共享狀態競爭或熱路徑。`
- 其餘證據編號指向這次修補沒動的行,或屬鎖與交易類(範圍外),本席未判。

### 未驗範圍
沒跑建置與 `run.py` 完整流程,沒做改壞翻紅,沒讀保留題,沒驗真的 `claude` 子程序。沒有改 repo 任何檔;臨時目錄 `/tmp/lumos-seat-work/code-從零專案考題/世界-sonnet` 已刪。
