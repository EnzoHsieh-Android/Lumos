severity: major

### F1 時間上限的新斷言只守總額,改成「給整份預算、不扣已用掉的時間」照樣全綠
severity: major
blocking: 是
引句:「check("查詢程序有時間上限,不超過整個鏡頭的預算", len(limits) == 1 and isinstance(limits[0], float) and 0 < limits[0] <= m._LENS_SPEC_BUDGET, limits)」
file: `scripts/lumos_tests/test_impact_batch.py:557`
依據: repro: 在 cdc45c329 的複本把 `scripts/lumos` 的 `timeout=max(1.0, deadline - _time.monotonic())` 改成 `timeout=_LENS_SPEC_BUDGET`,並把 `impact-hook.py` 的 `min(cap, max(3.0, left()))` 改成 `min(cap, APPLY_PATCH_BUDGET_SEC)`,再跑 `python3.14 scripts/test_lumos.py -k t_dispatch_lens_spec_one_process` 與 `-k t_impact_hook_multi_one_process`
```
修後 cdc45c329(兩處都改壞):
  t_dispatch_lens_spec_one_process    8 passed, 0 failed
  t_impact_hook_multi_one_process    58 passed, 0 failed
修前 072d95c38(同樣兩處改壞):
  t_dispatch_lens_spec_one_process    7 passed, 0 failed
  t_impact_hook_multi_one_process    55 passed, 0 failed
另在修後改壞狀態跑 t_dispatch_lens_spec_scan_budget_truncates:1 passed
```
歸因:有證據的原有漏查。修前修後同一改壞都照綠,這次修補只堵住「完全沒給上限」那一半。

- **要守的行為**:計劃寫明派工附筆記的時間上限「是剩下的預算」,掛鉤各工作區「全部組共用現有的 20 秒」。
- **失敗場景**:有人重構時改成傳整份預算。
  - 鏡頭:前面抽候選、算落點已用掉十幾秒,查詢還能再拿 30 秒,超過掛鉤內層的總帳。
  - 掛鉤:兩個工作區各拿 20 秒。
  - 外層一砍,算好的結果全丟。
- **為什麼守不到**:三個斷言比的都是總額(30、10.0、120.0)。第 471 行題名寫「不超過掛鉤自己剩的時間」,實際比的是被替身固定成 120 的內層預算,沒有量「剩下多少」。
- **目前的程式是對的**,缺的是測試。
- **建議**:讓替身或前一步先耗掉一段已知時間(可換掉時鐘),斷言上限不超過「預算減已耗」。掛鉤那邊斷言第二組拿到的上限小於第一組,差值至少是第一組耗掉的時間。

### F2 改用既有逐行讀法後,`result` 不是物件時整支鏡頭丟例外(修前只略過那一支)
severity: minor
blocking: 否
引句:「impacts = {str(r.get("file")): r.get("result") for r in _drift_jsonl_parse(raw) if r.get("rc") == 0}」
file: `scripts/lumos:102699`
依據: repro: 暫存複本裡寫一支殼,載入 lumos、把查詢子程序的第二行換成 `result` 為清單或字串,呼叫 `cmd_dispatch_lens_spec`;修後與修前各跑一次
```
修後 cdc45c329:
  result是清單 | 例外 AttributeError 'list' object has no attribute 'get'
  result是字串 | 例外 AttributeError 'str' object has no attribute 'get'
修前 072d95c38:
  result是清單 | 略過 ['src/app.py'] | 節點 ['甲', '丙']
  result是字串 | 略過 ['src/app.py'] | 節點 ['甲', '丙']
```
歸因:有證據的修復回歸。

- **目前到不了**:子程序就是同一支 `lumos`,`result` 只會是物件或 null,所以列 minor。
- **順帶更正一個判斷**:`r1-repro.txt` 說拿掉的型別判斷是多餘的。它對 null 是多餘的,對其他非物件值不是。
- **建議**:`if data is None` 改成 `if not isinstance(data, dict)`。

### F3 比對與量測腳本仍有「兩邊都沒查到東西卻判有效」的路
severity: minor
blocking: 否
引句:「def report(name, old, new, extra="", ok=lambda v: v[0] == 0 and v[1]):」
file: `governance/review-reports/查一支檔的筆記加速/compare-old-new.py.txt:58`
依據: repro: 把預設的 `ok` 套在「查到零筆」的回傳形狀上
```
D 兩邊都空: True      # [0, {"file":"a.py","results":[],"meta":{}}]
C 兩邊都空: True      # [0, '{"files": ["a.py"], "results": []}\n']
另跑 lumos search "zzqq不存在詞":rc=0,輸出 33 字(E 段同樣算「有內容」)
```
歸因:有證據的原有漏查。修前完全沒有這項檢查,同一輸入兩版都放行。此條在 `r2-repair-腳本.patch`。

- **C、D、E 段**:「真的有內容」只看字串或字典非空,實際上只擋得住離開碼非 0 或完全沒輸出。
- **量測腳本的 `single` 模式**:沒有任何內容檢查(結尾 `what != "single"`)。多支那一路即使每一行 `rc` 都非 0、整批離開碼 0,也會量成變快。
- **建議**:改看解析後的 `results`、`homes` 或命中筆數。`single` 模式也檢查每一行的 `rc` 與結果筆數。
- **沒發現會誤判無效**:10 個搜尋詞實跑都是 rc=0 且有輸出。B、D 整段要跑很久,沒有實跑。

