severity: minor

審查範圍:收斂 spec 固定版本 1e219a35,對照 r3-snapshot.patch。repo HEAD 的計劃檔跟固定版本逐字相同,`git diff` 無輸出。我沒跑任何測試,也沒建臨時目錄,所以沒有東西要刪。

## 逐條裁定 S1–S16

| 條款 | 裁定 | diff 佐證 |
|---|---|---|
| S1 | 已實作 | `CHOICE_KILL_HINTS` 與 `_choice_hint_problems`,缺類別、多類別、空字串或純空白都判整張表壞。`choice_tables` 輸出 `hints`。`t_choice_kill_hints_table` 涵蓋表中四列。 |
| S2 | 已實作 | `_choice_hint_lines`、`_choice_boundary_hint`、`_choice_int_lit` 照左右位置、型別範圍與 `[0-9]` 比對實作。預期值表十二列都有案例,含 `count < 5` 得 4、`1__000L` 得 1000、全形數字不印、`x > 2147483647` 不印。行序是存活、為什麼、怎麼殺掉它、觀測、範圍項。四處輸出(choice-points、判成存活兩處、存活清單)和判讀材料都已接上。`_cks_after` 與 `_ck_env` 預設值照 spec 改。建議輸入跟提示寫在同一行(用「;」接),跟 spec「`_cks_after` 只略過三種行」一致,我不算偏離。 |
| S3 | 已實作(有 ⚠ 見文末) | `_choice_infect_elig` 涵蓋 ①–⑦,⑤ 排在 ④ 前面。節點跨行、節點不是運算式、`-1 < n`、`flags[i]`、break、continue 都有案例。「全 SBR 只叫一次、有 ROR 叫兩次」有對照測試。 |
| S4 | 已實作 | `_read` 分 infected、same、unreached,不認得的行略過,檔不見記觀測檔不存在,超過 8MB 記觀測檔超過上限。`_call` 對得到本批名字時拿掉那支重跑一次,對不到本批名字記觀測那一次跑不乾淨。 |
| S5 | 已實作 | `_apply` 與 `_solo` 實作兩階段:單獨也紅的拿掉,其餘重編,仍紅整組記觀測式編不過,嫌疑超過 `_CHOICE_COMPILE_SOLO_MAX` 整組記嫌疑太多且不逐個單獨編。`_choice_compile_suspects` 加 `cap=None`。嫌疑太多歸「套不上」,跟 spec 的 `_CHOICE_INFECT_WHY` 表一致。 |
| S6 | 已實作 | `window_left`、`_CHOICE_INFECT_MIN_SECS`、`_CHOICE_INFECT_CALLS_MAX`、`_InfectCompile.cap`。`_apply` 在 `got is None` 時先判,記時間不夠。原樹對照組耗 550 秒的新列由 `t_choice_infect_apply_out_of_time` 涵蓋。`_call_gate` 與 `_batch_gate` 處理餘額不足與呼叫次數上限,逾時記時間不夠。 |
| S7 | 已實作 | `_choice_infect_line` 同時比 `new_sha`、`tests_sha`,並處理 `_CHOICE_TESTS_UNKNOWN`、第 4 層各句、`cmd=False` 的判讀材料。`t_choice_infect_hint_lines`、`t_choice_infect_layer_redo_no_l4`、`t_choice_infect_unknown_tests_stale` 涵蓋新增列:new_sha 不同、不明標記、依覆蓋判不印過期、`--redo` 不接第 4 層。 |
| S8 | 已實作 | `--no-infect` 與 `LUMOS_SKIP_CHOICE_INFECT=1` 設 `infect_on`。run 事件記 `infect off`,帳上舊觀測照印。`t_choice_infect_off` 兩種開關都測。 |
| S9 | 已實作 | `_choice_kill_infect` 處理判殺掉時中斷。觀測途中第一個訊號走 `_situation_rule_signals` 與 `prep.on_signal`,一筆事件都不寫,`interrupted` 為真。總時限到時時窗為負,記時間不夠。例外記觀測程式例外。HEAD 比對用 `_lens_full_sha`。還原失敗有測試。 |
| S10 | 部分(見下) | 觀測式字串與 spec 逐字一致,`t_choice_infect_expr_contract` 與 `t_kotlin_str_lit_formfeed` 釘字串形狀。人工驗收紀錄不在 diff 內。 |
| S11 | 已實作 | `_batches` 依觀測測試集合分批,讀檔只算本批編號。`t_choice_infect_attribution` 涵蓋。 |
| S12 | 已實作 | 白名單、`_CHOICE_INFECT_TYPES`、四種結果驗證、關門事件表、`_gov_row` 的 `ck`、`_GOV_FIELD_TYPES`、`_gov_choice_count_infect` 與 `_gov_choice_count_killed`(觀測後被殺掉分三組)、`_render_gov_choice_infect` 無事件不印。 |
| S13 | 已實作 | `_choice_node_info` 以字元位移算 `node_s`、`node_e`,`t_choice_infect_node_chars` 含中文、UOI、C-33。 |
| S14 | 已實作 | `_infect_guard` 的呼叫帶 `source=_CHOICE_KILL_GATE`、`prep_only=True`,包 `redirect_stdout`。**上一輪「沒傳 on_row」已對齊**:現在不傳 `on_row`,程式註解寫明「不收 on_row 的錯誤列」,結尾補記平台組沒進準備。 |
| S15 | 已實作 | 新增三列都已對齊,見下。 |
| S16 | 已實作 | `_choice_infect_tests` 以 `p["order"]` 為底,只在條款經過且 keep 多於 pass 時取交集,並拿掉 abort。 |

