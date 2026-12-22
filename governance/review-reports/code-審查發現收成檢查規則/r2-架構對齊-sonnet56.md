severity: major

## F1 範圍模式讀提交內容另寫一套「先問大小再讀」,沒走共用的有界批次讀取
severity: major
blocking: 是
引句:「sz = _lens_git(repo_root, "cat-file", "-s", spec, timeout=120)」
file:line:`scripts/lumos:55657`(`_fr_check_diff_file`);既有讀法在 `scripts/lumos:63340`(`_nodehome_cat_blobs_capped`)
- 專案讀「版本:路徑」並限制大小,共用的是 `_nodehome_cat_blobs_capped`。它的說明寫明「上限放在批次讀取這一層,不另起查法」,底下的 `_nodehome_cat_blobs` 也寫明為什麼不逐支 `git show`。
- 新碼對每支改到的檔各開一次 `cat-file -s` 和一次 `show`。每次逾時各 120 秒,沒有整批的截止時間。
- 失敗場景:400 支 `.py` 都改一行,跑 `check --diff HEAD~1..HEAD`。修後開了 803 個 git 行程、花 27.96 秒。同一批內容用共用函式讀是 2 個行程、0.25 秒。
- 歸因:有證據的修復回歸。同一案例修前(25a9945b,只有逐支 `show`)是 401 個行程、9.83 秒;修後(800b65d5,多了逐支問大小)是 803 個行程、27.96 秒。「沒走批次讀取」這個寫法修前就在,修補加的大小上限又另寫了一套,行程數翻倍。秒數是單次量測。
依據: repro: 臨時 repo 放 400 支 `m<i>.py`,提交兩版;載入兩版 `scripts/lumos`,包住 `subprocess.run` 計次,跑 `cmd_finding_rules_check(diff="HEAD~1..HEAD")`,再對同 400 個 spec 呼叫 `_nodehome_cat_blobs_capped`
```
before
git_calls 401 sec 9.83
batch_calls 2 sec 0.16 400
after
git_calls 803 sec 27.96
batch_calls 2 sec 0.25 400
```

## F2 「這支是不是 Python 檔」又寫了一份
severity: minor
blocking: 否
引句:「"""副檔名 .py,或沒有副檔名而首行是 python 的 #!(首行判法共用 _shebang_line_is_python)。"""」
file:line:`scripts/lumos:55606`(`_fr_is_python`、`_fr_has_other_ext`);既有寫法在 `scripts/lumos:76372`(`_drift_probe_is_py`)與 `_nodehome_code_kind`
- 既有的 `_drift_probe_is_py(p, txt)` 就是「`.py`,或 `_nodehome_code_kind` 判為沒副檔名且首行是 python」。新碼把副檔名那段重寫了一次。
- 失敗場景:之後有人改 `_nodehome_code_kind` 的副檔名規則,`finding-rules check` 不會跟著改,同一支檔兩個指令判得不一樣。
- 現在兩者結果相同:7 個檔名乘 4 種首行共 28 組,差異 0。
- 歸因:有證據的原有漏查。修前(`before/scripts/lumos:55539`)與修後都有同一支 `_fr_is_python`。
依據: file: `scripts/lumos:76372`

## F3 段落標題說只用 ast.walk,實作是自己排佇列走訪
severity: minor
blocking: 否
引句:「# ── 三條 Python 規則(AST 判讀,不跑程式;只用 ast.walk,不寫遞迴走訪)──」
file:line:`scripts/lumos:55244`
- 緊接著的 `_FrScope.__init__` 用 `collections.deque` 加 `ast.iter_child_nodes` 自己走廣度優先,不是 `ast.walk`。
- 失敗場景:讀者照標題以為走訪交給 `ast.walk`,改這段時找錯地方。這是檔內自相矛盾。
- 歸因:有證據的原有漏查。對兩版各跑 `sed -n "/^# ── 三條 Python 規則/,+45p" | grep -n "ast.walk\|deque\|iter_child"`,輸出同樣是第 1 行標題、第 18 行 `deque`、第 29 行 `iter_child_nodes`。
依據: file: `scripts/lumos:55262`

## F4 「擋下:」行把外來路徑原樣印出,沒走單一出口
severity: minor
blocking: 否
引句:「print("擋下:給的路徑一支都讀不到:" + "、".join(str(p) for p in paths), file=sys.stderr)」
file:line:`scripts/lumos:55758`;既有出口在 `scripts/lumos:27486`(`_say_block`)
- `_say_block` 的說明是「訊息常帶外來文字,印之前一律過 `_out_clean`」。本功能的 `_fr_out` 也寫「文字輸出一律在印出那一刻整行消毒」,但 stderr 這幾行沒走任何一支。
- 失敗場景:傳一個含 ESC 序列或換行的不存在路徑,控制碼原樣進終端。
- 歸因:有證據的原有漏查。命令是兩版各跑 `finding-rules check "$(printf 'no\033[31mX')"`,讀回 stderr。兩版都是 rc=2、內容 `'擋下:給的路徑一支都讀不到:no\x1b[31mX\n'`。
依據: file: `scripts/lumos:27486`

