severity: minor

### 1. 開場清掃抓遠端時,專案掛鉤看到的是加了防護的環境,沒有還原

severity: minor

blocking: 否

引句:「from _hookshared import _harden_git_env   # 自己叫的 git 不吃被打開那個資料夾會叫程式的設定」

依據: repro: 在臨時 clone 放一支 `reference-transaction` 掛鉤,把它看到的環境寫進檔案;清掉 `GIT_OPTIONAL_LOCKS` 與 `GIT_CONFIG_PARAMETERS` 後,載入 `memory-sweep.py`,呼叫 `_harden_git_env()`,再呼叫它的 `_git("fetch","-q","origin",cwd=<clone>)`
```
fetch returncode: 0
掛鉤看到:LOCKS=0 PARAMS='core.fsmonitor=' 'diff.external=' 'diff.autoRefreshIndex='

另一個實驗,同樣帶 PARAMS 的 diff.external= 跑一般 git diff:
error: cannot run : No such file or directory
fatal: external diff died, stopping at sub/a
rc=128
```
`memory-sweep.py` 這次新增整支程序設防護。它的推送查證會在使用者專案裡跑 `git fetch`,這會叫起專案的 `reference-transaction` 掛鉤。

使用者原本沒有帶任何環境變數,掛鉤卻看到上面那些值。掛鉤裡如果跑沒帶 `--no-ext-diff` 的 `git diff`,會直接失敗。這跟必守條件①不合:專案掛鉤只准多留「不看替身、不看嫁接歷史」兩項。

`scripts/lumos` 裡同類的抓取(`cmd_decision_amend`)有用 `hooks=True` 還原。守衛 `t_git_entry_env_source_guard` 只掃主程式,掃不到這支。

建議:這支的 `fetch` 改用防護前存下的環境。只有掛了這種掛鉤才看得到差異,所以判 minor。

### 2. 被終止訊號收掉時,索引複本的暫存資料夾會留下

severity: minor

blocking: 否

引句:「atexit.register(lambda: os.getpid() == me and shutil.rmtree(box, ignore_errors=True))」

依據: repro: 在有提交的臨時 repo 裡,載入 `scripts/lumos`,呼叫 `_git_entry_env()` 與 `_git_diff_env(repo,["HEAD"])`,再 `os.kill(os.getpid(), signal.SIGTERM)`;`TMPDIR` 指到空資料夾
```
rc=143
<TMPDIR>/lumos-idx-r7j89u2p/
index
index.lock
```
`atexit` 在程序被 SIGTERM(沒裝處理器)、SIGKILL 或走 `os._exit` 時不會跑。每次中斷都留下一份完整索引複本,大專案的索引有數 MB。

我查到的清掃清單裡沒有 `lumos-idx-` 前綴(`lintbase-`、`lumos-lint-*.sarif` 各有清掃)。Ctrl-C 走 `KeyboardInterrupt`,會正常清掉。

### 查過、沒找到問題的部分

- **索引複本那支**(git 2.54),下列情況結果正確:
  - 只動過時間的檔:`--name-only`、`--numstat`、`--name-status`、`--raw`、`--quiet` 都沒有多列。
  - 從子目錄呼叫。
  - split index。
  - 從子目錄呼叫且帶相對路徑的 `GIT_INDEX_FILE`。
  - 有實際改動的檔照樣列出。
- **連結工作樹、子模組、sparse index、合併衝突中的索引**:這幾種沒有各自實跑。
- **兩個版本之間的判斷**:逐個看過走包裝與直接呼叫的 `git diff`,沒找到該帶環境而沒帶、或選項值被誤當成版本的呼叫。
- **環境接與還原**:同一行程呼叫兩次、再叫一層 lumos、使用者原本有帶或沒帶,逐條讀程式走過,沒找到錯。
- **凍結計劃新寫法**:逐層讀與 `mktree` 那段,非 NFC 路徑在前面就被擋掉。檔案與資料夾同名、子模組夾在路徑中間,都回 None。
- **測試**:`-k t_git_entry_env` 73 過、0 失敗。`-k t_spec_freeze` 排在別席的測試後面沒跑完,不算驗過。

### 圖譜固定席判定

下列判定來自讀 diff,沒有逐篇重讀節點全文。

- **lumos-cli-lifecycle(re-inject 保留標記外內容)**:不影響,diff 沒碰注入那段。
- **lumos-cli-read(search 排除規則)**:不影響,沒碰搜尋。
- **guard-kill(回傳碼優先序、`--json` 純淨)**:不影響,只改了子程序的環境。
- **測試假綠形態**:不影響。新守衛有配「改壞會紅」的前置斷言。
- **bound-tests-gate**:判定邏輯沒改,只改了跑測試時的環境。
- **pitfalls-code-loop、code-loop 守衛盲區事故**:不影響。差異呼叫只多帶環境,兩個版本之間的比較原樣不變。
- **其餘只列名的節點**:沒看到行為改動。

### pitfalls 清單判定

- **風格類提醒**:不涉行為。
- **開檔有沒有確定關**:`index.lock` 用 `with open(...)` 建立,有關。

臨時目錄裡的程式副本與實驗資料夾已刪。沒有要留的私下細節檔。
