severity: clean

三處修補我都逐項走過,沒找到會做出錯行為的問題,也沒有「第二種做法」或跨層直呼。窄關鍵字 `test_ref_hit`(9 支)與 `run_no_result_py`(21 支)我跑過,全綠。

## 三問(對照修補差異)

1. **分層與依賴方向:對齊。**
   - `_py_uncaught_exc` 放在 `_ran_count` 正下方(`scripts/lumos:79603` 之後),只被 `_run_no_result`(`scripts/lumos:79660`)呼叫。
   - `_run_no_result` 的呼叫端 `_run_no_result_note`(`scripts/lumos:79674`)是同一組呼叫鏈,沒有新增跨層呼叫。
   - 棧別差異仍收在 `_run_no_result` 一處(`_bound_is_cs` 與 python 兩支),沒有散落的 `if stack == ...`。
   - `_NsTrJudge._judge`(`scripts/lumos:57379`)改走共用入口 `_test_ref_hit`,方向與 `_classify_test_refs`(`scripts/lumos:79336`)一致。
   - 圖譜說明寫進 `_test_ref_hit` 與 `_run_bound_tests` 的 docstring 和既有的 Issue、`Systems/規格閘`,沒有另開新位置。

2. **命名與錯誤處理:對齊。**
   - 新常數 `_PY_TB_HEAD`、`_PY_EXC_LINE_RE` 與 `_ANSI_RE`、`_RUN_NO_RESULT_TAG` 同為底線開頭的模組常數。
   - 新測試 `t_run_no_result_py_assertion_is_red`、`t_spec_gate_py_assert_script_is_red` 沿用 `t_*` 與 `_rrf_*` 命名。
   - `_py_uncaught_exc` 沒有例外路徑,找不到就回空字串,與鄰居的寫法一致。

3. **第二種做法:沒有。**
   - `_judge` 原本自己判斷「整串在不在集合裡、不在就取最後一段」,這一份判斷現在併進 `_test_ref_hit`,是收斂不是新增。
   - `_judge` 的行為沒變。`_classify_test_refs` 判 `real`,當且僅當 `_test_ref_hit(..., dotted=True)` 非 None。`_judge` 傳入的 `methods_for` 與 `profile_of` 跟它一致,所以 `_test_ref_hit(...) or method` 的後備分支實際走不到。非 C# 平台的 `模組.函式` 也一樣:修前取最後一段,修後由 `dotted=True` 取最後一段。
   - 測試新增的 `_rrf_mset_compares`(AST 掃描)是這個檔裡第一支專門找「拿名字比集合」的輔助。但 `test_lumos.py` 已有大量就地使用 `ast.walk` 的結構檢查(`ast.walk` 出現 89 處),所以我沒有把它當第二種做法。

## 修補內容的具體輸入走查

- **traceback 被別的輸出夾在中間或連鎖例外:** 標頭一出現就重置,所以最後一段才算。連鎖例外中段是 AssertionError、最後是 ModuleNotFoundError 時,結果是沒有結果。測試有覆蓋這個案例。
- **標頭前有時間戳或前綴:** 標頭必須在行首、`ln.rstrip() == _PY_TB_HEAD`,所以 `INTERNALERROR>` 開頭的不認。這是刻意的保守。
- **Windows 換行:** `splitlines()` 會處理 `\r\n`,`rstrip()` 會去掉尾端的 `\r`,沒有問題。
- **例外類別帶模組路徑:** regex `[\w.]*` 吃得下 `shop.errors.FeeError`。直譯器本身不會印 `builtins.AssertionError`。pytest 的 `E   AssertionError` 一定伴隨摘要行,數得出支數,走不到新分支。
- **輸出超過 256KB:** `_kill_cap`(`scripts/lumos:29525` 起的 `_kill_run` 所用)留頭尾並截掉中段。標頭落在被截掉的中段時,例外類別為空,退回「沒有結果」。這是保守的方向,不會誤判成紅。截斷標記行以 `...` 開頭,不符合 regex,也不會被當成例外那一行。
- **非 C# 平台:** `_run_no_result` 的 `count_re` 分支也會呼叫 `_py_uncaught_exc`,但別的平台印不出 Python 的標頭,所以沒有影響。
- **語法樹版結構檢查:** 變數名是全檔收集的,最多會多抓不相干的 `in` 比較,誤報不會漏報,而且整份目前是綠的。我沒找到會被現有寫法漏掉的具體寫法,所以不列。

## 已驗與未驗

- **已驗:** 上述各輸入的走查,加上兩組窄關鍵字測試。
- **未驗:** 沒跑 `-k spec_gate` 整組,也沒跑 dotnet 的真實專案。
- **整份其餘部分:** 我只重點審了修補差異,沒有重讀 `r2-snapshot.patch` 的全部。上一輪已處理或放行的項目我沒重報。
