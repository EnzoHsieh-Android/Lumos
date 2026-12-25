severity: major

## 資源席報告(code-從零專案考題 r1)

範圍:engine 包的子程序、逾時、暫存、常駐程序、家目錄隔離與費用。沒有跑 dotnet、gradle 或 run.py 的完整流程,也沒跑 selftest;沒讀保留題。實驗在自己的臨時目錄做,已刪掉,工作樹沒改。

### F1 指令逾時只殺直接子程序,孫程序繼續跑

severity: major

引句:「return subprocess.run(cmd, text=True, capture_output=True, check=False, timeout=LIMIT, **kw)」

位置:`governance/eval/route-benchmark/stacks.py:26`(`finish`)。`route.py:28` 的所有走法指令與 `run_tests` 都走它。

失敗場景:
- 某題把迴圈改壞,`dotnet test` 底下的 testhost 卡住不結束。
- 1800 秒到了,只有 `dotnet` 被 kill,testhost 與 MSBuild 子程序變成孤兒,繼續吃 CPU。
- 接著 `run.py` 的 `finally` 把工作目錄整個刪掉,孤兒還開著裡面的檔。
- `git push` 底下掛鉤開的程序、gradle 包裝腳本起的程序同理。
- 自測 `t_nothing_waits_forever` 只起一支沒有子程序的 python,抓不到這件事。
- 表態 `py-external` 的「有逾時」成立,但逾時沒有清掉整棵程序。

修法方向:`Popen(start_new_session=True)`,逾時時對自己那個程序群組 `killpg`。

依據: repro: `python3.14 -B e1.py`(把 `stacks.LIMIT` 設 1,跑 `finish(("sh","-c","sleep 20 & echo $! > child.pid; wait"))`,逾時後對記下的 pid 做 `os.kill(pid, 0)`)
```
StackError: sh 跑了 1 秒還沒結束
grandchild still alive pid 47506
```

### F2 按 Ctrl-C 之後,剩下的付費審查照樣全部發出

severity: minor

引句:「with cf.ThreadPoolExecutor(6) as pool:」

位置:`reviewer.py:61-67`(`panel`)。

失敗場景:
- 預設 3 輪會先把 24 次呼叫全部排進佇列,6 個同時跑。
- 使用者發現設錯,按 Ctrl-C。當下在跑的子程序收到訊號結束。
- 工作執行緒接著從佇列拿下一個,開新的子程序;`with` 的 `shutdown(wait=True)` 不取消待辦。
- 結果是 24 次全部花掉,結果卻一份都拿不到。
- `--rounds` 沒有上限,填大數字時損失跟著放大。

修法方向:例外時 `pool.shutdown(cancel_futures=True)`。

依據: repro: `python3.14 -B e2.py`(把 `reviewer.ask` 換成跑 `sleep 2` 的假函式,開獨立程序群組跑 `panel`,1 秒後對該群組送 SIGINT,數發出幾次)
```
launched before Ctrl-C: 6 total launched: 24 secs after Ctrl-C: 6.1 rc -2
```

### F3 家目錄隔離的說法不實:常駐程序與紀錄會留在真的家目錄

severity: minor

引句:「跑的時候換掉家目錄,不碰你的設定;只共用套件快取。」

位置:`README.md:18`、`stacks.py:32-40`、`reviewer.py:36`。

實際行為:
- **不只共用套件快取**:`GRADLE_USER_HOME` 指到真的 `~/.gradle`,常駐程序登記、`gradle.properties`、`init.d` 都在裡面。本機目前沒有後兩個檔。
- **Java 不看 `HOME`**:本機 Kotlin 編譯常駐程序的工作目錄是真的 `~/Library/Application Support/kotlin/daemon`。
- **常駐程序沒關**:跑完後 Gradle 與 Kotlin 常駐程序仍活著,程式沒有 `--no-daemon`,也沒有停掉它們。
- **審查席用真的家目錄**:`ask` 沒有傳 `env`,每次呼叫都在 `~/.claude/projects/` 留一份逐字稿,暫存目錄刪了紀錄還在。
- **NuGet 可能寫入新套件**(只讀碼,未跑):`dotnet test` 沒有離線選項,缺套件時會下載進真的快取,`env` 註解寫的「不裝新東西」沒有機制保證。

本機觀察(唯讀,沒有殺任何程序):
- Gradle 常駐程序 pid 19729,今天 15:14 啟動,看的時候已 5 小時。它的 log 有 `currentDir=…/T/shop-60sfhmum/proof`。
- Kotlin 常駐程序 pid 22825,啟動參數指向 `…/T/kotlin-compiler-in-shop-….alive`。
- `~/.claude/projects/` 有 7 個名字含 `-shop-` 的資料夾(不保證全是 `run.py` 產生的)。其中審查席那一個有 25 份逐字稿,共 4.6 MB。

修法方向:gradle 加 `--no-daemon`,dotnet 關掉節點重用與編譯伺服器;審查呼叫關掉會談保存(旗標名我沒查證);README 照實寫。

