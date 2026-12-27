severity: minor

### delguard 那條換上的斷言抓不到它宣稱要抓的事
severity: minor
blocking: 否
引句:「"漏改夥伴檔" in r.stderr and "can't open file" not in r.stdout + r.stderr」
依據: file: `scripts/lumos_tests/test_023_extract_span.py:1452`

位置是 `scripts/lumos_tests/test_023_extract_span.py` 約 1743–1745 行。

- 斷言名稱寫「掛鉤不去跑它」,但 `"can't open file"` 這半句永遠不會翻紅。只提醒的那一類檢查,標準錯誤一律丟掉(掛鉤 `_lumos_check_run` 的 `remind` 分支是 `2>/dev/null || true`)。
- 所以就算有人讓沒有 `scripts/lumos` 的 repo 照樣去呼叫 delguard,python 印的那句也看不到。實際能翻紅的只有前半句,也就是「找不到…漏改夥伴檔」的提醒有沒有印。
- 舊斷言是盯 `-f` 條件的字面;新斷言沒有等價地守住「沒有 lumos 就不叫它」。
- 產品行為目前沒問題:`CC_PY` 只在 `-f` 成立時才有值。
- 這條是讀碼推得的,沒有實跑改壞。

除此之外沒有找到會出錯的地方。以下是查過的內容。

**掛鉤被刪的行,在新碼哪裡補回**

| 舊行為 | 新位置 |
|---|---|
| 漏改夥伴檔、刪除傳播只提醒、丟標準錯誤 | `_lumos_checks_remind` 加 `remind` 分支;併跑時子程序把描述子 2 接到空裝置 |
| delguard 的 `-f scripts/lumos` 條件 | 一道一道跑:`CC_PY` 非空隱含 `-f`;併跑:`_batch` 那段的 `-f` |
| 找不到 3.14 或 lumos 時的提醒 | 一道一道跑那段的 `else` |
| 日期加引號擋下,排在兩道提醒之後、Gate PY 之前 | `_lumos_polluted_stop`;併跑收到「通過」後呼叫;併跑清單在 polluted 時不列會擋的檢查 |
| Gate PY | 原樣保留在一道一道跑那段 |
| 格式檢查跳過空行與已刪檔、相對路徑去 `.md`、全部跑完才擋、總說明 | `_lumos_checks_block`、`_lumos_lint_stop`、母程序的 `bad_notes` |
| home check、note-shape 只有離開碼 1 擋 | `gate` 分支與 `_commit_checks_judge` |
| 上線點字樣 `home check --staged`、`note-shape --staged` | 檢查表裡仍連著寫、不加引號 |
| `CC_PY` 在後面的 Gate 2、Gate 3 | 沒有使用,`set -u` 下不會炸 |

**併跑少掉的 3.14 驗證**:併跑不再先問 `python-path`。PATH 上的假直譯器不會在描述子 3 寫出「開始、通過」,會退回一道一道跑,那條路仍有驗證。刻意偽造回條不在威脅模型內。

**做過的小實驗**:臨時 repo,4000 篇長檔名筆記,配一支不認得 `commit-checks` 的假 lumos(模擬消費專案的舊版)。
- 清單遠大於管道緩衝,掛鉤沒有卡住,離開碼 0,只多印「併跑沒有啟動」那一句。
- SIGPIPE 被忽略時另有一行 `echo: write error: Broken pipe`,出自 `echo "$STAGED" | grep -q` 那行,舊掛鉤就有,不是這次帶入的。

**沒做的**:沒有跑 `scripts/test_lumos.py`。派審時負載 70–89,超過 60 的上限,所以各測試綠不綠我沒有驗。

**pitfalls 四條檔案 handle**

誤報: E8dc08cf51d62, E8bbbfa3a9ce0, Ec9f29fb53050, E20d53cc68137 理由:空裝置的描述子 dup 之後立刻關;另外三處 `open(5/told/seen[0])` 都在 `with` 裡。開子程序失敗時管道雖沒關,母程序隨即 `os._exit(3)`。

**其他證據**:ruff、秘密掃描沒有命中。秘密掃描有 1 支太大沒掃到,照證據包所述,我沒有另外查。

**固定席筆記**

| 筆記 | 判定 |
|---|---|
| lumos-cli-read(search 預設排除 superseded) | 不影響,沒碰搜尋路徑 |
| 測試假綠形態 | 新測試多半有「真的擋了」「真的併跑」這類前置斷言;例外是上面那條 delguard 斷言 |
| guard-kill(離開碼優先序、`--json` 純淨) | 不影響;`_cli` 只在 `argv[1]` 是 `commit-checks` 時分流 |
| design-loop(處置閘第五步) | 不影響,沒碰 |
| slim-gen-生成器 | 多一段起訖註解;`commit-checks` 不在 `DEFAULT_KEEP`,我沒有實際產一次精簡版 |
| 每支檔有家 | `home check --staged` 仍由掛鉤呼叫,仍排在 Gate 3 之前,上線點字樣還在 |
| 筆記內容閘 | 逐篇 lint 與 note-shape 的篇目、擋法、字樣都保留 |
| 測試執行器 | 新測試檔名符合載入規則;它用到的 `_HOOK_API_FAKE` 在排序較前的 `test_054` 定義 |
| 只列名的其餘節點 | 沒有逐篇讀;從這份 diff 看不到它們宣稱的行為被動到 |

臨時目錄 `/tmp/lumos-seat-work/code-提交檢查併成一次啟動/通才-sonnet` 已刪。
