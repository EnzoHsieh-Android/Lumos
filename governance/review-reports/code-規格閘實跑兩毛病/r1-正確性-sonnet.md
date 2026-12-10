severity: minor

先講結論:這份改動的主線做對了,我只挑到一個小問題。`_test_ref_hit`、`_run_no_result`、`_spec_gate_judge_items`、init 四塊都走過具體輸入,改壞實驗也都被測試抓到。

## c1 純斷言腳本的 Python 測試,真紅被降成弱證據

severity: minor
blocking: 否
引句:「    if (profile or "") == "python" or (_RAN_EVIDENCE.get(profile or "") or {}).get("count_re"):」
file: `/Users/enzo/harness/lumos-csharp-realrun-fixes/scripts/lumos:79630` 附近(`_run_no_result` 的 Python 分支,檔內實際行號以 grep 為準)

- **輸入**:Python 專案的 `run_cmd` 是自訂的純斷言腳本(例如 `python3 tests/check.py {method}`)。測試真的斷言失敗,輸出只有 `Traceback ... AssertionError`,結束碼 1。
- **路徑**:`_run_bound_tests` 判紅後,`_run_no_result_note` 呼叫 `_run_no_result("python", tail)`。`_ran_count` 讀不到 pytest 摘要行、`Ran N tests` 或自家執行器的「N 案例」,回 `None`,`_run_no_result` 回 True。`_spec_gate_judge_items` 因此把它改判 weak,風險低計劃回 1。
- **結果**:真的測試失敗(TDD 的紅)被當成「指令沒跑起來」。
- **重現**:我實跑 `_run_no_result("python", "Traceback (most recent call last):\n  File \"t.py\", line 3\nAssertionError\n", None)`,回 True。同樣的 `FAILED (failures=1)` 沒帶 `Ran N tests` 時也回 True。
- **範圍**:pytest 和 unittest 一定有摘要行,所以只影響自訂執行器。Issue 的「數不出支數就不是紅」是刻意設計,但〈已知〉清單沒有寫這條副作用,Issue 正文也沒提醒 Python 自訂執行器的人。

## 已驗主張(未發現問題)

- **`_test_ref_hit`**
  - 我用 C#、Python、Kotlin、無 profile 四種平台,各跑 `Foo`、`A.Foo`、`N.A.Foo`、`A.B.Foo`、`Foo.Bar`、`A.Nope`、`A.`、`.`、`.Foo`、空字串、`A. Foo`、`Foo<int>`、`Foo(int)` 等 15 種名字,`dotted` 兩種值都走過。
  - 「類別.不存在的方法」不會因為類別段碰巧等於某個方法名而判存在,因為只比最後一段。
  - 只有 C# 在 `dotted=False` 時認 `類別.方法`。Python 和 Kotlin 在 `dotted=False` 時仍整串比,`dotted=True`(`_classify_test_refs`)才取末段,跟主線一致。
  - 九個呼叫端的 `dotted` 參數都對。
  - `methods_for` 是普通函式時沒有 `profile_of`,會安全退回「不是 C#」。
- **`_run_no_result`**
  - C# 分支靠 `res["ran"]` 判斷,有 Failed 結果檔時不會被降級。
  - Python 分支下列四種輸入都沒誤判:帶色碼的 pytest `1 failed`、unittest 的 `Ran 1 test`、`no tests ran`、pytest 的 `1 error`。
  - unittest 在 3.14 加 `FORCE_COLOR` 時,`Ran` 那行沒有被上色,所以 `\b` 吃不到的疑慮不成立。
- **`_BtTails`**
  - 傳普通 dict、傳 None 都走 `getattr(..., None)`,安全。
  - `noresult` 只在結果整理的串行迴圈裡寫,同時跑時不會漏。
  - 同一個 (root, cmd) 共用一份 `res`,key 對。
- **S6 決策**:`read_nonzero=noresult is not None`,合約測試閘不帶旁路所以仍不讀。決策文字跟程式一致。
- **init**
  - 已有設定檔就提早 return,不會蓋掉使用者填好的指令。
  - 真的 dotnet 9 驗證了「兩支 csproj + sln 會 MSB1011」和「同名 sln 加 csproj 會建置成功」。
  - `Directory.Build.proj` 加一支 csproj 時,`dotnet test` 會挑 `Directory.Build.proj` 並死在 MSB4057。init 判成有歧義、留佔位,結果保守但正確。
- **改壞實驗**:我在臨時副本上各改壞一處,對應的 `-k` 測試都紅。
  - `_test_ref_hit` 拿掉方法段比對,`cs_dotted` 一組全紅(archive、dispositions、Check T、push、regress)。
  - `_run_no_result` C# 分支改成永遠回 False,`no_result` 組的 `t_run_no_result_judgement` 與 `t_bound_tests_no_result_side_channel` 紅。
  - 判弱證據那行改成 `pass`,`broken_cmd` 組三支紅。
  - init 的挑方案檔改成永遠不留佔位,`t_init_csharp_ambiguous_solution` 紅。
  - `_test_in_tree` 在表態閘改傳 `name` 而非 `seg`,`t_dispositions_test_anchor_cs_dotted` 紅。
- **圖譜**:新加的 PITFALL 行與兩篇 Issue 跟程式行為一致。
  - 「推送前規格閘擋下壞指令時仍自動記一筆逃逸」,Issue 〈還沒處理的〉已誠實寫了,我確認程式碼就是這樣:`real = real or why not in _ENV_MISSING_WHYS` 對「跑不出結果:」的說明為真。
  - 這跟同檔「環境沒跑起來不記逃逸」的理由不一致,但已在文件承認,我沒另立 finding。
- **資源**:`_run_no_result_why` 對 256KB 上限內的輸出做一次 `_ANSI_RE.sub` 與 `splitlines`,線性;結果夾由 `_cs_trx_run` 的 finally 清掉。

## 未驗範圍

- 沒有實跑主線版與分支版在同一個小專案上的九處輸出對照,只靠讀碼確認「純方法名走 `name in mset`,行為不變」。
- 沒有裝 pytest,pytest 的輸出樣式是用字串模擬的。
- 沒有跑 `-k spec_gate` 整組,也沒有跑 `-k choice`。
- 圖譜鏡頭的「這次新增的殘留」那一段在派工鏡頭裡算不出來,我沒有核對 residual-index 與治理帳,那一題我不答。
- 固定席節點(bound-tests-gate、規格閘等)我只比對了新加的 PITFALL 與程式行為,沒有逐條重驗各節點既有的 ★INVARIANT★。這次改動沒動到那些合約綁的測試名,判不影響。

臨時目錄 `/tmp/lumos-seat-work/code-規格閘實跑兩毛病/正確性-sonnet` 已刪除。
