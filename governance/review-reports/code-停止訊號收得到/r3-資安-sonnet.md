severity: clean

看過這次修補與整份快照,在這三類裡沒找到新的可利用問題,也沒有因這次改動而變大的權限。

**逐檔結果**

- **`.github/actions/test-tools/action.yml`(裝工具那一行)**
  - 檔案內容經 `$(tr …)` 放在雙引號裡,shell 不會再解譯一次,所以只會是 pip 的一個參數,塞不進別的指令或選項。
  - pip 端有一個行為:版本檔寫成 `/../某資料夾` 時,`ast-grep-cli==/../evil` 會被 pip 當成本機資料夾來裝。我用 `python3.14 -I` 呼叫 pip 的 `parse_req_from_line` 確認過,回的是指向該資料夾的 `file://` 連結。
  - 這不是本次引入的,改之前同樣的內容就進同一個參數,現在只是換成從動作自己的位置讀。
  - 外來合併請求在 `pull_request` 檢查裡本來就能改動作檔和考題、直接跑任意程式;`ci.yml` 權限是 `contents: read`,我沒搜到 `pull_request_target` 或 `secrets.`。所以拿到的東西沒有變多。
  - 雲端試跑只能手動觸發,用的本來就是被測提交自己的動作檔,之後也會跑它的考題,同樣沒有變大。
- **`scripts/lumos_tests/test_choice_cloud.py`**
  - 交給 bash 的是 `"echo " + pin`,`pin` 整串寫死在考題裡。從流程檔抽出來的字只拿去做字串比對,不執行。
  - `$(tr … < …/VERSION)` 讀到的內容只會被印出來,不會再被執行。
  - 版本檔若被換成指向 repo 外的捷徑,失敗訊息會印出內容。原本那條 `ver` 檢查就有同樣行為,而且跑這份考題本身已經等於執行對方的程式。
- **`scripts/lumos_tests/test_cloud_run.py`**:只跑 `git ls-files`,讀動作檔與 `cloud-run.yml`。那些 `cat …` 樣本字串只做比對,不執行。
- **`scripts/lumos_tests/test_route_benchmark.py`**:只在清單裡多掛兩支考題名。
- **`governance/eval/route-benchmark/reviewer.py`(停止流程)**
  - 工作執行緒的例外經佇列交回主執行緒,照舊走 `cancel_futures` 加 `stop_live()`。
  - 剛好在停止前一刻被撿走的那一場,不是被 `stop_live()` 收掉,就是開起來後看到停止旗標自己收。提示要到 `communicate` 才送進去,所以這條路不會花到錢。
  - 重丟的是原本那個例外物件,沒有多帶出保留題內容的路徑。
- **`governance/eval/route-benchmark/selftest.py`**
  - `sh -c` 裡插進去的只有計數器的整數。
  - 要送訊號的程序編號來自自己建的暫存夾。
  - 我跑了 `t_closing_the_terminal_stops_everything`,全部通過,包括「停止訊號由別的執行緒收到也停得下來」。
- **兩篇 Systems 筆記與三份簽章檔**
  - 新增的筆記行與簽章說明是描述性文字,沒有夾帶給 AI 的指令。
  - 三支考題檔現在的 `shasum -a 256` 與簽章檔記的值一致。

**沒列成發現的一點(推論,沒有重現)**

- 送出審查那一瞬間仍會拿鎖,作者在筆記裡也承認了。
- 如果停止訊號剛好讓那把鎖沒放掉,`except` 段先呼叫的 `pool.shutdown` 會卡住,後面的 `stacks.stop_live()` 就跑不到,已經開的付費審查會繼續跑。
- 把 `stop_live()` 排到 `shutdown` 前面,可以讓在跑的程序先被收掉。這個順序不是這次改的,也沒有外人能拿來利用的路徑。

引句:「run: python -m pip install --quiet "ast-grep-cli==$(tr -d ' \r\n' < "$GITHUB_ACTION_PATH/../../../configs/ast-grep/VERSION")"」

引句:「# 執行的是這裡寫死的,不執行從流程檔抽出來的字」

實驗用的暫存夾 `/tmp/lumos-seat-work/code-停止訊號收得到/資安-sonnet` 已刪。專案檔沒有改動。
