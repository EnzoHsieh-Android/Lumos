severity: clean

我沒找到任何 finding。所有查到的結果都支持這輪修補成立。`lumos doctor` 在臨時副本的結果是 0 issues(1126 篇)。

**修補範圍與歸因**
- 修補是三份計劃的逾時字樣說法,加上治理帳、逃逸帳、審查帳的新增行。
- `docs/lumos-toolchain-knowledge` 底下只動了 3 個檔、5 行(`git diff 0596675213..d019bfbdb`)。
- 因為沒有 finding,歸因欄不適用。

**repair 待驗:改後的說法跟程式現況一致(已驗)**
- 主張:三份計劃寫的現行 reason 字樣「壞版測試跑超過時限」跟程式一致。
  - 查證:`_CHOICE_TIMEOUT_WHY = "壞版測試跑超過時限"`,在 `scripts/lumos:18578`。
  - 查證:測試 `t_choice_kill_no_result` 的 `check("S9 壞法逾時 → no_result、reason 壞版測試跑超過時限、rc 2"…)` 釘住 `startswith("壞版測試跑超過時限")`。
  - 結果:一致,`-k choice_kill_no_result` 為 9 passed。
- 主張:第四段計劃的 FACT 行把 `t_choice_kill_merge_failed_first` 當作釘住「逐支流程遇到單支逾時就判跑不出結果」的測試。
  - 結果:`-k choice_kill_merge_failed_first` 為 22 passed,說法站得住。
- 主張:「2026-12-05 前字樣是『測試掛住』」這句歷史說明正確。
  - 查證:`git diff` 顯示舊字樣就是「測試掛住」,Issue 筆記 `壞版測試逾時被報成測試掛住加Gradle輸出.md` 也記錄了這件事。

**preserve 待驗:原有結構沒被破壞(已驗)**
- 這次改動沒有動到任何預期值表的列。
  - 查證:`git diff --word-diff` 顯示三份計劃只改了 S9 條款句、S17 的 manual 說明、「已知差異」一段文字,以及 FACT 行。
  - 查證:改動檔的 `^[+-]|` 計數為 0。
  - 結果:S17 的表列 `| S17 |…沒判測試掛住 |` 還是舊字樣、沒被改,已簽的預期值表沒被改動。
- 兩個條款句式仍合法。
  - S9 仍是「當…應…」,綁 `[test:t_choice_kill_no_result]`。
  - S17 的 `[manual:…]` 內沒有半形 `]`。
  - S17 內新加的是全形括號和 `「」`,不影響解析。
- FACT 行欄位齊全:`[來源:人工]` 和 `[confirmed:2026-12-05]` 都在。
- 新增的連結 `[[Projects/選擇點變異回報修補_計劃]]` 能解析。
- `lumos lint` 四篇(三份計劃加回報修補計劃)都是 0 問題。

**邊界鏡頭**
- 全形冒號:新增的 reason 字樣用全形冒號「壞版測試跑超過時限:上限 N 秒」,測試以 `reason.split(":")[0] == _CHOICE_TIMEOUT_WHY` 驗冒號前段,結果正確。
- 連結寫法:新增連結沒有別名或錨點,lint 通過。
- 行內括號:S17 的 manual 有連續兩組全形括號「(reason 開頭…)(那個壞法本身…)」,lint 通過。
- 超長行:被改的長行最長約 1500 字元以上,lint 沒報錯。

**missed 項(未判,不算 finding)**
- S17 的條款條件文字和表列仍寫「被判成測試掛住」,但 manual 通過條件已經改成看 reason 開頭。
- 這是措辭過期,屬 minor。條件文字沒動,是因為動它會改到已簽的預期值表。
- 我拿不到失敗場景,所以沒標成 finding。

**未驗範圍**
- `lumos spec-gate` 在臨時副本跑超過 120 秒,被移到背景,我沒讀它的輸出。
  - 靠 lint 和測試子集補足。
- 治理帳、逃逸帳、審查帳的新增行,沒逐筆驗證。
- residual-ask 逐條必答題:派工附的「這次新增的殘留」算不出來,我沒有對照到可答的條目。
  - 這份差異不含 `governance/residual-index.json` 的變動(讀到的 184 行裡沒有),所以不適用。

**清理**
- 臨時目錄 `/tmp/lumos-seat-work/code-選擇點變異回報修補/邊界-sonnet` 我還沒刪。
  - `spec-gate` 可能還開著它。
  - 請編排者確認沒有程序在用後,再照字面指令 `rm -rf /tmp/lumos-seat-work/code-選擇點變異回報修補/邊界-sonnet` 刪。

總結:整份最高等級 clean,blocking 共 0 條
