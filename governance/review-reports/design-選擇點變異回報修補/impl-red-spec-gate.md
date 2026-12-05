# 實作前規格閘(紅燈證據)

- 時間:2026-12-05 07:11 +0800
- 版本:75d1e57ec(工作目錄已寫好八支新測試與三處既有斷言改字樣,產品碼未動)
- 指令:`python3.14 scripts/lumos spec-gate Projects/選擇點變異回報修補_計劃`(rc 0)

```
[spec-gate] 計劃風險: 高(關鍵字「錨點」(第 174 行,守衛面);連到 Systems/guard-kill(risk/守衛面);實務隱患節缺已排除行:守衛面)
    風險高=還原提交之後外面還要人收拾(金流、對外送出、資料不可逆、守衛面)或沒證明不用,照走設計審;要當風險低:硬訊號一個都不能命中,且「## 實務隱患」節裡四類各一行 `已排除:<類>:<理由≥4 字>`
[spec-gate] 舊否決: 圖譜寫下的有 668 筆;動手前跑 lumos rejections 讀完、按概念比對,撞到先問人
[spec-gate] 依據來源: ✓ 6 列
[spec-gate] 範圍覆蓋: ⚠ 舊計劃:這份計劃的條款都還沒標範圍(不逐項列;條款定義行補 [scope:N] 才會檢查)
[spec-gate] 條款綁定: ✓ — 10 條全標(綁了 10/靠人 0;句式與回退節已驗)
[spec-gate] 預期值表: ✓ — 16 列(指紋 546e36838145);推送前要簽:lumos signoff '選擇點變異回報修補_計劃' --expected --note "<確認了什麼>"
[spec-gate] 跑: S1 紅(t_choice_layer_mode_conflict)
[spec-gate] 跑: S2 紅(t_choice_layer_mode_conflict)
[spec-gate] 跑: S3 紅(t_guard_kill_timeout_detail_secs)
[spec-gate] 跑: S4 紅(t_choice_kill_timeout_reason_secs)
[spec-gate] 跑: S5 紅(t_choice_kill_timeout_gradle_hint)
[spec-gate] 跑: S6 紅(t_choice_kill_survived_ran_n_tests)
[spec-gate] 跑: S7 紅(t_choice_pick_ror_boundary_first)
[spec-gate] 跑: S8 紅(t_choice_pick_ror_boundary_first)
[spec-gate] 跑: S9 紅(t_choice_tables_first_cand_problems)
[spec-gate] 跑: S10 紅(t_choice_pick_boundary_first_keeps_disposed)
[spec-gate] 相依回歸: [R1] 當本計劃落地,Systems/guard-kill 的「guard kill rc 優先序:survived→rc1、drifted/a…」應維持 ← t_guard_kill_rc_precedence
[spec-gate] 相依回歸: [R2] 當本計劃落地,Systems/guard-kill 的「guard kill --json 模式**成功跑完時(rc 0/1)** st…」應維持 ← t_guard_kill_json_purity
[spec-gate] 相依回歸: ✓ — 2 支全綠(來自 1 個節點)
[spec-gate] 資安登記: 連到的節點登記了 0 條護欄();格子算不出來(status=unknown),open 數不印
[spec-gate] 匯總: 條款 10/綁了 10/靠人 0/紅 10/綠 0/弱證據 0/相依回歸 2 支綠
    紅=新行為還沒做、綠=既有行為或已做完,兩種都合法;風險高只印不擋。接著走:
    lumos loop next
[spec-gate] 紅燈版: 沒存 t_choice_layer_mode_conflict(不是 Kotlin 或 Java 的測試)
[spec-gate] 紅燈版: 沒存 t_guard_kill_timeout_detail_secs(不是 Kotlin 或 Java 的測試)
[spec-gate] 紅燈版: 沒存 t_choice_kill_timeout_reason_secs(不是 Kotlin 或 Java 的測試)
[spec-gate] 紅燈版: 沒存 t_choice_kill_timeout_gradle_hint(不是 Kotlin 或 Java 的測試)
[spec-gate] 紅燈版: 沒存 t_choice_kill_survived_ran_n_tests(不是 Kotlin 或 Java 的測試)
[spec-gate] 紅燈版: 沒存 t_choice_pick_ror_boundary_first(不是 Kotlin 或 Java 的測試)
[spec-gate] 紅燈版: 沒存 t_choice_tables_first_cand_problems(不是 Kotlin 或 Java 的測試)
[spec-gate] 紅燈版: 沒存 t_choice_pick_boundary_first_keeps_disposed(不是 Kotlin 或 Java 的測試)
```

## 逐支紅的原因(`python3.14 scripts/test_lumos.py -k <名>`)

### t_choice_kill_survived_ran_n_tests

```
  ✗ S6 印「存活:跑了 2 支守的測試都沒抓到這個壞法」、不含「沒有測試守著」  choice-kill:1 個壞法 × 最多 3 支測試(基準每條測試指令只跑一次、最長 600 秒;壞法最長基準耗時的 5 倍、至少 3 秒;總時限 1800 秒,到了就停在配方之間)
  ✗ FAILED t_choice_kill_survived_ran_n_tests(1 條斷言)
```

