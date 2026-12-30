severity: minor

### 改名後測試裡還在叫舊名字 `_Runpy`,「擺環境時丟例外」那一格現在是假綠
severity: minor
blocking: 否
引句：「"\n_Runpy._run_module_as_main = lambda *a: 1/0\n")):」
依據: repro: `python3.14 -I -B -c "p='scripts/shared_build.py';exec(compile(open(p,encoding='utf-8').read()+'\n_Runpy._run_module_as_main = lambda *a: 1/0\n',p,'exec'),{'__name__':'shared_build','__file__':p})"`
```
NameError: name '_Runpy' is not defined. Did you mean: 'Runpy'?
```
- **位置**:`scripts/lumos_tests/test_query_launch.py:423`(`t_query_launch_broken_falls_back`)。
- **出什麼錯**:這一格原本要讓 `run()` 在擺環境時丟例外,確認入口會改跑原檔。改名後,附加的那一行在載入 `shared_build.py` 時就丟 `NameError`,這一格等於重複了「共用模組丟例外」,照樣全綠。同一支測試的說明文字已改成 `Runpy`,注入字串沒改。
- **影響**:目前行為沒壞。我在臨時複本改附加 `Runpy._run_module_as_main = lambda *a: 1/0`,經入口跑 `--help` 仍印出 usage,rc=0。壞掉的是守衛:這條退回路徑之後改壞不會有測試紅。這不是可利用的洞。
- **修法**:把注入字串改成 `Runpy.`。
- **歸因**:有證據的修復回歸。修前(`b7f713b00`)`class _Runpy` 有 1 個,同樣的附加行能載入並換掉方法(我的實跑印出 `修前 loaded; method patched: <lambda>`)。修後 `class _Runpy` 有 0 個,丟 `NameError`。

### 資安三類:沒有發現可利用的洞
- **①提示注入**:`install` 沒帶 `--force` 時,現在會把入口檔第三行的字串原樣印出,沒有消毒。要利用得先能改 `~/.local/bin` 的捷徑,屬範圍外,不列發現。
- **②越界讀寫與執行**:
  - 載入編好的程式前,逐層查資料夾、查 `code` 的擁有者、權限、型別與大小,再比指紋。同一帳號刻意偽造或搶跑屬範圍外。
  - 掛鉤改叫第三行的原檔時,只收絕對路徑,原檔與它的資料夾照同一套檢查,只轉一層;六份內容只有兩種雜湊,我沒有逐行比對這兩種的差異(長度差 1 字元)。
  - 解除安裝只刪帶記號的入口檔,以及通過可信檢查的 `~/.cache/lumos/build`,沒看到會跟著捷徑刪到別處。
  - 安裝提早建資料夾時,既有資料夾的權限不會被改。
  - 新寫的程式與文件沒看到密鑰或信箱。
- **③一步繞過守衛**:沒發現新的。家目錄是相對路徑時,快取已不再落進專案。
- **併發類檢核題**:在本 repo 屬範圍外。`pit.txt` 的「檔案 handle」在 `query_launch.py` 的幾處讀檔都有 `with`。

### 三問
**① 原問題的修復有什麼行為證據**(症狀編號照派工)
- **2、3、6 已修復**:我在臨時 HOME 兩版各跑一次。

| 情境 | 修前 `b7f713b00` | 修後 `ef1e09c65` |
|---|---|---|
| umask 002、沒有 `~/.local`,跑 `install` | `.local` 是 `drwxrwxr-x`,印「不把入口檔放那裡」,捷徑指原檔 | `drwx------`,捷徑指 `entry.py` |
| 入口檔第三行是 `MAIN = {[]}`,跑 `uninstall` | `TypeError: cannot use 'list' as a set element` | `✓ 未安裝`,rc=0,檔案保留 |
| `HOME=rel`,跑入口的 `--help` | `w2/rel/.cache/lumos/build/shared-…/code` 長出來 | `w/rel` 底下什麼都沒有 |

- **1、5**:修後跑 `lockf -k … python3.14 scripts/test_lumos.py -k t_query_launch_install_cycle`,結果 `43 passed, 0 failed`。我沒有把守衛拿掉看測試會不會紅,所以「拿掉會紅」未判定。
- **4(遞迴少 4 層)**:我沒跑 `t_query_launch_errors_once`,未判定。
- **7(改名與文件)**:共用模組已改名,但有上面那個殘留;文件是否全部跟程式相符,未判定。

**② 修補處的正常、錯誤與相鄰路徑**
- **安裝提早建資料夾**:既有 `~/.local` 是 0775 時,跑完仍是 `drwxrwxr-x`,照樣裝得起來,停在原檔。
- **全新 HOME**:安裝後跑 `~/.local/bin/lumos --help`,正常印 usage,快取長出 1 份。
- **沒有啟動檔的複本、解除安裝**:上面那支測試裡對應的格子通過。
- **擺環境時出錯退回原檔**:成立,證據見上面發現的實跑。
- **舊名字**:只有上面那一處還在叫。
- **Windows、各種 Python 參數下的遞迴上限**:沒有實跑,未判定。

**③ 新發現在兩版的結果**:修前附加行載入成功、方法被換掉;修後 `NameError`。

### 看過的檔
- **派工與材料**:`brief.md`、`r2extra.md`、`seat-sec.md`、`r2-repair-binding.json`、`pit.txt`(前段)、`r2-repair.patch`、`r2-snapshot.patch`。帳本、簽章、凍結判定這類紀錄檔的長行有截斷,部分段落只看到預覽,沒有逐字讀完;計劃筆記全文也只讀了部分段落與修補差異。
- **現行程式**:
  - `scripts/query_launch.py`、`scripts/shared_build.py`
  - `scripts/lumos` 的安裝、解除安裝、可信檢查、原子寫入段
  - `scripts/lumos_tests/test_query_launch.py`(大部分)
  - `scripts/hooks/claude/` 六支掛鉤的 `_trusted_lumos`
- **量測**:`governance/review-reports/唯讀查詢讀編好的主程式/量測腳本.txt`。它只在臨時家目錄建捷徑,沒看到資安問題。
- **沒做的**:沒讀 python-idioms 技能檔,資安條款照 `seat-sec.md` 列的 R15、R16、R18 對照。上一輪席報告與 `r1-intake.md`、`r1-fix.json` 依要求沒讀。

臨時目錄 `/tmp/lumos-seat-work/code-唯讀查詢讀編好的主程式/r2-資安-sonnet` 已刪;repo 裡追蹤中的檔沒有被改動。
