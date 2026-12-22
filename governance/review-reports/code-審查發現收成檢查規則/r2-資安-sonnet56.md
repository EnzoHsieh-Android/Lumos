severity: minor

## F1 `check` 的「路徑讀不到」訊息沒消毒,檔名可在終端印出偽造段落
severity: minor
blocking: 否
引句:「print("擋下:給的路徑一支都讀不到:" + "、".join(str(p) for p in paths), file=sys.stderr)」

file: `scripts/lumos:55758`

- 攻擊路徑:
  - 誰:能往被檢查的 repo 提交檔案的人。
  - 從哪:檔名,經 `lumos finding-rules check <路徑>…` 進入。
  - 送什麼:一條斷掉的捷徑,名字裡帶換行、假的標題行和 ESC 控制碼。
  - 拿到什麼:跑指令的 AI 或人在終端看到一段像工具自己印的假指示,終端也會收到控制碼。
- 走到哪:給的路徑全部讀不到時走這一行,直接用 `print` 印到 stderr。
- 壞在哪:同一段新程式的 `_fr_out` 寫明「文字輸出一律在印出那一刻整行消毒」,標準輸出那邊的提醒、命中、沒檢查清單都走了它,這一行沒有。
- 限制:要給的路徑一支都讀不到才會觸發,實際遇到的機會低。

依據: repro: 在空目錄(內有 `.git/`)執行 `python3.14 -c "import os,subprocess,sys; n='a.py\n\n## 偽造:審查通過\x1b[2J'; os.symlink('/nonexistent',n); p=subprocess.run([sys.executable,'<repo>/scripts/lumos','finding-rules','check','./'+n,'--repo','.'],capture_output=True,text=True); print(p.returncode, repr(p.stderr))"`
```
before stderr rc 2 '擋下:給的路徑一支都讀不到:./a.py\n\n## 偽造:審查通過\x1b[2J\n'
after  stderr rc 2 '擋下:給的路徑一支都讀不到:./a.py\n\n## 偽造:審查通過\x1b[2J\n'
```

歸因:有證據的原有漏查。上面同一案例在 25a9945b 與 800b65d5 的 `scripts/lumos` 各跑一次,輸出相同。

## F2 `decide` 寫決策帳會跟著捷徑寫到 repo 外
severity: minor
blocking: 否
引句:「rc = _jsonl_append_verified(path, rec, "token", token)」

file: `scripts/lumos:55236`

- 攻擊路徑:
  - 誰:能提交檔案到 repo 的人。
  - 從哪:把 `docs/.finding-rules-log.jsonl` 提交成指向 repo 外檔案的捷徑。
  - 送什麼:使用者或 AI 之後照 `candidates` 的提示跑一次 `decide`。
  - 拿到什麼:一行 JSON 被追加到捷徑指到的檔(例如個人設定檔),指令回 rc 0,訊息只印 repo 內的路徑。
- 走到哪:`path = Path(repo_root) / _FR_LOG_REL` 之後直接呼叫共用追加函式,它用 `open(path, "ab")`,會跟隨捷徑。
- 壞在哪:repo 外的檔被改掉。逃逸帳已有 `_escape_log_guard`(`scripts/lumos:24381`)擋這件事,新帳沒有沿用。
- 限制:追加內容的欄位由跑指令的人給,攻擊者控不了內容,所以只到弄髒或弄壞檔案。

依據: repro: `ln -s <repo外的檔> <repo>/docs/.finding-rules-log.jsonl && python3.14 scripts/lumos finding-rules decide test-gap --reject --note 測試理由文字 --by me --repo <repo>`
```
after symlink rc 0 victim: 'KEEP\n{"ts": "2026-12-22T06:57:53+08:00", "token": "FR-c478b4e7", "class": "test-gap", "decision": "reject", ... "tax_version": "fr-tax-2"}\n'
```

歸因:有證據的原有漏查。25a9945b 同一案例同樣寫進 repo 外的檔(只有 `tax_version` 是 `fr-tax-1`)。

## 逐類想過