### t_choice_kill_timeout_gradle_hint

```
  ✗ t_choice_kill_timeout_gradle_hint EXCEPTION: module '_lumos_inproc' has no attribute '_choice_timeout_gradle'
```

### t_choice_kill_timeout_reason_secs

```
  ✗ S4 那一行印「跑不出結果:壞版測試跑超過時限:上限 5 秒」、摘錄前有「輸出摘錄:」、沒有輸出印「(沒有輸出)」  '  app/src/main/java/x/Vm.kt:5  C-7  跑不出結果:測試掛住'
  ✗ S4 整行「壞版測試跑超過時限」只出現一次  '  app/src/main/java/x/Vm.kt:5  C-7  跑不出結果:測試掛住'
  ✗ S4 帳上 verdict no_result、reason 以「壞版測試跑超過時限:上限 5 秒」開頭、冒號前段等於 _CHOICE_TIMEOUT_WHY、rc 2  rc=2 {'ts': '2026-12-05T07:09:39+08:00', 'commit': '7e494a9', 'gate': 'choice-kill', 'kind': 'choice-kill', 'hard': False, 'nodes'
  ✗ t_choice_kill_timeout_reason_secs EXCEPTION: module '_lumos_inproc' has no attribute '_CHOICE_TIMEOUT_WHY'
```

### t_choice_layer_mode_conflict

```
  ✗ S1 結果檔加 --list --part 1 → rc 2、標準錯誤講 --part 是印材料用、標準輸出空、帳不多一筆  rc=0
  ✗ S2 結果檔加 --template → rc 2、點名 --template、帳不多一筆、不印材料  rc=0
  ✗ S2 結果檔加 --template → 兩條路都給(拿掉 --template、拿掉結果檔)  choice-layer:清單 f4aa12897820,3 個存活分成 1 份;這是第 1 份。其他份:lumos choice-layer --part <n> --list f4aa12897820;派全新代理只看材料判讀,結果存成 JSON 後 lumos choice-layer <結果.json> --list f4aa
  ✗ S2 --withdraw 加 --part → rc 2、點名 --part、帳不多一筆、不印材料  rc=2
  ✗ S2 結果檔加 --redo → rc 2、點名 --redo、帳不多一筆、不印材料  rc=0
  ✗ S2 --template 加 --reason → rc 2、點名 --reason、帳不多一筆、不印材料  rc=0
  ✗ S2 --template --diff --redo --part 2 --list → rc 0、照印第 2 份、標準錯誤講這次的 --diff/--branch/--redo 不看  rc=0 
  ✗ FAILED t_choice_layer_mode_conflict(7 條斷言)
```

### t_choice_pick_boundary_first_keeps_disposed

```
  ✗ t_choice_pick_boundary_first_keeps_disposed EXCEPTION: _choice_pick() got an unexpected keyword argument 'first'
```

### t_choice_pick_ror_boundary_first

```
  ✗ S7 前置:型錄讀出的表帶 first(四列邊界候選)  None
  ✗ t_choice_pick_ror_boundary_first EXCEPTION: _choice_pick() got an unexpected keyword argument 'first'
```

### t_choice_tables_first_cand_problems

```
  ✗ t_choice_tables_first_cand_problems EXCEPTION: module 'ktpack_check' has no attribute 'CHOICE_FIRST_CAND'
```

### t_guard_kill_timeout_detail_secs

```
  ✗ S3 on_row 的列帶 timeout_s 5(int)  {'recipe_id': '718011f708eeca4ffd8e803b61fd745d24fd06cda258e2110e74119e4a505cc3', 'group': None, 'invariant': '臨時', 'test': 'TestLimitFive', 'platform': 'csharp-xunit', 'verdict': 'tim
  ✗ S3 result_out 的列帶 timeout_s 5  {'recipe_id': '718011f708eeca4ffd8e803b61fd745d24fd06cda258e2110e74119e4a505cc3', 'short': '718011f708ee', 'verdict': 'timed_out_weak', 'weak': True, 'detail': ' whole-suite(弱證據:紅燈可能來自無
  ✗ S3 殺傷力帳本那筆帶 timeout_s 5  {'ts': '2026-12-05T07:09:16', 'node': 'Systems/Limit.md', 'commit': '2641a46', 'invariant': '臨時', 'test': 'TestLimitFive', 'platform': 'csharp-xunit', 'verdict': 'timed_out_weak', 'note': '',
  ✗ S3 detail 以「逾時:壞版測試跑超過時限 5 秒」開頭(on_row 與 result_out)  ' whole-suite(弱證據:紅燈可能來自無關測試)' ' whole-suite(弱證據:紅燈可能來自無關測試)'
  ✗ FAILED t_guard_kill_timeout_detail_secs(4 條斷言)
```

