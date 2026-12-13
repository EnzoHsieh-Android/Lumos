severity: minor

## 逐條發現

### A1 子指令的「什麼時候用」沒登記到 HELP_WHEN,自己寫在 parser 裡
severity: minor
blocking: 否
引句:「什麼時候用:對叢集做了部署、更新或擴縮之後,想知道它是不是真的在工作」
file: `scripts/lumos:95120`(`sub.add_parser("deploy-verify", …)`)
1. 專案規定頂層子指令的「什麼時候用」只放在 `HELP_WHEN` 一處(`scripts/lumos:93869`)。`_fill_help_when`(`:94059`)和測試 `t_…`(`scripts/test_lumos.py:30591` 起)都靠它,說明段也寫「單一來源是 HELP_WHEN」(`scripts/lumos:46`)。
2. 我用腳本掃過:所有 `sub.add_parser(…)` 頂層指令裡,只有 `deploy-verify` 不在 `HELP_WHEN`,文字直接寫在 `description=`。
3. 對照 `lint-new`(`scripts/lumos:95136`)是 `"什麼時候用:" + HELP_WHEN["lint-new"]`,文字仍留在 `HELP_WHEN`。
4. 現況不會壞:`--help` 看得到文字,覆蓋率測試的 90% 門檻也過。但之後改這句話的人要去兩處找。
重現:未能重現出失敗,只能用上面的掃描證明它是唯一的例外。

### A2 擋下後記帳的逾時,自己算了一套預算,沒用 `_inner_budget`
severity: minor
blocking: 否
引句:「left = _outer_budget(_DEFAULT_BUDGET) * _BUDGET_RATIO - (_tm.monotonic() - (_BUDGET_START or _tm.monotonic()))」
file: `scripts/hooks/claude/deploy-verify-hook.py:1447`(`_record_block`)
1. 對照 `stop-lint-hook.py:526` 附近:同樣是擋下後呼叫 `--record-stop-block`,逾時寫成 `max(1.0, _inner_budget(default=30.0))`。
2. 這支把 `_inner_budget` 的算式展開重寫一次,再加一個自己的 `_RECORD_TIMEOUT` 上限。同一支檔的 `:883` 也有一份同樣的算式。
3. 這個預算函式是各鉤子逐字複本、有守衛盯著的那一段。多出來的手算式不在守衛範圍,之後預算規則改了不會跟著改。
4. 同一處的例外處理也不同。鄰居用單一 `except Exception: pass`。這支分成逾時、OSError、非零結束碼三種,各記一筆 `mark`。這比較細,算改進,只是跟鄰居不同。
重現:未能重現,這是結構上的不一致。

### A3 檔頭說「只記、不擋」,同一支檔卻有收工擋
severity: minor
blocking: 否
引句:「之後收工時才知道有哪些部署還沒驗過。這支只記、不擋、不輸出任何東西給模型。」
file: `scripts/hooks/claude/deploy-verify-hook.py:5`
1. 同一支檔有 `_on_stop`、`_emit({"decision": "block", …})` 和 `systemMessage`,會擋、也會輸出。
2. 檔頭那句只對 PostToolUse 那半成立。鄰居檔頭(`stop-lint-hook.py:10` 附近)有照實寫出「擋停」。
3. 這是內部矛盾的文字。照它理解的人會誤判這支鉤子的行為。
重現:未能重現,讀檔頭與 `:1462` 即可對照。

