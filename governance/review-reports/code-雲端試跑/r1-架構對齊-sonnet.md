severity: major

## F1 — 自造一支跑 git 的包裝,沒有逾時
severity: major
blocking: 是
引句:「r = subprocess.run(["git", "-C", str(root), *args], input=data, capture_output=True, check=False, env={**os.environ, **(env or {})})」
依據: repro: 把 PATH 上的 git 換成 `exec sleep 4`,分別叫主程式的 `_lens_git(..., timeout=1)` 與 `cloud_run.git`
```
_lens_git: None 1 秒
cloud_run.git: 沒有上限,等了 4 秒
```
- **差在哪:** 主程式的 `_lens_git`(`scripts/lumos:95059`)已支援 env、data、binary,並帶逾時。它的說明寫明「不另寫第三個 git 包裝」。
- **這份怎麼做:** `scripts/cloud_run.py:80` 另寫 `git()`,沒有任何時間上限。這支工具本來就載入了主程式。`known_tests`、`_prepare_subject`、`scan` 裡讀 email 那三處,還繞過自己的包裝直接叫 `subprocess.run`。
- **後果:** git 卡住時工具一直等。雲端那一半的 41 分鐘停手時限也管不到套差異那幾步。
- **最小修法:** `git()` 改成呼叫 `lumos._lens_git(..., binary=True, data=..., env=...)`,外層只保留「失敗丟 Stop」。

## F2 — 暫存索引沒帶主程式那組關掛鉤的 `-c` 參數
severity: major
blocking: 是
引句:「yield {"GIT_INDEX_FILE": str(idx)}」
依據: repro: 暫存 repo 裝一支 `post-index-change` 掛鉤,叫 `cr.diff_tree(repo, "HEAD", [])`
```
暫存索引觸發掛鉤: /var/folders/.../T/cloud-run-n624g52w/index
/var/folders/.../T/cloud-run-n624g52w/index
```
- **差在哪:** 主程式對暫存索引的做法是每個 git 呼叫都帶 `_git_untrusted_c()`(`scripts/lumos:54040`)。這組參數是 `core.fsmonitor=false`、`core.hooksPath=/dev/null`、`diff.external=`。`_spec_freeze_build`(`scripts/lumos:98404` 起)就是這樣做,註解寫明指向暫存索引時 `read-tree`、`update-index` 會跑掛鉤。
- **這份怎麼做:** `_own_index` 底下的 `add`、`read-tree`、`update-index`、`reset` 全部不帶。
- **後果:** 使用者 repo 的掛鉤被拿著暫存索引叫起來。
- **最小修法:** `_own_index` 底下的 git 呼叫前面加 `*lumos._git_untrusted_c()`。

## F3 — 自造原子寫檔,暫存檔名固定
severity: major
blocking: 是
引句:「tmp = path.with_name(path.name + ".tmp")」
依據: repro: 兩個程序對同一路徑各呼叫 400 次 `cr._write_json`
```
同一路徑兩個程序同寫,噴 OSError 次數: [86, 92]
```
- **差在哪:** 主程式有 `_write_bytes_atomic`(`scripts/lumos:41695`)與 `_write_lf`(`:41672`)。暫存檔名帶 pid 與 uuid、用 O_EXCL 建、例外時刪暫存檔。`_write_lf` 的說明寫明固定暫存檔名踩過同一個症狀。
- **後果:** 兩個會談同時 `wait` 同一個編號時,寫 `<編號>-result.json` 會丟未接住的例外。
- **最小修法:** 本機端直接用 `lumos._write_lf`。雲端那一半從 `tool/scripts/lumos` 同樣載入得到。

## F4 — 耗時表另寫一套讀法,比主程式鬆
severity: major
blocking: 是
引句:「table = json.loads((root / DURATIONS).read_bytes())["tests"]」
依據: repro: 耗時表放 `{"version":1,"tests":{"t_a":-100000}}`,兩邊各讀一次
```
主程式:拒收 t_a 的秒數不是非負的有限數字:-100000
cloud_run:收下,估不出的= []
```
- **差在哪:** `_read_durations_table`(`scripts/lumos:94750`)的說明寫明,測試執行器與刷新指令共用這一支,因為原本兩邊各寫一套、嚴格度不同。這份是第三套。
- **後果:** 壞表(負數、NaN)會讓「一台跑不跑得完」的檢查放行。
- **最小修法:** 改叫 `lumos._read_durations_table(root / DURATIONS)`。`ValueError` 與表不存在時當成估不出。`build` 要能拿到 `lumos`。

