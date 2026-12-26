severity: minor

第 2 輪資安複看的結果：上一輪跟資安有關的幾項大多修住了，沒找到 blocker 或 major。有兩個 minor：一個是這次修補帶來的回歸，一個是「保留題外流」沒補完。

### F1 關終端或送 SIGTERM 時，開出去的程序不再跟著死

severity: minor
blocking: 否

引句:「p = subprocess.Popen(cmd, text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True, **kw)」

**位置**：`governance/eval/route-benchmark/stacks.py:32`，清理邏輯在同檔 `:38`。

**攻擊路徑（③非刻意繞過）**
- **誰**：使用者本人，或照常操作的 AI。
- **從哪**：`run.py` 跑到一半時關掉終端，或對它（整個程序群組）下 `kill`。
- **送什麼**：SIGHUP 或 SIGTERM。
- **拿到什麼**：「中途停就連同子程序收掉」這道守衛被走過。

**失敗場景**
- `start_new_session=True` 讓子程序離開了原本的程序群組，訊號到不了它們。
- Python 收到這兩個訊號預設直接結束，`except BaseException` 不會執行。
- 正在跑的付費審查（最多 6 個）和建置會留下來繼續跑。900 秒與 1800 秒的時限原本靠父程序執行，父程序死了就沒人管。
- 還沒發出的審查不會再發。
- 暫存工作目錄（跑保留題時裡面是埋錯版專案）不會刪。這點修前就如此。

`README.md:20` 寫的「中途按停」，用 Ctrl-C 成立。

**歸因：有證據的修復回歸。**
- 做法：把 `011ec2af7` 的 `stacks.py`、`casefile.py` 用 `git show` 取到臨時目錄。用同一支驅動程式呼叫 `stacks.finish(["sh","-c",…sleep 40])`，再對驅動程式的程序群組送訊號。

| 訊號 | 修前子程序 | 修後子程序 |
|---|---|---|
| SIGHUP | 死 | **活著** |
| SIGTERM | 死 | **活著** |
| SIGINT | 死 | 死 |

- 沒驗：沒有用真的模型程序或建置工具重現，用的是 `sleep`。

**建議**：在 `run.py` 把 SIGTERM、SIGHUP 轉成例外，讓現有清理走得到。審查席那一段的主執行緒收到後，本來就會呼叫 `stop_live()`。

依據: 修前／修後訊號實驗；README.md:20

### F2 保留題讀題失敗時仍會印出題號與分類

severity: minor
blocking: 否

引句:「cases, sha = casefile.load(a.seal or (sealed_file(a.holdout, a.lang) if a.holdout else casefile.HERE / "cases" / f"{a.lang}.toml"))」

**位置**：`governance/eval/route-benchmark/run.py:258`。固定訊息的包裝從 `:265` 的 `score_holdout` 才開始。錯誤訊息出自 `casefile.py:47`、`:49`、`:51`，由 `run.py:299` 印出。

**攻擊路徑（③一次正常編輯就走過去）**
- **誰**：改工具的人或 AI。
- **從哪**：改了 `casefile.py` 的 `_KEYS`、`HARMS` 或 `OWNERS`（例如題目多加一個欄位），之後照 README 跑保留題。
- **送什麼**：舊的封存檔。
- **拿到什麼**：畫面印出一個保留題的題號，以及分類或欄位差異。使用紀錄也不會留任何一筆。

**失敗場景**：我用自己編的假封存檔（題號 `FAKE-SECRET-ID`、後果 `FAKE-SECRET-HARM`）跑 `run.py --lang csharp --holdout <臨時目錄> --who x --why y`，印出 `量不出來:FAKE-SECRET-ID:分類不在清單裡 FAKE-SECRET-HARM/測試`。README 寫的是「出錯也只講一句固定的話」。

**歸因：有證據的原有漏查（這次修補沒補完）。** 同一指令、同一假檔，修前 `011ec2af7` 與修後輸出完全相同，都是 rc=2。

**建議**：`a.holdout` 且不是 `--seal` 時，讀題與算指紋也放進固定訊息的包裝。

依據: 修前／修後同一案例實跑

### 三問

**① 上一輪的資安相關重大問題修好了嗎**

| 項目 | 判定 | 修後證據 | 修前 |
|---|---|---|---|
| 保留題加 `--prove` 外流題號 | 已擋下 | 自測「不准逐題證明」通過 | 只讀差異：參數檢查沒有 `a.prove`，沒實跑 |
| 量分數途中出錯帶出題號 | 這條路已修，讀題階段沒有（F2） | 自測「出錯不講是哪一題」「程式自己壞掉也不講」通過 | 只讀差異，沒實跑 |
| 會談紀錄留下保留題 | 旗標確實帶出去了，實際效果**未判定** | 自測用假指令確認有 `--no-session-persistence` | 只讀差異：沒有這個旗標 |
| 逾時只殺外層程序 | 已修 | 自測「裡層照樣收掉」兩例通過 | 沒實跑 |
| 按停後付費審查繼續發 | Ctrl-C 這條已修，其他訊號見 F1 | 自測「沒發完的不發」通過 | 沒實跑 |

- 會談紀錄那項的實際效果沒驗：我想查 CLI 的說明，被審查席守衛擋下，沒有繞過。
- 推送比較範圍、少抓幾十題、lumos 材料、判分字句、假題等項不是資安面，我沒有判定。

**② 修補有沒有弄壞別的**
- 資安面只發現 F1。
- `python3.14 -B selftest.py` 全部通過。
- 這只證明自測涵蓋到的正常與錯誤路徑。沒跑 `run.py` 完整流程、建置和真模型，整體無回歸**證據不足，未判定**。

**③ 新發現在修前、修後的結果**：F1 修前會收掉、修後不會；F2 修前修後相同。

### 逐類檢查
- **①提示注入**：已看，無。進審查席提示的是 repo 自己的考題檔、暫存專案產生的 lumos 材料和慣例手冊。
- **②讀寫與執行越界**：已看，沒有新的洞。
  - 走路線與建置用白名單環境，殘留的 `LUMOS_SKIP_*` 帶不進去。
  - 新的 `sys.path.append` 只指向本 repo 的 `scripts`。
  - 審查席用真的家目錄、NuGet 寫真的快取，兩者 README 都有寫明。
  - 快照裡沒找到真的密鑰、個人信箱或本機路徑。`ShopPay-Prod-Key-2026` 是考題的假資料。
- **③非刻意繞過**：F1、F2。

### 證據包判讀
- `Ef72568f4de29`（資安，`kotlin.toml:301`）是考題故意埋的 SQL 注入字串，誤報。
- 其餘 E 項是效能、併發、資源類，不屬本席。

### 其他
- **與這次修補無關，只讀碼沒實跑，不是資安問題**：`--seal` 如果拿到的是 `.sealed` 檔本身，`seal_holdout` 會把它再封一層，之後讀不回來，可能毀掉唯一一份保留題。
- **未讀範圍**：`judged.toml` 只看開頭並全檔掃過密鑰與路徑樣式；兩份 baseline JSON 只掃樣式與抽看欄位；帳本列只抽看。保留題目錄與上一輪各席報告沒有讀。
- **清理**：沒改 repo 任何檔。實驗程序都已收掉，`/tmp/lumos-seat-work/code-從零專案考題/資安-sonnet` 已刪除。
