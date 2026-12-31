severity: minor

## 問 1:分層與依賴方向

**對齊。**
- `cmd_dotnet_gate` 走的路跟鄰居相同:
  - 掛鉤逐 ref 呼叫它(`scripts/hooks/pre-push`,寫法照秘密掃描、介面契約兩段)。
  - 設定沿用 `_ss_settings`,只多帶段名與預算(`scripts/lumos:73928`)。
  - 主線候選走 `_push_mainlines`,工作樹走 `_isolated_worktree`,訊號走 `_situation_rule_signals`,記帳走 `_gate_event_or_warn`。
- `scripts/new_project.py` 仍然只透過 `core` 命名空間拿主程式的函式,新增的 `dotnet_majors` 照同一條路(`scripts/lumos:49683`)。
- `configs/new-project/ci/csharp-starter.yml` 是插在 `tail.yml` 之前的步驟片段,`$FROM` 由 `head.yml` 算,跟既有拼接方式一致。
- 沒看到跨層直呼。

## 問 2:命名與錯誤處理

**大致對齊,有兩處跟鄰居不一樣(F1、F2)。**
- `_vs_`、`_dc_`、`_dn_` 前綴、`_LUMOS_SKIP_*` 變數名、離開碼 0/1/2/3、掛鉤的回傳碼對映,都跟鄰居相同。
- 測試檔用假工具腳本加 `plan.json`、`calls.jsonl`,跟 `scripts/lumos_tests/test_127_contract_diff.py` 同一套。

## 問 3:第二種做法

**沒有整套另起的做法,有幾處小工具與鄰居重複(F3、F4、F5)。**

### F1 最外層例外的處理跟兩道鄰居閘不同:已知閘開著也回 3,而且不記治理帳
severity: minor
blocking: 否
引句:「_ss_say(f"{_DN_GATES[gate]['name']}:沒查到——lumos 內部錯誤({type(e).__name__})。")」
file: `scripts/lumos:76859`
依據: file: `scripts/lumos:75446`
1. 鄰居 `_ss_guarded` 與 `cmd_contract_diff`(`scripts/lumos:76280` 起)分三種情況:設了略過就照略過記帳;還不知道閘開沒開回「沒檢查」並記帳;已知開著走「沒掃/沒比到」,block 模式擋下並記帳。
2. 新的這支在 `_dn_main` 丟例外時(例如 `_dn_finish` 或 `_ss_settings` 出錯),只印一句。本機回 3、掛鉤放行,治理帳沒有任何一筆,略過環境變數也不看。
3. 「沒查到本機放行」是計劃的既定選擇,離開碼本身可以說得通;不一致的是不記帳、不看略過。其他每一條出口都有 `_dn_record`。

### F2 `--ci` 跟秘密掃描的同名旗標行為不同:沒有時間上限下限
severity: minor
blocking: 否
引句:「if _dn_skip_once(gate) and not ci:」
file: `scripts/lumos:76823`
依據: file: `scripts/lumos:75527`
1. 秘密掃描的雲端模式會把預算墊高到 `_SS_CI_BUDGET`(300 秒),理由寫在常數旁:雲端逾時沒有放行的出路(`scripts/lumos:73789`)。
2. 新閘的 `--ci` 沒有這個下限。套件漏洞閘預設 120 秒,雲端冷快取還原超時就算「沒查到」,`--ci` 下回 1。
3. 另外 `--ci` 在秘密掃描只准手動模式、不印放行指令;新閘兩樣都沒跟。接手的人不能假設同名旗標同語意。

### F3 放行的 AI 未看過提醒寫了第三份,而且跟判定讀的不是同一版放行檔
severity: minor
blocking: 否
引句:「keys = [k for k, it in cur.items() if k.startswith(prefixes) and _lint_waiver_ai_unacked(it)]」
file: `scripts/lumos:58444`
依據: file: `scripts/lumos:75973`
1. 既有做法是用 `_lint_waivers_split` 分類、`_lint_waivers_ai_pending` 計數(`_ss_ai_note`、`_cd_ai_note`)。本次已在 split 加了第 7、8 份(vuln、起點檢查)。
2. 新的 `_lint_waive_ai_note` 不用它們,改用前綴自己篩。`_lint_waivers_ai_pending` 仍只取 `[:6]`。舊的兩份也沒有改用這支通用版。
3. 同一支閘裡,提醒讀工作目錄的放行檔,判定 `_dn_waivers` 讀被推那一版(`scripts/lumos:76441`)。鄰居兩道閘的提醒與判定都讀工作目錄。讀被推版本在專案裡有先例(選擇點那道),所以只報提醒與判定不同版這一點:沒提交的 AI 放行會被提醒點名,判定卻不認。

### F4 日期與專案檔副檔名各自重寫了一份既有的東西
severity: minor
blocking: 否
引句:「return datetime.datetime.now(datetime.timezone.utc).date()      # 用 UTC:本機與雲端才會在同一天到期」
file: `scripts/lumos:76456`
依據: file: `scripts/lumos:9849`
1. `_vs_today` 與既有 `_secinv_today` 內容相同;後者註明「測試可換掉這支凍結日期」。
2. `_vs_until` 與 `_secinv_date`(`scripts/lumos:10208`)是同一種「YYYY-MM-DD 字串轉日期」,後者多一道年份範圍檢查。
3. `_vs_work` 自己列 `(".csproj", ".fsproj", ".vbproj")`,既有常數是 `_DOTNET_PROJ_EXTS`(`scripts/lumos:48151`)。
4. `_dn_read` 與 `_ss_read_text`(`scripts/lumos:75130`)功能重疊;差別是新的不設讀取上限、會吃掉 BOM。

### F5 `new_project.py` 自帶一份略過資料夾清單
severity: minor
blocking: 否
引句:「dirs[:] = [d for d in dirs if d not in (".git", "node_modules", "bin", "obj")]」
file: `scripts/new_project.py:144`
依據: file: `scripts/lumos:48140`
1. 主程式走訪專案用 `_stack_scan_skip`(共用清單含 `vendor`、`build`、`.venv`、`governance`、`.lumos` 等)加 `_dotnet_output_dir`。
2. 同一個 `_no_starter` 裡,前一步 `cx.exts` 走的是這套共用規則,下一步找專案檔卻用另一份清單。
3. 結果是 `vendor/` 底下的 `.csproj` 在這裡算「專案已經有專案檔」,在副檔名統計裡則不存在。

### ⚠ 交編排者:dotnet 的叫法跟其他「lumos 自己組指令」的閘不同(不列入計數)
- `scripts/lumos:76395` 用 `_kill_run` 組 shell 字串,再以 `>`、`2>` 導檔。全檔只有這一處這樣寫。
- gitleaks、oasdiff 走參數清單、不經 shell(`_ss_spawn_wait`,`scripts/lumos:75104`)。`_lint_spawn` 本身也收 `argv`、`err_path`、`dn_tmp`。
- `_kill_run` 是既有函式,守門與合約測試跑 `dotnet test` 就用它,且自帶 dotnet 暫存目錄隔離。所以我不判成第二種做法。要統一的話,改走 `_lint_spawn` 的 argv 版即可。

本次只讀程式與快照對照,沒有跑測試或任何 `dotnet` 指令,也沒有建立臨時複本。

不對齊共 5 條,其中 major 0 條。整體最高:minor。
