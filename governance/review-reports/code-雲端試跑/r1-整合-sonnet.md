severity: major

## F1 — 沒裝 gitleaks 的機器上,三支測試會紅,不是略過
severity: major
blocking: 是
引句:「rc, say = w.run("send", "--test", "t_add", "--diff", "--preview", "--include", "told.txt")」
依據: repro: 先在自己的臨時目錄做 `bin/python3.14` 連結,再跑 `PATH=<bin>:/usr/bin:/bin <bin>/python3.14 scripts/test_lumos.py -k t_cloud_run_`
```
  ✗ FAILED t_cloud_run_break_limits(1 條斷言)
  ✗ FAILED t_cloud_run_diff_files(4 條斷言)
  ✗ FAILED t_cloud_run_executes_and_records(4 條斷言)
157 passed, 9 failed, 1 skipped(來源 repo 專用)
```
- **哪裡出錯**:帶差異時 `cmd_send` 一定先掃秘密,`--preview` 和改壞模式也一樣。這三支沒有先看有沒有 gitleaks,所以拿到「沒有掃完」,離開碼 2。
- **後果**:只有 `t_cloud_run_scan_before_send` 有 `_which("gitleaks")` 的略過。其他開發機照本 repo 的慣例應該是「沒裝就略過」,實際會紅,推 main 時的全套會被擋。CI 有裝 gitleaks,所以線上看不到。
- **最小修法**:這三支需要真掃描的段落,開頭照同一個寫法丟 `_SrcOnly`;或在 `_CrWorld` 換掉掃描,只讓 S9 用真工具。

## F2 — 「真執行器字樣沒變」那條斷言永遠成立
severity: major
blocking: 是
引句:「check("真的執行器:紅、逾時、例外印的字樣沒變", all(x in text for x in ('✗ FAILED {t.__name__}(', '✗ TIMEOUT {t.__name__}:', '✗ {t.__name__} EXCEPTION:')))」
依據: repro: 用 `_suite_bundle` 取整套原文,把執行器那幾行 `print(f"  ✗ …` 的字樣改掉,再查同一個字串
```
✗ TIMEOUT {t.__name__}: 原本次數 2 執行器改字後仍找得到: True
✗ {t.__name__} EXCEPTION: 原本次數 2 執行器改字後仍找得到: True
✗ FAILED {t.__name__}( 原本次數 2 執行器改字後仍找得到: True
```
- **原因**:`_suite_text()` 是入口加全部分檔,包含 `test_cloud_run.py` 自己。這一行寫的三個字面值,讓它永遠找得到。
- **會放過什麼**:執行器哪天改了逾時或例外那行的字樣,`_how` 會一律回「斷言」。改壞測試驗證就把逾時、例外當成「抓得到」(違反 S7),而這支測試照綠。小執行器與真的是否一致,目前沒有任何東西在守逾時和例外這兩項。
- **最小修法**:只讀入口檔 `Path(GRAPHCTL).parent / "test_lumos.py"`。

## F3 — 正常結束後不收孫程序,測試照綠
severity: major
blocking: 是
引句:「check("孫程序也收掉了", left == [], left)」
依據: rule:Projects/雲端試跑_計劃#S15
- **改壞方式**:在臨時目錄的 `cloud_run.py` 副本,把 `os.killpg(p.pid, signal.SIGKILL)` 改成 `if stopped: os.killpg(...)`,跑 `t_cloud_run_executes_and_records`。結果除了「真執行器」那條以外全綠。那條因為我的副本目錄沒有真執行器,已排除。
- **原因**:帶孫程序的情境只有逾時那一條。
- **後果**:計劃寫明「正常結束、逾時、例外之後都整組收掉」。正常結束時漏收,孫程序會拖慢下一次重複,正好污染要量的偶發紅。
- **最小修法**:加一個情境,被測程式開一支睡 60 秒的孫程序後正常離開,斷言 `pgrep` 找不到它。