## F5 — 自己收程序群組,中斷時沒收
severity: major
blocking: 是
引句:「os.killpg(p.pid, signal.SIGKILL)」
依據: repro: 假的 `test_lumos.py` 睡 30 秒,子程序裡叫 `cr._run_step`,再對它送 SIGINT
```
中斷工具後,測試子程序仍活著:是
```
- **差在哪:** 主程式收群組用 `_kill_proc_group`(`scripts/lumos:35884`)。`_lint_wait`(`:59109` 起)在 `except BaseException` 也收整組。
- **這份怎麼做:** 直接叫 `os.killpg`,而且只在正常走完等待那條路。`finally` 只刪暫存目錄。
- **後果:** 測試開在新 session,終端的 Ctrl-C 到不了它,會留下孤兒程序,它的暫存目錄同時被刪掉。這條主要走雲端機器,我的重現是直接叫函式。
- **最小修法:** 把開程序到收程序整段包在 `try/finally`,用 `lumos._kill_proc_group(p)` 收。

## F6 — 流程檔用自己的正規式讀
severity: minor
blocking: 否
引句:「row = re.search(r"^\s*shards: \[(.*)\]\s*$", text, re.MULTILINE)」
依據: file: `scripts/ci_all_green.py:31`
- **差在哪:** 同層工具讀流程檔明寫「用主程式那一份,不另寫」(`_ci_split_jobs`,`scripts/lumos:86436`)。
- **這份怎麼做:** 對整個檔找 `shards:` 與 `SHARD_TOTAL`,沒有先限定在 `shards` 工作內。
- **備註:** 主程式沒有取矩陣值的函式,正規式本身省不掉。
- **最小修法:** 先用 `_ci_split_jobs` 取出 `shards` 工作的內容行,再比對。

## F7 — 「擋下」訊息沒過清字元那一層
severity: minor
blocking: 否
引句:「print(f"{e.label}:{e}", file=sys.stderr)」
依據: file: `scripts/lumos:28656`
- **差在哪:** 主程式的 `_say_block` 把「擋下:」訊息一律過 `_out_clean`。
- **這份怎麼做:** `show` 與 `report` 有清,但 `Stop` 訊息沒清。它帶檔名(`judge_scan` 的命中位置)、git 的 stderr 與 gh 的錯誤。
- **最小修法:** `main` 印之前過 `_out_clean`。

## F8 — gh 回傳 `None` 被當成功 ⚠
severity: minor
blocking: 否
引句:「if rc is not None and rc != 0:」
依據: file: `scripts/lumos:91987`
- **差在哪:** 主程式的慣例是 `if rc is None or rc != 0` 視為失敗。`rc` 是 `None` 代表 gh 不在或逾時。
- **這份怎麼做:** 照樣往下等結果。可能是故意的(逾時時請求或許已送到),但沒寫原因。
- **最小修法:** 補一句理由,並把 `err` 印出來。

## 三問

**1. 分層與依賴方向:沒有不對齊。**
- 載入主程式的 `_load_lumos` 寫法,跟 `scripts/ci_all_green.py:31`、`scripts/push_queue.py:39` 一致。
- 叫 `_ci_gh`、`_out_clean` 這類底線函式,同層已有先例(`ci_all_green.read_jobs` 叫 `_ci_workflow_texts`、`_ci_split_jobs`)。
- 秘密掃描走命令列 `secret-scan --json`,是公開介面,不算跨層直呼。
- 主程式沒有反過來依賴這支工具。

**2. 命名、錯誤處理、離開碼、訊息:大致對齊。**
- 離開碼 0/1/2 與「擋下:」字首,跟 `scripts/lumos:72336` 一帶的用法一致。
- `--even-if-off` 的 `dest="ss_even"` 沿用 `ss_` 前綴(`scripts/lumos:118320`)。
- 不一致的只有 F7、F8。

**3. 第二種做法:有。**
- F1 到 F6:跑 git、暫存索引、原子寫檔、耗時表、收程序群組、讀流程檔。
- 對齊的部分:解析 gh 輸出(經 `_ci_gh`)、秘密掃描的呼叫、清控制字元的主要路徑。
- 壓縮編碼:只看到主程式有卷證用的 `lzma`(`scripts/lumos:48735`),沒看到可沿用的傳輸打包函式。
- 裁定過的兩處沒有列。

這次派工沒有附固定席筆記或證據包,所以沒有逐條回答的項目。

重現用的臨時檔都放在指定的席位目錄,跑完已刪。repo 沒有改動。

不對齊共 8 條,其中 major 5 條
共 8 條,blocking 5 條
