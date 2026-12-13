severity: minor

整體看來，這份 diff 是在既有的程序內跑法旁邊補了一支更完整的輔助函式，結構與依賴方向都對得上。有幾處寫法跟鄰居不同，列在第二、三問。

**1. 分層與依賴方向**

沒有跨層直呼。`_cd_cli_inproc` 放在 `_cd_run` 與 `_cd_inproc` 之間（`scripts/test_lumos.py:194637`），跟 `_cd_` 系列輔助函式同區。它透過 `_load_lumos_inproc()`（`scripts/test_lumos.py:277`）拿 lumos 模組，再呼叫 `m._cli()`。入口選擇跟同檔 `scripts/test_lumos.py:48838` 的 `rc = m._cli()` 一致，不是 `main()` 或內部函式。環境變數來自 `_cd_env`，跟 `_cd_inproc`（`scripts/test_lumos.py:194671`）同一條。

有一處差異：`_cd_inproc` 由呼叫端傳入 `m`，`_cd_cli_inproc` 改成內部自己叫 `_load_lumos_inproc()`。這在 `_cd_run` 這種不帶 `m` 的呼叫端是合理的，結構上不算錯。

**2. 命名與錯誤處理**

命名沿用 `_cd_*_inproc` 與 `_CD_*` 常數的風格。Docstring 與註解的寫法（繁中、一句說明加原因）跟鄰居一致。

`contract-diff.md` 新增的 WHY 行格式齊全（出處、因、不選、代價、test）。它取代原本的 `REVISIT:` 行，寫法跟同檔其他 WHY 行一樣。`測試執行器.md` 的 PITFALL 只改了「三支」成「兩支」。

兩處寫法跟鄰居不同：

- `SystemExit` 的處理是這份 diff 自己寫的一套：整數碼直接用，`None` 當 0，字串碼印到 stderr 並回 1。同檔鄰居有兩種做法。`_lr2_call_main`（`scripts/test_lumos.py:62689`）是 `except SystemExit: pass`。`scripts/test_lumos.py:8950` 和 `scripts/test_lumos.py:10252` 載入模組時也是 `except SystemExit: pass`。新寫法其實比較貼近真的子程序語意，但它是第三種寫法。
- 環境變數整包 `clear()` 再 `update()` 還原，這點跟 `_cd_inproc` 一致。但執行器已經用 `_keep_lumos_entry_env`（`scripts/test_lumos.py:50377`）替每支測試包住 `_LUMOS_ENTRY_ENV` 那四個變數。新函式整包還原是超集，所以功能上重複，不衝突。

引句:「入口自己改的環境變數(GIT_NO_REPLACE_OBJECTS 等)也跟著還原,不留到下一個案例。」
severity: minor
blocking: 否

**3. 第二種做法**

`_cd_cli_inproc` 沒有另立一套載入或呼叫機制，而是重用既有零件：`_load_lumos_inproc`、換 `sys.argv`、`redirect_stdout`／`redirect_stderr` 包住 `m._cli()`、`_cd_env`，結構也跟 `_cd_inproc` 同形。它只比 `_cd_inproc` 多走一層，從 `cmd_contract_diff` 換成整支 `_cli`，所以參數解析和入口環境清理都會走到。這個差別有必要：被測的就是命令列入口。同檔其他程序內跑 `_cli` 的地方（`scripts/test_lumos.py:48838`、`scripts/test_lumos.py:8950`）都是零散內嵌寫法，沒有可重用的共用輔助函式，所以這裡沒有可重用而不用的既有函式。

有三處新增的做法是專案原本沒有的：

- **還原三種訊號處理函式。** 同檔其他程序內呼叫 `main` 的測試不做這件事。必要性可以對照 `scripts/lumos:47301`，那裡的 `_lint_wt_on_term` 會 `signal.signal(SIGTERM／SIGHUP, ...)`。`contract-diff` 路徑自己有沒有裝訊號處理，我沒逐一確認，但整支 `_cli` 走得到這類裝法，還原有道理。
- **模組層可切換的旗標 `_CD_RUN_SUBPROCESS`，加上測試裡用 `global` 暫時改它。** 同檔唯一的 `global` 是 `scripts/test_lumos.py:280` 的載入快取單例。全檔沒有「執行模式布林旗標」的先例（我只搜了行首 `_NAME = True/False` 與 `global _`）。同一個輔助函式內建兩種跑法，是刻意用來對照的。
- **`_cd_run` 與 `_ss_run` 不再對稱。** `_ss_run`（`scripts/test_lumos.py:188014`）仍然只走子程序，`_cd_run` 改成預設程序內。`contract-diff.md` 的 WHY 有說明原因，但兩個姊妹系列從此是兩種預設。這是這份 diff 引入的新分歧。

引句:「_CD_RUN_SUBPROCESS = False」
severity: minor
blocking: 否

引句:「rc = e.code if isinstance(e.code, int) else (0 if e.code is None else 1)」
severity: minor
blocking: 否

不對齊共 3 條，其中 major 0 條
最高等級:minor
