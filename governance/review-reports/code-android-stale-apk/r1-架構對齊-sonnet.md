severity: minor
**架構對齊結果:6 條不對齊,我判定的 major 是 0 條,max severity 是 minor。** 其中第 1 條(iOS 刪、Android 移開兩套做法)照嚴重度錨可能該算 major,我標 ⚠ 交編排者。本次只讀檔,沒跑任何測試或建置,沒建暫存目錄。

## 問 1:分層與依賴方向 —— 對齊
- 腳本只碰裝置,判定和寫紀錄仍交給 `lumos android-e2e judge`。`mark_red` 也是走 `lumos()` 子程序,沒有自己寫紀錄(對照 `scripts/templates/android-e2e-run.sh:332`、`ios-e2e-run.sh:349`)。
- `lumos` 端的 `_e2e_full_record` 仍經 `_e2e_record_update`(`scripts/lumos:64543` 一帶),鎖、原子寫和捷徑守衛都沒有繞過。
- `_e2e_gate_worktree_newer` 重用 `_e2e_load_json`、`_e2e_record_err`、`_e2e_gate_times_err`、`_e2e_ts`,沒有跨層直呼。
- 推送閘原本判定讀提交樹,現在多讀工作目錄那份紀錄。這是有意的新行為,已寫進決策 d2。

## 問 2:命名與錯誤處理 —— 大致對齊,有小出入
- `_e2e_` 前綴、`(值, 錯誤訊息)` 回傳、`_e2e_gate_block` 出口、腳本的 `say`/`die`/`st.fail` 都跟鄰居一致。
- `_e2e_gate_body` 改成放行也 `raise _E2eGateStop`,既有的 `_e2e_gate_done`(`scripts/lumos:65633`)本來就用丟例外帶放行結果,不列。
- 出入見第 2、3、4、6 條。

## 問 3:第二種做法 —— 有一處要裁
- `Steps.fail`、`mark_red` 照「兩邊照抄、測試比語法樹」的慣例,`_IE_SHARED` 和 `_ie_diff` 都有補上,對齊。
- `_e2e_keep_old` 是把既有那支擴成整套和按功能共用,沒有另寫一支。
- `move_file` 不是 `shutil.move` 的重複:它多了先寫暫名再換名,repo 裡沒有同功能的共用函式。
- 出入見第 1、5 條。

## Findings

**1. ⚠ 同一個「舊產物充數」問題,兩支姊妹腳本解法不同**
iOS 是建置前直接刪,Android 是移到 `previous.apk`、建成才刪、沒建成印還原指令。圖譜有寫 Android 為什麼移開(救得回來),但這個理由對 iOS 一樣成立,沒寫 iOS 為什麼照舊刪。Issue 原本的修法也寫「照 iOS 那支」。下一個接手的人(例如加第三個平台)要自己猜該照哪套。兩邊產物形狀不同(資料夾與單檔),技能文件也分開寫明了行為,所以我暫給 minor。編排者若認定這就是「第二種做法」,應升 major。
引句:「建置前先把上次的 APK 移開:build 接了管線會吃掉失敗、產物也可能放到別處,那時指令照樣回 0,不移就拿舊的去驗。」
severity: minor
blocking: 否
依據: file: `scripts/templates/ios-e2e-run.sh:510`