## 逐條判定

**證據包**
- `E23e44a927fc6`(資源,正規式層):指到讀卷證的開檔。`_fr_read_head` 用 `with open` 加 `f.read(limit)`,有上限、會關檔,不成立。專案另有 `_read_fd_capped`(說明寫「有界讀的唯一一份」),但鄰居直接 `open` 讀的地方也有,⚠ 交編排者,不列 finding。
- 秘密掃描這次是 `off`,沒檢查。

**圖譜鏡頭的固定席**(依據是 `r2-pack-code.patch` 的改動段落;綁定測試我沒有跑)

| 節點 | 判定 |
|---|---|
| `lumos-cli-read` | search 濾網沒被改到 |
| `guard-kill` | rc 優先序與 `--json` 純度沒被改到 |
| `design-loop` | 處置閘沒被改到 |
| `bound-tests-gate` | `code-loop check` 的跑測試邏輯沒被改到 |
| `lumos-cli-lifecycle` | re-inject 沒被改到 |
| `測試假綠形態` | 是測試寫法合約,不在本席範圍,未判定 |
| `pitfalls-code-loop`、`loop-convergence-recording` | `_BOOKKEEPING_FILES` 多收決策帳,寫法跟鄰近帳本一致 |

**新增殘留**
- `governance/residual-index.json` 在這個範圍沒有改動。
- `docs/.governance-log.jsonl` 新增的列,依 gate 與 verdict/kind 彙總,沒有 `residual-ask` 列,也搜不到「殘留」「判測不到」。
- 所以沒有可逐條答的殘留問答,換號重問與第二代理的問題不適用。

**其他查過、沒列的**
- 讀 `.lumos/config.json` 時不擋捷徑檔:鄰居本身不一致(`_note_lint_config`、`_review_basis_config` 擋,`_fix_check_config`、`_testlayers_load_config` 不擋),⚠ 交編排者。

## 三問

**1. 分層與依賴方向**
- 大致跟鄰居一樣:`main` → `_fr_dispatch` → `cmd_finding_rules_*`,放在 `cmd_rule_gap` 旁邊(`scripts/lumos:54721` 一帶)。
- 共用件多數有重用:`_jsonl_append_verified`、`_canary_ledger_rows`、`_write_bytes_atomic`、`_ns_diff`、`_notelines_parse_hunks`。
- 不一樣的是讀提交內容那一層(F1)。

**2. 命名與錯誤處理**
- `_fr_` 前綴、`cmd_` 入口、rc 0/2、「擋下:」字樣、`HELP_WHEN` 與子指令註冊跟鄰居一樣。
- 不一樣的是 stderr 外來文字沒消毒(F4),鄰居是 `_say_block`(`scripts/lumos:27486`)。

**3. 第二種做法**
- 有兩處:有界讀提交內容(F1,`scripts/lumos:63340`)、判 Python 檔(F2,`scripts/lumos:76372`)。

**修補行為證據**(修前 25a9945b、修後 800b65d5,同一批臨時 repo)

| 案例 | 類型 | 修前 | 修後 | 結論 |
|---|---|---|---|---|
| `diff.noprefix=true` 下 `--diff` 有一處該報 | repair | 「三條規則都沒有命中」 | 報出 `a.py:3` | 已修復 |
| `--diff ""` 加一個路徑 | repair | 忽略空的 `--diff`,照路徑檢查 | 擋下並說明 `--diff` 是空的 | 已修復 |
| 預設 git 設定下同一範圍 | preserve | 報 `a.py:3` | 報 `a.py:3` | 正常路徑仍成立 |
| 設了 `diff.external` | preserve | 報 `a.py:3` | 報 `a.py:3` | 仍成立 |
| 認不得的範圍 `nosuch..HEAD` | 錯誤路徑 | 擋下 | 擋下(訊息改了) | 仍擋下 |
| 400 支檔的 `--diff` | 相鄰呼叫路徑 | 401 個行程、9.83 秒 | 803 個行程、27.96 秒 | 代價變差(F1) |

- ① 原問題的修復效果:上表兩個 repair 案例有兩版證據。修前版本有自己的 git 包裝 `_fr_git`,修後改走 `_lens_git`,這是讀碼所見。
- ② 修補處的正常、錯誤與相鄰路徑:只驗了上表列的案例。SARIF 寫檔、檔名被 git 加引號、`stats` / `candidates` / `decide` 三個動作未判定,本席沒跑。
- ③ 各條新發現的兩版結果寫在各自的歸因行。

最高等級是 major。不對齊共 4 條,其中 major 1 條(F3 是檔內說明自相矛盾,不算在不對齊裡;F1、F2、F4 三條,加上 ⚠ 的設定檔捷徑不計,實際不對齊為 3 條,其中 major 1 條)。

更正上一句的計數:不對齊共 3 條,其中 major M=1 條。
