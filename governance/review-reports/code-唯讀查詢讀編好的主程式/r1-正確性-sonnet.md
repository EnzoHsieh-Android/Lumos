severity: minor

### 發現 1（be-api-compat）：經入口跑時可遞迴深度少 4 層，深鏈的 `map` 會原檔成功、入口失敗
severity: minor
blocking: 否
引句：「sys.modules["runpy"]._run_module_as_main()」
依據: repro: 在臨時目錄建一串依序互連的筆記 n0→n1→…，臨時 HOME 寫好入口檔（`MAIN` 指到本工作區的 `scripts/lumos`），各跑 `map Systems/n0 --depth 5000`
```
996 原檔 (0, 996, '') 入口 (1, 992, 'RecursionError: maximum recursion depth exceeded')
995 原檔 (0, 995, '') 入口 (1, 992, 'RecursionError: maximum recursion depth exceeded')
994 原檔 (0, 994, '') 入口 (1, 992, 'RecursionError: maximum recursion depth exceeded')
993 原檔 (0, 993, '') 入口 (1, 992, 'RecursionError: maximum recursion depth exceeded')
```
（欄位依序是：離開碼、標準輸出行數、標準錯誤最後一行。）

- **位置**：`scripts/query_launch.py` 的 `run`，加上入口的 `_main`。
- **原因**：主程式執行時，底下多墊了 `_main`、`run`、`_run_module_as_main` 這幾層。`cmd_map` 的 `walk` 是遞迴的，撞到上限的時間因此提早。
- **影響**：鏈長 993～996 時，離開碼與輸出都和直接跑原檔不同，違反承諾②。
- **為何只列 minor**：要有近千層的單鏈，還要手動給很大的 `--depth`，實際圖譜幾乎碰不到。
- **可能的修法**：`run` 裡把遞迴上限加上多出的層數，或在〈不做〉寫明接受。

### 發現 2：放入口的資料夾變得不可信時，「把捷徑換回原檔」這一步沒有測試
severity: minor
blocking: 否
引句：「if not dst.samefile(src):」
依據: file: `scripts/lumos_tests/test_query_launch.py:545`（行號是概略位置；指的是 `t_query_launch_install_cycle` 裡「放入口檔的地方不可信」那一格）

- **漏掉的情境**：那一格用的是全新的家目錄。走到 `_install_entry` 時 `dst` 已經指向原檔，`samefile` 恆為真，`_swap_symlink(dst, src)` 從沒被執行。
- **具體改壞**：把這兩行整段刪掉，測試應照樣全綠。這個改壞不在作者的 `mq.py` 清單裡。
- **刪掉後的後果**：已經裝了新入口的機器，之後 `~/.local/share` 變成別人能寫，重跑 `install` 會印警告，但捷徑仍指向那個不可信資料夾裡的入口檔。
- **驗證程度**：由讀測試推得，沒有實際改壞後跑測試。
- **補法**：加一格「先正常安裝，再 `chmod 0777` 那個資料夾，重裝後捷徑要指回原檔」。

### 發現 3：`_entry_main` 自稱讀法跟掛鉤相同，但少接 `TypeError`
severity: minor
blocking: 否
引句：「讀法跟掛鉤的 _trusted_lumos 相同。」
依據: repro: `python3.14 -c "import ast; ast.literal_eval('{[]}')"`
```
TypeError cannot use 'list' as a set element (unhashable type: 'list')
```
- **位置**：`scripts/lumos` 的 `_entry_main`。它只接 `OSError`、`ValueError`、`SyntaxError`，六支掛鉤另外接了 `TypeError`。
- **觸發**：入口檔有標記行，但第三行被手改成 `MAIN = {[]}` 之類。
- **後果**：`lumos install` 或 `uninstall` 直接丟追蹤，而不是回 `None`。`uninstall` 走到這裡時，捷徑已經刪掉，後面的技能與快取清理就不做了。
- **為何只列 minor**：只有手改入口檔才會發生。

### pitfalls 與證據包逐條
- 誤報: Efc62553a2758, E35805813d576, Ecf3266f0d298, Ed10063f2b906, E062413a3e973, E5eb564a6d5e0, Eb06dd8b772a0, Ee1438cfa5832, E947743d7be88, E3f1fe013e749, Ebe251458d4af, Eb543a3921042 理由:這些開檔都用 `with` 包住（含 `open(fd, "wb")`），提早返回與例外路徑都會關。
- **py-eventloop、py-parallel、py-external**（Efd5da2dd1c6e、Ec13ee3166176、E876b46d7022a）：不適用。沒有非同步、平行或外呼。
- **py-memory**（Eec3e726527a6）：編好的那份讀之前有 64 MB 上限（`_find` 的 `lstat`），原檔本來就要整份讀。表態可接受。
- **py-hotpath**（Ef346573f6e5f）：表態掛的 `t_query_launch_same_output` 只驗「第二次不再編譯」，沒有量時間。時間的依據是雲端量測。
- **ruff 那幾條**：依交代不報。

### 固定席筆記
- **`lumos-cli-lifecycle`（re-inject 只動 sentinel 之間）**：不影響，這次沒碰注入路徑。安裝行為的改動限於捷徑與入口檔。
- **`lumos-cli-read`（search 預設排除 superseded）**：不影響。查詢邏輯沒改，編好的就是同一份原始碼。
- **`測試假綠形態`**：相關，發現 2 就是「現場走不到被測分支」這一型。
- **`bound-tests-gate`、`design-loop`**：不影響。`code-loop check` 與 `loop` 不在清單，一律跑原檔。
- **`codex-harness`**：六支掛鉤的改動逐字相同。非入口檔照舊回原路徑；多出的只有「空檔不採用」。
- **`測試共用主程式`、`測試執行器`**：`compiled` 抽出後，`_build` 的警告判斷與資料夾命名跟原本一致。
- **其餘只列名的節點**：依改動內容沒看到會破壞的地方，我沒有逐篇讀。

### 角色卡
- **be-api-compat**：`install` 對舊捷徑直接換新，不需要 `--force`。舊入口配新主程式靠 `prepare` 的約定；主目錄切到沒有啟動檔的版本時走原檔。對上的只有發現 1。
- **be-authz**：沒有端點。掛鉤的可信檢查對原檔多驗了一次。

### 另外查過、沒找到問題的部分
- **直接比對**：用臨時 HOME 的入口，在無旗標、`-P`、`-O`、`-OO`、`-X utf8`、`-W error` 下，跑 `--help`、`stats`、`links`、`map`、`search`、縮寫參數。首次與第二次的輸出、離開碼都與原檔相同。
- **管線中斷**：`search | head -1` 兩邊都是離開碼 120，錯誤訊息相同。
- **新舊互讀**：舊版 `install`、`uninstall` 遇到新入口、舊掛鉤配新入口，讀程式沒看出會讓查詢失敗。
- **寫一半與併發**：暫存檔加 `os.replace`，清舊與搶寫最壞只是少存一次。
- **時間與不可逆**：時鐘倒退時剛存的那份保留；`uninstall` 只刪可信的 `build/` 與帶標記的入口檔。
- **量測腳本**：門檻判斷與輸出一致。

我沒有跑 `scripts/test_lumos.py`。臨時目錄已刪除。
