severity: minor

## 四問(架構對齊)

**1. 分層與依賴方向:對齊,而且比修前乾淨。**
- 修前 `_choice_human_lines` 直接收 `decs`,選擇點整理層必須認得「沒講定的決定」。修後改收併題函式 `merge`,併題函式在 `cmd_choice_points` 接上:`scripts/lumos:95856`。整理層不再認得決定,方向是指令層 → 決定區段,沒有反向。
- 選擇點整理文字的函式 `_choice_human_lines` 在 `scripts/lumos:101300`,現在只有一個呼叫端 `_choice_points_human`(`scripts/lumos:95871`)。推送閘沒有呼叫它,所以不給 `merge` 就等於輸出不變。
- 決定區段呼叫 `_choice_layer_work`、`_choice_layer_prune`、`_choice_layer_json`、`_choice_layer_read_part`:`scripts/lumos:20754`、`20757`、`20778`、`20766`。這是計劃寫明的「改成可指定資料夾名、不複製一份」,沒有跨層直呼。

**2. 命名、錯誤處理、離開碼、輸出方式:對齊。**
- 無前綴的 `_one_line` 改成 `_sd_line`,全 repo 已沒有 `_one_line`、`_sd_flat`、`_sd_vault_rel` 的殘留。這是修前沒前綴的命名不一致,修後補上。
- `_choice_layer_print_part` 抽出後,兩邊訊息跟修前逐字一致:`scripts/lumos:99042`、`20788`。
  - 選擇點版的「清單不在了,重跑 …」與「;重跑 …」沒變。
  - 決定版的 `again=""` 與 `_SD_LIST_GONE` 沒變。
  - 都走 `_situation_rule_say`,離開碼不變。
- `_sd_record` 開頭補 `_choice_layer_prune`(`scripts/lumos:20930`),跟選擇點收答案的做法一樣:`scripts/lumos:99211`。`_sd_part` 不清,跟 `_choice_layer_part_cmd` 一樣,取份只讀不改。

**3. 有沒有引入第二種做法:修補本身沒有新增;只有一處值得記(F1)。**
- 讀檔:`_sd_list` 的 JSON 讀取改走 `_choice_layer_json`(`scripts/lumos:98985`),`_choice_layer_list` 也走它(`scripts/lumos:98999`)。原本兩份讀法合成一份。
- 消毒:`_so_flat`(`scripts/lumos:19122`)取代 `_sd_flat` 和 `_SoText` 裡的內嵌寫法,印字沿用 `_so_show`,沒有新增另一種消毒。
- 路徑:`_so_vault_rel`(`scripts/lumos:20179`)把 `_so_report` 與 `_sd_` 兩份相同的算法合成一份。`_ns_vault_rel`、`_drift_vault_rel`、`_arch_target_vault_rel` 是「從樹或清單找圖譜」,語意不同,不算重複。
- 排序與併題:仍用 `_ask_rank`(`scripts/lumos:101101`)與 `_choice_ask_groups`(`scripts/lumos:101106`),沒有改動。

**4. 落點:對齊。**
- 程式都在 `scripts/lumos` 既有區段,測試在 `scripts/test_lumos.py` 的 `t_spec_decisions_` 系列。
- 計劃補了〈做法〉的指紋說明、S10 與 S11 的新綁定測試,以及〈依據來源〉表一列。Verification 只改措辭。

## 發現

### F1 指紋與材料對「改名」用兩種讀法,跟 repo 其他處一律 `--no-renames` 的做法不同
severity: minor
blocking: no
引句:「whole = diff("--no-renames") if raw and b"\nrename from " in raw else raw」
依據: file: `scripts/lumos:20567`
- 對照:同類「改名認不認得出來要看暫存了沒」的問題,repo 其他處一律單次 `--no-renames`,沒有雙讀。
  - `scripts/lumos:58230`(註解 58215 寫明理由,是改名的舊路徑也算、跟提交後一樣)
  - `scripts/lumos:28826`
  - `scripts/lumos:91904`
- 這裡是第一次問 git 用 `_NS_DIFF_ARGS` 的 `-M`(`scripts/lumos:61792`),有 `rename from` 才第二次用 `--no-renames` 重問。
- 結果:`files`(給 AI 看的材料)是認改名的版本,`sha`(指紋)是不認改名的版本。同一份改動有兩種解讀,後人改一邊容易漏改另一邊。
- 這是刻意的:測試 `t_spec_decisions_stale` 的「材料只附改到的那一行」要求材料認改名。所以結構上站得住,只是比 repo 慣例多一條分支,等級 minor。
- 兩邊不一致時 `files` 與 `sha` 對不上,現在只靠 `t_spec_decisions_stale` 一支測試守。
- 歸因:修補造成的。修前版(`git show 01d8a6b1b76f:scripts/lumos`)只問一次,指紋與材料用同一份,沒有雙讀。這也是修前「改名的檔暫存後被誤報成又改過」那個問題的來源。

## 三問

1. **修補要解的問題解了嗎?** 照讀碼判斷解了:指紋走 `plain`(不認改名),暫存前後一樣。我沒有跑測試,這席只判架構,手上的證據是 `t_spec_decisions_stale` 新增的那段。
2. **修補處的相鄰路徑還成立嗎?**
   - `choice-layer --part`:訊息逐字一致,見四問第 2 點。
   - 收判讀結果:`_choice_layer_list` 讀檔後的形狀驗證沒動。
   - 推送閘那份清單:沒有呼叫端傳 `merge`,輸出不變。
   - 一個邊角行為(不算結構問題):`_choice_human_asks` 現在在涵蓋 0 個存活時印「沒有存活」。原本會印「涵蓋 0 個存活」。
3. **同一個案例修前修後各是什麼?** 列完清單後改名的檔:修前暫存前後指紋不同,被報成又改過;修後指紋相同,不報。我沒有另外造案例重現,只讀程式與新增的測試。

## 固定席

- `Systems/lumos-cli-read`、`lumos-cli-lifecycle`:不受影響。改動沒碰 search 與 re-inject。
- `Systems/guard-kill`、`bound-tests-gate`、`loop-convergence-recording`、`pitfalls-code-loop`:不受影響。改動沒碰 guard kill 的離開碼、推送閘綁定測試的判定、收斂記帳或 pitfalls 分級;`scripts/lumos` 與 `scripts/test_lumos.py` 只是牽連檔。
- `Systems/design-loop`:不受影響。規格閘多印的提醒不改任何一道檢查擋不擋;這份 diff 只改 S13 的測試案例。
- `Systems/測試假綠形態`:有關聯。新增的測試(`t_spec_decisions_stale` 的改名案例)有 ★前置★ 斷言證明現場成立,符合那條 INVARIANT。
- 其餘只列名的節點(`測試執行器`、`check-r-guard`、`cochange-guard`、`canary-audit` 等):不受影響。

最高等級:minor(F1)。
