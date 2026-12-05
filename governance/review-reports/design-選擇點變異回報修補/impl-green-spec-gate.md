# 實作後規格閘(綠燈)

- 時間:2026-12-05 08:47 +0800
- 版本:5c118fbd2 加工作目錄裡四篇的實作(提交前跑)
- 指令:`python3.14 scripts/lumos spec-gate Projects/選擇點變異回報修補_計劃`(rc 0)

```
[spec-gate] 計劃風險: 高(關鍵字「錨點」(第 174 行,守衛面);連到 Systems/guard-kill(risk/守衛面);實務隱患節缺已排除行:守衛面)
    風險高=還原提交之後外面還要人收拾(金流、對外送出、資料不可逆、守衛面)或沒證明不用,照走設計審;要當風險低:硬訊號一個都不能命中,且「## 實務隱患」節裡四類各一行 `已排除:<類>:<理由≥4 字>`
[spec-gate] 舊否決: 圖譜寫下的有 674 筆;動手前跑 lumos rejections 讀完、按概念比對,撞到先問人
[spec-gate] 依據來源: ✓ 6 列
[spec-gate] 範圍覆蓋: ⚠ 舊計劃:這份計劃的條款都還沒標範圍(不逐項列;條款定義行補 [scope:N] 才會檢查)
[spec-gate] 條款綁定: ✓ — 10 條全標(綁了 10/靠人 0;句式與回退節已驗)
[spec-gate] 預期值表: ✓ — 16 列(指紋 546e36838145);推送前要簽:lumos signoff '選擇點變異回報修補_計劃' --expected --note "<確認了什麼>"
[spec-gate] 跑: S1 綠(t_choice_layer_mode_conflict)
[spec-gate] 跑: S2 綠(t_choice_layer_mode_conflict)
[spec-gate] 跑: S3 綠(t_guard_kill_timeout_detail_secs)
[spec-gate] 跑: S4 綠(t_choice_kill_timeout_reason_secs)
[spec-gate] 跑: S5 綠(t_choice_kill_timeout_gradle_hint)
[spec-gate] 跑: S6 綠(t_choice_kill_survived_ran_n_tests)
[spec-gate] 跑: S7 綠(t_choice_pick_ror_boundary_first)
[spec-gate] 跑: S8 綠(t_choice_pick_ror_boundary_first)
[spec-gate] 跑: S9 綠(t_choice_tables_first_cand_problems)
[spec-gate] 跑: S10 綠(t_choice_pick_boundary_first_keeps_disposed)
[spec-gate] 相依回歸: [R1] 當本計劃落地,Systems/guard-kill 的「guard kill rc 優先序:survived→rc1、drifted/a…」應維持 ← t_guard_kill_rc_precedence
[spec-gate] 相依回歸: [R2] 當本計劃落地,Systems/guard-kill 的「guard kill --json 模式**成功跑完時(rc 0/1)** st…」應維持 ← t_guard_kill_json_purity
[spec-gate] 相依回歸: ✓ — 2 支全綠(來自 1 個節點)
[spec-gate] 資安登記: 連到的節點登記了 0 條護欄();格子算不出來(status=unknown),open 數不印
[spec-gate] 匯總: 條款 10/綁了 10/靠人 0/紅 0/綠 10/弱證據 0/相依回歸 2 支綠
    紅=新行為還沒做、綠=既有行為或已做完,兩種都合法;風險高只印不擋。接著走:
    lumos loop next
```

## 改壞驗證(每條新判斷分支改壞一處,清 __pycache__ 後跑綁的測試,全部翻紅、還原後綠)

| 改壞 | 測試 | 結果 |
|---|---|---|
| 模式互斥判定一律回 None | t_choice_layer_mode_conflict(S1、S2 六案) | 紅 |
| 取份讀的選項只剩 --list | t_choice_layer_mode_conflict(照抄手冊兩案) | 紅 |
| 拿掉取份「這次的 --diff/--branch/--redo 不看」那行 | t_choice_layer_mode_conflict | 紅 |
| 結果檔加 --part 的專句拿掉 | t_choice_layer_mode_conflict(S1) | 紅 |
| _kill_timeout_field 一律回空 | t_guard_kill_timeout_detail_secs(三處白名單) | 紅 |
| 逾時列不寫 detail 字樣 | t_guard_kill_timeout_detail_secs | 紅 |
| 逾時摘錄退回 detail | t_choice_kill_timeout_reason_secs(字樣出現兩次) | 紅 |
| 秒數放進冒號前段 | t_choice_kill_timeout_reason_secs(統計鍵) | 紅 |
| 拿掉「(沒有輸出)」 | t_choice_kill_timeout_reason_secs | 紅 |
| 是不是 Gradle 一律 True | t_choice_kill_timeout_reason_secs(非 Gradle 不印) | 紅 |
| 只看第一個詞是不是 gradlew | t_choice_kill_timeout_gradle_hint(cd app && 那案) | 紅 |
| 拿掉 Gradle 提示那行 | t_choice_kill_timeout_gradle_hint | 紅 |
| 存活數 N 不扣基準不綠 | t_choice_kill_survived_ran_n_tests | 紅 |
| 存活改回固定字串 | t_choice_kill_survived_ran_n_tests | 紅 |
| 優先候選不看唯一就排第一 | t_choice_pick_ror_boundary_first(跨行不唯一那案) | 紅 |
| 不把優先候選排第一 | t_choice_pick_ror_boundary_first | 紅 |
| _choice_file_points 的 partial 不帶 first | t_choice_pick_ror_boundary_first、t_choice_points_batch5_stable | 紅 |
| 自檢不驗值 | t_choice_tables_first_cand_problems | 紅 |
| 表裡沒有的鍵也回報 | t_choice_tables_first_cand_problems | 紅 |
| 不看類別是不是 ROR | t_choice_tables_first_cand_problems | 紅 |