**2. 同一種失敗,兩支腳本記在不同的步驟名**
「建完找不到產物」iOS 記成 `install` 步,Android 記成 `build` 步。iOS 計劃寫步驟名沿用 `build`、`install`,讀 `steps.json` 或 logs 的人會看到兩種歸法。
引句:「st.fail("build", f"建完找不到 {rel}(或它是捷徑)」
severity: minor
blocking: 否
依據: file: `scripts/templates/ios-e2e-run.sh:519`

**3. 讀工作目錄紀錄時自己判捷徑,沒用共用守衛**
寫端用 `_repo_path_unsafe` 逐層擋捷徑。新的讀端只看最後一層,`.lumos` 或 `e2e-records` 是捷徑時照樣跟過去。最後一層是捷徑時回 `(None, None)` 靜默略過,跟這道閘「判不清就擋」的寫法相反。`scripts/lumos:82326` 一帶的註解記過同一類審查發現,當時改成讀寫兩端同一支。
引句:「if p.is_symlink() or not p.is_file():」
severity: minor
blocking: 否
依據: file: `scripts/lumos:64549`

**4. `mark_red` 判斷 judge 成敗的方式跟鄰居不同**
腳本裡呼叫 `lumos` 的既有寫法看回傳碼(`rc != 0`)。`mark_red` 丟掉 rc,改用「stderr 有沒有字」判斷,而且不論成敗都印「先前的通過還沒能作廢」。兩支腳本照抄,所以兩邊都是如此。
引句:「_, _, err = lumos("android-e2e", "judge", run_dir, "--repo", root, *(["--no-record"] if SELECTIVE else []))」
severity: minor
blocking: 否
依據: file: `scripts/templates/android-e2e-run.sh:332`

**5. 新測試檔另寫了一套中斷輔助和假 Maestro 劇本格式**
`_esb_cut` 和既有的 `_ie_term_when` 做同一件事:起腳本、等旗標檔、送訊號。新版多了可選訊號、輸出寫檔。假 Maestro 也另立 `plan`/`n` 格式,既有的是 `rcs`,而同一支新檔的 `t_android_e2e_stale_apk` 又用 `rcs`。把 `_ie_term_when` 加訊號參數比較一致。SIGKILL 時用檔案接輸出有其必要,所以不判 major。
引句:「def _esb_cut(root, fake, env, script, sig, *args, flag="pid"):」
severity: minor
blocking: 否
依據: file: `scripts/lumos_tests/test_ios_e2e.py:671`

**6. ⚠ 紀錄多了判定會讀的 `red` 欄,版本號和型別驗證沒跟**
上次為判定新增欄位(`checks`)時,升了 `E2E_RECORD_SCHEMA` 到 2,並在 `_e2e_record_err` 驗型別。`red` 兩樣都沒做:舊版 lumos 讀新紀錄會忽略它,不會提示更新。讀取端用 `is True`,型別不對不會崩。要不要升版牽涉舊版相容的取捨,交編排者。
引句:「runs["red"] = True」
severity: minor
blocking: 否
依據: file: `scripts/lumos:63492`

## 固定席筆記逐條判
我依派工附的摘要行和 diff 範圍判,沒逐篇打開全文。
- **`guard-kill`(兩條合約)**:不影響。diff 沒動 guard kill 的回傳碼或 `--json` 輸出。
- **`bound-tests-gate`**:不影響。改的是端到端驗收那一道和 Android 腳本,合約綁定測試的執行邏輯沒動。
- **`測試執行器`**:不影響。新分檔的檔頭和放置位置照既有分檔。
- **`測試假綠形態`**:不破壞。新測試多處有「★前置★」斷言證明現場成立。
- **`lumos-cli-read`**:不影響,沒動 search。
- **`lumos-cli-lifecycle`**:不影響,沒動 re-inject。
- **`pitfalls-code-loop`、`loop-convergence-recording`**:不影響。`code-loop check` 的介面和審查帳沒改,只是端到端驗收多一種擋下原因。
- **只列名的 `reversibility-governance-ledger`、`design-loop`、`canary-audit`、各 `slim-*` 與計劃筆記**:從 diff 看沒有碰到它們的功能面,我沒打開查證。
- **`test-quality-handbook`、`arch-alignment-lens`、`授權與歸屬`**:不影響。新測試檔有 SPDX 檔頭。

不對齊共 6 條,沒有重大的;第 1 條要不要升級待編排者裁
總結:最高等級是 minor

相關檔案:
- `/Users/enzo/orca/workspaces/lumos-toolchain/android-stale-apk/governance/review-reports/code-android-stale-apk/r1-snapshot.patch`
- `/Users/enzo/orca/workspaces/lumos-toolchain/android-stale-apk/scripts/lumos`
- `/Users/enzo/orca/workspaces/lumos-toolchain/android-stale-apk/scripts/templates/android-e2e-run.sh`
- `/Users/enzo/orca/workspaces/lumos-toolchain/android-stale-apk/scripts/templates/ios-e2e-run.sh`
- `/Users/enzo/orca/workspaces/lumos-toolchain/android-stale-apk/scripts/lumos_tests/test_e2e_stale_build.py`
