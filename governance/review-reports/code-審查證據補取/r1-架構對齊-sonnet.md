severity: major

## F1 自己解析 `.git` 檔找 git 目錄,沒有照專案「問 git、只去一個換行」的做法

severity: major
blocking: 是
引句:「return Path(root) / line[len("gitdir:"):].strip() if line.startswith("gitdir:") else None」
file: `scripts/evidence_sparse.py:45`
依據: 專案取 git 路徑的做法見 `scripts/lumos:44496-44506`(`_git_line`,明寫「不用 strip()/rstrip」)和 `scripts/lumos:71564-71579`(用 `rev-parse --git-path` 問,不自己拼路徑);另有 `scripts/lumos:2131` 的 `--git-path` 取用。

1. 鄰居要找 git 目錄底下的檔(`shallow`、`index`、`logs/HEAD`),一律用 `rev-parse --git-path` 或 `--absolute-git-dir` 問 git,再用 `_git_line` 只去一個結尾換行。這份差異的 `_git_dir` 改成自己讀 `.git` 檔、切 `gitdir:`、再做 `.strip()`。這是同一件事的第二套做法,而且用的正是專案明文禁止的去尾寫法。
2. 守衛抓不到它。`_git_path_guard_files()`(`scripts/lumos_tests/test_032_enforcement_vendored.py:836-839`)只掃 `scripts/lumos` 與 `scripts/hooks/claude/*.py`,新模組不在清單裡。
3. 後果可重現。git 目錄名結尾帶空白時(`--separate-git-dir`),`strip()` 吃掉空白,規則檔找不到,`sparse` 回 False。結果是有證據沒取出卻不補,也不擋。這是邊界情形,列在這裡是說明兩套做法的行為確實不同。

我在自己的暫存目錄建了一個小 repo,並複製被審的 `evidence_sparse.py` 去跑:

```
git init -q "--separate-git-dir=$D/gd " $D/src/w
# 提交一份 governance/review-reports/x/r.md,再 sparse-checkout set --no-cone '/*' '!/governance/review-reports/'

git ls-files -t:
H a/f
S governance/review-reports/x/r.md

Tree(...):
git_dir='…/架構對齊-sonnet/gd' sparse=False hidden=frozenset()
```

修法方向:由主程式用既有 git 包裝問 `rev-parse --git-path info/sparse-checkout`,經 `_git_line` 傳進 `Tree`。若為了「完整工作樹不多開 git」而保留手寫解析,至少改成只去一個換行、註明對照 `_git_line`,並把這支檔加進守衛清單。

## F2 載入配套模組又寫了一種建模組的方式

severity: minor
blocking: 否
引句:「mod = types.ModuleType("evidence_sparse")」
file: `scripts/lumos:117031`
依據: 既有配套載入在 `scripts/lumos:117246-117251`(`_test_quality_load_bundle`),用 `importlib.util.spec_from_file_location` 加 `module_from_spec`,登記進 `sys.modules` 後 `exec(compile(raw, …))`。

1. 兩處做的是同一件事:用驗過指紋的位元組建一個模組。讀檔與驗指紋已共用 `_bundle_read`,只有建模組物件這一步分成兩套。
2. 新寫法建出的模組沒有 `__file__` 和 `__spec__`,跟既有配套模組的樣子不同。接手的人要分辨哪一套才是配套檔的標準載入法。
3. 這只差在幾行、沒有觀察到行為問題,所以列 minor。

## 三問

### 1. 分層與依賴方向:對齊

- 新模組放在主程式旁、不匯入主程式,git 與開鎖檔由主程式注入(`_evidence_tree`,`scripts/lumos:117037-117045`)。主程式單向依賴它。
- git 走既有的 `_lens_git`,帶 `binary`、`data`、`unset`(`scripts/lumos:95158`),沒有另寫包裝。鎖檔走 `_regular_own_fd`(`scripts/lumos:2882`)。帳走 `_ledger` 與 `_canary_ledger_rows`。
- 安裝清單、錨點清單、兩支掛鉤的豁免清單都照 `scripts/push_queue.py`、`test_quality*.py` 的登記方式補了。
- 例外是 F1:找 git 目錄這一步繞過了 git。

### 2. 命名與錯誤處理:大致對齊,兩處 ⚠ 交編排者

- 對齊:內部例外往上丟、在 `_cli` 統一接住印「擋下:」(`scripts/lumos:119641-119651`),跟 `WriteBlocked`、`_LedgerDamaged` 同一種接法。`EVIDENCE_NEEDS`、`EVIDENCE_FREE` 跟 `HELP_WHEN` 一樣是主程式裡的登記表。私有名稱的前綴寫法一致。
- ⚠ 擋下訊息直接 `print`,沒走 `_say_block`(`scripts/lumos:28667`,註明外來文字的單一出口)。這裡的訊息帶 git 的 stderr 和索引裡的資料夾名。但鄰居本身不一致,`_cli` 既有那段也是直接 `print`,所以不硬判。
- ⚠ 比對鍵 `_key` 用「NFC 再 casefold」(`scripts/evidence_sparse.py:25-26`)。主程式的 `_canon_caseless`(`scripts/lumos:459-467`)明說這種寫法會把官方算同名的判成不同名。但檔內仍有幾處用舊寫法(例如 `_drift_c4_dir_key`),新模組又不匯入主程式,所以不硬判。

### 3. 第二種做法:不對齊

- F1(git 目錄解析)和 F2(模組載入)。
- 檔案鎖的非阻塞輪詢跟 `scripts/push_queue.py:121-134` 寫法相似。那支不裝進消費專案,新模組無法沿用它,而且兩者逾時後的處理本來就相反(排隊放行、補取擋下),不算第二種做法。
- 稀疏取出的判斷和 `ls-files -t` 沒找到可沿用的既有函式。`_wt_changed_nofilter` 用的 `-v` 是另一個用途。

不對齊共 2 條,其中 major 1 條。

實驗用的暫存目錄 `/tmp/lumos-seat-work/code-審查證據補取/架構對齊-sonnet` 已刪。repo 內沒有改動任何檔。沒有跑測試。

結束