## F4 — 假的 gh 不理 `--json` 欄位清單,少要一欄測試照綠
severity: major
blocking: 是
引句:「if a[:2] == ["run", "view"]: print((d / "run.json").read_text()); sys.exit(0)」
依據: repro: 在臨時副本把 `follow` 的欄位清單拿掉 `headSha`,跑 `t_cloud_run_executes_and_records`、`t_cloud_run_resume`、`t_cloud_run_diff_files`
```
drop-headSha t_cloud_run_resume 綠 []
drop-headSha t_cloud_run_diff_files 綠 []
drop-headSha2 t_cloud_run_executes_and_records 綠 []
```
- **走樣處**:真的 `gh --json` 只回點名的欄位,假的整份照給。
- **後果**:實機上 `run.get("headSha")` 是 None,每一台的 `tool_commit` 都對不上,每一趟都判不出。`attempt`、`event`、`displayTitle` 漏掉也是同一類。合併前沒有真的在 GitHub 上跑過,這是唯一能擋的地方。
- **最小修法**:假 gh 的 `run list` 與 `run view` 按 `--json` 清單過濾鍵。

## F5 — 失敗率上限只驗了 3 次那一格
severity: major
blocking: 是
引句:「check("3 次全過(撈到的別支 t_add_more 紅不算)", rc == 0 and "要求 3 次,過 3、紅 0、判不出 0" in say and "失敗率上限約 100%" in say and "不是放行證據" in say, f"{rc} {say}")」
依據: rule:Projects/雲端試跑_計劃#S1
- **缺口**:預期值表 S1 寫「27 次全過 → 印失敗率上限約 11%」,沒有任何斷言對到它。S1 綁的 `t_cloud_run_verdict_pass_red` 只叫 `verdict`,不看畫面。
- **兩種改壞都照綠**(同樣用臨時副本跑 `t_cloud_run_executes_and_records`):
  - 把 `{300 / k:.0f}%` 換成固定的 `{100:.0f}%`。
  - 把 `k = req["repeat"]` 換成 `k = len(steps)`。多個單位時會把總次數當成每支的次數,把把握講得過高。
- `k < 3` 那一句「講不出失敗率上限」也沒有測試。
- **最小修法**:直接叫 `report`,給 27 次、兩個單位的步驟,斷言印出 11%;另給 2 次,斷言「講不出」。

## F6 — 其他改壞後照綠的地方
severity: minor
blocking: 否
引句:「rc, say = w.run("send", "--test", "t_add", "--repeat", "3", "--busy", "1")」
依據: file: `scripts/lumos_tests/test_cloud_run.py:573`
以下三項都在臨時副本改過,`t_cloud_run_executes_and_records` 照綠:
- **忙碌程序**:`range(req["busy"])` 改成 `range(0)`。`--busy` 完全沒作用也不會被發現。
- **本機主線**:拿掉 `_prepare_subject` 裡的 `git branch --track main`。假流程用 `git clone`,本來就有本機 main;真的 checkout 指定提交時沒有。這是假流程與實機的走樣。
- **結果檔的聲明**:`finish` 寫結果檔時拿掉 `note`。S13 那支的說明寫「結果檔與畫面都講不是放行證據」,但沒有讀結果檔。

**附帶資料**:派工詞尾端這次沒附固定席節點,也沒有證據包,沒有要逐條回答的項目。提到的鎖檔我沒有動。

**收尾**:我的臨時目錄已刪。兩次測試紅各留下一份 `gctl-run-*` 現場,在系統暫存區。第一份是 `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-tvaoda26`;第二份名稱被我截掉了,認不出是哪一個。同一區有很多別人的現場,所以我都沒刪,請編排者處理。repo 裡 `git status` 看得到的未提交項目都在 `governance/review-reports/code-雲端試跑/`,不是我寫的。

共 6 條,blocking 5 條