### F4 略過標籤改了字,另一份計劃的驗收條款還寫舊字
severity: minor
blocking: 否
引句:「+ (f";沒查成(時間不夠或查詢失敗):{_lens_spec_names_line(skipped_files)}" if skipped_files else ""))」
file: `docs/lumos-toolchain-knowledge/Projects/派工鏡頭可指定目標repo_計劃.md:181`
依據: file: `docs/lumos-toolchain-knowledge/Projects/派工鏡頭可指定目標repo_計劃.md:181`
歸因:有證據的修復回歸(文件)。修前程式與 [S39] 都寫「超預算沒算」,修後只改了程式、測試和 `Systems/派工鏡頭`。

照 [S39] 去對輸出會找不到那行字。把條款裡的「超預算沒算」改成「沒查成」即可。

## 三問

**① 上一輪的重大問題**

| 問題 | 判定 | 依據 |
|---|---|---|
| (a) 沒帶時間上限 | 部分修好 | 新斷言要求 `isinstance(float)`,傳 None 會紅。這一點是讀斷言加 `r1-repro.txt` 的紀錄,我沒重跑那幾種改壞。「上限應是剩下的時間」仍沒守,見 F1。 |
| (b) 改動文字沒送 | 修好 | 斷言比對每一項的 `payload.query`,該題 58 綠。改壞我沒重跑。 |
| (c) `--diff` 吞例外 | 修好 | 斷言要求原例外拋出,`t_impact_files_stdin` 28 綠。改壞我沒重跑。 |
| (d) 三個旗標漏傳 | 修好 | 斷言同時要求旗標有作用、且等於 `--file` 的結果,同題 28 綠。改壞我沒重跑。 |
| (e) 第二套逐行讀法 | 修好 | `_impact_files_rows` 已移除,改用 `_drift_jsonl_parse`。副作用見 F2。 |

**② 修補有沒有弄壞別的行為**

`cmd_dispatch_lens_spec` 用同一支殼在兩版各跑一次,每例記「略過哪些檔」和「附哪些節點」。載入的版本由複本 `git checkout` 指定,並用 `rev-parse` 確認;修前的行為差異也印證載到的是舊版。

| 輸入 | 修後 | 修前 |
|---|---|---|
| 原樣;停在第二行一半;停在多位元組中間 | 正確,斷掉之後的列為略過 | 相同 |
| 中間壞行;缺 `rc`、`result` 或 `file` | 只略過那一支 | 相同 |
| 子程序輸出為 None | 三支全略過 | 相同 |
| 多一個沒問的檔名;同名第二筆 `rc` 非 0 | 不受影響 | 相同 |
| 同名第二筆 `rc` 0 但 null | 該支略過 | 照附 |
| 順序顛倒 | 三支都對到自己的筆記 | 只剩一支 |
| `result` 是清單或字串 | 丟例外(F2) | 略過該支 |

- 沒有找到「附錯檔的筆記」或「把沒查成的檔默默當成沒有筆記」的情況。
- `errors="replace"` 不會把半行變成有效結果:子程序用 `ensure_ascii` 輸出,全是 ASCII,而物件的任何前段都不是合法 JSON。這一點是讀程式推得。
- 檔名含換行、U+2028、NFD:子程序原樣回傳檔名,經 JSON 跳脫來回不變。這也是讀程式推得,沒實跑。
- 修後的 `t_dispatch_lens_spec_one_process`(8)、`t_impact_hook_multi_one_process`(58)、`t_impact_files_stdin`(28)、`t_dispatch_lens_spec_sentinels_every_output_point`(4)都綠。
- 新斷言沒看到恆綠或恆紅。掛鉤的 `limits(10.0)` 一組,理論上在第一組開程序後又耗掉超過 7 秒時不會開第二組,`len(got) == 2` 會紅。那兩次查詢是立即回傳的替身,我判斷很難碰到,沒實測,不列發現。

**③ 新發現在兩版的結果**:F1 兩版都照綠;F2 只有修後丟例外;F3 兩版都放行;F4 只有修後不一致。

**固定席筆記**:這次修補改到的程式行為只有派工附筆記的讀法和略過標籤。
- `design-loop`、`lumos-cli-read`、`bound-tests-gate`、`guard-kill`、`lumos-cli-lifecycle` 的合約各管處置閘、search、合約測試閘、guard kill、re-inject,這次沒碰到。
- `測試假綠形態` 要求還原翻紅的測試有前置斷言。(c)、(d) 的新斷言有配「平常查得到」與 `want != plain`。
- `派工鏡頭` 的哨兵合約該題 4 綠。
- 只列名的節點沒有逐篇讀。

**未驗範圍**:沒跑全套;沒重跑 `r1-repro.txt` 的 0 到 12 號改壞;比對與量測腳本沒整份跑。角色鏡頭 `be-api-compat`:只有略過行的文字變了,JSON 欄位名沒變。`be-authz`:本次沒有端點,不適用。

臨時目錄只刪了我自己那一層,repo 根沒有改動。
