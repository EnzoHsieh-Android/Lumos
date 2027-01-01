severity: minor

### F1 註解與筆記說有一場被中斷就馬上停掉其他的,實際只有最早那場沒完成的中斷時才成立
severity: minor
blocking: 否
引句:「for k, j in jobs.items():  # 逐場等,不等全部:有一場被中斷就要馬上停掉其他的」
依據:file: `governance/eval/route-benchmark/reviewer.py:85`。我在副本裡把 `ask` 換成假的:第 1 場睡 3 秒、第 6 場丟 `RuntimeError`、其餘睡 0.3 秒,共 36 場,`python3.14 -B late.py` 輸出 `3.0s 才停,已發 36/36 場`。

- **失敗情境:** 迴圈照送出順序逐場等。後面某場丟出 `ask` 沒接住的例外(它只接 `stacks.StackError`)時,要等排在前面的場次全部跑完才會看到。這段期間(單場上限 900 秒)不會呼叫 `stop_live`,執行緒池繼續發新的付費審查。
- **範圍:** 這不是本次改出來的,改前的 `{k: j.result() ...}` 順序相同。問題在新註解與 `Systems/從零專案考題` 那條 PITFALL 的修法把它寫成保證。現有的 `t_interrupted_review_stops_paying` 只讓第一場中斷,驗不到其他場次。
- **建議:** 二選一。用 `cf.wait(待完成集合, timeout=0.5, return_when=cf.FIRST_COMPLETED)`,哪場先完成就先取它的 `result()`;或把註解與筆記改成照送出順序發現。

### 實跑過、沒發現問題的部分

**裝工具那一行**(pip 換成 echo,用 `bash --noprofile --norc -eo pipefail`):

| 情況 | 結果 |
|---|---|
| 專案根、子資料夾、路徑含空白與中文、路徑中間有 `/./subject/` | 都讀到 `0.51.1` |
| 動作多放一層深度 | 讀不到,印出 `ast-grep-cli==` |
| 版本檔缺檔或空檔 | 同樣印出 `ast-grep-cli==` |

- 後兩種情況下 bash 本身回傳 0。我另外實跑 `pip install --dry-run --no-index --target ./t 'ast-grep-cli=='`,結果是 `Invalid requirement`、回傳 1。所以這一步會紅,不會裝成最新版。
- `GITHUB_ACTION_PATH`:官方變數文件只寫它是動作所在路徑、只支援複合動作,範例是遠端動作。本地 `uses: ./…` 時的實際值文件沒寫,我也沒在真的 runner 上驗。

**停止訊號考題**
- 修好的版本:`t_closing_the_terminal_stops_everything` 全部通過,約 7 秒。
- 把 `reviewer.py` 的等待改回舊寫法:新案例翻紅,`(6, True, '30 秒還沒停')`,整支約 42 秒。這支測試抓得住它要守的錯。

**只讀程式判斷、沒實跑**
- **六個子程序起不來:** 輔助執行緒不會送訊號。父程序等約 30 秒加 30 秒後強制收掉主程序,案例判紅。還沒寫出 pid 檔的假 `claude` 會自己活到 40 秒才結束。
- **沒有 `pthread_kill` 的平台:** 這支自測本來就用 `killpg` 和 `preexec_fn`,只能在 POSIX 上跑,沒有新增限制。

實驗都在 `/tmp/lumos-seat-work/code-停止訊號收得到/邊界-sonnet` 的副本裡做,做完已刪除。工作目錄的檔沒動。
