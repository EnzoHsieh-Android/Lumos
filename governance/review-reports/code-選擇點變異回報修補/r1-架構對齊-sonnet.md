severity: minor

我只比對 diff 和既有做法是否一致，不找 bug。鎖檔 `/Users/enzo/.cache/lumos/dispatch-lens/b39e495aac28c371a163d2842ff7679dca3e21f21b1437d47aba2133801969ac.json.warming` 在我檢查時不存在，沒有要處理的鎖。

## 問題 1：分層與依賴方向
**對齊。**
- **共用層沒有被拉去判 choice-kill 的事。** `cmd_guard_kill` 只多了一個通用的 `timeout_s` 欄位，由 `_kill_timeout_field` 帶進三處：`on_row`、`result_out`、殺傷力帳本(`_kill_log_rows`)。這個欄位跟既有的 `fail_excerpt` 白名單是同一種擴法，見 `scripts/lumos:29516`、`scripts/lumos:28193`。
- **Gradle 判斷留在 choice-kill。** `_choice_timeout_gradle` 只在 `_ChoiceKillRun.finish` 裡呼叫，不進 guard-kill 的共用列(`scripts/lumos:82431`、`scripts/lumos:83437`)。
- **規則包沒有反向依賴 lumos。**
  - `check.py` 的 `_choice_first_cand` 只讀自己的常數 `CHOICE_FIRST_CAND` 和讀好的列。
  - 它的位置、回傳 `(out, probs)` 的形狀和 `_choice_retired_problems` 一樣，見 `configs/ast-grep/kotlin-android/check.py:1565`、`:1646`。
  - lumos 這邊用 `tables.get("first")` 讀取，跟 `tiers=tables.get("tiers")` 同一種讀法(`scripts/lumos:81925`)。
- **呼叫鏈跟鄰居一樣。** `_choice_pick` 把 `first=` 轉給 `_choice_pick_iter`，寫法跟 `tiers=` 一樣(`scripts/lumos:81819`)。我查過 `_choice_pick`、`_choice_pick_iter`、`_choice_kill_judge` 的呼叫端，各只有一處，沒有漏改的呼叫點。

## 問題 2：命名與錯誤處理
**大致對齊，有兩條 minor，見下。**
- **互斥擋下的做法跟既有的一致。** `cmd_choice_layer` 的互斥擋下走 `_situation_rule_say`，印「擋下:…」到 stderr 並回 rc 2，跟 `cmd_situation_rule` 的 `--point 跟 … 互斥` 同一路(`scripts/lumos:86491`、`:80151`)。`cmd_home` 的註解也明講不用 argparse 互斥群組(`scripts/lumos:90649`)。
- **命名慣例照舊。** 常數 `_CHOICE_TIMEOUT_WHY` 緊鄰 `_CHOICE_BASE_RED`，註解寫法和用途相同，見 `scripts/lumos:18578`、`:18767`。
- **型別判斷照鄰居。** `type(v) is int and v > 0` 跟 `CHOICE_TIERS` 的寫法相同。

## 問題 3：第二種做法
**沒有引入第二種做法。**
- **Gradle 判斷** 重用既有的 `_gradle_task_list`，沒有另寫字串比對。
- **互斥判法** 沒有既有的通用函式可對。專案裡只有各指令各自手寫的檢查，所以新的表格式 `_choice_layer_mode_conflict` 不算違反。
- **取整** 用的 `math.ceil` 跟檔內其他秒數處理一致(`scripts/lumos:84796`、`:85776`)。
- **測試輔助** 沿用 `_ck_repo`、`_ck_run`、`_ckl_cmd`、`_mk_kill_env`。`_ckl_fresh_template` 是把原本 inline 的另載模組寫法收成函式(`scripts/test_lumos.py:155696` 與 `:155720`)。

## 不對齊的 findings

### Finding 1
severity: minor
blocking: 否
引句:「`first, fp = _choice_first_cand(out["choice"])`」
佐證 file: `configs/ast-grep/kotlin-android/check.py:1538`
說明：`choice_tables` 的回傳字典，其他鍵(`choice`、`arid`、`categories`、`tiers`、`hints`)都在開頭那個字面值裡一次宣告。只有 `first` 是之後才用 `out["first"] = first` 補上(約 `:1567`)。結構沒錯，但回傳的鍵集合散在兩處，讀的人要往下翻才知道有 `first`。

### Finding 2
severity: minor
blocking: 否
引句:「`return f"{head}:輸出摘錄:{' '.join((excerpt or '').split()) or '(沒有輸出)'}"`」
佐證 file: `scripts/lumos:82416`
說明：其他 no_result 原因一律是「原因:摘錄」，摘錄前沒有標籤，空摘錄就只剩原因(同函式最後一行 `scripts/lumos:82423`)。逾時這一條多了「輸出摘錄:」標籤和「(沒有輸出)」佔位，同一個 `reason` 欄位出現兩種摘錄格式。這是計劃〈做法〉2 明定的，結構對，所以只列 minor。

⚠ 交編排者的兩點，判不準所以不硬判：
- `cmd_guard_kill` 裡 detail 寫死「壞版測試跑超過時限」(`scripts/lumos:29517`)，跟 choice 層的 `_CHOICE_TIMEOUT_WHY` 是同一句話、兩處各寫。共用層不能反向依賴 choice 常數，所以這是分層下的合理重複，不算 finding。但要注意日後改字樣得兩處一起改，目前只有測試 `t_choice_kill_timeout_reason_secs` 會抓到。
- `_choice_pick_iter` 裡 `row["category"] == "ROR"` 的判斷，在 `_choice_first_cand` 已經篩過一次，lumos 這邊再判一次是重複防呆。專案沒有對照可比，兩邊都留著也不構成第二種做法。

不對齊共 2 條，其中 major 0 條

臨時目錄 `/tmp/lumos-seat-work/code-選擇點變異回報修補/架構對齊-sonnet` 只建了空的 `tmp/` 子目錄，沒有放任何實驗檔，也沒有開任何子程序。清理照編排者的整行指令跑：`rm -rf /tmp/lumos-seat-work/code-選擇點變異回報修補/架構對齊-sonnet`。
