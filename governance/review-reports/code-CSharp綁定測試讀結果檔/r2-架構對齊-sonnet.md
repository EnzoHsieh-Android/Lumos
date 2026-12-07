severity: minor

### 節點上限常數又多寫了一份「20」
severity: minor
blocking: 否,風格偏好與重複寫死,不會做出錯的行為,也沒有引入第二種做法
引句:「_BOUND_LOG_NODES_CAP = 20   # 帶 C# 明細的事件整行裝不下時 nodes 最多留幾個」
file: `scripts/lumos:1935`
這是修補帶進來的。既有的兩處呼叫端各自寫死 `nodes_cap=20`,分別在 `scripts/lumos:63442` 和 `scripts/lumos:68129`。修補多加一個具名常數,卻沒讓那兩處改用它,所以現在有三份「20」。註解寫「同 `_gate_event_fit` 其他呼叫端」,但沒有任何東西綁住這個一致。

### 修補不重用 `_gate_event_fit` 的理由站得住
severity: minor
blocking: 否,這是對 docstring 理由的判讀,不是缺陷
引句:「不直接呼叫 _gate_event_fit:它用 _gate_event_build 組事件來量(多 head_sha 等欄),跟這裡實際寫的那一行不同;而且它是先丟清單、最後才截節點,」
file: `scripts/lumos:1935`
這是修補帶進來的,我的判斷是理由成立。
- `_gate_event_fit` 的 `size()` 量的是 `_gate_event_build` 組出的事件,不是 `_bound_tests_log` 實際交給 `_append_governance_log` 的那一筆。
- 它的順序是先丟清單、最後才截節點,跟這裡要的相反。
- 修補有重用既有的 `_gate_event_fit_drop` 做二分截斷,沒有自己重寫一份。旗標也沿用同一個 `cs_items_truncated`。
- 節點截斷只有一行判斷,算不上第二套實作,所以我沒有列 major。

### 同一個函式裡 `_cs_lang_row` 被算兩次
severity: minor
blocking: 否,只是多算一次,結果一致
引句:「_row, _cs = _cs_lang_row(_prof), _bound_is_cs(_prof)」
file: `scripts/lumos:79659`
這是修補帶進來的。`_bound_is_cs` 內部已經呼叫 `_cs_lang_row`,這一行又自己呼叫一次。結果一致,沒有第二種做法,只是不夠精簡。

## 沒有發現
- **`skip_env`:** 沒有重寫既有工具。它走參數,過濾條件跟既有的 `_CHOICE_RUN_ENV_USER_FIRST` 串在同一個推導式裡。預設是空元組,`_ChoiceCsRun.run` 沒改。
- **`_bound_is_cs`:** 取代了三處手寫的「列存在或在 `_BOUND_CS_PROFILES`」判斷。整支程式現在只剩一處 `in _BOUND_CS_PROFILES`,沒有留下第二份。
- **`_trx_reader_depth`、`_trx_reader_ready`:** `JUNIT_MAX_DEPTH` 的讀取全檔只剩一處。`_choice_trx_read` 與 `_run_bound_tests` 都叫它,沒有跨層直呼。
- **測試的結構斷言:** 用 `inspect.getsource` 加 `count`,跟專案既有做法一致。例如 `test_lumos.py:39969`、`:60111` 都在數整檔或整個函式的某個寫法。

## 配對案例(只讀碼,沒有執行)
- **P1:** 通過。`_ChoiceCsRun.run` 的呼叫沒改,`skip_env` 預設空元組,環境照舊六個。結果夾的 `parent` 參數沒動。
- **P3:** 通過。
  - `_choice_trx_read` 在配套不在時,仍在同一位置回傳同一個空結果。判斷從 `isinstance(..., int)` 換成 `is None`,但 `_trx_reader_depth` 內部做了同樣的 `isinstance`,等價,連 bool 的行為也一樣。
  - 合約測試閘開跑前改用 `_trx_reader_ready()`,語意相同,所以會判 `no-reader`。
- **R1、R2、P2、P4:** 這個鏡頭不答,沒有驗。

我沒有跑任何測試,也沒有動工作樹,只讀了 patch 與 `scripts/lumos` 對照段落。
`/tmp/lumos-seat-work/code-CSharp綁定測試讀結果檔/架構對齊-sonnet` 已用字面路徑刪掉(`lsof +D` 檢查時沒有程序開著它)。
