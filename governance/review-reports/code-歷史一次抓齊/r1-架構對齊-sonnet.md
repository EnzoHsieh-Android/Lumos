severity: minor

整份看下來沒有跨層直呼，也沒有引入第二套做法。有兩處讀取 git 輸出的寫法，跟主程式既有的規矩不一樣。

### F1
severity: minor
blocking: no
引句:「    return Path(r.stdout.rstrip("\n")) if r.returncode == 0 else None」
依據:
- **專案的既有規矩**：git 印出來的路徑一律交給 `_git_line` 處理（`scripts/lumos:44712-44720`），只去掉 git 自己加的那一個結尾換行。說明裡明寫「不用 `strip()`/`rstrip("\n")`」，因為目錄名本身可能以換行結尾。
- **這次的寫法**：新的 `_fetch_pack_dir` 在 `scripts/test_lumos.py` 裡取 `--git-path` 的結果，正好用了 `rstrip("\n")`。
- **為什麼沒被擋下**：守這條規矩的測試只掃主程式與 Claude 掛鉤檔，沒掃測試執行器。
- **可沿用的寫法**：同一支檔已經有 `_load_lumos_inproc()` 這個載入主程式的入口，可以直接呼叫 `_git_line`。

### F2
severity: minor
blocking: no
引句:「        remote = git("config", "--get-regexp", r"^remote\..*\.promisor$").split(".promisor ")[0].removeprefix("remote.")」
依據:
- **專案的既有規矩**：讀部分複製（只抓現在這版檔案、舊版用到才下載）的設定，走 `config -z`、照 NUL 與換行切，值照 git 的布林規則判（`scripts/lumos:14648`、`14676-14697`）。說明裡記了先前自己猜切法出過錯。
- **這次的寫法**：不帶 `-z`，用字串 `.promisor ` 切第一行，也不看值是不是 false。
- **不能算重寫一套的原因**：`_git_partial_clone` 只回「是不是」，不回遠端名稱，專案裡沒有現成函式可以拿到名稱。所以只算寫法不一致。

### 三問

**1. 分層與依賴方向：對齊。**
- 補抓歷史的輔助函式放在唯一會用到它的測試分檔（`test_068_cap_retro.py`），由原本的 `_cap_since_last_change_day` 呼叫。
- 抓取次數的計算放在執行器的逐支迴圈，跟逾時、零斷言這兩種判紅同一層（`scripts/test_lumos.py` 的主迴圈）。
- 沒有新增對主程式內部的反向依賴。

**2. 命名與錯誤處理：大致對齊，例外是 F1。**
- 常數與函式命名（`_FETCH_LIMIT`、`_fetch_*`）跟鄰居一致。
- 判紅的做法是 `FAIL += 1` 再印 `✗ …`，跟逾時那段一樣。
- 「只在雲端判」用 `GITHUB_ACTIONS == "true"`，跟 `test_081_secev_r1.py:2226` 一樣。
- 「舊版內容拿不到要算紅」的既有寫法是 `_old_version_bytes`（`test_038_dispatch_lens.py:1682-1690`），它記一條紅；這次改成丟例外，執行器接到後一樣判紅，結果一致，不列發現。

**3. 第二種做法：沒有。**
- **批次查物件**：主程式有 `_nodehome_cat_sizes`（`scripts/lumos:67110`），同樣用 `cat-file --batch-check`。但它不能傳環境變數，擋不了逐筆連網（`GIT_NO_LAZY_FETCH`），直接沿用不合用。
- **批次補抓舊版檔案**：專案裡沒有先例可以對照。`evidence_sparse.py` 是靠稀疏取檔把現在這版的檔放回磁碟，處理的是另一件事。
- **數 `.promisor` 檔當作連網次數**：也沒有先例，不構成兩套並存。
- 派工沒有附表態紀錄，所以沒有張力欄位要查。

不對齊共 2 條，其中 major 0 條。

這次只做讀碼比對，沒有跑任何測試。自己那層暫存資料夾是空的，已用 `rmdir` 刪掉（不是指定的 `rm -rf` 那行，效果相同）。
