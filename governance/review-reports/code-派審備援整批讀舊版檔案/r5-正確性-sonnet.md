severity: minor

blocker 0 條、major 0 條、minor 2 條。上一輪那條重大問題確實修好了。修補沒弄壞「全都讀得到」時的輸出,但「讀不到要講明」有一條路沒接上。

### F1 沒有副檔名的 Python 檔,舊版讀不到時仍印成「非 python 檔」和「三格皆空(已查)」

severity: minor
blocking: 否

依據: repro: 在臨時 repo 放無副檔名、開頭是 python 的 `tool`,以及呼叫它的 `use.py`;改 `tool` 後提交,刪掉舊版 `tool` 的鬆散物件,再呼叫 `_lens_fallback(d, base, head, ["tool"], …)`。修後輸出如下,狀態是 `attached-empty`:
```
呼叫者(base 版識別字在 base 樹 code 檔的引用):
  tool:非 python 檔,呼叫者格跳過
  (0)
三格皆空(已查:受影響測試 0、共改 0、呼叫者 0)
```
物件完好時,同一案例是 `helper ← use.py:1(base)`。

引句:「if not f.endswith(".py") and not (Path(f).suffix == "" and _shebang_python_blob(root, base_sha, f)):」

`_shebang_python_blob` 讀不到時回 False,在走到新的「舊版讀不到,跳過」之前就 `continue` 了。`unread_changed` 沒被設起來。

這讓新筆記那句「改到的那支自己讀不到就講明跳過」對無副檔名的檔不成立。本 repo 的主程式 `scripts/lumos` 就是這種檔。

**沒有列為 major 的理由:**
- 我在部分複製裡跑完整指令 `dispatch-lens`,離開碼是 2,錯誤輸出有「沒查成:[缺物件] …上面的結果不完整」,這次也不寫快取。所以直接敲指令的人不會被靜默誤導。
- 派工掛鉤走背景那條路拿不到任何文字(見下面對新問題單的核對)。
- 完整複製但物件壞掉時,能不能走到這裡我沒驗 ⚠。

**建議:** 讓 `_shebang_python_blob` 分得出「讀不到」和「不是 python」,讀不到時走同一條「舊版讀不到,跳過」,並補一題無副檔名的案例。

**歸因:有證據的原有漏查。** 同一支重現腳本在 `65570df2a` 和 `a697b0e8c` 兩版輸出逐字相同。

### F2 時間用完時,改到的檔會被說成「舊版讀不到」

severity: minor
blocking: 否

依據: repro: 兩支改到的檔 `a.py`(只有純新增)和 `b.py`。把 `_lens_hunks_base_ranges` 包一層 `sleep(6.5)`,預算給 7.2 秒,呼叫 `_lens_fallback`。
```
修後 attached-partial
  a.py:純新增 hunk 1 個不涵蓋
  b.py:舊版讀不到,跳過
  (0)
修前 attached-empty
  a.py:純新增 hunk 1 個不涵蓋
  (0)
三格皆空(已查:受影響測試 0、共改 0、呼叫者 0)
```

引句:「notes3.append(f"  {f}:舊版讀不到,跳過")」

`gt()` 在剩不到 1 秒時直接回 None,跟「讀不到」走同一個分支。檔案其實好好的,卻被說成讀不到,看的人會往壞物件或部分複製的方向查。

逐支退回路徑的最後一支 `git show` 逾時,照程式讀也會算進「另有 N 支舊版讀不到」,因為後面沒有下一次 `left()` 把它轉成 TimeoutError。這一點我沒實跑。

修後仍比修前好,修前是謊報「已查」。要修的話,`gt` 回 None 時先看剩餘時間,沒時間就丟 TimeoutError。

**歸因:有證據的原有漏查。** 這個迴圈本來就沒講逾時,修補只是把沉默換成了錯的原因。兩版輸出如上。

### 三問

**① 上一輪的重大問題修好了嗎?修好了。**
我在複本裡各改壞一次,跑 `-k t_lens_fallback_`:

