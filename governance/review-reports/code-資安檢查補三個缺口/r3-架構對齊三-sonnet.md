severity: clean
審材:r3-repair.patch

**1. 分層與依賴方向:對齊**
- `_secgap_registry` 仍放在原位,只呼叫資安證據那一道已有的三支函式:`_secev_vault_report`、`_secev_grep_trace`、`_secev_trace_in`,沒有自己讀圍欄。
  - 「不只一個圖譜」時用 `_secev_grep_trace(...) is False` 判沒痕跡,跟閘的預檢同一種寫法。對照 file: `scripts/lumos:13474`(`_secev_stage_head`)與 `_secev_main_side_trace`。
  - 「先看痕跡、再看錯誤」的順序,跟閘先用 `_secev_trace_in` 判 `no_registration`、之後才看 `read_complete` 一致。對照 file: `scripts/lumos:13609`。
- `_secgap_plan_file` 原本自己組 `_secinv_env` 加 `_SecinvErrors([])`,現在改走 `_secinv_build(..., want_env=True)` 這個既有入口。
  - 對照 file: `scripts/lumos:19139`(`_secinv_report`)、`scripts/lumos:12380`(`_secev_worktree_trace`)、`scripts/lumos:13235`。
  - `_secinv_report` 不回傳 env,所以這裡直接呼叫 `_secinv_build` 是合理的,不算繞過。

引句:「_rep, env = _secinv_build(vault, load_vault_safe(vault), want_env=True)」

**2. 命名與錯誤處理:對齊**
- `_rep, env` 的丟棄變數寫法跟 `rep, _env` 一致。對照 file: `scripts/lumos:19139`。
- 回傳的狀態字串仍是原本的 none、broken、inactive、active,沒有新增。
- 計劃側的例外接法 `_SECEV_RESILIENT` 與 `scope=unknown` 沒有改動,提醒的輸出方式也沒動。對照 file: `scripts/lumos:89268`。
- D-61 新樣本沿用同族的 `// === main-ok 說明` 格式。對照 file: `configs/ast-grep/kotlin-android/samples/situation/D-61.kt.txt:7`。
- 測試的新案例加在既有的表格式迴圈與 `_SGAP_KT` 清單裡,沒有另立測試框架。

**3. 第二種做法:沒有引入**
- 登記痕跡的判定全部沿用 `_secev_*`,沒有另一套讀登記的辦法。修補反而拿掉了計劃側自組 Env 的那一條路。
- 付款樣式與 D-61 的證據樣式都是在原有的正規式上擴充,沒有新增另一份詞表。
- `_sgap_put` 多收 bytes 只是同一支測試輔助函式的擴充。寫檔改用 `write_bytes` 加 `.encode("utf-8")`,跟 `scripts/test_lumos.py` 多數寫法一致。

不對齊共 0 條,其中 major 0 條

(我只做了靜態對照,沒有跑測試,也沒有建臨時目錄,所以沒有東西要清。)