依據: file: `governance/eval/route-benchmark/stacks.py:40`

### F4 等機器閒下來沒有上限

severity: minor

引句:「while os.getloadavg()[0] >= limit:」

位置:`run.py:33-40`(`wait_for_quiet`)。

失敗場景:
- 審查當下本機負載是 `97.47 127.24 115.09`,門檻 20。這時跑 `run.py` 只印一行,之後不出聲地一直等。
- `--max-load 0` 則永遠不會結束。
- `stacks.LIMIT` 寫的是「不永遠等下去」,這條等待路徑沒有受它管。
- 多版本之間每次都重新等,中途卡住時,已花的建置時間與暫存目錄都掛在那裡。

依據: E0eee74c69657

### F5 跑完十幾分鐘、花完錢,最後一步出錯就整批丟掉

severity: minor

引句:「a.out.write_text(json.dumps(result, ensure_ascii=False) + "\n")」

位置:`run.py:252`、`run.py:255`、`reviewer.py:36`。

失敗場景:
- `--out` 指到不存在的資料夾:`measure` 全部跑完才丟 `FileNotFoundError`。寫檔排在 `print(report)` 之前,分數也看不到,`finally` 再把工作目錄刪掉。
- 沒裝審查用的指令:骨架、各版本、推送都跑完,到 `panel` 收結果時丟 `FileNotFoundError`。
- `except` 只接 `CaseError` 與 `StackError`,所以是一段堆疊,不是「量不出來」。`dotnet`、`ast-grep` 那類缺工具也一樣。

修法方向:開跑前檢查工具在不在、`--out` 的父資料夾在不在;先印報告再寫檔。

依據: repro: `python3.14 -B e1.py` 與 `e3.py`(`finish` 跑不存在的指令;寫到不存在的資料夾)
```
uncaught FileNotFoundError [Errno 2] No such file or directory: 'no-such-tool-xyz'
FileNotFoundError
```

### F6 判不出的回覆不計費用,報告的美元數偏低

severity: minor

引句:「except (ValueError, TypeError, KeyError, AttributeError):」

位置:`reviewer.py:44-52`(`read`)。

失敗場景:模型回了散文而不是 JSON 陣列,或回覆標成 `is_error`、換了模型。錢已經花了,`read` 回 `(None, 0)`,「模型費用約」就少算。逾時那次同樣記 0。

依據: repro: `python3.14 -B e3.py`(餵 `total_cost_usd: 0.5`、`result` 是散文的回覆)
```
(None, 0)
```

## 證據包逐筆判讀

- **toml 裡的 SQL 與併發命中**,全是考題材料(埋錯內容或證明測試),不是產品路徑。
  - 誤報: Ee4ad6e2317f1, Ecc49b50dd809, E16b14df287b5, E3982d4ee90e5, E2f7fe2b4ad40, Eefaf8f8787c1, Ebcbdf57b2ebb, E56279840b2ad, Eef575835a7e3, E6aef04d928a1, E1d61e987aca4, E132a1ea6d956 理由:C# 考題字串,不在本工具的執行路徑上
  - 誤報: E09236ef621ce, Eaf7739815f9b, Ef72568f4de29, E9d95f17d1b16, E8dca88bd031d, Ecd4d91df7609 理由:Kotlin 考題字串,跑在自建的小專案裡
  - 誤報: E71f2cd6c1689 理由:是考題裡的 `ShopDatabase.open` 測試碼,不是本工具開檔
- **E0eee74c69657**(sleep):每 10 秒看一次負載本身合理,缺上限,見 F4。
- 誤報: E0f56fef80b3c 理由:`log_use` 用 `with` 開檔
- **Efd5da2dd1c6e**(事件迴圈):同步腳本,表態 `na` 成立。
- **E876b46d7022a**(外呼逾時):有逾時、沒有重試;逾時的清理不完整,見 F1。
- **Ef346573f6e5f**(熱路徑)、**Eec3e726527a6**(記憶體):資料量小,表態成立。子程序輸出整份進記憶體,目前規模沒問題。
- **Ec13ee3166176**(並行上限):上限 6 成立;取消行為見 F2。

## 固定席筆記

這個包只新增檔案與一支測試分檔,主程式 `scripts/lumos` 沒改。

- **lumos-cli-read、bound-tests-gate、canary-audit、design-loop、guard-kill、lifecycle 與 slim 安裝系列**:不影響,它們的行為都在主程式或安裝腳本裡。
- **授權與歸屬**:不影響白名單;新測試分檔帶 SPDX 兩行,`governance/` 下的檔不在我看到的下放範圍(未逐行核對 `_vendor_toolchain`)。
- **測試假綠形態、test-quality-handbook、測試執行器**:分檔的判定要求離開碼 0 且有 `ok t_` 行,另核對自測清單。資源面沒看到違反;F1 是自測沒蓋到的情境。
- **arch-alignment-lens**:架構一致性歸另一席,本席不判。
- **殘留段**:尾端沒有附,不需作答。

最高嚴重度:major
