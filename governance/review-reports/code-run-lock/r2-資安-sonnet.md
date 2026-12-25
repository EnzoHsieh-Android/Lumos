severity: minor

這次修補加的 `-I` 在現場真的擋得住。我沒找到能直接利用的洞,下面兩條都是小問題。

**現場驗證(`-I`)**
- 我在目前目錄放了同名的 `fcntl.py`、`os.py`、`subprocess.py`、`json.py`、`sitecustomize.py` 等檔。
- 同時設了 `PYTHONPATH`、`PYTHONSTARTUP`、`PYTHONHOME`、`PYTHONUSERBASE`。
- 分別用系統的 `/usr/bin/python3`(3.9.6)和 `python3.14`(3.14.6)跑。
- 兩個版本都是:第一份拿到鎖,第二份回「正在跑」(1),`run_lock_verify` 回 0,沒有任何假模組被執行。
- 對照組不帶 `-I` 時,`fcntl` 在兩個版本上都會從目前目錄載入。

## F1 `-I` 只有上鎖那一處有測試守著,另外兩處拿掉照樣全綠

severity: minor
blocking: 否
引句:「list="$(python3 -I -c "$_RUN_LOCK_LIST_PY" run-lock-list "$1" 2>/dev/null || true)"」
依據: repro: 在臨時 clone(e44d3621b)逐處拿掉 `-I`,再跑 `python3.14 scripts/test_lumos.py -k t_run_lock_ignores_modules_in_cwd`
```
base                              9 passed, 0 failed
拿掉 TAKE 的 -I                   6 passed, 3 failed
拿掉 LIST 的 -I                   9 passed, 0 failed
拿掉 SAME 的 -I                   9 passed, 0 failed
```
- **位置:** `governance/run-lock.sh` 的 `_run_lock_held` 與 `run_lock_verify`;測試在 `scripts/lumos_tests/test_run_lock.py` 的 `t_run_lock_ignores_modules_in_cwd`。
- **情境:** 有人日後把 LIST 那行的 `-I` 拿掉,目前目錄裡一支 `subprocess.py` 就會在列出持有者時被執行,測試不會紅。
- **SAME 那處影響較小:** 它只匯入 `os` 與 `sys`,這兩個在直譯器啟動時就已載入。
- **修補本身要擋的錯:** 同名 `fcntl.py` 讓上鎖變空操作,這條有測試守住。

## F2 (與本次修補無關的舊寫法)看門狗讀健康檔的 python 仍會從目前目錄找模組

severity: minor
blocking: 否
引句:「python3 -c "import json,sys; json.load(open(sys.argv[1]))" "$tmp" 2>/dev/null」
依據: repro: 在放有假 `json.py` 的目錄裡,用 `/bin/bash <clone>/governance/wrapper-watchdog.sh` 跑看門狗(`HOME` 指到假目錄,`osascript` 換替身)
```
每日治理 wrapper 的健康狀態檔讀不動(…/.daily-governance-health.json)——看不出它跑了沒。
rc=0
HIT:
json          ← 目前目錄的假 json.py 被執行
```
- **攻擊路徑:**
  - 誰:能讓使用者的某個目錄裡出現 `json.py` 的人,例如下載來的專案。
  - 從哪裡:使用者人在那個目錄,手動執行看門狗或每日治理。
  - 送什麼:一支 `json.py`。
  - 拿到什麼:以使用者身分執行任意碼,看門狗的判定也會被帶歪。
- **同類位置:** `wrapper-watchdog.sh` 的 `read_health`、`awake_sec`、`secs_since_local`、`wrapper_log_last_finish`,以及 `daily-governance.sh` 的 `write_health`。我只實跑了 `read_health` 這一條。
- **為何只列 minor:**
  - 兩支排程的 plist 都把工作目錄固定在 repo 的 `governance/`,排程路徑碰不到這件事。
  - 要手動在不可信目錄裡執行才會成立。
  - 這些行不在本次修補內,上鎖路徑也不受影響。

## 三類逐項

- **①提示注入:** 已看,無。鎖檔內容讀回來只收十進位數字才使用。看門狗的訊息只進紀錄檔與桌面通知(`osascript` 用參數傳),這次改的路徑沒有送進 AI 派工詞。
- **②讀寫與執行越界:** 除 F2 外沒有。
  - `eval` 開、關描述子用的是腳本內固定的 7、8、9,`RUN_LOCK_FD` 在載入時重設。
  - 錯誤訊息裡的 `rm -rf` 與 `lsof --` 路徑有單引號跳脫。
  - `save_state` 的暫存檔與目的檔都在 repo 的 `governance/` 內;能在那裡預先擺捷徑的人本來就能改腳本。
  - 新增內容沒看到密鑰、新信箱或前雇主專案名。這一項是用正規式掃修補差異加人工看程式段,秘密掃描工具本身是關的(證據包標「沒檢查」)。
- **③非刻意繞過守衛:** 已看,無新發現。殘留的 `PYTHON*` 環境變數與目前目錄的同名檔,對上鎖已經無效。

## 證據與表態

- `E0f0c12916df8`(infra-path)、`E728cef645aee`(infra-portable):資安面沒看到可利用處。
- `Efaccb9a9035f`(infra-pid):表態寫「不殺任何程序」,但本次修補的 `_RUN_LOCK_LIST_PY` 在逾時時會 `p.kill()`。它殺的只是自己開的 `lsof` 子程序,用 `Popen` 物件指定,沒有殺錯對象的風險。只是表態那句話(記在修補前的 f606dd71)已不完全符合現況。
- `Ee7b33540dd88`、`E2bc78de5c852`、`Ec50b47d9a1e0`:不屬資安面,沒有評。

## 清理

- 我的 `/tmp/lumos-seat-work/code-run-lock/資安-sonnet` 已刪。
- 拿掉 `-I` 讓測試變紅時,測試執行器在那層之外留了一個現場:`/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-ra61ewxg`。這是我這次跑出來的,因派工詞限定只能刪自己那一層,我沒有動它,請編排者刪除。
- repo 內我沒有改任何檔。

總結:兩條都屬縱深防禦層級,不擋放行。

claude-sonnet-5-6
