severity: minor

**1. 分層與依賴方向:大致對齊,有一處不齊(F1)**

- **盤點讀法(對齊)**:`_secgap_registry` 改走資安證據那一道的 `_secev_vault_report` 和 `_SecevTree`,再用 `_secev_active_sec`、`_secev_trace_in` 判定,不再自己 grep 加解析。對照 `scripts/lumos:13223`。
- **計劃連結(對齊)**:`_plan_linked_rels` 改用全檔唯一的 `_plan_system_links`,再用 `env.find` 對名字。對照 `scripts/lumos:18470`、`scripts/lumos:1026`。
- **切節與已排除行(對齊)**:`_secgap_plan_kinds` 用 `_h2_section_lines`(含 `spans`)、`_HAZARD_H2_RE`、`_excluded_line`。它比 `_door_exclusions` 寬,不限四類名稱,註解有交代理由。對照 `scripts/lumos:16291`、`scripts/lumos:16426`。
- **判定結果傳遞(對齊)**:`_secgap_unless_judged` 掛在 `_codeloop_guard_verdict` 上,沿用既有的 `last_*` 傳法。
- **找圖譜(對齊)**:`_secgap_plan_file` 改用 `_secinv_select_vault`。對照 `scripts/lumos:9490`。
- **讀圖譜(不對齊)**:同一支 `_secgap_plan_file` 繞過盤點入口,直接呼叫盤點內部的步驟,見 F1。

**2. 命名與錯誤處理:對齊(F1 所含的錯誤處理除外)**

- **命名**:`_SECGAP_NOTDO_H2_RE` 跟 `_HAZARD_H2_RE`、`_SCOPE_H2_RE` 同一套命名(`scripts/lumos:16391`、`scripts/lumos:17404`)。
- **寬接例外**:`_secgap_diff` 的 `except Exception`,跟分級輸出與敏感路徑判定「附加提示出錯不拖垮分級」的寫法一致(`scripts/lumos:89582`、`scripts/lumos:88526`)。
- **較窄的例外清單**:`_secgap_plan_file` 用 `_SECEV_RESILIENT`,跟規格閘資安那一行一致(`scripts/lumos:19133`)。
- **輸出訊息**:每行以「提醒:」開頭,錯誤只印類別名,跟鄰居一樣。
- **C# 規則與樣本**:`known-miss-` 前綴和規則檔頭的「已知漏」寫法沿用既有慣例。
- **Kotlin 樣本**:`// === bad ARCH-9x` 標頭沿用既有慣例。
- **測試**:`_sgap_node` 改用既有的 `_seclist_ctrl` 造資料,是往鄰居靠。

**3. 第二種做法:沒有達到重大等級的**

- **已收掉的自寫版本**:修補移掉了自寫的〈不做〉切節正則、自寫的連結剝括號、自寫的登記掃描,都改用既有函式。
- **詞表**:`_SECGAP_KINDS` 這次只是擴寫法,沒有另開一份。
- **順帶看到、不計入**:抽出的 `_SECEV_TRACE_KINDS` 只有 `_secev_trace_in` 在用。緊鄰的 `_secev_worktree_trace`(`scripts/lumos:12375`)仍內寫一份只有三種的清單。這個差異修補前就有,不是這次引入的,交編排者決定要不要順手併。

## F1 計劃端直接呼叫盤點內部步驟,讀取錯誤被丟掉

severity: minor
blocking: 否
依據: file: `scripts/lumos:89263`
引句:「env = _secinv_env(vault, load_vault_safe(vault), _SecinvErrors([]))」
歸因:有證據的修復回歸(這個直呼是本次修補新增的行)

**不一致在哪:**
- 既有做法是「安全快照交給 `_secinv_build`(要 Env 就帶 `want_env=True`),或走公開讀法 `_secinv_report`」,見 `scripts/lumos:10526`、`scripts/lumos:19137`、`scripts/lumos:12380`、`scripts/lumos:13235`。
- `_secinv_env` 原本只有 `_secinv_build` 一個呼叫端。新碼直接呼叫它,並塞一個用完即丟的錯誤清單。
- 快照自帶的 `errors` 也沒有人看。鄰居遇到讀不完整時會有反應:差異端 `_secgap_registry` 視為寫壞、不提醒;規格閘會印「讀取不完整」。
- 依讀碼推斷(沒有實跑),計劃端在有筆記讀不到時,仍可能照樣說「專案一條資安護欄都沒登記」。

**建議:** 改用 `_secinv_build(..., want_env=True)` 或 `_secinv_report` 取得 Env。讀取不完整時,回既有的 `scope: unknown`。

不對齊共 1 條,其中 major 0 條。

(本次只讀碼,沒有建實驗目錄、沒有改任何檔案,所以沒有東西要清。)
