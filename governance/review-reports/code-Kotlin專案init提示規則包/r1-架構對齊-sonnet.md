severity: minor

這份 diff 的結構跟鄰居一致,沒有第二種做法或跨層直呼。有一條 minor 和兩個判不準的 ⚠。對照行號取自被審版本 74c965b50 的 scripts/lumos。

## 問 1 分層與依賴方向:對齊
- 新增的 `_init_kt_lint_hint`(38525)掛在 `_init_additive_setup` 收尾,緊接 `_init_lint_hint`(38476、38515),位置和呼叫方式跟 eslint 那支一樣。
- `_kt_lint_unwired` 只呼叫既有的 `_is_toolchain_repo`(37920)、`_lint_load_and_validate`(44962)、`_stack_ext_counts`(38783)。範本取路徑用既有的 `_kt_toolchain_root`(43135)。沒有跨層直呼。
- 健檢 F 段兩處呼叫都放在既有分支鏈裡,用空清單 `warn([], …)`,跟 eslint「還沒接上」那則(4198 附近)的形狀一致。
- 這條新分支只擋「沒宣告」的情況,不影響「有宣告」的分支。
- 偵測 Kotlin 沒有另立一套。`_stack_ext_counts(root).get(".kt")` 是既有的數副檔名函式,它自帶略過 `node_modules` 等目錄的剪枝。
- 宣告有沒有 `kt` 鍵,`_lint_decl_view`(47165)沒有暴露這個資訊,所以自己讀 `"kt" in c` 不算重複造輪子。判斷方式跟 `_lint_android_ci_advisories`(44804)的 `config.get("kt")` 同義。

## 問 2 命名與錯誤處理:大致對齊,有 F1
- 命名:`_init_kt_lint_hint`、`_kt_lint_unwired`、`_KT_LINT_*` 都照鄰居的 `_init_lint_hint`、`_KT_CATALOG_REL`、`_KT_SIT_Q` 一路。
- 印訊息:init 收尾用 `  ⚠ …` 開頭,指令 `lumos doctor` 另起一行縮排,跟 38521–38522 一樣。健檢走 `warn([], 標題, 建議)`,不計 issues。
- 壞宣告時回 False 不疊一句,有註解說明,跟「F 段另一則會講」一致。

### F1 `_kt_lint_unwired` 自己重載宣告檔
severity: minor
blocking: 否
對照:`run_doctor` 在 F 段開頭已經載入 `_lf = _lint_load_and_validate(...)`,並用 `_lfv` 看宣告狀態(4194–4195)。新函式 `_kt_lint_unwired(root)` 自己再呼叫一次 `_lint_load_and_validate`,在 F 段又重載一份宣告。F 段裡它被呼叫的兩處也各自重載一次。eslint 那支 `_linter_config_hits` 只吃 root、不碰宣告檔,所以沒有這個問題。init 收尾沒有現成的 `_lf` 可傳,所以那一端合理;只有 doctor 端的重複算是小偏差。
引句:「    lf = _lint_load_and_validate(root)」
佐證:file: `scripts/lumos:38545`(新函式內);對照 file: `scripts/lumos:4194`

## 問 3 第二種做法:沒有 major,有兩個 ⚠
- 函式內 `import json as _j` 和 `import shlex` 是 repo 慣例。檔內 `import json as _j` 有 106 處,函式內 `import shlex` 在 470、24558、27799 都有。頂層沒有 json 或 shlex 的 import,所以局部 import 反而對齊。
- ⚠ `$HOME/` 縮寫:diff 用 `"$HOME/" + shlex.quote(base.relative_to(Path.home().resolve()).as_posix())` 自己縮寫。
  - 專案裡目前只有解析方向的程式(45561–45562 把 `$HOME/` 展開成絕對路徑)和一處寫死的 `export PATH="$HOME/.local/bin:$PATH"`(36890)。
  - 沒有「把絕對路徑縮成 `$HOME/…`」的現成 helper,所以不算第二種做法。
  - 這是專案裡第一個產生端,之後若有第二個產生端,建議抽成共用函式。判不準,交編排者。
- ⚠ Kotlin 偵測口徑:diff 的主題是 Kotlin/Android,但判斷只看有沒有 `.kt` 檔,不判 Android。專案裡另有 Android 判法(`_KT_BUILD_ANDROID` 搭配 `_android_build_texts`,44685、44812),Kotlin 伺服端專案也會被印出這則。
  - 這段偵測的註解沒有講明是刻意放寬,而且 `_KT_LINT_UNWIRED` 的字面也沒限定 Android。
  - 鄰居 eslint 的 `_linter_config_hits` 偵測的是「工具設定檔」,不是語言,所以沒有現成的口徑可對。判不準,交編排者。
- 測試端:`_kt_skeleton` 是新的 helper,而鄰居用 `_lint_hint_repo`、`_doctor_f_section`。init 測試要真跑 `init` 子程序,骨架需要 git 和 `build.gradle.kts`,所以另立可以理解。doctor 測試有重用 `_lint_hint_repo` 和 `_doctor_f_section`,沒有問題。

不對齊共 1 條,其中 major 0 條。另有 2 個 ⚠ 交編排者。

這份報告的暫存目錄已依指示刪除。
