severity: major

### F1 新考題宣稱守「沒讀成的」和「每一格是自己的」,這兩件改壞了照樣全綠
severity: major
blocking: 是
引句:「check("t_every_review 每一格都是自己的、花費與沒讀成的也對", (said, usd, lost) == (want, 16, {}) and took < 10」
依據:file: `governance/eval/route-benchmark/selftest.py:323`。我在臨時複本逐一改壞 `reviewer.py`,每次跑 `selftest.py` 的 `t_every_review_lands_in_its_own_cell t_one_broken_review_stops_the_rest t_interrupted_review_stops_paying t_stopping_catches_late_starters t_closing_the_terminal_stops_everything`,下面五種的結束碼都是 0:

| 改壞什麼 | 結果 |
|---|---|
| `lost` 一律是空的(`lost = {} and {...}`) | 綠 |
| 沒讀成的原因取錯欄(`got[arm,v,i][2]` 改成 `[0]`) | 綠 |
| 沒讀成的判斷寫錯(`is None` 改成 `== 0`) | 綠 |
| 每一輪都放第一輪的結果(`got[arm,v,0]`) | 綠 |
| 輪次倒著放 | 綠 |

- **失敗情境**:`lost` 這行正是這次改寫的。如果它變成永遠空的,額度用完或沒回覆的審查就不會進結果檔的「沒讀成的回覆」。考題裡沒有任何一場回 `None`,所以只驗到空對空。
- **輪次看不到的原因**:各輪的提示詞一模一樣,假的 `ask` 只按材料回話,同一版本的四輪結果相同,放錯輪也分不出來。
- **建議**:讓假的 `ask` 用計數器,每次回不同內容,並讓其中一場回 `(None, 1, "某原因")`;核對 `lost` 的鍵和原因,以及各輪拿到的值。因為多執行緒的完成順序不固定,輪次要用可控的方式對上,例如把併發壓成 1。

### F2 用 `$PWD`、`$(pwd)` 或層數寫錯的寫法讀專案檔,考題照樣綠
severity: major
blocking: 是
引句:「loose = [w for w in re.findall(r"[\w./-]+", rest) if posixpath.normpath(w) in known」
依據:file: `scripts/lumos_tests/test_cloud_run.py:936`。我把考題裡的 `bad()` 原樣抽出來,在臨時複本執行,下列 `run:` 回傳的問題清單全是 `[]`:

- `cat "$PWD/configs/ast-grep/VERSION"`
- `cat "${PWD}/configs/ast-grep/VERSION"`
- `cat "$(pwd)/LICENSE"`
- `cat ~+/LICENSE`
- `cat subject/configs/ast-grep/VERSION`
- `cat "$GITHUB_ACTION_PATH/../../configs/ast-grep/VERSION"`(少一層)

- **失敗情境**:之後有人在共用動作多加一步,寫 `$PWD/configs/...`。雲端試跑的工作目錄不是 `subject/`,這一步找不到檔,整趟裝不起來,也就是這次要防的事故,考題卻放行。
- **原因**:`$PWD/configs/...` 切出來的字是 `/configs/...`,開頭多一個斜線,比不到清單,第一段又是空字串。
- **和上一輪的關係**:上一輪點名的四種寫法和「寫在前面的只取出一部分」都修好了,但同一類寫法還沒收齊。說明只承認「名字拆開再拼」看不到。
- **建議**:凡是字裡含追蹤清單的路徑(以斜線為界)、又不是接在正確的 `home` 後面,就算有問題,並另擋 `PWD`、`pwd`、`~+`。或者把說明收窄成實際抓得到的範圍。

### 上一輪四條的結論
| 上一輪的問題 | 結果 |
|---|---|
| ① 「只取出一部分」寫在 `path` 前面看不到 | 修好了,現在切整個步驟 |
| ② 從別處算起的寫法照樣綠 | 點名的修好了,同類仍有漏,見 F2 |
| ③ 等待計數寫錯,考題照綠 | 修好了,見下面的改壞結果 |
| ④ 登記回呼那一瞬間仍可能卡死 | 修好了,回呼已經拿掉 |

**改壞後會紅的(`panel` 的等待與收尾)**
- 少等一場、出錯不丟、全部做完才看錯誤:考題出錯。
- `one` 只接 `Exception`、外層只接 `Exception`、等待不設時限、不收程序:考題卡到我設的 25 秒時限,算抓得到,但表現是卡住而不是明確的紅。
- 不取消還沒發的:3 條失敗。

**停止訊號注入實驗**
- 做法:在主執行緒的位元組指令層級送真的 `SIGTERM`,走 `run.stop_cleanly()` 的處理程式,每個點分出一個子行程。
- 卡死只出現在 `pool.submit` 裡面,包含它開執行緒的那段。這是作者承認還在的窗口,改前的寫法同樣經過 `submit`,所以不另列。
- 送出以外的點(收佇列、放進 `got`、離開執行緒池)抽到的都沒有卡死,也沒有留下程序。因為各次執行的指令數會浮動,這部分不是逐點窮舉。
- 注入時看到的幾次「還有 1 個程序登記中」,子行程都正常結束,是還在收的那一刻,不是漏收。

**其他檢查過、沒有問題的**
- 格子名稱 `(組, 版本, 輪)` 不會重複。
- 0 輪直接回傳空結果。
- `ask` 丟 `BaseException` 會交回主執行緒。
- 兩場同時出錯時,先進佇列的先丟出。
- 沒看到無關改動混進這次修補。
- 角色卡 be-api-compat、be-authz 不適用,這次沒有對外端點。

**無關這批改動的舊問題**:收尾區塊若是因為某場出錯才進去,這時才收到的停止訊號可能打斷 `stop_live`。這是讀程式推的,沒做實驗。

**實驗範圍**:沒跑整套,也沒跑 `-k`,只在臨時複本裡跑上面列的自測和注入腳本。臨時目錄 `/tmp/lumos-seat-work/code-停止訊號收得到/正確性-sonnet` 已刪除,專案目錄沒有改動。
