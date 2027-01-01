severity: minor

### F1 新考題把流程檔那一行交給本機 bash,行尾接的指令會在跑測試的人電腦上執行
severity: minor
blocking: 否
引句:「r = subprocess.run(["bash", "-e", "-o", "pipefail", "-c", "echo " + line]」
依據:file: `scripts/lumos_tests/test_choice_cloud.py:921`(整行抽出)與 `:923`(接在 `echo ` 後交給 bash)。我用同一條抽取式與同一組 bash 參數,在自己的臨時目錄跑一行假的流程內容 `python -m pip install ast-grep-cli; touch "<臨時目錄>/ran-from-action"`,輸出 `ran: True`。

- **誰**:投稿合併請求的外部人。
- **從哪裡**:`.github/actions/test-tools/action.yml` 裡裝 ast-grep 的那一行。改之前這一行只在雲端機器上執行。
- **送什麼**:在那一行尾端接 `; <指令>`,或插入一段 `$(...)`。`echo ` 只讓第一道指令變成列印,後面接的照樣執行。
- **拿到什麼**:維護者在本機跑 `t_choice_ci_wired` 時(手動跑,或推送前挑到它),指令以本人身分執行,並帶著完整的 `os.environ`。

為什麼只列這一級:同一個投稿者本來就能直接改測試檔,讓它在本機執行任意碼,所以沒有多給新能力。差別只在審的人看到「只改了流程檔」時,可能不會想到本機也會執行它。

建議:不要執行整行。只抽出引號裡的 `ast-grep-cli==$(...)` 參數,先用寫死的完整樣式 `fullmatch` 整行,形狀不符就直接判紅、不執行;通過了再交給 bash。

### 另外查過、沒有列為發現的

- **版本檔內容進 pip 參數**:命令替換包在雙引號裡,結果固定是以 `ast-grep-cli==` 開頭的單一參數,不會多出選項,也不會被 shell 再解讀一次。改前改後參數形狀相同,只差讀檔位置。
- **讀檔位置**:`cloud-run.yml` 用的是 `./subject/` 那份動作,往上三層就是 `subject`,版本檔與動作來自同一個提交。能改版本檔的人本來就能改動作本身。這個工作的權限是 `contents: read`,而且 `persist-credentials: false`。
- **停止流程**:我跑了 `selftest.py t_closing_the_terminal_stops_everything`,全部通過,包括「停止訊號由別的執行緒收到也停得下來」這一條。讀 `panel`、`finish`、`stop_live` 的程式,沒找到改動後會多留下付費程序的路徑。

我的臨時目錄 `/tmp/lumos-seat-work/code-停止訊號收得到/資安-sonnet` 已刪除,專案裡的檔案沒有改動。
