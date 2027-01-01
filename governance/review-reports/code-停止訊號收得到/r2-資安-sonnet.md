severity: clean

資安三類(提示注入、讀寫與執行越界、非刻意就能繞過的守衛)沒有找到可利用的發現。

**裝工具那一行(版本檔內容進 pip 參數)**
- 檔案內容在雙引號裡做命令替換,只會接在 `ast-grep-cli==` 後面成為單一參數。shell 不會再解讀一次,也不會拆出新選項。
- 改前改後的參數形狀相同,只差讀檔位置。
- `.github/workflows/cloud-run.yml` 用的是 `./subject/` 那份動作,往上三層就是 `subject`,所以動作和版本檔來自同一個提交。能改版本檔的外部投稿者本來就能改動作本身,沒有多拿到能力。
- 試跑那份工作只有 `contents: read`,而且 `persist-credentials: false`。

**考題用 bash 執行的那一份**
- `scripts/lumos_tests/test_choice_cloud.py` 交給 bash 的是 `"echo " + pin`,`pin` 是考題裡寫死的字串。
- 從流程檔抽出的那一行只拿來比對是否一字不差,不會被執行。
- 命令替換會讀專案裡的版本檔,但讀到的內容只被印出,不會再被執行。
- 上一輪的 F1(把流程檔整行交給 bash)已經關掉。

**停止流程會不會留下還在花錢的程序**
- 我讀了 `reviewer.panel`、`stacks.finish`、`stacks.stop_live`、`run.stop_cleanly`,沒找到這次改動後會多留下付費程序的路徑。
- 某一場出錯時,空出來的執行緒可能在主執行緒取消前又接到下一場。這一場不是被 `stop_live` 收掉,就是開出來後自己看到停止旗標而收掉。

**實跑結果**
- `python3.14 -B governance/eval/route-benchmark/selftest.py t_closing_the_terminal_stops_everything` 全部通過(rc=0),包含「停止訊號由別的執行緒收到也停得下來」。
- 三支改過的考題檔,sha256 跟 `governance/anchors/scripts/lumos_tests/` 下的簽章檔一致。

**三類以外,供編排者知道(不列為發現)**
三份簽章檔的備註寫「AI 代簽,待主人複核」,沒寫是依哪一次授權代簽的。先前的備註有寫授權來源。建議確認這次代簽有授權。

**清理**
我的臨時目錄 `/tmp/lumos-seat-work/code-停止訊號收得到/資安-sonnet` 已刪除,別席的目錄沒有動,專案檔案沒有改。
