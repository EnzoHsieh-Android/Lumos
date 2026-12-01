severity: minor

我沒找到 blocking 級問題。seat-check 的三個寫出點、roster 的四行、`_sc_changed_files` 和錨點清單,在惡劣輸入下都沒崩,也沒漏出原始控制字元。下面只有兩條 minor。

提醒:你指定的鎖檔 `…/0e202e42…json.warming` 在我這邊不存在,所以沒有刪鎖。

## 實測範圍

- **seat-check 欄位矩陣:** 欄位是 round、seat、lens、auditor、id、materials,各放在最外層與 `seats[0]` 兩處。每個欄位餵 7 種型別(字串、數字、布林、null、陣列、物件、巢狀陣列),再加 9 種字元(孤立代理字元、ESC、OSC、U+2028、U+0085、零寬與 RLO、換行與 CR、20 萬字超長、NUL)。三個寫出點(文字、`--json`、`--ledger`)共跑 576 次,零 Traceback,rc 都只有 0 或 2。
- **深層巢狀:** lens 巢狀 500 到 10 萬層,三種寫出點都 rc0。
- **輸出乾淨度:** 席名、lens、材料路徑、報告檔名和引句裡帶 ESC、OSC、U+2028、U+0085、RLO 時,文字與 stderr 輸出沒有原始控制位元組,只有 `\uXXXX`。`--json` 和 `--ledger` 沒有原始 U+2028,帳檔一行一筆,讀回來不失真。
- **roster 四行:** 席名提示、真兼任、看不出是哪一家、命名歧義這四行,放進 ESC、OSC、U+2028、U+0085、零寬、孤立代理字元和非字串 auditor 後都沒有原始控制字元。seats 為空、null、字串、物件的派工單也不崩。
- **`_sc_changed_files`:** 路徑含 TAB(含 `a\tb.py`、`tab\t1\t2.py`)、換行、中文加空白、二進位檔、刪除、改名,`split("\t", 2)` 都解對。另外 git 會把「刪 `gone.py`」和「改名成 `new\tname.py`」配成一組改名,這是 git 本身的行為,解析沒有錯。
- **`_sc_judge` 錨點清單:** 14 種壞形狀都沒崩,包括 anchors 是數字、布林、字串、null、頂層是陣列或數字、NaN、10 萬層巢狀、二進位檔。

## E1 材料路徑是 FIFO 時 seat-check 永遠卡住
severity: minor
blocking: 否
- 位置:`scripts/lumos` 的 `cmd_seat_check` 讀材料那段迴圈。
- 重現:`mkfifo ff; echo '{"round":"r1","seat":"S","materials":["ff"]}' > d.json; python3.14 scripts/lumos seat-check r1-S.md --dispatch d.json`。8 秒逾時後仍卡住。`/dev/zero` 同樣會吃光記憶體。
- 補充:`except (OSError, UnicodeDecodeError)` 抓不到「讀不完」。主線舊寫法也卡,不是這次修補新增的。派工單由編排者自己寫,所以只算 minor。
引句:「                mat_texts[mp] = _quote_norm(c.read_text(encoding="utf-8"))」

## E2 `_sc_changed_files` 的路徑被改寫,跟 git 裡的真實路徑不同
severity: minor
blocking: 否
- 位置:`scripts/lumos` 的 `_sc_changed_files`。
- 重現:在暫存 repo 提交檔名 `" lead.py"`、`"trail.py "`、`"cr\rx.py"`,再呼叫 `_sc_changed_files(rr,"HEAD~1..HEAD","")`。
- 實際輸出:`'lead.py'`、`'trail.py'`、`'cr\nx.py'`。前導與尾端空白被 `.strip()` 吃掉,`\r` 被 `text=True` 的換行轉換變成 `\n`。
- 影響:`_sc_churn` 之後拿改寫後的路徑去 `git show base:old`,查不到就當原本 0 行,結果偏向判成大改動,屬保守方向。錨點檔或 hook 不會因此被漏判。
- 補充:`.strip()` 這行不在這次修補的 diff 裡,是原本就有的。
引句:「        parts = t.split("\t", 2)    # -z 模式路徑不跳脫、可能含 TAB:前兩欄是數字或 -,其餘整段是路徑(代碼審 r3 E3)」

## 順帶觀察,不算 finding

- `--json` 與 `--ledger` 遇到 `NaN` 欄位值會輸出 `NaN`,嚴格 JSON 解析器讀不了,Python 讀得了。⚠ 沒有具體的受影響讀取端,所以沒標嚴重度。
- 本席沒碰 roster 在 `loop_dir` 的 glob 路徑,也沒碰 diff 其餘部分(`_lint_new_tools`、`_range_start_sha`、`lint-waive`)。

最嚴重 severity:minor;blocking 共 0 條

收尾:暫存目錄 `/tmp/lumos-seat-work/code-實驗回饋小修第二批/r4-邊界-sonnet` 已用字面絕對路徑刪除,刪前 `lsof` 無程序開著。兩個背景程序都等到結束才交報告,沒有殘留。
