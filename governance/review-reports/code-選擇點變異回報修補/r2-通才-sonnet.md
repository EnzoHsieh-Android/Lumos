severity: minor

只有 1 條 minor finding,不擋。鎖檔 `…/748c8d83….json.warming` 不存在(cat 回 No such file),我沒動任何鎖。

## Finding

1. 加速計劃 S17 條款內部字樣不一致

severity: minor
blocking: 否
file: `docs/lumos-toolchain-knowledge/Projects/選擇點變異加速_計劃.md:185`,同檔預期值表 S17 列在第 214 行。

失敗場景:這輪只改了 S17 `[manual:…]` 括號裡的通過條件,改成「reason 開頭不是「壞版測試跑超過時限」」。同一條款的條款句頭仍寫「應 沒有被判成測試掛住」,預期值表第 214 行 S17 列也仍寫「之後逐支沒判測試掛住」。

- 修補後程式不再產生「測試掛住」這個 reason(`scripts/lumos:18578` 的 `_CHOICE_TIMEOUT_WHY`),所以句頭那個詞在現行帳上已不存在。
- 表格列不能改,因為改了會讓已簽的預期值表失效;這個取捨合理。
- 條款句頭在預期值表範圍之外(表格在第 194 到 222 行,條款在第 185 行),可以同步,卻沒有。
- 人照 manual 做會得到正確判斷,所以不是 major。
- 同一條款裡新舊字樣並存,日後讀的人要自己推斷這兩個詞是同一件事。

引句:「而且接著的逐支流程 應 沒有被判成測試掛住」

歸因:有證據的修復造成。修前整條都是舊字樣,是一致的。這輪只改了括號內。命令:`git diff -U0 0596675213 d019bfbdb -- <加速計劃>`,只動了第 185 和 233 行。

## 三問

**1. 原問題的修復效果有何行為證據?**
這輪修補是文件說法同步,目的是讓三份計劃跟程式現況一致。

- claim:三份計劃改後的每一句說法,跟 `_CHOICE_TIMEOUT_WHY`、`t_choice_kill_no_result`、`t_choice_kill_merge_failed_first` 一致。
- 比對結果:
  - `_CHOICE_TIMEOUT_WHY = "壞版測試跑超過時限"`,reason 實際格式是「壞版測試跑超過時限:上限 N 秒:輸出摘錄:…」。
  - `t_choice_kill_no_result` 的 S9 斷言 reason 以「壞版測試跑超過時限」開頭、rc 2。
  - `t_choice_kill_merge_failed_first` 的 S1 案 5 斷言合併版 reason 以「壞版測試跑超過時限」開頭。
  - 這與 FACT 行「判跑不出結果:壞版測試跑超過時限並停在那個壞法(S1 案 5 釘住)」相符。
- 命令:在我的 `--shared` 副本(檢出 d019bfbdb)跑 `python3.14 scripts/test_lumos.py -k t_choice_kill_no_result`,結果 9 passed、0 failed;`-k t_choice_kill_merge_failed_first` 為 22 passed、0 failed。
- 加速計劃第 233 行「已知差異」的說法也對:逐支逾時記新字樣,快篩可能判存活。
- 不判斷的部分:第 233 行「兩種結果推送閘都要人處置」這一半是既有說法,我沒對推送閘程式碼驗證。

**2. 修補處的正常、錯誤與相鄰呼叫路徑是否仍成立?(preserve 結果)**
- 三份計劃 `lumos lint` 皆「0 問題」。
- 預期值表沒被改到:
  - 改動選擇點計劃的改動在第 103 和 210 行,表從第 229 行起。
  - 加速計劃的改動在第 185 和 233 行,表在第 194 到 222 行。
  - 第四段計劃只動 FACT 行。
- 預期值表的指紋範圍不受影響。
- S9 條款句仍是合法條款句,綁定 `[test:t_choice_kill_no_result]` 不變。
- 治理帳裡沒有任何 `clause_id` 事件(situation-rule 人裁寫回)綁到這三份計劃,所以改條款字面不會讓既有人裁記錄失配。
- 第四段 FACT 行欄位齊全:`[來源:人工] [confirmed:2026-12-05]`,並多了到修補計劃的 `[[連結]]`。
- 治理帳新增的 canary blocked(quote-rule:legacy)加 design-loop converged 兩列,格式與早前已有的列一致(例如 `code-CSharp誠實層` 的 converged、2026-12-03 的 canary blocked)。
- 未驗範圍:我沒跑 `lumos spec-gate`,所以規格閘對 S9、S17 字面變動的判定沒親眼看到。

**3. 新發現的同一案例在修前、修後各是什麼結果?**
- finding 1 在修前(0596675213)條款句頭、括號、預期值表三處都是舊字樣,一致。
- 修後括號改新、句頭與表仍舊,不一致。
- 另外殘留的「測試掛住」都是泛稱,不是 reason 字面值,所以不報:
  - 第二段計劃 RETIRE-IF ④ 的「(測試掛住)」
  - 第三段 FACT 的「一支測試掛住被逾時收掉」
  - 第四批常用語法計劃
  - Verification 紀錄(2026-11-26)的歷史數字
  - `scripts/test_lumos.py:147415`、`147467`、`147480` 的合成資料,用的是假帳
- 範圍外沒讀的:這輪沒有程式或測試變更(binding 的 attribution_limits 已載明),所以我沒審 `scripts/lumos`、規則包、型錄的行為,只讀了跟文件說法對照所需的函式。

最後一行:max severity = minor,blocking 共 0 條。