| 狀態 | 結果 |
|---|---|
| 原版 | 59 過、0 紅 |
| 挑測試檔只收 100644 | 53 過、6 紅 |
| 挑程式檔只收 100644 | 54 過、5 紅 |

**② 有沒有弄壞別的行為?除 F1、F2 外沒找到。**
- **全都讀得到時:** 手寫的逐字預期通過,我自造的完好案例修前修後也相同。
- **`text is None`:** `_lens_base_texts` 只有兩個呼叫處,兩處都接了。
- **數量與狀態:** 兩格各自計數。改到的那支讀不到、只有呼叫者格讀不到這兩種,都會轉成 `attached-partial`。
- **逾時與讀不到同時發生:** 整批迴圈丟 TimeoutError 時,那一格只印「另有未查(超時)」,已累計的讀不到支數和 `notes3` 不印。狀態仍是沒查完,不會誤報查完。單支的情況見 F2。
- **下游:** `fallback_status` 只被寫進 JSON 輸出和 armed 的 `meta.json`。我在 `scripts/` 裡沒找到任何依它分支的程式,只有既有測試讀它。快取格式沒變。
- **符號連結與子模組:** 挑檔只收 100644 和 100755,符號連結不讀。改到的子模組(160000)不說成讀不到,有斷言守著。
- **`_shebang_python_blob` 讀不到:** 見 F1。

**③ 同一案例修前、修後**
- **F1:** 修前修後相同,都印「非 python 檔」加「已查」。
- **F2:** 修前印「三格皆空(已查)」,修後印「舊版讀不到」、狀態 `attached-partial`。

### 新問題單與筆記核對
- **新問題單寫得對。** 部分複製裡缺一份測試檔舊版,跑 `--deadline 40 --json`,約 42 秒後離開碼 5,輸出 `timed_out: true`、`lock_uncertain: true`,沒有任何缺物件說明。
- **重現時有個前提問題單沒寫。** 缺的那份必須是備援真的會讀的檔。我第一次沒放 `.lumos/config.json`,那支測試檔沒被讀,結果離開碼 0、正常回應。
- **「改之前的主線一樣」我沒有自己跑主線驗證。**
- **「這種專案沒有變快」成立。** 新增的測試用真的 `--filter=blob:none` 複本斷言整批問大小會整個失敗,這題通過。
- **「改到的那支自己讀不到就講明跳過」不完全成立**,見 F1。

### 固定席筆記判定
- **guard-kill 兩條 INVARIANT、lumos-cli-read、lumos-cli-lifecycle、測試假綠形態:** 修補沒碰它們管的程式,不受影響。
- **bound-tests-gate:** 修補只改備援段與它的測試,閘的邏輯沒動,不受影響。
- **pitfalls-code-loop、loop-convergence-recording、reversibility-governance-ledger(RISK):** 不受影響。
- **只列名的其餘節點:** 沒逐篇打開。從修補範圍看,改動只在派工鏡頭備援段。

### 環境
- 我自己那層 `/tmp/lumos-seat-work/code-派審備援整批讀舊版檔案/正確性-sonnet` 已照指示刪掉。
- 測試紅時留下的現場沒刪,都在 `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/` 底下:
  - `gctl-run-lwlpycn3`:第一個改壞。
  - `gctl-run-1109hovz`:第二個改壞。
  - `gctl-run-qhinx1pb`:我的臨時考題,因為沒寫斷言而被判紅。
- 臨時考題只加在複本裡,跑完已還原。
- 有一次臨時考題在 `~/.cache/lumos/dispatch-lens/` 留下快取,`--deadline` 那次另有一個 `38178e8113…json.warming` 鎖檔。我沒動它們。

一行總結:可執行檔那條重大問題修好了、兩處改壞都會紅;剩兩條小問題,無副檔名的 Python 檔讀不到仍印「已查」,以及時間用完被說成「舊版讀不到」。
