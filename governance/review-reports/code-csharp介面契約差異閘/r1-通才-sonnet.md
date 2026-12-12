severity: minor

我讀完整份差異,也讀了 `_ss_*`、`_push_range_start`、`_lint_wt_resolve_tool`、`_ls_tree_items`、`_nodehome_cat_*` 這些被重用的函式。我用真 oasdiff 1.43.0 跑了以下測試:
- `t_contract_diff_real*`:18 項通過。
- `t_prepush_contract_diff*`:31 項通過。
- `t_contract_diff_base_selection`:9 項通過。
- `t_ci_yml*`:57 項通過。
- `t_gov_split_pairs_drift`:4 項通過。
- `t_secret_scan_waiver_bucket`:14 項通過。
- `t_gov_stats_choice_dedup`:4 項通過。

我另外在臨時 repo 手動跑了一次 `contract-diff --diff A..B`。路徑含空白、中文與 `[1]*` 的 YAML 文件,擋下訊息與放行指令都正確。

整套 `-k contract_diff` 的背景執行沒印任何輸出就結束,所以我沒拿到那一輪的結果;上面的子集是分開重跑的。CI 的 oasdiff 下載(sha256 與資產名)我沒核對,因為審查席的 Bash 不能用 `gh`,也沒查到別的辦法。

### C1 圖譜指令總目錄沒列 contract-diff,但說明頁寫「108 個指令的總目錄」
severity: minor
blocking: 否
引句:「`commands/INDEX.md`**(本 skill 目錄下)是 108 個指令的總目錄」
- 位置:`skills/lumos-project-notes/reference.md` 把總目錄的指令數從 107 改成 108。
- 對不上的地方:`skills/lumos-project-notes/commands/INDEX.md:38` 第 06 列只列到 `room-guard·test-guard·secret-scan(掃秘密)`,沒有 `contract-diff`。這一列沒被改到。
- 後果:照總目錄找「推送前比介面契約」會找不到。
- 補充:Systems/contract-diff 筆記說這是刻意的,因為總目錄有字數上限,守衛掃的是全部子檔。但 reference.md 對總目錄的數字說法和這個取捨互相矛盾。照文件操作不會做出錯的事,所以只算 minor。

### C2 介面契約差異閘的設定、三版合併、記帳等是秘密掃描那組的整段複本
severity: minor
blocking: 否
引句:「設定讀法、三版合併、問版本、記帳照它的結構另寫(那幾支寫死 secret_scan 區塊、gitleaks 字樣與秘密掃描的最低版本)」
- 位置:`scripts/lumos` 的 `_cd_cfg_hint`、`_cd_cfg_at`、`_cd_settings`、`_cd_unchecked`、`_cd_say_skip_env`、`_cd_record*`、`_cd_tool_version`、`_cd_say_exits`、`_cd_ai_note`,各自對應 `_ss_*`。
- 維護風險:`_cd_settings` 和 `_ss_settings`(`scripts/lumos:60895`)的 `relax`、`by_main`、`pushed_bad` 邏輯逐行平行。其中一份修了判定,另一份不會跟著動。
- 已知與處置:Systems/contract-diff 的第一條 WHY 已寫明這個代價,是設計審認可的取捨。我沒找到比現行判定更錯的行為,所以維持 minor。

### C3 沒開這道閘的專案,每推一個 ref 也要付一次 lumos 啟動成本
severity: minor
blocking: 否
引句:「掛鉤找到註冊字樣就對每個 ref 叫一次 lumos,沒開這道閘的專案也付這一次啟動(秘密掃描量過約 1.1 秒)」
- 位置:`scripts/hooks/pre-push` 新增那一段,每個 ref 都 `"$PY" "$GRAPHCTL" contract-diff`。推 100 個 tag 約多 110 秒。
- 代價:這是推送熱路徑上的阻塞。同一段的 else 分支已經有零成本的 `git cat-file blob … | grep -q '"contract_diff"'` 可用,但閘的開關要看被推版、遠端舊值、主線三版,簡單預檢不夠。
- 處置:筆記已有 `REVISIT:2027-03-31` 回頭條件,所以只列 minor。

### 圖譜與 pitfalls 鏡頭
- **pitfalls**:`lumos pitfalls --diff` 在 `scripts/lumos` 的新程式範圍出現 4 條 `pitfalls-builtin`「檔案 handle 有沒有 with/確定 close?」。位置在 62645、62732、62734、62763,逐一對上原碼,全是 `with open(...)`,判誤報。
- **ruff C901**:新函式 `_cd_cfg_parse`、`_cd_main`、`_cd_run`、`_cd_compare_in`、`_cd_one`、`_cd_finish` 超過複雜度上限,放行檔剛好新增 6 筆 C901 放行。
- **既有函式**:`_lint_waive_ack` 與 `cmd_lint_waive` 的複雜度在基準版就已超標,指紋是 `def` 行片段,沒有新增告警。
- **圖譜節點**:這次沒附固定席節點,沒有逐條要答的合約。
- **八個角度的結論**:我找過「`_lint_waivers_split` 回傳改五份的所有呼叫端」「放行檔別的閘有沒有把 `contract:` 當成自己的指紋」「資源清理」「超時與預算」「版本、設定三版合併」「掛鉤回傳碼對映」,都沒有找到會出錯的行為。我也試了 `_cd_is_oas3` 的邊角輸入(CRLF、BOM、引號、`openapi: 3.0.0# x`、`...` 結束標記),沒有造成誤放行。

最高等級:minor