上一輪我報的三條現況:
- **沒傳 on_row**:已對齊(見 S14)。
- **原樹對照組紅**:`_run` 先編原樹,`got[0] != 0` 時全記平台組沒進準備,不套觀測式、不跑合併呼叫。`t_choice_infect_control_red` 驗證只編一次且樹還原。
- **圍欄擋下**:`_kill_target` 回 None 的那一項記觀測式沒套上,其餘照跑。`t_choice_infect_target_fence` 驗證。

預期值表新列 CRLF 與重複行:`apply_compile` 改回文字模式讀寫,跟 `_kill_merge_apply` 同種。`t_choice_infect_crlf_apply` 用真實管線的多行 `old`,驗證觀測式和合批編譯都套得上、還原後位元組不變。「撤回保留原換行」已確實撤回。

## 縮水

(無)

## 未實作

## S10 人工驗收紀錄不在 diff 內
severity: minor
blocking: 否

引句:「改觀測式產生函式的提交要附一次重跑紀錄」

這個提交新增 `_choice_infect_expr`,diff 內沒有實驗專案六支測試的重跑紀錄(Verification 筆記或其他證據)。S10 的 `[manual:]` 靠人跑,對話裡驗不了。r1 與 r2 的規格符合席也報過同一點。建議由編排者在收尾前補紀錄,或明確記為後補。

## 多做

(無)。所有行為變更在 spec 都有對應。壞法 dict 的 `node_*` 欄位、`_kotlin_str_lit` 共用、`_kill_merge_pre` 抽出、`_cks_after` 與 `_ck_env` 的改動、06 手冊補述,spec 都有寫。

## ⚠ 交編排者

1. **S3 ⑦ 的合併前置檢查時機。** spec 把「測試名不能合併」「指令太長」寫進「可觀測的存活 ⑦」。實作把這兩條放在 `_InfectPrep._batches` 用 `_kill_merge_pre` 判,不在 `_choice_infect_elig`。記的原因字串一樣,預期值表那兩列也有 `_InfectPrep` 測試。兩處差別:
   - 這類存活會先被套觀測式並編譯一次,才在合併前被排除。
   - 「全部存活都不可觀測時不呼叫 guard kill」只對資格類原因成立,全部存活只因撞名或指令太長時仍會呼叫一次。
   我判不準算縮水還是可接受的實作拆法,暫不計入。
2. 小瑕疵:`t_choice_infect_too_many_suspects` 的 docstring 還寫「時間與環境類」,斷言與 spec 都是「套不上」。這只影響測試註解。

縮水+未實作共 1 條;最嚴重等級 minor;blocking 共 0 條
