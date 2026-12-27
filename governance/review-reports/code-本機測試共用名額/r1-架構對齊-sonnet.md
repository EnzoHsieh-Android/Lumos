severity: major

**1. 分層與依賴方向**

放的層大致跟鄰居一樣。排隊邏輯留在 `scripts/push_queue.py`,家目錄信任檢查、開檔、寫 jsonl 都借主程式那一份(`_mkdir_trusted_under_home`、`_regular_own_fd`、`_home_cache_append_line`),沒有另寫。這跟 `scripts/cloud_run.py:70-78` 借主程式的寫法一致。

新增的方向是主程式 `_TestSlot` 反過來載入 `push_queue`,而 `push_queue` 又會再載入一份主程式。不對齊的地方見 A1、A4。

**2. 命名與錯誤處理**

常數 `HEAVY`/`LONG`/`SHORT`/`SLOT_FILES`、私有 `_Line`、公開 `Grant`/`queue`,命名跟原檔一致。`events.jsonl` 走共用的追加寫入,跟 `scripts/test_lumos.py:773` 一致。`_BtReasons.queued` 沿用「掛旁路字典、不改函式簽名」的既有做法,對照 `scripts/lumos:103024` 的 `module_runs`。錯誤處理有一處不一致,見 A2。

**3. 第二種做法**

有一處載入隔壁腳本沒走共用函式(A1),另有一處工具鏈本體判別是手寫的(A3)。鎖沿用 `flock`。票檔「暫存名上鎖後改名」是因為要先上鎖才能露面,既有的快取原子寫入做不到這件事,不算第二種做法。

---

**A1. `_TestSlot` 自己寫一段載入隔壁腳本的程式**

主程式已有共用的 `_load_hook_file`。它會關掉 bytecode、檢查必備函式、把匯入失敗變成一句原因,說明裡寫明「同一支檔裡載入掛鉤檔只有一種做法」。規則包自檢、新專案登記表、收工解析器、spec-freeze 都走它。新碼直接用 `spec_from_file_location` 加 `exec_module`,這三件事都沒有,也會在 `scripts/` 留下 `__pycache__`。

⚠ 交編排者兩點:`push_queue.py` 嚴格說不是「掛鉤檔」;`scripts/test_lumos.py` 原本就有的 `_load_push_queue` 也是直接載入。但主程式內部的慣例是走共用函式。

severity: major
blocking: 是
依據: file: `scripts/lumos:52248`
引句:「spec = importlib.util.spec_from_file_location("push_queue", prog)」

**A2. 排隊程式壞掉時,主程式這條路沒有接住例外**

執行器那條路包了 `try/except`,印「排隊程式跑不起來」後照常跑,`scripts/push_queue.py` 開頭也寫明排隊壞掉只印原因。`_TestSlot` 的載入和 `q.queue` 都沒有保護。`push_queue.py` 有語法錯或丟例外時,殺傷力驗證與合約測試閘會直接噴 traceback。

severity: minor
blocking: 否
依據: file: `scripts/test_lumos.py:817`
引句:「self._grant = q.queue(what, q.LONG, want)」

**A3. 工具鏈本體的判別是手寫的,沒用 `_is_toolchain_repo`**

主程式已有 `_is_toolchain_repo(root)`,判別鍵是 `skills/lumos-project-notes/SKILL.md`,很多呼叫端都用它。新碼改成判「資料夾存在」,再加 `scripts/test_lumos.py` 是否存在。後面這個條件可以保留,前半段應呼叫既有函式。

⚠ 同檔也有用資料夾判別的舊例(`scripts/lumos:304`、`scripts/lumos:52291`),不過那兩處判的是「這支程式自己的位置」,不是目標 repo。照錨點「既有已有同功能」可以算 major,我因有舊例列 minor,請編排者裁。

severity: minor
blocking: 否
依據: file: `scripts/lumos:45758`
引句:「(root / "skills" / "lumos-project-notes").is_dir() and (root / "scripts" / "test_lumos.py").is_file()):」

**A4. 主程式呼叫 `queue` 時沒給 `load_lumos`,自己又載入自己一次**

這次新增的參數就是給「呼叫端已經有載入主程式的方法」用的,執行器有傳(`scripts/test_lumos.py:816`)。主程式沒傳,所以 `push_queue` 會在主程式裡把 `scripts/lumos` 再載成第二個模組。兩個呼叫端用法不一致,也讓依賴繞成「主程式 → 排隊 → 另一份主程式」。

severity: minor
blocking: 否
依據: file: `scripts/push_queue.py:315`
引句:「load_lumos:呼叫端已經有載入主程式的方法就給(載一次約 0.3 秒,不重載)」

---

不對齊共 4 條,其中 major 1 條。

本次只讀檔,沒跑測試,沒建任何臨時目錄或程序。
