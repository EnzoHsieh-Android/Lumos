severity: minor

### 1. 兩處說明「安裝/拆除了什麼」的文字沒跟著改

severity: minor

blocking: 否

引句:「p = sub.add_parser("install", help="裝全域指令 ~/.local/bin/lumos(只讀不寫的查詢用編好的主程式,較快;Windows 不變)")」

依據: file: `scripts/lumos:120914`

這次只改了 argparse 的 help。
- `scripts/lumos:120914` 那張指令說明表的 `install` 仍寫「symlink 到 ~/.local/bin」。
- `scripts/lumos:45134` 的 teardown 確認清單會列出機器全域要拆的每一樣,但沒有列入口檔和 `~/.cache/lumos/build/`。teardown 走 `cmd_uninstall`,這兩樣實際上會被刪。

### 2. 啟動檔跨模組叫底線開頭的私有名稱

severity: minor

blocking: 否

引句:「sys.modules["runpy"] = shared["_Runpy"](code, main)」

依據: file: `scripts/lumos:121186`

`scripts/query_launch.py:141` 叫 `shared["_pick"]`,`:217` 叫 `shared["_Runpy"]`。主程式跨配套模組用的是公開名稱,例如 `_evidence_module().Tree` 和 `.Unavailable`,排隊程式則是 `queue`。

同一份 diff 把新抽出的共用函式取名 `compiled`(公開),`_pick` 和 `_Runpy` 卻保留底線。只讀 `shared_build.py` 的人會以為這兩支可以隨意改。檔頭有一句註記提到它們被共用,但名稱本身看不出來。

### 3. 換捷徑失敗時暫存捷徑留著

severity: minor

blocking: 否

引句:「tmp = link.with_name(f"{link.name}.{os.getpid()}.tmp")」

依據: repro: 把 HOME 指到臨時目錄,載入 `scripts/lumos`,讓 `os.replace` 失敗(目標是一個資料夾)

```
m._swap_symlink(d/"lumos", Path("/x"))   # d/"lumos" 是資料夾
IsADirectoryError
['lumos', 'lumos.93486.tmp']
```

同檔的原子寫入 `_write_bytes_atomic`(`scripts/lumos:42176`)遇到任何例外都會刪掉暫存檔再往上丟。`_swap_symlink`(`scripts/lumos:44880` 附近)沒有這一段。下次重跑時 pid 不同,舊暫存不會被清掉。上面是直接呼叫重現的,正常安裝流程裡 `os.replace` 失敗很少見。

### 4. 啟動檔在主程式裡是就地寫一段載入碼(⚠ 鄰居本身有兩種寫法,交編排者)

severity: minor

blocking: 否

引句:「exec(compile(launch.read_bytes(), str(launch), "exec"), space)   # 不走一般匯入:不在 scripts/ 留快取檔」

依據: file: `scripts/lumos:52542`

主程式載入旁邊的腳本,現有兩支共用函式:
- `_load_hook_file`(`:52542`):排隊程式、線上檢查總結都走它。它關掉 bytecode,失敗時回傳一句原因。我實測它載得動 `query_launch.py`。
- `_sibling_module`(`:121157`):從位元組當場編,但要求傳入內容指紋。

`_install_entry`(`:44866`)另外寫了第三段。它不直接用 `_load_hook_file` 有理由:計劃要求啟動檔一律從原始碼編,而一般匯入可能讀到舊的 `__pycache__`。`_sibling_module` 又需要指紋。所以我沒有判成「第二種做法」。

### 5. 啟動檔建資料夾後收權限的寫法跟主程式不同

severity: minor

blocking: 否

引句:「os.chmod(cur, 0o700)        # mkdir 給的權限會被 umask 遮掉」

依據: file: `scripts/lumos:99764`

主程式的 `_mkdir_trusted_under_home` 經 `_mkdir_private_layer` 用 `_chmod_no_follow` 收權限。那支函式的說明寫明為什麼不直接用 `os.chmod`(會跟著捷徑走)。`trusted_box`(`scripts/query_launch.py:104`)的說明寫「判準相同」,判準確實相同,但收權限用的是會跟著捷徑走的 `os.chmod`。兩者收權限失敗時的處理也不同:主程式忽略錯誤,啟動檔回傳 None。刻意搶換不在威脅模型內,所以只記一致性。

### 三問

**1. 分層與依賴方向:對齊。**
- 六支掛鉤把入口檔解回原檔,改動是逐字相同的複本,沿用既有「掛鉤各帶一份 `_trusted_lumos`」的寫法。
- 安裝與解除安裝仍在 `cmd_install`、`cmd_uninstall`。
- 正式查詢路徑現在依賴原本只給測試用的 `shared_build.py`。計劃有寫明,兩支檔的說明也改了,兩支都在簽章清單(`scripts/lumos:48796` 起的 `ANCHOR_FILES`)。
- 我沒看到跨層直呼。

**2. 命名與錯誤處理:大致對齊,有上面第 2、3、5 條。**
- `# lumos-managed: entry` 沿用既有的「自己裝的檔」標記(`_SKILL_MARKER`、`_CODEX_AGENT_MARK`,`scripts/lumos:47646`、`:47769`)。
- ⚠、✗、✓ 與離開碼 2 的用法跟 `cmd_install` 一致。
- 刪快取前先過 `_trusted_private_dir`,跟 `_home_cache_evict` 一致。

**3. 第二種做法:沒有達到 major 的。**
- 入口檔寫入沿用 `_write_bytes_atomic`,只加了 `mode` 參數,沒有另寫一套。
- `trusted_box`、`_save` 是第二份可信檢查和快取寫入。原因是主程式還沒載入、叫不到,計劃有寫明,`t_query_launch_trust_matches_main` 比對主程式、掛鉤、啟動檔三邊的答案。
- 就地載入啟動檔見第 4 條(⚠)。

**表態記錄 `py-memory` 的張力題:** 既有寫法確實是 `_pick` 整份讀進記憶體。這次的做法跟宣稱一致:`_find` 先看大小,超過 `_MAX`(64 MB)就不讀。沒有查到假的。

不對齊共 5 條,其中 major 0 條。
