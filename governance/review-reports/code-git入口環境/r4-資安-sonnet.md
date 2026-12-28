severity: minor

讀程式與考題結果,沒找到「在別人給的資料夾裡仍會執行對方指令」的新路徑,扣掉已知還沒防的過濾器與抓遠端。下面三條都是守衛測試的涵蓋缺口,目前的主程式沒有因此漏接。

### 1. 內容守衛把「參數裡有冒號」的 show 一律當成讀單一檔案,放行了輸出補丁的寫法

severity: minor

blocking: 否

引句:「blob = verb == "show" and any(isinstance(x, ast.JoinedStr) and ":" in ast.unparse(x)」

依據: file: `scripts/lumos_tests/test_git_entry_env.py:652`

`_gee_content_search` 原意是只免掉整個參數是「版:檔」的 show。實際判法是後面任一參數含冒號就免。

- 常見寫法 `--format=format:…`、`--pretty=tformat:…`,或格式字串裡帶冒號(例如「作者: 主旨」),都符合這個條件。
- 這樣的 `show <提交>` 會輸出補丁,預設會做文字轉換。沒帶 `--no-textconv` 時守衛照樣綠。
- 帶格式化規格的 f-string,經 `ast.unparse` 後也會出現冒號。
- 正反樣本清單裡沒有「show 加含冒號的格式參數」這一格。

建議改成:只有非 `-` 開頭的參數本身含冒號,才算「版:檔」,並補一條要紅的樣本。`Systems/hook信任邊界` 寫「log、show、diff-* 會碰到內容的由 t_git_entry_env_source_guard 盯」,在這個缺口補上前講得比實際滿。

歸因:有證據的原有漏查。`git show e90e8d661:scripts/lumos_tests/test_git_entry_env.py | grep -A14 'def _gee_content_search'` 顯示修前只查 `-S`、`-G`、`-L`,這類 show 同樣不紅。修後新增了涵蓋範圍,但留下這個豁免。

### 2. 「還原完又蓋回去」的守衛只看 update 與 |=,逐鍵指定照樣綠

severity: minor

blocking: 否

引句:「if [ast.unparse(a) for a in n.args] not in ([], ["extra_env"]) or not _gee_env_adds(n):」

依據: file: `scripts/lumos_tests/test_git_entry_env.py:562`

`_gee_env_spoiled` 只收 `AugAssign` 和 `.update(...)`。下面幾種平常寫法不在其中,`_gee_assigned` 也只收指定給名字的敘述:

- 先 `e = _git_user_env()`,再 `e["GIT_…"] = os.environ[…]`。
- 用迴圈把 `os.environ` 逐鍵寫回 `e`。
- 用別名 `e2 = e` 之後再對 `e2` 做 `update`。

後果是使用者的指令吃到 Lumos 的 git 設定,違反必守條件①;這不會讓對方的指令被執行。目前主程式裡我抽查到的逐鍵指定(`_LENS_WARM_ENV`、`LUMOS_LENS_*` 等)沒有蓋回 git 變數。

歸因:有證據的原有漏查。`git show e90e8d661:… | grep 'good = lambda x'` 顯示修前只做字面比對 `_git_user_env(`,這些寫法同樣綠。

### 3. 鉤子只要呼叫過共用防護就整支免查,公開守衛不盯鉤子裡的文字轉換旗標

severity: minor

blocking: 否

引句:「if any(isinstance(n, ast.Call) and ast.unparse(n.func).split(".")[-1] == "_harden_git_env" for n in ast.walk(t)):」

依據: file: `scripts/lumos_tests/test_git_entry_env.py:828`

(與這次修補無關,修補沒碰這支函式。)

- `_harden_git_env` 關不掉專案自取名字的文字轉換程式,這類只能靠呼叫點帶旗標。
- `_content_diff_unguarded` 與 `_gee_content_search` 在公開守衛裡都只掃主程式。
- 因此在 `check-graph-sync.py`、`stop-lint-hook.py`、`memory-sweep.py` 照平常寫法新增一個取內容的 diff 或 show 而沒帶旗標,我看到的守衛不會紅。
- 目前鉤子裡取內容的 git 只有 `show "HEAD:" + 路徑`,沒有現行漏接。

建議讓兩支掃描也掃 `scripts/hooks/claude/*.py`。

歸因:有證據的原有漏查(修補差異裡這支函式沒有任何變動)。

---

## 三問

**① A–E 的修復各有什麼行為證據**

| 項 | 判定 | 證據 |
|---|---|---|
| A 取差異少關一項 | 已修 | (公開版:這一格寫到哪類設定配哪個指令,由編排者抽掉、另存,原文 sha256 `2ef1d1859c1e3cce8cefcd8d19072c43a3d9fe720feae5410ad1f40341df675e`;其餘各段逐字未動。) |
| B 守衛看不到漏帶 | 讀程式看已修 | `guarded()` 現在兩組旗標都要求,樣本含「只關一邊」兩種。`log`、`show` 那一半另有上面第 1 條缺口。本席沒跑測試。 |
| C 群組共用留下寫不進的資料夾 | 讀程式看已修,行為未判定 | `_nodehome_index_tree` 把 `core.sharedrepository` 等用 `-c` 帶進空資料夾。帶過去的都是權限、落盤、壓縮值,不是指令。新測試有比群組寫入位,本席沒跑;考題表不量權限。 |
| D 對照清單漏一項 | 清單已對齊,測試紅綠未判定 | `_LUMOS_ENTRY_ENV` 與 `_GIT_ENTRY_ENV` 的鍵加 `GIT_CONFIG_PARAMETERS` 一致。 |
| E 整份蓋回去被放過 | 讀程式看點名的寫法已擋 | `_gee_env_restored` 改看結果的結構,字典展開蓋回、`dict(..., **x)`、`update`、`\|=` 都不放行。殘餘見第 2 條。 |

**② 修補處的相鄰路徑**

- 讀程式沒看到弄壞:`_NS_DIFF_ARGS` 拿掉 `--no-textconv` 之後,`_ns_diff` 與 `_ns_batch_diffs` 兩處呼叫都在呼叫位置補上了。
- `rev-parse` 改成一次問一項,`write-tree` 仍清掉 `GIT_WORK_TREE`、`GIT_COMMON_DIR`、`GIT_PREFIX`。
- 實際執行的正常與錯誤路徑:未判定(本席只讀)。

**③ 新發現在修前、修後的結果**

第 1、2 條修前修後都不紅;第 3 條修補沒碰。

## 固定三類

- **①外部自由文字進派工詞或指令:** 已看,無。修補新增的輸出是固定句子。帶進 `-c` 的專案設定值以清單參數傳遞,鍵名由固定樣式限定。
- **②讀寫跑到專案外、照外來路徑寫檔、寫出金鑰或信箱:** 已看,修補沒有新增。物件庫與索引路徑的取得方式只改成逐項詢問,寫入目標和原本相同。
- **③照平常操作一步就走過的守衛:** 見第 1–3 條。

## 其他核對

- **圖譜固定席:** 這次沒附(鏡頭計算超時),不逐條判。
- **pitfalls 開檔沒確定關那一條:** `_git_diff_env` 一帶的 `index.lock` 用 `with open` 開,會關。
- **考題表例外:** 「驗合約」屬跑專案自己的程式,依據站得住。「拉來源被髒檔擋 × 檔案監看」對應更新時拉 Lumos 自己的來源,也在固定名單內。
- **「本來就不會」的鉤子:** 依據與 `loose()` 的判法一致,這幾支只問路徑、設定、遠端。
- **文件:** `hook信任邊界`、`回合結束寫法檢查` 改成「鉤子只跟入口同一組 git 設定項」,與 `_harden_git_env` 的內容相符。

我跑過的只有唯讀的 `grep`、`sed`、`cat`、`git show`、`git status`,沒跑測試,臨時目錄裡沒建東西。

本席只讀程式與測試結果,沒有自己動手攻擊。