### A4 放行時輸出 `systemMessage`,是專案鉤子裡沒有過的輸出形狀
severity: minor
blocking: 否
引句:「_emit({"systemMessage": f"本回合有 {len(probs)} 筆部署沒有通過驗收:"」
file: `scripts/hooks/claude/deploy-verify-hook.py:1488`
1. 對照鉤子的輸出形狀只有三種:
   - Stop 擋停:`{"decision":"block","reason"}`(stop-lint-hook.py、check-graph-sync.py)。
   - `hookSpecificOutput`(ci-status-hook.py:251、bypass-ask-hook.py:1182)。
   - 純 stderr。
2. 我用 grep 確認其他鉤子完全沒用過 `systemMessage`。
3. 這是第一個用它的鉤子。不放進 `reason`、直接給使用者看,是有意的,檔內有註解。但專案裡沒有先例,也沒有守衛或測試保證 Stop 事件下它的行為。
4. 我不判它對錯,只記為「新的形狀」。

### A5 `_shared()` 回的是臨時類別,不是共用模組本身
severity: minor
blocking: 否
引句:「sh._cache_dir_under_home, sh._claim_mark, sh._mark_name = _cache_dir_under_home, _claim_mark, _mark_name」
file: `scripts/hooks/claude/deploy-verify-hook.py:1493`
1. `stop-lint-hook.py:36` 附近的 `_shared()` 直接 `import _hookshared` 回傳模組。`check-graph-sync.py:46` 也是直接匯入。
2. 這支另造一個 `_Sh` 物件,逐個複製五個屬性。往後 `_hookshared` 新增名字,要記得同步改這個複製清單。

### A6 檢查清單格式錯印到 stdout,同一個函式的別種錯誤印到 stderr
severity: minor
blocking: 否
引句:「print(f"✗ 驗收清單格式錯:{e}")」
file: `scripts/lumos:47406`(`cmd_deploy_verify`)
1. 同一函式裡,`--workload` 格式錯(`print(f"✗ {bad}", file=sys.stderr)`)和用法錯都走 stderr。
2. 清單格式錯同樣是回 2 的參數類錯誤,卻走 stdout。鄰居 `cmd_lint_check` 的 rc2 錯誤走 stderr。
3. 腳本用 `2>/dev/null` 或只收 stdout 時,會把這類錯誤混進正常結果。

## 三問

1. 分層與依賴方向:對齊。
   - 鉤子沒有直接讀寫治理帳,擋下記帳是請可信的 lumos 做。這跟 `stop-lint-hook.py:526` 的 `--record-stop-block` 同一條路,主程式端 `_dv_record_stop_block`(`scripts/lumos:47743`)也比照 `_lint_new_record_stop_block`。
   - 主程式用的是既有函式:`_home_cache_write`(`:77469`)、`_home_cache_append_line`(`:77493`)、`_gate_event_or_warn`(`:1977`)、`_kill_proc_group`(`:29580`)、`_anchor_repo_root`。
   - 鉤子匯入共用模組的路線也跟 stop-lint、check-graph-sync 一樣(`_hookshared`,安裝清單與錨點清單都有補:`scripts/lumos:39991`、`:40938`、`:38642`)。
   - 快取目錄用 `_cache_dir_under_home("deploy-verify")`,所以也沿用了「超過 7 天自動清」的做法(`_hookshared.py:27`)。
   - 鉤子直接讀 `.lumos/config.json` 和收據檔,是讀取、不是寫入。`ci-status-hook.py:39` 也直接讀同一支設定檔,有先例。
   - 沒有跨層直呼。

2. 命名與錯誤處理:大致對齊,有 A2、A3、A4、A5、A6 五處小差異。
   - 結束碼:鉤子一律回 0,fail-open,走 `_guard(..., swallow=True)`,跟鄰居一樣。
   - 擋停形狀是 `{"decision":"block","reason"}`,佔名額後才輸出、寫不出去就退回名額,跟 `stop-lint-hook.py:383` 到 `:520` 同一個順序。
   - 主程式結束碼 0/1/2/3 的含義是新定義的。檔頭有註明,跟 `lint-new` 一樣各自說明自己的 3。

3. 第二種做法:沒有「另一套讀設定、原子寫檔、找 lumos」的做法。
   - 找 lumos:用 `_trusted_lumos` 逐字複本,跟各鉤子相同。
   - 原子寫檔:用 `_home_cache_write`。
   - 逾時預算:`_outer_budget` 和 `_inner_budget` 是逐字複本,只有 A2 那一處手算。
   - 待驗收檔的追加寫(`os.open` 加 `O_APPEND|O_NOFOLLOW`)是鉤子自己的。主程式放棄驗收時追加用的是 `_home_cache_append_line`。鉤子不能匯入主程式,所以兩端各一份。檔內有說明,不算第二種做法。
   - 還有幾處「兩邊各一份」,都有註解說明因為鉤子不能匯入主程式,不算第二種做法:
     - `_dv_sid_name` 對 `_mark_name`(`_hookshared.py:137`),規則一字不差(我比對過 regex 與 120 字上限)。
     - `_dv_read_pending` 對 `_read_pending`。
     - 收據欄位的 schema。
   - `_dv_mgmt_get` 自己用 `urllib`,沒用 `_http_get_json`(`scripts/lumos:50159`)。後者不能帶 Authorization,也會走環境代理,需求不同,可接受。
   - ⚠ 交編排者:鉤子裡複製了約 500 行的「切指令」段(`_Normalizer`、`_split_cmdsubs` 等)。正本在 `bypass-ask-hook.py`,別的鉤子沒有第二份。
     - 圖譜 `Systems/hook信任邊界.md:33` 把它記成有意的決策,也有守衛 `t_deploy_hook_verbatim_copies`。
     - 但 `_hookshared.py` 檔頭的分界原則是「漏帶只會功能退化的放共用模組,安全邊界相關的才複製」。切指令在這支鉤子裡只用來分類記錄,歸哪一邊,專案沒有明確先例。
     - 我不硬判是否算「第二種做法」。

表態記錄(py-eventloop 答「不適用」):我開檔驗過,句子為真。
- `_fit` 的 `while True`(`deploy-verify-hook.py`,patch 約 1103 行)每一圈都縮短資料,再清空欄位,最後 `return None`,不是輪詢。
- 對照的三支鉤子(lumos-entry、stop-lint、bypass-ask)用 `grep -c "while True"` 數過,都是 0。
- 所以這條不報。

不對齊共 6 條,其中 major 0 條。另有 1 條 ⚠(複製切指令段)交編排者。

臨時目錄已清,我沒建過,路徑本來就不存在,`rm -rf` 已照指令跑。
