severity: minor

## ②讀寫與執行越界

已看,無新增面。走過的路:
- **執行路徑**:module_cmds 的值經 `_module_cmd_items`、`_run_bound_tests`、`_run_cmd_expand` 執行,殺傷力驗證走 `_isolated_worktree` 加 `_kill_run_dir`。`{method}` 仍由 `_run_cmd_expand` 的 `_posix_fill_in_quote_context` 照引號狀態跳脫,測試名還是同一條路。模組指令的 `root` 取自 `pentry["root"]`,跟 run_cmd 一樣在平台根跑。沒有新的 shell 插值。
- **鍵的用途**:鍵只用在 `os.path.join(root, *norm.split("/"))`、`os.listdir`、`os.lstat`、`os.path.isfile`,以及比對字典。沒有拿去拼指令字串,也沒有拿去寫檔或刪檔。
- **鍵越界**:`_e2e_relpath_err` 擋掉絕對路徑、`..`、反斜線、`[*?`、控制字元與看不見的字元。我實跑了含符號連結的鍵 `core/lnk/x`(連到平台根外面),得到「不能經過符號連結」。`_gradle_has_build` 先對符號連結目標做 `isfile`,但只是存在探測,不讀內容,之後仍被 `_module_cmds_disk_issue` 擋下。大小寫不同的路徑只會回錯誤句,不會被放行。
- **環境變數與安裝腳本**:patch 沒有動 hook、安裝腳本或下載來源,也沒有新增密鑰或信箱。

## ①提示注入與輸出注入

已看,無。走過的路:
- 錯誤訊息、`_platform_cmd_key`、規格閘略過句、修正關卡句、`_kill_module_group` 的同名錯誤句、`_module_cmd_items` 的兩種錯誤、合約測試閘的探針句、`_module_cmds_some`,所有「鍵、平台名、資料夾名、測試檔路徑、測試名」都先過 `_module_cmds_show`,也就是 `_out_clean` 加 80 字截短。
- 指令原文只在探針失敗句裡出現,有過 `_out_clean(…, 300)`。
- 寫進殺傷力帳本與 `--json` 的 `module` 欄是正規化後的鍵。它先過 `_e2e_relpath_err`,所以沒有換行、零寬字元或 `[`,不會形成 `[[連結]]`。反引號會留下,JSON 序列化會跳脫換行。我實跑含反引號、`]]`、U+202E 的鍵,被規則擋下,訊息中的方向字元已被清成空白。
- 殘留的未消毒輸出:`_spec_gate_runnable` 退回舊路徑時的 `'/'.join(sorted(nocmd))` 印的是原樣平台名,還有修正關卡舊句的 `{it[1]}`。這兩處在改動前就是這樣,平台名來自設定檔,屬既有信任邊界,不列為發現。

## ③非刻意繞過的守衛

走過的路:
- **表寫成 null、0、空字串、`false`**:`"module_cmds" in spec` 且不是 dict,記 `module_cmds_error`。
- **表寫成 `{}`**:視為沒有表,是設計如此。
- **鍵打錯字、資料夾改名**:`_gradle_has_build` 找不到建置檔,記錯誤。
- **有 `module_cmds_error` 的平台**:合約測試閘、規格閘、修正關卡、一般殺傷力驗證都判證不出或記錯誤列,不放行。
- **標準錯誤被收起來**:警告不記入已講過,閘仍看 `module_cmds_error`。
- **舊版工具**:讀到有表的設定時會忽略這個鍵,退回平台 run_cmd。這是舊行為,不是新洞。
- **只剩一條需要提的路,見 s1。**

### s1 多平台設定下 `test.module_cmds` 靜默不生效、完全不提醒
- 攻擊路徑(③):
  - 誰:使用者本人或照常操作的 AI。
  - 從哪裡:在 `.lumos/config.json` 同時寫了 `platforms` 和最上層 `test.module_cmds`。
  - 送什麼:`{"platforms":{"android":{"profile":"kotlin-junit","run_cmd":"./gradlew test --tests '*{method}'"}},"test":{"module_cmds":{"core/money":"…"}}}`。
  - 拿到什麼:`load_platforms` 回傳 `derived=None`、標準錯誤為空,合約測試閘、規格閘、修正關卡與殺傷力驗證全部照平台 `run_cmd` 跑。使用者以為有逐模組保護,實際沒有。
  - 後果:通常是找不到測試而紅(擋住),不是新增的假綠。但 run_cmd 若剛好能在別的模組或同名測試上跑出綠,就會用錯指令判綠。
- 比較對象:同一個「最上層 `test` 在多平台下不生效」的情況,`test.run_cmd` 有 `_config_has_top_run_cmd` 提醒,這個新鍵沒有。作者在計劃的〈不做〉段明寫了不加提醒,理由是結果是紅不是假綠。
- 只能判到推論:「剛好能跑綠」需要特定專案型態,我沒有造出來。所以不升到 major。
- 回歸成本:加提醒大約是仿 `_config_has_top_run_cmd` 的幾行。

引句:「寫了 `platforms` 之後最上層 `test` 整段不生效是既有行為,這個鍵也一樣,而且不提醒。」
severity: minor
blocking: 否
依據: repro: `python3.14 t.py`(以 SourceFileLoader 載入 scripts/lumos,在臨時專案呼叫 `load_platforms`)
```
({'platforms': {'android': {...run_cmd...}}, 'test': {'module_cmds': {'core/money': '...'}}}) -> (derived=None, stderr='')
```

## 看過的檔

patch 內 `diff --git` 的每個檔都看過:
- README.en.md
- README.md
- docs/.canary-log.jsonl
- docs/.governance-log.jsonl
- docs/lumos-toolchain-knowledge/Issues/人裁run_cmd事前檢查漏擋與測試綁定的邊角.md
- docs/lumos-toolchain-knowledge/Issues/多模組專案只能設一條測試指令.md
- docs/lumos-toolchain-knowledge/Projects/Android多模組支援總路線_計劃.md
- docs/lumos-toolchain-knowledge/Projects/多模組依模組選測試指令_計劃.md
- docs/lumos-toolchain-knowledge/Systems/bound-tests-gate.md
- docs/lumos-toolchain-knowledge/Systems/gradle模組認法.md
- docs/lumos-toolchain-knowledge/Systems/guard-kill.md
- docs/lumos-toolchain-knowledge/Systems/test-profile-multiplatform.md
- docs/lumos-toolchain-knowledge/Systems/代碼審修正關卡.md
- docs/lumos-toolchain-knowledge/Systems/棧別提問表態閘.md
- docs/lumos-toolchain-knowledge/Systems/規格閘.md
- governance/anchor-baseline.json
- governance/replay/多模組依模組選測試指令/verdict.json
- scripts/lumos
- scripts/test_lumos.py
- skills/lumos-project-notes/reference.md

我逐行讀了 scripts/lumos 的 patch,其餘檔案只對 module_cmds 的安全面做了掃描,沒有逐行細讀。

共 1 條,blocking 0 條,max severity minor。臨時目錄已刪。
