severity: major

### F1 掛鉤的防護檢查規則(`_gee_uses_of`)

severity: major
blocking: 是
依據: file: `scripts/lumos_tests/test_git_entry_env.py:1051`
引句:「if not (told if by_name else any(v.endswith(".py") for v in told)):」
歸因:有證據的原有漏查(兩版查證見保密段)

有一條資安發現,細節在保密段。

### F2 兩個行程同時清存檔時,`Book.trim` 會多刪別的會談的存檔

severity: minor
blocking: 否
依據: repro: 在 scratch 裡放四份各 1000 位元組的存檔,`KEEP_MAX=3000`,讓 `a.json` 在本行程刪之前先被刪掉,再呼叫 `Book.trim`
```
{'2.json': True, 'a.json': False, 'b.json': False, 'c.json': True}
```
引句:「for _t, n, f in sorted(kept):」
歸因:有證據的修復回歸。`git show 3ba0d1771:scripts/hooks/claude/_changedfiles.py | grep -n "def trim\|KEEP_MAX"` 沒有輸出,這支函式是修補時新加的。

- **輸入:** 存檔總量超過 200 MB,兩個會談同時拍第一份快照。
- **壞在哪:** `f.unlink()` 遇到檔已經不在會丟例外,被 `suppress(OSError)` 吞掉,`total -= n` 跟著跳過。迴圈以為沒省到空間,接著刪下一份較新的。上面的例子只需要刪 `a.json`,`b.json` 也被刪了。
- **後果:** 被多刪的會談,還沒推的待推清單一起沒了。下一條指令重拍時只列還沒提交的檔,已提交的那幾支不會再提。
- **最小改法:** 用 `f.unlink(missing_ok=True)`,檔本來就不在也照樣扣掉大小。

### F3 `_hook_script` 收緊後,檔名後面直接接 `;` 或 `||` 的註冊認不出來

severity: minor
blocking: 否
依據: repro: 把修後的正規式套在幾種指令字串上
```
'/h/hooks/x.py||true' -> '/h/hooks/x.py||true'
'/h/hooks/x.py;true' -> '/h/hooks/x.py;true'
'"/a/my.py tools/python" "/h/hooks/x.py"' -> 'my.py'
```
引句:「後面要接引號、空白或結尾:直譯器的路徑裡也可能有」
歸因:有證據的修復回歸。舊版正規式 `([\w.-]+\.py)` 在前兩個字串上取得到 `x.py`(見 `r2-repair.patch`)。

- **輸入:** 使用者手改過 lumos 的掛鉤指令,在沒加引號的檔名後面直接接 `||true`。
- **壞在哪:** 認不出檔名,`_equivalent` 判成不同一支,重裝時會再註冊一份,同一支掛鉤跑兩次。
- **影響範圍:** lumos 自己寫出的指令都有引號或空白,不受影響,所以這條很邊緣。
- **順帶:** 註解要防的情況只擋了一半。資料夾名是「`my.py` 加空白」時仍然取錯。
- **最小改法:** 後面允許的字元補上 `;|&)`。

### 固定席筆記逐條判
- **lumos-cli-lifecycle(重注入只改標記之間):** 不影響。這輪沒改重注入;安裝那支只改認檔名的正規式,例外見 F3。
- **測試假綠形態:** 有關。F1 是規則比它自己寫的說明窄。「註冊表讀得到」的前置只要求至少 8 支,漏掉一種寫法不會紅:把 `memory-sweep.py` 改成單引號或換行註冊,正規式就看不到它,但仍有 9 支。現在的註冊表全是雙引號寫法,所以只記在這裡。
- **bound-tests-gate、guard-kill、lumos-cli-read、pitfalls-code-loop:** 不影響。這輪差異沒碰閘的判定、變異的離開碼和查詢。
- **測試執行器:** 不影響。只新增考題。
- **改檔前推播:** 這輪我沒驗 `impact-hook.py`。
- **只列名的其餘節點:** 沒逐篇打開,不下判斷。

### 驗過、判為沒問題的
- **考題實跑:** 全部通過。
  - `t_cmdpush_big_files`:6 過
  - `t_cmdpush_many_files`:20 過,整支 8.3 秒
  - `t_git_entry_env_other_files_guard`:32 過
  - `t_cmdpush_other_places`:40 過
- **`_odd_roots`:** 空白、括號、逗號、各種引號寫法、只是開頭一樣的另一個工作區,都有考題而且通過。中文、結尾斜線和正規式特殊字元我只讀過程式(有 `re.escape`、路徑先正規化),沒另外實跑。
- **`_fitting`:** 剛好等於上限會取;單份超過上限時,後面的小檔照取。累積超過時,小檔也會標「大」,這是總量上限的取捨。剛好等於的邊界沒有考題,讀程式判定沒問題。
- **名單 0、10、11 支:** 讀程式判定沒問題。0 支不講,11 支會寫「共 11 支」。名單長到一支都列不下時,支數會寫兩次,只影響觀感。
- **`trim` 單份就超過 200 MB:** 會把別人的全刪光、只留自己。現實中一份約 5.6 MB,不列為發現。
- **忙碌機器上的考題:** 沒找到可重現的時紅時綠。4,000 支那一題依賴第一次看檔在 5 秒內做完,我只在負載約 22 時跑過一次。

### 回答三問
1. **第一輪重大問題修好了嗎:** 我只驗了大檔、大量檔、路徑認名、守衛這幾組,對應考題在修後通過;沒有重跑修前的紅。守衛那一組(b6)只收掉一部分,見 F1。其他組沒驗。
2. **有沒有弄壞別的行為:** 找到 F2、F3 兩個小問題。沒看到跟修正無關的改動。
3. **新函式跟同類做法一不一樣:** `trim` 的刪檔沒考慮別的行程先刪,見 F2。

**沒驗:** Windows、別的時區與檔案系統、`command-notes-hook.py` 裡「印完才清」的逐點砍程序與交錯。

**總結:** 一條 major(防護檢查規則有漏)、兩條 minor。我的實驗資料夾已刪。
