severity: minor

第二輪的四個問題,程式、測試與兩支腳本的部分都有修到。只找到一處很小的殘留:派工鏡頭計劃裡有一條條款還用舊說法。

### F1 [be-api-compat] 同一份計劃的 S31 仍用舊說法「超預算」

severity: minor
blocking: 否
引句:「找得到那行、太泛與超預算、固定席的牽連檔」
file: `docs/lumos-toolchain-knowledge/Projects/派工鏡頭可指定目標repo_計劃.md:173`
依據: file: `docs/lumos-toolchain-knowledge/Projects/派工鏡頭可指定目標repo_計劃.md:173`
歸因: 有證據的原有漏查。

- **兩版查證**:
  - 命令是 `git show <版>:docs/lumos-toolchain-knowledge/Projects/派工鏡頭可指定目標repo_計劃.md | grep -n "太泛與超預算"`,`cdc45c329fa` 與 `59060d5713` 都在第 173 行命中。
  - `git show <版>:scripts/lumos | grep -c "沒查成(時間不夠或查詢失敗)"` 在兩版都是 2,代表標籤在修前就改了。
  - `git diff cdc45c329fa 59060d5713` 對這份計劃只改到 S39,沒改 S31。
- **失敗場景**:讀 S31 列舉輸出點的人,會去找一行叫「超預算」的輸出,但現在那一段叫「沒查成(時間不夠或查詢失敗)」。這只是措辭,照做不會出錯。
- **建議**:把「超預算」改成「沒查成」。

## 三問

### ① 原問題的修復有什麼行為證據

在暫存複本切版本,每次改壞都確認只替換到一處,跑完 `git checkout -q scripts` 還原。命令都是 `python3.14 scripts/test_lumos.py -k <函式名>`。

| 問題 | 改壞方式 | 修前 `cdc45c329` | 修後 `9abf2dc3a` |
|---|---|---|---|
| (a) 鏡頭 | 時間上限改成 `_LENS_SPEC_BUDGET`,不扣已用時間 | 8 過 0 敗(照綠) | 9 過 1 敗,實測上限 `[30.0]` |
| (a) 掛鉤 | 時間上限只在迴圈前算一次 | 58 過 0 敗(照綠) | 56 過 2 敗,兩組上限相同 |
| (b) 結果不是物件 | 把判斷改回 `if data is None`(即修前寫法) | 修前程式就是這個寫法 | 測試丟 `'list' object has no attribute 'get'`;還原後 10 過 0 敗 |

- **(c) 比對腳本**:我把兩版的 `report()` 抽出來,餵「兩邊結果都是空清單」。
  - 修前版回 `bad_total 0`,判有效。
  - 修後版印「★比對無效★」,`bad_total 1`。
- **(c) 量測腳本**:離開碼從 `what != "single" and bad` 改成 `bad`,單支模式的無效判斷這部分是讀程式確認的,沒整份跑。
- **(d) 舊標籤**:`grep -rn "超預算沒算" docs scripts skills` 沒有命中,只剩 F1 的措辭。

### ② 修補處的正常、錯誤與相鄰路徑是否仍成立

在 `9abf2dc3a` 上這三支都全綠:

| 測試 | 結果 |
|---|---|
| `t_impact_hook_multi_one_process` | 58 過 |
| `t_dispatch_lens_spec_one_process` | 10 過 |
| `t_impact_hook_old_lumos_fallback` | 8 過 |

- **preserve 案例**:
  - 鏡頭這邊,卡住(只收到第一支)、null、清單、字串、離開碼非 0、檔名對不上、程序開不起來,測試輸出都逐項通過。
  - 半行與壞行我是讀程式確認:鏡頭用 `_drift_jsonl_parse` 跳過解不開的行;掛鉤用 `split(b"\n")[:-1]` 丟掉最後的半行。
- **假時鐘**:
  - `_ib_clock` 只換 `time.monotonic`。`subprocess` 用的是 `from time import monotonic as _time`,不受影響。
  - `patch.object` 離開時會還原。
  - 鏡頭那題撥快 7 秒後,第一次呼叫只剩約 23 秒預算。本次負載約 27,整支測試 14 秒,照樣通過。
- **`_inner_budget` 替身**:改成扣 `elapsed` 後,原有題目沒有變弱,掛鉤的時間上限反而能被抓到(見上表)。
- **兩支腳本**:
  - 五支量測目標用目前的 lumos 查,輸出都是單行 JSON,篇數是 44、10、3、16、10,不會因「查到 0 篇」被誤判無效。
  - 搜尋查不到時的輸出不含 `Systems/`,E 段不會把空結果算成有查到。

### ③ 新發現的案例在修前、修後各是什麼結果

只有 F1,修前、修後都存在。修補引入的新回歸我沒有找到。

## 圖譜鏡頭與角色卡

**固定席節點**(只判這份 diff 會不會破壞它們宣稱的行為):

- `lumos-cli-read`:搜尋排除作廢節點的濾網沒有被改到。
- `bound-tests-gate`、`guard-kill`:合約測試閘與變異驗證的離開碼、輸出路徑都沒有改到。
- `design-loop`、`lumos-cli-lifecycle`、`pitfalls-code-loop`:處置閘、重新注入與分級邏輯不在改動範圍。
- `測試假綠形態`:新增的時間上限斷言,改壞後確實翻紅。
- `測試執行器`:只改了測試內容,執行器沒動。
- 只列名的其他節點沒有逐篇讀。

**證據包**:派工詞說沒附上,我自己讀了 `r3-evidence.json`。裡面只有兩題棧別題:

- `py-external`:鏡頭與掛鉤的子程序呼叫都帶時間上限。
- `py-eventloop`:改動沒有非同步程式。

**角色卡**:

- `be-api-compat`:`skipped_files` 等 JSON 欄位名沒變,只改了人讀標籤。
- `be-authz`:沒有新增或改動端點。

## 讀過的材料

- `r3-repair.patch`
- `r3-pack-程式.patch`
- `r3-repair-binding.json`
- `r3-evidence.json`
- `compare-old-new.py.txt`、`measure-time.py.txt`
- `scripts/lumos` 與 `impact-hook.py` 的相關函式

`r1`、`r2` 的席報告與收貨紀錄沒有讀。我自己的暫存資料夾已刪除。
