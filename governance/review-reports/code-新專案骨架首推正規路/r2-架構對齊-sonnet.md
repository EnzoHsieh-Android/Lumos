severity: minor

**1. 分層與依賴方向:對齊。**
- 四處新加的引號都落在同一個擋下訊息的渲染層,也就是 `_nodehome_render_build`(`scripts/lumos:53672`、`scripts/lumos:53679`)和 `_nodehome_render`(`scripts/lumos:53718`、`scripts/lumos:53720`)。
- 它們只多呼叫同檔頂層的小工具 `_sh_quote`(`scripts/lumos:468`),沒有跨層直呼。
- 新測試 `t_skelpush_nodehome_paths_with_spaces_quoted` 用的是既有的 `_nh_repo`、`_nh_file`、`_nh_git`、`_nh_check`、`_skp_new_line`(`scripts/test_lumos.py:71993` 起、`scripts/test_lumos.py:166979`)。
- 它用 `subprocess.run([sys.executable, GRAPHCTL, *vault, ...])` 跑指令,跟 `t_skelpush_nodehome_printed_command_passes` 和 `scripts/test_lumos.py:167` 同一做法。

**2. 命名與錯誤處理:大致對齊,有一處同訊息引號不一致(F1)。**
- 檔路徑用 `_sh_quote`,跟其他印指令處一致:`scripts/lumos:16845`、`scripts/lumos:16865`、`scripts/lumos:62007`、`scripts/lumos:62009`、`scripts/lumos:77854`。
- 同一條訊息裡,檔路徑現在有引號,但節點名沒有。其他印指令處的節點名一律過 `_sh_quote`,例如 `lumos signoff {_sh_quote(Path(rel).stem)}`(`scripts/lumos:16845`)、`lumos spec-gate {_sh_quote(Path(prel).stem)}`(`scripts/lumos:16865`)。
- 這是把引號補到一半,見 F1。
- 測試命名 `t_skelpush_nodehome_*` 和筆記裡 `[test:]` 的寫法,都跟既有那幾支一致。

**3. 第二種做法:沒有。**
- 修補用的是既有的 `_sh_quote`,沒有自寫引號。
- `_drift_sh`(`scripts/lumos:65360`)是另一個為 drift 提示寫的變體,刻意讓中文不加引號。修補沒選它,選的是同檔印路徑指令用得最多的 `_sh_quote`(約 25 處),所以不算引入第二種做法。
- 一個對照:`_sh_quote` 會把中文路徑也加單引號,但這跟 `scripts/lumos:16232` 的註解寫的行為一致,而且這個擋下訊息裡的檔路徑本來就以 ASCII 為主。

### F1 同一份擋下訊息裡檔路徑加了引號,指令裡的節點名沒加
severity: minor
blocking: 否
引句:「L.extend(f"      lumos append {first} about_code {_sh_quote(x)}" for x in take)」
對照:file: `scripts/lumos:16845`(`lumos signoff {_sh_quote(Path(rel).stem)}` 把節點 stem 也加引號)、file: `scripts/lumos:53672`(`first` 是候選節點 stem,沒過 `_sh_quote`)。
說明:同一行指令裡,路徑參數過了 `_sh_quote`,節點名參數沒過。同樣沒引號的還有下一行 `lumos set {first} responsibility ...`。節點名取自既有筆記的檔名,含空白或 shell 特殊字元的機率低,所以只算 minor。

不對齊共 1 條,其中 major 0 條
