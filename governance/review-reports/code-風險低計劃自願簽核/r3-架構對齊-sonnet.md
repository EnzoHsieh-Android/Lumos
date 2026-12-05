severity: minor

鎖檔 `/Users/enzo/.cache/lumos/dispatch-lens/e84a9c90…json.warming` 不存在,沒有要處理的鎖。審材已完整讀完,對照時用的是 aaaa08bc 的檔案內容。

### 問 1 分層與依賴方向:對齊
- `_spec_gate_voluntary_sign_line` 放在規格閘層,只呼叫 `_gov_vc_gate_events`、`_expected_clause_sets`、`_expected_table`、`_expected_table_sha` 和 `_expected_sign_hits`。這些跟鄰居 `_spec_gate_expected_part` 用的是同一批,沒有跨層直呼。
- 它在 `_spec_gate_front` 裡緊接 `_spec_gate_print_door`,跟同一處的 `_spec_gate_print_rejections` 放法一樣。
- 簽核側的新函式 `_expected_voluntary_table`、`_expected_sign_table`、`_expected_print_probs` 跟 `_cmd_signoff_expected` 的關係,跟既有的 `_expected_requirement`、`_expected_table` 一樣。呼叫方向是 cmd → helper → 共用判斷,沒有反向依賴。
- 讀治理帳用既有的 `_gov_vc_gate_events`(`scripts/lumos:24988`),沒有另一套讀法。治理帳壞了就不印這一行,跟 `_spec_gate_ruled_events` 的「帳壞當沒有」一致(`scripts/lumos:14808`)。
- `_expected_sign_hits` 從 `_expected_push_one` 抽出來,推送前和規格閘那一行共用,方向正確。
- 統計列的 `_GOV_FIELD_TYPES`(`"voluntary": (bool,)`)與 `cmd_gov` 的 `voluntary` 欄位,寫法照 `origin` 那行的現成做法,同一區的 `interrupted`、`merge_tripped` 也登記了 `(bool,)`(`scripts/lumos:19415`、`19419`)。

### 問 2 命名與錯誤處理:對齊
- 命名:規格閘的函式叫 `_spec_gate_*`,簽核的叫 `_expected_*`,鄰居也是這兩組。
- 錯誤處理:擋下訊息印 stderr、回 2,跟 `_cmd_signoff_expected` 原有的「擋下:…」一致。
- helper 自己印原因、回 None 當哨兵,跟 `_spec_gate_load` 的做法一樣(`scripts/lumos:16785` 的註解寫「_spec_gate_load 自己已印原因」)。
- 規格閘那一行印 stdout,前綴 `[spec-gate] `,不影響 rc,跟同一函式裡其他提示行一致。
- 指令提示用 `_sh_quote(Path(rel).stem)`,表格輸出用 `_esc_clean`、`_out_clean`,都沿用 `_expected_push_one` 的寫法。
- 測試:`t_sgfix_*` 開頭都有 `print("t_…")`,docstring 用 `[Sn]` 加「應抓到的錯」,跟鄰居 `t_sgfix_new_code_missing_teaches_order`、`t_sgfix_low_not_red_stub_value_hint` 同格式。
- 註:`t_sgfix_signoff_expected_low_no_table` 和 `t_sgfix_gov_stats_voluntary_separate` 沒有 `@_hre_since`,跟鄰居 `t_signoff_expected_*` 不同。這兩支走的路徑不看生效日,判為沒有影響,不列 finding。

### 問 3 第二種做法:有一條 minor
見 F1。治理帳讀取、指紋計算、跳脫輸出都沒有另起一套。

### F1 自願簽那一行手寫了一份「這份計劃的簽核」判斷,與 `_expected_sign_hits` 重複
severity: minor
blocking: 否
引句:「mine = [e for e in evs if e.get("kind") == "expected-signed" and isinstance(e.get("plan"), str) and nfc(e["plan"]) == nfc(rel)]」
file: `scripts/lumos:16832`
對照:`scripts/lumos:17988`(`_expected_sign_hits`)。它的註解寫「推送前與規格閘的自願簽那一行共用這一支……不手寫第二份」。
1. `_spec_gate_voluntary_sign_line` 先用上面那行手寫的 `mine` 篩出「kind=expected-signed 且 plan 經 NFC 後相符」的事件,用來判斷「沒簽就不印」。
2. 接著才呼叫 `_expected_sign_hits(mine, rel, sha)` 比指紋。篩選時用的「kind 加 plan 比對」,跟 `_expected_sign_hits` 裡的是同一條判斷,現在有兩份。
3. 之後如果改了 plan 的比對規則(例如改成 repo 相對路徑),只改 `_expected_sign_hits` 的人,會讓規格閘那一行的「沒簽不印」與「對得上」判斷分家。
4. 結構沒壞,所以只列 minor。要消除重複,可以讓 `_expected_sign_hits` 在 `sha=None` 時也回「這份計劃的簽核」。是否要改交編排者決定。
- 歸因:有證據的原有漏查。修補差異(`r3-repair-review.patch` 的 `scripts/lumos` 部分)只有註解改字和 `note` 改名 `hint`,沒碰 `mine` 那行,所以在修前版本 9bc83d60 就已存在。

### 修補鏡頭與已驗主張
G1 到 G4 對的是 r2 的幾個發現(`note` 變數被覆蓋、NFC 比對、問題數多算、註解與行為不符)。

- **G1 repair**:`_cmd_signoff_expected` 把附註變數從 `note` 改名 `hint`,`--note` 不再被覆蓋。
  - claim:自願簽與必簽事件的 `note` 都等於使用者給的 `--note`。
  - case_source:`t_sgfix_signoff_expected_voluntary_low` 的 ⑧。
  - after:我跑 `python3.14 scripts/test_lumos.py -k sgfix_`,75 passed、0 failed。
  - before:修前版本的 `note` 被覆蓋,這是 diff 內容推得(`r3-repair-review.patch` 約第 97 到 106 行),我沒有在修前版本實跑。
  - comparison:修前是否紅,屬未判定(沒有跑修前版本)。
- **G1 preserve**:只缺 S3 時印「沒有簽(1 處)」,提示另印一行、不是條列項。
  - case_source:`t_sgfix_signoff_expected_low_no_table` 的 ③b。
  - after:綠。
- **G2 repair**:規格閘那一行的 NFD/NFC 路徑比對,以及「帳裡只有別份計劃的簽就不印」。
  - case_source:`t_sgfix_spec_gate_voluntary_sign_line` 的 ⑧、⑨。
  - after:綠。
  - before:未判定(沒有跑修前版本)。
- **G2 preserve**:這支測試原有的 ① 到 ⑦ 子斷言,修後仍全綠。
- **G4**:`_expected_requirement` 的說明已補上規格閘另讀 signoff 事件這件事。這只能人讀,我讀過,與程式實際行為一致。
- **未驗範圍**:
  - 推送前那一路的 NFD 案例(只靠共用函式)。
  - `--note` 超過 200 字截斷。
  - 修前版本的實跑對照。
- 我沒有留下 `gctl-run-*` 暫存目錄(測試沒有紅)。

不對齊共 1 條,其中 major 0 條。最高嚴重度:minor。

我的臨時目錄已按指定的字面指令刪除,沒有用到備用路徑。
