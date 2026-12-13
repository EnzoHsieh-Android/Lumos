severity: minor

我沒有開臨時目錄(用不到),只讀了 `r3-pack-a.patch`、`r3-repair-a.patch` 和 `scripts/lumos`。收尾用整行字面指令刪那一層,原本就不存在,所以沒有東西被刪。

## 三問

**1. 分層與依賴方向:對齊。**
- 新碼都放在選擇點判讀那一帶(`_choice_layer_*`),跟鄰居同層。
- 找家節點走 `_impact_home_map` 加 `_nodehome_key`,跟 `scripts/lumos:79222`、`scripts/lumos:17793` 一樣。補丁特地改了註解說明為什麼不經 `_home_systems`(`scripts/lumos:91801`,那支會去掉 `.md`)。這個差別是對的。
- 讀 git 走 `_secev_git`(`scripts/lumos:10879`),跟派工詞點名的鄰居相同。
- 作廢判斷用 `_ns_superseded`,跟 `scripts/lumos:59657`、`scripts/lumos:5001` 一樣。
- 讀筆記欄位用 `_note_summary_entries` 加 `_slot_strip_keys` 加 `parse_decisions`,沒有另寫解析。
- 寫回路徑(`_situation_rule_point_gap`)反過來讀判讀層的資料,這個方向本來就有(它已經在用 `_CHOICE_LAYER_NAMES`),不算跨層直呼。

**2. 命名與錯誤處理:大致對齊,有兩處小差異。**
- 回傳都是 `(值, 原因)` 或 `(None, 原因)` 這種元組,訊息用 `_kill_esc` 消毒,跟鄰居一樣。
- `import bisect` 寫在函式裡,模組頂端 `scripts/lumos:57` 已經有,但 `scripts/lumos:5038`、`scripts/lumos:14636` 也是這樣寫,不算新做法。
- 差異見下面 F2 和 F3。

**3. 第二種做法:沒有 major。有三處「第二份寫法」,結構都沒壞。**
補丁處本身做對了一件事:把標題、段頭、「沒附」行抽成 `_choice_layer_src_title`、`_choice_layer_src_sechead`、`_choice_layer_src_skipline`,讓 `_choice_layer_src_block` 和 `_choice_layer_src_meas` 共用。這跟專案「別各寫一份」的習慣一致。

### Findings

#### F1 條目那幾行的版面,在兩處各算一次(補丁引入)
`_choice_layer_src_ecost` 用位元組算術重算圍欄、原文、圍欄、截斷標記,`_choice_layer_src_block` 又用逐行拼出同樣的版面。標題、段頭、沒附行已經共用,只有條目這一塊還是兩份。
有測試守著:`scripts/test_lumos.py:169770` 比較 `_choice_layer_src_meas` 和實際組出來的整塊大小,所以改一邊會紅。所以只列 minor。
引句:「return 2 * (len(f.encode("utf-8")) + 1) + len(txt.encode("utf-8")) + 1」
severity: minor
blocking: 否
歸因:有證據的修復引入(`_choice_layer_src_ecost` 在 r3-repair-a.patch 裡新增)

#### F2 切掉測試名平台前綴的做法,又多了一份(原有)
`_situation_rule_test_core` 自己 `load_platforms` 再呼叫 `_split_test_ref_ex`,失敗時退回 `_unwrap_backticks`。⚠ 鄰居本身就不一致:
- `_bind_name_problem`(`scripts/lumos:28402`)只在多平台時做檢查。
- `_choice_killing_name`(`scripts/lumos:91720`)嚴格切失敗後改用 `lenient=True`。
- `_kill_method_name`(`scripts/lumos:28577`)一律用 `lenient=True`。

新函式的退路是整串拆反引號,跟 `_choice_killing_name` 的 lenient 不同。同一個輸入(例如 `android:Foo`,但 `android` 沒定義)可能得到不同名稱。不過前面 `_bind_name_problem` 已經先擋了這種輸入,實際影響小。這是鄰居自己有三種寫法,我不硬判,交編排者。
引句:「測試名切掉平台前綴(_split_test_ref_ex,讀取端同一支)、拆掉頭尾一對反引號後的名稱;前綴不合法時退回整串拆反引號」
severity: minor
blocking: 否
歸因:有證據的原有漏查(不在 r3-repair-a.patch 裡)

#### F3 「人工驗條款已撤除」的判法在這支檔裡有第二份(原有)
`_choice_plan_view` 內嵌了 `all(str(m).startswith("已撤除") ...)`,跟 `_ns_tr_manual_clauses`(`scripts/lumos:60531`)是同一個判斷。註解說「同 `_ns_tr_manual_clauses` 的撤除判法」,但實際是複製,沒有抽成共用小函式。`_ns_tr_manual_clauses` 還多一道 `_ns_tr_retired(sp)`,兩邊現在能分歧。
引句:「and not all(str(m).startswith("已撤除") for m in r.get("manual") or [])}」
severity: minor
blocking: 否
歸因:有證據的原有漏查

#### F4 判讀層的函式和常數放在寫回區塊裡(原有)
`_choice_layer_has_commit` 和 `_CHOICE_LAYER_LOW_TRUST` 放在 situation-rule 寫回那一區(`scripts/lumos:96403` 附近),但讀端的 `_choice_layer_src_tail`(`scripts/lumos:93538`)也在用。其他 `_CHOICE_LAYER_*` 常數都集中在 `scripts/lumos:93300` 附近。只是放的位置不同,結構是對的。
引句:「_CHOICE_LAYER_LOW_TRUST = "⚠ 判讀第 2 層的依據裡有提交說明(可信度低),寫回前先跟人確認這真的是需求"」
severity: minor
blocking: 否
歸因:有證據的原有漏查

不對齊共 4 條,全數不擋。補丁處沒有引入新的第二種做法。
