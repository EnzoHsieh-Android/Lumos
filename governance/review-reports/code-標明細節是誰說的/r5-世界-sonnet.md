severity: minor

### F1 計時器剛好在收尾時響,結果被丟掉,而且 SIGALRM 的 handler 留在原地
severity: minor
blocking: no
引句:「signal.setitimer(signal.ITIMER_REAL, 0)」
依據: repro: 對 `_so_hard_limit` 跑 3000 次,每次讓 f 在上限前 0 到 80 微秒才回傳
```
$ python3.14 race.py r/scripts/lumos   (修後 d1a7d3562)
N 3000 result None though f finished: 5 handler left installed: 5
$ python3.14 race.py old_lumos         (修前 c6c6a29b7668)
N 3000 result None though f finished: 3 handler left installed: 3
```
來源:https://docs.python.org/3/library/signal.html
- 輸入與路徑:f 已經算完,鬧鐘在 `finally` 裡的 `setitimer(0)` 執行前響了。`_SoTimeUp` 從 `finally` 丟出來,外層 `except` 接住並回 None。
- 錯在哪:Python 官方文件寫明 handler 丟出的例外可以出現在任何 bytecode 之後,可能讓程式落在不預期的狀態。這裡 f 的結果被丟掉,`signal.signal(..., SIG_DFL)` 也沒跑到,`up` 留在 SIGALRM 上。
- 後果:同一個程序再呼叫 `_so_hard_limit` 時,第一個 `if` 判斷「別人在用鬧鐘」,直接 `return f()`,硬上限就不設了。
- 影響很小:CLI 一個程序只呼叫一次,而且多半只是少算一次測試那一半(`values_error` 有講)。
- 修法方向:把 `signal.signal`(換上 handler)到 `setitimer(0)` 整段放進一個 `try/finally`,並在 `finally` 先用一個旗標讓 handler 不再丟例外。
- 歸因:有證據的原有漏查。`_so_hard_limit` 不在 r4 修補差異裡,修前與修後的次數都不是 0。

### F2 FluentAssertions 的 `ContainInConsecutiveOrder(params)` 只認第一格
severity: minor
blocking: no
引句:「_SO_CS_ARGC = {"BeInRange": 2, "NotBeInRange": 2, "HaveElementAt": 2, "BeOneOf": None, "ContainInOrder": None}」
依據: repro: `m._so_cs_should("ContainInConsecutiveOrder", ["1","2","3"])`
```
['1'] ['3.14']   # 第一個是 ContainInConsecutiveOrder 的結果,第二個是 BeApproximately(3.14, 0.01) 的結果
```
來源:https://docs.python.org/3/library/signal.html(無關。FluentAssertions 的官方文件我沒有查到原文,⚠ 此條的規格面只靠記憶,未判定)
- 輸入與路徑:`.Should().ContainInConsecutiveOrder(1, 2, 3)` 走 `_so_cs_should`,表裡沒有它,只回 `args[:1]`。
- 結果:2 與 3 不進「寫死的值」清單,是漏報一個邊角值。
- `BeApproximately(3.14, 0.01)` 的精度值同樣不進清單,屬於取捨,不算錯。
- 歸因:有證據的修復回歸不成立。這張表是 r4 才改的,舊版連 `ContainInOrder` 外的 `BeInRange` 判斷都比較粗。歸因:未判定。

## 三問
1. 原本的問題修好了嗎:
   - 實跑 `_so_csv_cells("a, 'b,c', 'it''s', ''")` 得 `['a','b,c',"it's",'']`,跟 JUnit 的單引號與 `''` 跳脫規則相符。
   - 實跑 `_so_cs_that(["Calc(2)","Is.EqualTo(5)","\"msg\""])` 得預期 `(5)`、實際 `Calc(2)`,順序正確。
   - `Is.EqualTo(5).Within(0.1)` 會把容差 0.1 也當成預期值,這是保守地多問,不算錯。
2. 修補處的相鄰路徑還成立嗎:
   - 新增的 `_SO_CS_CONSTRAINT_RE`、`_SO_KOTEST_RE`、heads 的日期 regex 都有長度界線或 possessive,沒找到會暴增的輸入。
   - Python 3.14 的 `re` 可以被 SIGALRM 打斷:對 `(a+)+$` 跑 `_so_hard_limit(…, 0.3)`,0.3 秒就回 None。文件仍寫 C 層長計算不會被打斷,但在這個版本沒踩到。
   - `subprocess.run` 遇到 BaseException 會殺掉子程序,所以 `git cat-file` 不會留下。
3. 同一個案例在修前與修後各是什麼結果:
   - 競態:修前 3/3000、修後 5/3000,兩邊都有,是原有問題。
   - 其他兩個案例我沒有造修前的對照輸入,未判定。

## 方向
「測試寫死的值要查得到出處」我沒查到現成工具能直接做,所以沒有建議。可以考慮的小改動:`_so_hard_limit` 改成先把一個旗標設起來再收尾,免得 handler 在收尾時才丟例外。

## 固定席
- `lumos-cli-read`、`guard-kill`、`lumos-cli-lifecycle`、`pitfalls-code-loop`、`loop-convergence-recording`:不受這份改動影響。我沒有看到它們的合約被碰到,只讀不改,也沒有改任何一道閘的回傳碼。
- `bound-tests-gate`、`測試假綠形態`、`design-loop`:不受影響。新測試只加在 `t_spec_origin_` 底下,沒有動這些合約綁的測試。

最高等級:minor。
