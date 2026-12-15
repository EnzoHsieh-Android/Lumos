severity: minor

已完整讀派工詞檔,共 125 行。

我讀了乙包(測試檔與計劃筆記),並在臨時 clone 裡對 `scripts/lumos` 做了改壞實驗。實驗用的 clone、`gctl-run-*` 殘留現場都已刪。

**finding 1**
severity: minor
blocking: 否
- 位置:`scripts/test_lumos.py` 的 `t_choice_layer_review_r2`、`t_choice_layer_sources_budget`(守 S5「20KB 沒換行的合約行截到 16KB 內加(這段截斷)」);對應程式是 `scripts/lumos:_choice_layer_src_cut` 的 `- 8` 餘裕。
- 場景:`r2-mutation.txt` 把這個 8 判成「等價」,但只試了 8 改 9。把 8 改成 0 時,兩支測試照綠(`21 passed`、`6 passed`)。餘裕的用途是圍欄變長:條目開頭帶三個反引號時,圍欄從 3 個變 4 個,截斷後就會超額。
- 重現:用 `_choice_layer_src_pack` 餵 `"KEY:★INVARIANT★ ```" + "x"*20000`。
  - 原樣(8):附上、有截斷標記、整塊 16378 位元組。
  - 改成 0:該條整份掉進「沒附」,沒截斷。
  - 內文不含反引號時兩邊相同,所以現有測試的 `z` 內文看不出差別。
- 缺口:`t_choice_layer_sources_budget` 的 20KB 案例用純 `z`,`t_choice_layer_review_r2` ⑩ 的內文也沒反引號。補一案「截斷條目含 ``` 起頭」即可殺掉這個改壞。
- 歸因:修補引入的程式(`_choice_layer_src_cut` 在修前不存在)加上修補自己宣稱等價的判斷有誤。修前版對同一輸入有附上(大小 16378),所以不是修前就有的行為。
- 理由:要改壞餘裕且內文有連續 3 個以上反引號才會出事,機率低。出事時是整條掉進「沒附」,不會超出 16KB 上限,也不會寫出錯誤內容;程式本身沒有行為錯誤,只是缺一案測試。
- 引句:「room = cap - _choice_layer_src_meas(src, st, owners) - 8   # 8:圍欄可能變長的餘裕」。這句在修補差異的程式側,不在乙包 patch 內,證據是上述改壞實驗。測試側的對應引句:「check("S5 一條 20KB 沒換行的合約行 → 截到整塊 16KB 內、加「(這段截斷)」"」。
- file: `scripts/lumos:94056`(_choice_layer_src_cut)、`scripts/test_lumos.py:169552`(t_choice_layer_sources_budget)

**finding 2**
severity: minor
blocking: 否
- 場景:S7 要求四種名稱(含空白、反引號包住、`a|b`、中間夾反引號)「不因名稱擋下」。整條寫回指令只跑 `顯示 空狀態` 與 `a|b` 兩個代表,另兩個只過 `_situation_rule_args_problem`。
- 缺口:`--seg` 路徑沒有頭尾空白的「找既有條款、不插第二條」案,只驗人裁事件的測試名。講不出具體改壞(兩個入口的 `.strip()` 都被其他案守住),所以降為 minor。
- 引句:「if ok_name in ("顯示 空狀態", "a|b"):   # 整條指令只跑兩個代表」

**其他核對**
- 規格與測試:S7 的 `[test:]` 已列兩支新名,舊名 `t_situation_rule_test_name_shared_rule` 除歷史帳外沒有殘留引用。計劃條款、預期值表與測試 docstring 沒有互相矛盾。S5 的「保底 12KB」與測試「每份 > 8KB」是計劃自己的實作期訂正,一致。
- 圖譜鏡頭(固定席):這份 diff 只動測試檔與計劃筆記,沒有破壞 lumos-cli-read、guard-kill、bound-tests-gate、lumos-cli-lifecycle、測試假綠形態、design-loop 宣稱的合約行為。判斷依據是這些合約都不涉及選擇點判讀的測試名與旁證,綁定測試也都還在。
- 殘留:沒有新增殘留(編排者的 `git diff` 與治理帳核對一致)。這輪沒有重問或換編號的問答。

**三問**

1. **原問題的修復效果,有何行為證據?**
   - claim:旁證配額改成邊放邊記帳。
   - input:20 支檔、各 3 篇家節點、各 500 條。
   - expected:整塊只組 20 次(每份一次),不隨條目數成長。
   - 修前 `ab7c6405`:`_choice_layer_src_block` 呼叫 60700 次,耗時 7.53 秒。
   - 修後 `35ee2fa9`:呼叫 20 次,耗時 0.74 秒。
   - 命令:`python3.14 perf.py <clone>`(自寫腳本,臨時目錄已刪)。
   - case_source:r2 修補範圍 G1。
   - attribution:有證據的修復。
   - 補測試案例 G2–G5:各測試修後全綠(`t_choice_layer_review_r2` 21 條、`..._shared_rule_point` 13 條、`..._shared_rule_seg` 11 條、`t_choice_layer_old_doc_no_manual` 2 條)。
   - 全綠只證明現在通過,不證明修前會紅(這些測試修前不存在)。這部分標未判定。

2. **修補處的正常、錯誤與相鄰路徑是否仍成立?**
   - 正常:`t_choice_layer_manual_clause` 6 條全綠、`sources_material` 10 條全綠、`sources_budget` 6 條全綠。
   - 改壞後會紅(`-k` 子集,在 clone 內實跑):
     - `_choice_layer_has_commit` 只看第一項:`review_r1`、`review_r2` 紅。
     - 拿掉每份旁證 16KB 上限:`sources_budget` 紅。
     - `first = True`:`sources_budget` 紅。
   - 改壞後仍綠:
     - 餘裕 8 改 0,即 finding 1。
     - 保底 `÷ n` 改成 `÷ (n+1)`:budget 與 r2 全綠。四個存活時保底從 12KB 降到 9.6KB,仍滿足「每份 > 8KB」。這是計劃自己放寬後的結果,不算缺口。
     - `_choice_layer_cite_manual` 拿掉 `not in bound`:`review_r2`、`manual_clause` 全綠。我判斷多半是冗餘防線,因為 `manual` 集合在建立時已要求 `state == "manual"`,沒有逐案證實,未判定。
   - 相鄰路徑:S7 的 `--seg` 與 `--point` 兩條路都有各自的人裁事件測試名斷言。

3. **新發現的同一案例在修前、修後各是什麼結果?**
   - 只有 finding 1 是新發現。
   - 案例:帶 ``` 起頭的 20KB 條目。修前附上(16378 位元組),修後原樣也附上(16378 位元組)。
   - 修後程式本身沒問題,只是守它的測試缺口。歸因為修補自己引入、自己判錯等價。

**未驗範圍**
- 沒跑全套與推送閘。
- 沒逐條核對 `r3-pack-b.patch` 第 560 行之後的前輪舊測試內容,只用 `-k` 跑過相關子集。
- `t_disposal_clause_gate` 超時是否為主線原有慢測試,依 binding 的說法,我沒獨立驗。

總結:全份最高 minor
