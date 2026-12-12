severity: minor

整體看來,新函式的位置和呼叫方向都跟鄰居一致。只有幾處寫法偏離既有做法,都不影響結構。

**1. 分層與依賴方向**

新增的 `_cd_cli_inproc` 放在 `_cd_run` 與 `_cd_inproc` 之間,是 `_cd_*` 輔助群的一員。它透過 `_load_lumos_inproc()` 取得 lumos 模組,再走 `m._cli()`。這跟既有做法相同:
- `scripts/test_lumos.py:277` 的 `_load_lumos_inproc()` 是取模組的統一入口。
- `scripts/test_lumos.py:48838` 的測試已經是「換 `sys.argv`、`redirect_stdout`、叫 `m._cli()`」。
- `_cd_inproc` 在 `scripts/test_lumos.py:194678` 附近是「改環境變數、`redirect_stdout`、叫 `cmd_contract_diff`」。

依賴方向沒有往上跨層。`_cd_run` 簽名不變,三百多個呼叫端不用改。

有一處偏離:`_ss_run`(`scripts/test_lumos.py:188019`)是純子程序版,秘密掃描沒有程序內跑法。這道閘是專案裡第一個讓共用跑法預設走程序內的。這跟 `_cd_inproc`、`_ss_inproc` 另開一支給特殊案例用的結構不同。

**2. 命名與錯誤處理**

- 新函式 `_cd_cli_inproc` 沿用 `_cd_` 前綴和 `_inproc` 後綴,跟 `_cd_inproc`、`_ss_inproc` 一致。
- 測試名 `t_contract_diff_inproc_runner_*` 跟同批 `t_contract_diff_*` 一致。
- `TestTimeout` 的繼承:同檔另外兩個自訂例外 `_SrcOnly`(`scripts/test_lumos.py:129`)和 `_Hung`(`scripts/test_lumos.py:66954`)都繼承 `Exception`。`TestTimeout` 是同檔裡唯一繼承 `BaseException` 的自訂例外。
  - 它前面的註解有寫理由:受測程式的 `except Exception` 會吞掉它。
  - 它也有綁定測試 `t_contract_diff_inproc_runner_keeps_test_timeout`。
  - 唯一抓它的地方 `scripts/test_lumos.py:52031` 是明寫的 `except TestTimeout`,排在 `except Exception` 之前,所以行為沒壞。
  - 這個差異有理由,但不是範本寫法。這條只列為一條 minor,原因見下面第 1 條。
- 例外處理方式:`_cd_cli_inproc` 自己接 `SystemExit`,並把 `str` 型的 code 補印到 stderr。`scripts/test_lumos.py:48838` 的同類呼叫沒有接 `SystemExit`,所以這是新寫法。它是為了模擬子程序離開碼,理由在 docstring 裡。
- 新寫的 `_CD_RUN_SUBPROCESS` 是模組級開關,測試用 `global` 改它再還原:
  - 專案裡可比較的做法只有 `_LUMOS_INPROC` 快取,它是 `global` 單例,不是行為開關。
  - 其他地方的開關都是用 `m.xxx = ...` 暫時替換再 finally 還原。
  - 這個開關有註解,也有 try/finally 還原。
- 還原環境變數、`sys.argv`、工作目錄的寫法,跟 `scripts/test_lumos.py:48838` 的「存 `old_argv`、finally 還原」是同一型,只多存了環境變數和 cwd。
- 筆記摘要行:`contract-diff.md` 新增的 WHY 行帶 `[出處:][因:][不選:][代價:][test:]`,跟同檔其他 WHY 行一致。`測試執行器.md` 新增的 PITFALL 帶 `[出處:][根因:][修法:][test:]`,也一致。
- 兩份筆記的 `updated:` 都改成 `2026-12-13`,跟既有做法一致。

**3. 第二種做法**

這份 diff 引入了三種專案裡原本沒有的做法。理由都有寫明:

- 共用跑法預設在測試程序內走 `_cli`,可用旗標切回子程序。理由是子程序版合計約 11 分鐘,放寬上限只是治標。這個理由寫在 `_CD_RUN_SUBPROCESS` 的註解和摘要行的 `[因:]`、`[不選:]` 裡。
- `TestTimeout` 改繼承 `BaseException`。理由寫在類別註解和 PITFALL 行,並有綁定測試。
- 兩種跑法對照:`t_contract_diff_inproc_runner_restores_state` 同一案例各跑一次比對結果,確保兩種跑法行為沒有分叉。

沒有跨層直呼。這裡也沒有要新的外部依賴。

發現:

1. `TestTimeout` 在同檔自訂例外裡是唯一繼承 `BaseException` 的。理由有寫明,所以結構上對,只是跟 `_SrcOnly` 和 `_Hung` 不同。`scripts/test_lumos.py:129` 的 `_SrcOnly` 和 `scripts/test_lumos.py:66954` 的 `_Hung` 都繼承 `Exception`。
引句:「class TestTimeout(BaseException):」
severity: minor
blocking: 否

2. `_cd_cli_inproc` 另寫了一套「存環境變數、`redirect_stdout`、還原」的樣板。`_cd_inproc` 在 `scripts/test_lumos.py:194678` 附近已經有同型的樣板,兩份同時存在,但沒有共用輔助函式。差別是新函式多存了 `sys.argv` 與 cwd,並多處理 `SystemExit`,所以不是逐字重複。
引句:「saved_env, saved_argv, saved_cwd = dict(_os.environ), list(sys.argv), _os.getcwd()」
severity: minor
blocking: 否

3. 用模組級布林旗標加 `global` 來切換跑法,在這個測試檔裡沒有同型先例。這個檔裡其他切換都是用 `m.xxx` 暫時替換再 finally 還原。旗標有註解和 try/finally 還原,所以只是寫法不同。
引句:「global _CD_RUN_SUBPROCESS」
severity: minor
blocking: 否

不對齊共 3 條,其中 major 0 條
最高等級:minor
