severity: minor

上一輪那兩條都修好了。全都讀得到時,輸出在我比過的案例裡一字不變。只找到一條小問題:這次新增的一句筆記跟程式不符。blocker 0 條、major 0 條。

### F1 問題單新增的「沒設定的專案根本不會去讀測試檔,就重現不出來」與程式不符

severity: minor
blocking: 否
依據: repro: 在複本裡造一個沒有 `.lumos/config.json` 的專案(`a.py`、`use.py`、`tests/FooTests.cs`、`tests/test_a.py`),跑 `_lens_fallback` 改到 `a.py`,並記下整批讀取讀了哪些檔

```
no .lumos/config.json
受影響測試(base 樹測試檔內出現改動檔路徑的方法):
  a.py:識別度不足(命中 1/1),不列
  UsesA  (tests/FooTests.cs,1 次)
...
呼叫者(base 版識別字在 base 樹 code 檔的引用):
  fa ← use.py:1(base)
[status=attached partial=[]]
read: ['tests/FooTests.cs', 'tests/FooTests.cs', 'tests/test_a.py', 'use.py', 'a.py']
```

引句:「沒設定的專案根本不會去讀測試檔,就重現不出來。」

- **沒設定也會讀測試檔**:沒寫 `test_profile` 時預設是 `csharp-xunit`(file: `scripts/lumos:8295`、`scripts/lumos:8717`)。所以 C# 測試檔照樣被讀,上面讀到了 `tests/FooTests.cs`。
- **缺程式檔也算「真的會讀的檔」**:找呼叫者那格不看 `test_profile`,上面讀到了 `use.py` 與 `a.py`。缺其中一份舊版內容,走的是同一條「讀不全就不寫快取」的路。這次我沒有實際跑部分複製加 `--deadline`,這一點是從讀檔清單推得的。
- **實際影響**:照這句話的人會以為沒設定的專案重現不了、也不會中這個問題。
- **歸因**:有證據的修復回歸,這句是本次修補新增的。
  - `git show 667e749aa:<該問題單> | grep -c "沒設定的專案根本不會去讀測試檔"` 得 0。
  - 同指令對 `602180e7e` 在第 26 行命中。
- **建議改法**:改成「Python 專案要設定 `test_profile`,測試檔才會被讀」,並拿掉「就重現不出來」。

## 三問

### ① 上一輪兩條修好了嗎?

兩條都修好了,修前(`667e749aa`)與修後在同一個現場比過:

| 現場 | 修前 | 修後 |
|---|---|---|
| 真的刪掉沒副檔名 Python 檔 `boot` 的舊版物件 | `boot:非 python 檔`,狀態 attached,`fb` 那筆呼叫者無聲消失 | `boot:舊版讀不到,跳過`,attached-partial |
| 刪掉沒副檔名文字檔 `plain` 的物件 | `非 python 檔`,attached | `舊版讀不到,跳過`,attached-partial |
| 用包裝過的 `git` 讓前一支讀 14.3 秒(預算 15 秒),後面的 `a.py` 沒時間讀 | `a.py:舊版讀不到,跳過` 加 `(0)` | `呼叫者:另有未查(超時)` |

`plain` 讀不到時看不出是不是 Python,所以說「讀不到」是對的。

### ② 有沒有弄壞別的行為?

- **全都讀得到**:修前修後輸出相同。案例含 `.py`、沒副檔名的 Python 檔與文字檔、`.txt`、叫 `sub.py` 的子模組、叫 `vendor` 的子模組。
- **缺物件**:缺 `a.py` 或 `g.txt` 時,修前修後也相同。
- **`_lens_git` 回 None 的情況**:
  - 除了逾時,還有 `OSError`(開不了程序,例如資源耗盡)與 `ValueError`(參數含 NUL)。
  - 後者在這裡走不到,因為路徑來自 git。
  - 前者會被說成「超時」,字面不準。這種情況極罕見,修前說「讀不到」也一樣不準。我不列為發現。
- **整格丟掉已有說明**:可以接受。
  - 一般時間用完時,修前後面讀呼叫者那一步本來就會丟 `TimeoutError`,輸出相同。我跑了三個情境,都一樣。
  - 唯一變差的情境是預算還很夠、單一次 `git show` 超過 20 秒。修前會保留其他檔的 `fa ← use.py:1`,但把那支誤說成「非 python 檔」。修後整格只印超時。
  - 本機讀一支舊版要超過 20 秒很極端,而且有講明沒查完、狀態是 attached-partial。
- **拿掉的 `_shebang_python_blob`**:在整個複本(排除 `review-reports`)搜不到任何引用。`_drift_probe_is_py` 的說明已改寫,與程式一致。
- **新增的另外兩句筆記**:
  - 「讀到一半時間用完,說的是超時,不說成讀不到」與讀舊版檔案的程式一致。
  - 問題單那一段的其餘內容見 F1。

### ③ 同一案例修前、修後的結果

見上面的表與②。我沒有找到修後比修前更錯的輸出,只有上述 20 秒單檔逾時那一例資訊變少。

**與這次修補無關**(minor):`_lens_hunks_base_ranges` 的 `git diff` 逾時或失敗時回空範圍,呼叫者格可能安靜印 `(0)`,不講超時。

## 測試

- `-k t_lens_fallback_` 在修後版本跑出 64 passed、0 failed,跑前負載約 8。
- 單跑 `t_lens_fallback_output_unchanged` 是 19 passed。
- 新增的案例對得上修補點:
  - 逾時不說成讀不到(呼叫者格與逐支讀各一題)。
  - 沒副檔名又讀不到時講明讀不到。
  - 別的副檔名不去讀。
- 我沒有另做改壞實驗。

## 固定席筆記判定

- **`guard-kill`(兩條合約)、`lumos-cli-read`(search 排除規則)、`lumos-cli-lifecycle`(re-inject)**:修補沒有碰這些路徑,不會被破壞。
- **`bound-tests-gate`、`測試假綠形態`**:修補沒有改閘的邏輯。新增的測試有先確認現場成立,沒有發現違反。
- **`pitfalls-code-loop`、`loop-convergence-recording`、`測試執行器`**:修補沒有觸及。
- **只列名的其餘節點**:我沒有逐篇打開。這次修補只動備援讀舊版那段、兩篇問題單與一支測試。

## 清理

- 我的目錄 `/tmp/lumos-seat-work/code-派審備援整批讀舊版檔案/正確性-sonnet` 已用指定的字面指令刪掉。
- 測試全綠,應該沒有留下暫存現場。系統暫存區裡有很多既有的 `gctl-run-*`,我無法確認哪些是誰的,一個都沒動。

總結:兩條修補成立、沒發現弄壞別的行為,只剩問題單裡一句與程式不符的話要改。