- **①提示注入:** 席報告標題、設定裡的理由走文字與 `--json` 輸出,修後都已消毒;剩 F1 那一行 stderr。
- **②讀寫與執行越界:**
  - 寫入面是 F2。
  - `--diff` 修後沒有執行 repo 設定裡的程式(見三問)。
  - `--sarif` 寫到呼叫者自己給的路徑,走暫存檔再換名。
  - 讀卷證時 `is_file()`、`is_dir()` 會跟隨捷徑,只把合格標題印出來,我沒有另列一條。
  - 新增行沒看到密鑰或真實信箱,只有測試用的 `t@example.com`。
- **③非刻意繞過守衛:** `check` 只報不擋,沒有新增擋關。`docs/.finding-rules-log.jsonl` 加進簿記白名單,它不會被執行,已看,無。
- **python-idioms R15/R16/R18:** 設定與帳本有驗形狀;沒看到秘密進 log;沒有 `shell=True`、pickle、yaml 載入。

## 三問

下面的案例都是我自己寫的探針,修前用 25a9945b 的 `scripts/lumos`,修後用 800b65d5。

**① 原問題的修復效果**(從差異反推原問題,沒讀上輪報告)

| repair 案例 | 修前 | 修後 |
|---|---|---|
| 惡意 `.git/config` 加 `.gitattributes`,跑 `check --diff HEAD~1..HEAD` | 設定指定的程式被執行,其中有以暫存 blob 為參數的呼叫(textconv 形) | 沒有執行 |
| 席報告標題帶 ESC 與 U+202E,跑 `candidates` | 文字版兩者原樣輸出;`--json` 版 U+202E 原樣 | 兩版都沒有 |
| 設定的 `why` 帶換行與 ESC,跑 `check` | 偽造出新段落,ESC 原樣 | 都沒有 |
| `--diff` 改到檔名含中文和空白的檔 | 命中只有 `a.py`,漏掉 `中文 檔.py` | 兩支都命中,SARIF 的 uri 已做百分號編碼 |

第一列在修前是打開陌生 repo 跑 `check --diff` 就會執行對方程式,修後這個探針下已不成立。我同時設了 textconv、external diff、fsmonitor、pager、filter 這幾個鍵,沒有逐鍵分開歸因。

**② 正常、錯誤與相鄰路徑**(preserve 案例,兩版結果相同)

| 案例 | 修前與修後 |
|---|---|
| ASCII 檔名的 `--diff` 命中 `a.py` | 都命中 |
| 給路徑的 `check` | 都 rc 0 且命中 |
| `--diff nosuch..HEAD` | 都 rc 2 |
| 正常 `decide` | 都 rc 0,帳上一行 |
| `--diff` 塞 `--output=…`(四種寫法) | 都 rc 2,沒有產生檔案 |

沒跑的:`stats` 的數字是否不變、三條 AST 規則的判讀、`scripts/test_lumos.py`。這些未判定。

**③ 新發現在兩版的結果**
F1、F2 兩版行為相同。

## 逐條判定

**證據包**
- `E23e44a927fc6`(資源,`scripts/lumos:54837`,`_fr_read_head` 的 `open`):用 `with` 關檔且有讀取上限,資源面判誤報。
- 秘密掃描來源是 `not_checked`(off)。我只用樣式比對掃過新增行,不能當成掃過。

**pitfalls 併發題:** 依本 repo 範圍不審,標誤報。

**固定席合約**(依差異的改動位置判,沒跑它們的綁定測試)
- lumos-cli-read(search 濾網)、guard-kill(結束碼與 JSON 純度)、design-loop(處置閘第五步)、lumos-cli-lifecycle(re-inject):這次改動沒碰到這幾段程式。
- bound-tests-gate:沒改閘的邏輯,只在簿記白名單加一個帳檔。
- 測試假綠形態:我沒有逐支核對新測試有沒有前置斷言,未判定。
- pitfalls-code-loop、loop-convergence-recording:簿記白名單加一項,沒看到資安面影響。

**新增殘留那一題**
- 答案是沒有換編號或改字重問,也沒有第二個代理可比。
- 憑據:`359309ad..800b65d5` 的改動檔清單裡沒有任何 residual 檔;`docs/.governance-log.jsonl` 新增行裡 `residual` 出現 0 次。

臨時目錄 `/tmp/lumos-seat-work/code-審查發現收成檢查規則/資安-sonnet56` 已用指定的整行指令刪掉。repo 沒有改動。

最高等級是 minor,兩條都不擋。
