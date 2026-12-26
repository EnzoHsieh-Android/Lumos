severity: major

### 1 登記表分檔另寫了一套載入法,沒走共用的載入函式
severity: major
blocking: 是
依據: 專案已有共用的分檔載入 `_load_hook_file`。它關掉 bytecode、檔案不在或匯入失敗時回一句原因,註解寫明載入「只有一種做法」,而且是前一次架構審因為有人另組一套才收斂的。不只掛鉤檔在用,規則包自檢程式 `check.py` 也走它。新的 `_new_project_module` 自己呼叫 `spec_from_file_location`,沒關 bytecode,匯入失敗會直接噴 traceback。我在臨時複本跑一次 `lumos enforcement`,`scripts/__pycache__/` 就多出 `new_project.cpython-314.pyc`,而共用函式正是為了避免這件事。計劃第 76 行寫的是「用既有載入分檔的同一種做法載它」,實作跟它不一致。
引句:「spec = importlib.util.spec_from_file_location("lumos_new_project", p)」
file: `scripts/lumos:48012`
file: `scripts/lumos:51969`

### 2 列雲端檢查檔另寫了兩份,沒用既有的 `_ci_config_paths`
severity: major
blocking: 是
依據: `_ci_config_paths(root, github_only=True)` 已經負責列出 `.github/workflows/` 的 yml/yaml。它會略過解析後落在 repo 外的符號連結,現有的 doctor 檢查都經它讀。這次總表的 `_ci_state` 和拆除時的 `_deinit_say_ci` 各自用 `glob("*.y*ml")` 重列一次,兩份都沒有「不得指到 repo 外」這道判斷,接手的人要在三種列法之間猜。`_deinit_say_ci` 就在主程式裡,可以直接呼叫;登記表那邊照它自己的規矩由 core 交進去。
引句:「names = sorted(p.name for p in d.glob("*.y*ml")) if d.is_dir() else []」
file: `scripts/lumos:53603`
file: `scripts/lumos:44621`
file: `scripts/new_project.py:326`

### 3 本機帳的切行解析重寫了一份
severity: minor
blocking: 否
依據: 帳檔的切行與壞行處理已有共用的 `_drift_jsonl_iter`。`_local_events_tail` 讀完檔尾後自己逐行 `loads`,只接 `ValueError`,少了共用版接的 `RecursionError`。只讀檔尾是新需求,但拿到位元組之後可以直接交給共用版。專案裡仍有別處自己逐行解析,所以列 minor。
引句:「for ln in raw.split(b"\n"):」
file: `scripts/lumos:48024`
file: `scripts/lumos:83337`

### 4 工具檔指紋清單的讀法跟既有讀者不同
severity: minor
blocking: 否
依據: 既有讀者要求 `files` 欄是物件,否則當成讀不懂。`_toolkit_problems` 在缺 `files` 時退回拿整份最外層當清單,同一個檔兩處認的格式不一樣。
引句:「want = {k: v for k, v in (files.get("files") or files).items() if k in _VENDORED_ALL}」
file: `scripts/lumos:48046`
file: `scripts/lumos:45427`

### 5 登記表裡另包了一個 git 呼叫 ⚠
severity: minor
blocking: 否
依據: 主程式有共用的 `_lens_git`,它處理逾時、參數含 NUL、檔名轉義;它的說明寫過「不另寫第三個 git 包裝」。`_blobs_now` 在分檔裡自定義 `git()`,沒經 core 拿共用版,也跟這支檔開頭說的「不自己重寫一份」不合。⚠ 主程式與鄰居腳本裡直接呼叫 `subprocess` 跑 git 的地方也很多,鄰居本身不一致,要不要升級請編排者判。
引句:「return subprocess.run(["git", "-C", str(self.root), *a], capture_output=True, text=True, errors="replace", timeout=5, check=False)」
file: `scripts/new_project.py:200`
file: `scripts/lumos:95294`

### 6 推送編號的讀法有兩份
severity: minor
blocking: 否
依據: `_gate_event_build` 已經讀 `LUMOS_PUSH_ATTEMPT` 並截 64 字。新的 `_push_mark` 又寫一次同樣的讀取與截斷,兩邊沒有互相呼叫,日後改格式要改兩處。
引句:「att = os.environ.get("LUMOS_PUSH_ATTEMPT", "").strip()[:64]」
file: `scripts/lumos:1955`
file: `scripts/lumos:1976`

## 三問

**1. 分層與依賴方向:對齊,有一點標 ⚠**
- 依賴是單向的:主程式載 `scripts/new_project.py`,分檔不回頭載主程式,沒看到跨層直呼。
- 新的寫入紀錄走既有的 `_gate_event_or_warn`(`scripts/lumos:20083`、`77345`、`115004`),新閘名也登記在 `_KNOWN_GATES`。
- ⚠ 主程式用 `SimpleNamespace` 把函式交給分檔(`scripts/lumos:48090`),專案裡沒有「分檔要用主程式函式」的同型先例。最接近的 `scripts/push_queue.py:40` 是反方向,由分檔載入主程式。這是計劃明寫的選擇,我不列發現,交編排者判。

**2. 命名與錯誤處理:大致對齊**
- 函式前綴、「擋下:」開頭的訊息、`⚠`/`✓` 輸出、判不出時明講,都跟鄰居一致。
- 不一致的是分檔匯入失敗沒轉成一句原因(併入第 1 條),以及帳檔解析少接一種例外(第 3 條)。

**3. 第二種做法:不對齊**
- 第 1、2 條是 major:分檔載入、列雲端檢查檔。
- 第 3 到 6 條是小型重寫,列 minor。

**表態記錄:** 這次沒有 `status=tension` 的題,沒有四欄要查。

**不對齊共 6 條,其中 major 2 條。**

## 收尾沒做完的一件事
- **我的臨時目錄沒刪掉。** 照指定的整行指令執行時,被內建的刪除保險絲擋下,因為它要刪的是本席的工作目錄,需要人明確批准。我沒有重試或改寫指令繞過。
- 裡面是 repo 的共享複本、一個空的測試專案和假的家目錄,請編排者或使用者代刪:

```
rm -rf /tmp/lumos-seat-work/code-開新專案一次帶齊檢查/架構對齊-sonnet
```
