severity: minor
審的材料是 r2-snapshot.patch

沒有 blocker 或 major。現有的讀舊版處沒有變鬆，問題在新守衛擋得不夠寬。

**逐問結果**

**1. 守衛的繞過寫法**：我從 `94e421762` 抽出 `_real_root_git_shows`，餵各種樣本。

| 寫法 | 結果 | 這個專案的測試會不會寫 |
|---|---|---|
| 單行 `["git","-C",str(r),"show",…]`、`_nh_git(r,"show",…)`、`cwd=r`、`parents[1]` | 抓到 | 會 |
| `Path(__file__).resolve().parent.parent` 當根 | **漏** | 很常見，測試分檔裡有 55 處這樣取根 |
| argv 換行，`"show"` 和根變數不在同一行 | **漏** | 長行時會 |
| 先包區域函式 `def git(*a)` 再 `git("show",…)` | **漏** | 暫存 repo 的測試常這樣寫；讀真專案的目前沒看到 |
| 先組 `git = ["git","-C",str(r)]` 再 `[*git,"show",…]` | **漏** | 會，共用函式本身就是這個寫法 |
| 模組常數（`_REPO_ROOT_FOR_CS` 之類） | **漏** | 有先例 |
| `cat-file blob` | **漏** | `test_038` 有這種寫法，用在暫存工作樹 |
| 不帶 `-C` 或 `cwd`（吃目前目錄）、單引號、shell 字串、類別方法、`r: Path = …`、`root, x = …` | **漏** | 少見 |

另外，`run(v, "show", node, cwd=r)` 這種跟 git 無關的呼叫會被誤抓。這是往嚴的方向，不算洞。

原本那三處（掛鉤、舊版 lumos、golden）若改回單行直接 `git show`，依比對式抓得到。

**2. `test_064` 刪掉的路**：沒有少守。
- `git cat-file -t e6213559` 回 `Not a valid object name`。
- `git rev-list --all` 裡沒有這個前綴。
- `gh api …/commits/e6213559` 回 422 `No commit found`。
- 這個編號只出現在 9-30 的治理帳裡。
- 所以舊碼一直走替代分支，判斷式跟現在這行相同。9 月下旬的主線版本確實是 `v1.0`。

**3. `test_081` 改用共用函式**：沒有比原本鬆，反而更嚴。

| 情況 | 結果 |
|---|---|
| 淺層複本（沒有那個提交） | 前面的 `cat-file` 檢查先處理：CI 判紅，本機略過。跟原本一樣 |
| 提交在、內容缺 | 記紅後 return。原本是安靜不寫那支檔、繼續跑 |
| 那一版沒有某支檔 | 同樣記紅後 return，原本是安靜略過。紅字寫「提交在，就拿得到」，原因要看附上的 stderr |

四支檔在 `d42840cf` 都在。`-k t_secev_r2_golden_capture_reproduces` 結果是 6 passed。另外兩支新測試也全綠。

**4. 說明文字**：`test_064` 的新說明屬實。其餘見 F1 到 F3。

## F1 守衛漏掉常見的取根與呼叫寫法
severity: minor
blocking: 否
引句:「root = r"(?:GRAPHCTL\)?(?:\.resolve\(\))?(?:\.parent\.parent|\.parents\[1\])|_repo_root_for_discipline\(\))"」
依據: file: `scripts/lumos_tests/test_038_dispatch_lens.py:1718`

新測試用 `Path(__file__).resolve().parent.parent` 取根再 `git show`，或把 argv 拆成兩行，守衛都照綠。淺層或缺內容時，它就可能又安靜走別的路。docstring 寫的「讀真專案舊版本的測試都走」比實際守到的寬。目前我沒找到任何現有的繞過者。

建議：
- 根的樣式加上 `__file__`。
- 改用 AST，對整個呼叫節點（含多行）判斷，不要逐行比。
- `"blob"` 跟 `"show"` 一起看。
- 自檢樣本加上這幾種寫法。

## F2 掃描守衛的第二半只做子字串比對
severity: minor
blocking: 否
引句:「check("掃證據腳本的檢查用的是連版控一起看的那支", "bad = _review_report_scripts(root)" in body, "")」
依據: file: `scripts/lumos_tests/test_038_dispatch_lens.py:1740`

`getsource` 會連註解一起拿。把那行改成只掃磁碟、原句留在註解裡，或在下一行覆寫 `bad`，這條仍是綠的。直接整行換掉則抓得到。

建議：用 AST 確認函式裡 `bad` 只被指派一次，且右邊是呼叫 `_review_report_scripts`。

## F3 兩處說明仍寫「檔案內容用到才抓」
severity: minor
blocking: 否
引句:「工作之間不共用機器:每個工作各自 checkout(全部提交;shards 的檔案內容用到才抓)」
依據: file: `.github/workflows/ci.yml:13`

同一份修補在第 146 行附近已改成「舊版本的檔案內容用到才連網抓」。清單內的現行檔案在取檔時就抓好了，晚抓的是舊版本和沒取出的證據。這是依取檔工具稀疏取出的一般行為判斷，我沒有在雲端實跑驗。`test_081` 的 docstring（`:2221`）「跑全套的機器檔案內容用到才抓」也是同一個問題。

建議：兩處改成跟第 146 行同樣的說法。

我沒有改 repo 任何檔，`git status` 乾淨。自己建的兩支暫存探針已刪。

總結：最高等級 minor，blocking 0 條。
