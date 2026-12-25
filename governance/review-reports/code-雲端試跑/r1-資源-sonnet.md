severity: major

## F1 — 估時只算指定那一支測試,雲端卻用子字串選測試,實際可能多跑幾十倍
severity: major
blocking: 是
引句:「secs = {u: float(table[u]) for u in req["units"] if u in table}」
依據: repro: 在 repo 根執行下列指令(只讀)
```
$ python3.14 -B -c '
import sys,json; sys.path.insert(0,"scripts"); import cloud_run as c; from pathlib import Path
r=Path("."); q=dict(units=["t_guard"],of=0,repeat=100,machines=4,mode="none")
t=json.loads(Path(c.DURATIONS).read_bytes())["tests"]; n=[x for x in c.known_tests(r,"HEAD") if "t_guard" in x]
print("too_long:",c.too_long(r,q),"估每台分鐘",round(25*(t["t_guard"]+10)/60),"| -k 選中",len(n),"支,每台分鐘",round(25*sum(t.get(x,0) for x in n)/60))'
too_long: [] 估每台分鐘 9 | -k 選中 86 支,每台分鐘 496
```
- **哪個輸入**:`send --test t_guard --repeat 100 --machines 4`。同類的名字很多,例如 `t_lint` 會選中約 130 支,`t_codeloop_check` 約 24 支。
- **走到哪裡**:`_run_step` 用 `-k <名字>` 啟動執行器,而執行器的判法是 `keyword in t.__name__`,所以會選中所有名字含這串字的測試。`--list` 實測 `-k t_guard` 選中 86 支。
- **出什麼錯**:
  - 送出前判斷「跑得完」就照送,4 台各燒滿 41 分鐘,結果是判不出。這違反 S3 的「算起來跑不完時不送」。
  - 目標測試如果排在前面而且已經紅了,後面無關的測試拖到時限,整個執行器被砍。摘要 JSON 沒寫出來,那一次的紅就丟了,只剩判不出。
  - 每次的秒數與負載紀錄混進了別支測試。
- **最小修法**:`too_long` 把耗時表裡所有名字含該字串的測試加總,也就是跟 `-k` 用同一個判法,並在送出前講明實際會跑幾支。更好是讓單支測試只跑完全同名的那一支,但要注意舊提交的執行器沒有這個選項。

## F2 — 例外或中斷時,開出去的測試程序群組沒有收掉
severity: minor
blocking: 否
引句:「shutil.rmtree(tmp, ignore_errors=True)」
依據: repro: 用假的 `scripts/test_lumos.py`(睡 20 秒)叫 `_run_step`,分片兩份,讓帶 timeout 的 `wait` 丟 `KeyboardInterrupt`
```
KeyboardInterrupt 往外拋
還活著的子程序: [28899, 28902]
```
- **哪裡出錯**:`killpg` 只在正常路徑的迴圈裡做,`finally` 只刪暫存目錄。第二份 `Popen` 失敗、被取消時收到 SIGINT、或 `_how`、`_tail` 丟錯,子程序都留著。它們是 `start_new_session` 開的,收不到終端或父群組的訊號,暫存目錄卻已經被刪。
- **跟計劃的落差**:計劃寫「正常結束、逾時、例外之後都整組收掉」,程式沒做到例外這一段。雲端機器跑完就丟,實害有限,所以沒有列更高。在本機直接叫這支函式(測試就是這樣叫)才會真的殘留。
- **最小修法**:把 `killpg` 加 `wait` 移進 `finally`,對 `procs` 逐一做。`busy` 那串 `Popen` 也移進 `try` 裡。

## F3 — 接回時下載失敗或成品過期,本機已存的結果會被空結果蓋掉
severity: minor
blocking: 否
引句:「if verdict(req, run, results)[0] == UNKNOWN:」
依據: repro: 先寫一份含 `results` 的 `<編號>-result.json`,把 `follow` 換成回傳空結果,再叫 `finish`
```
接回後 results = {}
```
- **哪個輸入**:上一次是判不出(例如缺一台),本機已存了另外幾台的逐次紀錄與失敗輸出。14 天成品過期後,或網路不穩時,再跑一次 `wait`。
- **出什麼錯**:`follow` 不看 `gh run download` 的離開碼,拿到空字典。`finish` 直接覆寫舊檔,舊紀錄回不來。畫面只說「第 i 台沒有結果」,看不出是下載失敗。
- **最小修法**:新抓到的結果跟舊的合併,缺的那台保留舊值。下載的離開碼非 0 時講出來。

## F4 — 送出那一步的 gh 逾時或執行失敗,錯誤被丟掉,接著空等最多 90 分鐘
severity: minor
blocking: 否
引句:「if rc is not None and rc != 0:」
依據: file: `scripts/lumos:91968`(`_ci_gh` 遇到 `OSError` 或 `TimeoutExpired` 回 `(None, "", 原因)`)
- **哪個輸入**:`gh workflow run` 卡超過 60 秒或起不來,而 GitHub 其實沒收到。
- **出什麼錯**:`rc is None` 被當成成功,`err` 沒印。之後 `follow` 每 20 秒叫一次 `gh run list`,只顯示「GitHub 上還找不到這一趟」,到 `RUN_WAIT`(90 分鐘)才停。未能重現真實的 gh 逾時,這條是讀程式得出的。
- **最小修法**:`rc is None` 時印出 `err`,說明「不確定有沒有送到」;接著找幾分鐘仍找不到就停下,不要等滿 90 分鐘。

## 證據包與附帶筆記

| 證據 | 判定 |
|---|---|
| `E2311b831ff0b`、`Ec276da665982`(開檔資源) | 誤報:都在 `with` 裡。子程序的收尾問題另見 F2。 |
| `E6a36cfcb7a7a`、`Ee3cb74f7dd90`(迴圈裡 sleep) | 誤報:是有上限的 20 秒輪詢。`follow` 每輪兩次 gh 呼叫,一小時約 360 次,離 API 限額很遠。 |
| `Efd5da2dd1c6e`(事件迴圈) | 誤報:沒有 asyncio。 |
| `E876b46d7022a`(外呼逾時) | `_ci_gh` 有 60 與 300 秒逾時。本機的 `git` 與秘密掃描子程序沒有外層逾時,我沒找到具體會卡住的情境,不另立條。 |
| `Ef346573f6e5f`(熱路徑) | `judge` 是步數乘紀錄數,受 41 分鐘時限約束,規模可接受。 |
| `Eec3e726527a6`(記憶體) | 整份讀 log,結果檔每跑一次重寫一次。粗估每台最多約 500 列、約 9 MB,低於 `RESULT_MAX` 的 20 MB。本機 `.lumos/cloud-run` 只增不減,量小。 |
| `Ec13ee3166176`(並行) | 分片同時起、各自成群組,正常路徑會收掉;例外路徑見 F2。 |
| 附帶筆記(LUMOS-LENS) | 這次沒有附固定席節點,沒有要逐條答的。鎖檔我沒有動。 |

我沒有改 repo 裡任何檔,也沒有跑測試;只用 `--list` 列過一次測試名。`git status` 看到的 `governance/review-reports/code-雲端試跑/` 下的改動不是我做的。我的臨時目錄 `/tmp/lumos-seat-work/code-雲端試跑/資源-sonnet` 已刪掉。

共 4 條,blocking 1 條
