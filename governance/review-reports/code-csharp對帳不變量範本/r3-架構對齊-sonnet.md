severity: clean

這輪沒有 major 或 minor 的架構對齊問題。`_cs_restore_build` 拆成外層加 `_raw` 的寫法,和 `_with_env` 的用法,都沒有引入第二種做法,也沒有跨層直呼。我沒有跑任何指令驗證行為,只讀了修補差異和前例。

## 比對項(沒列為問題)

**`_cs_restore_build` 外層加 `_cs_restore_build_raw`**
- 判定:不算第二種做法。外層補提示、內層保留原始結果,在 repo 裡有同形前例。
- 對照前例:file: `scripts/test_lumos.py:100588`(`_rfp_git_raw`)、file: `scripts/test_lumos.py:126804`(`_sg_fence_raw`)、file: `scripts/lumos:80160`(`_impact_diff_raw`)。
- repo 裡沒有「結果外包一層提示」的獨立慣例。同類的 `_arch_tpl_cs_dotnet_test`(file: `scripts/test_lumos.py:121932`)是把原因直接放在回傳的輸出字串裡,不拆層。
- 這次是同一個測試輔助、同一種回傳形狀 `(狀態, 輸出)`,只是把提示集中在外層一個出口。方向和既有做法一致,而且比先前每個出口各自帶 `hint` 更集中。

**`_cs_dotnet_env` 的共用**
- file: `scripts/test_lumos.py:121950`。架構範本的 `_arch_tpl_cs_dotnet_test` 與新的 `_cs_restore_build_raw` 都走它,沒有重造環境清理,和既有做法一致。

**`_with_env` 的用法**
- 判定:同一個 helper,不是第二種做法。
- 對照前例:file: `scripts/test_lumos.py:113927`。
- 它的 docstring 寫明是「本檔其他測試的換環境變數寫法」。本檔仍有約 41 處手寫 `os.environ["PATH"]` 加 try/finally,例如 file: `scripts/test_lumos.py:1728`、file: `scripts/test_lumos.py:30129`。這次改用 `_with_env`,是從手寫改回共用 helper,方向正確。
- 原有的其他呼叫端都是傳 env 加 `m._sync_claude_plugin` 之類的函式,這次是第一次拿它改 `PATH`。`drop` 預設會順手 pop `LUMOS_SKIP_CLAUDE_PLUGIN`,和 dotnet 測試無關,但無害。這是風格層級,不列。

**測試形狀**
- `t_cs_restore_build_hint` 用假 dotnet 腳本加 `tempfile`,和本檔其他「假指令」測試同形。
- 新增的「找不到 dotnet」案例用空 PATH 目錄,沒有另立機制。

最高等級:clean
