# code-決定分類與等價證據與有值斷言 r1 修補的配對案例

給第 2 輪新席核對用:每組列「原問題(repair)」與「要維持的既有行為(preserve)」。這只是待驗範圍,不是作者判定已修好的證據;新席可以補案例。修前版本固定 1ba1e1a298cb6231b74bd3b6eefaac2d2aa36005,修後版本見 r2-repair-binding.json 的 after_commit。出處欄寫計劃 `Projects/決定分類與等價證據與有值斷言_計劃` 的〈AI 自己補的決定〉點號或預期值表的條款編號。

| 組 | 角色 | 待驗行為 | 出處 | 選例依據 | 證據指標 | 沒涵蓋 |
|---|---|---|---|---|---|---|
| G2 | repair | 兩份材料,第 1 份交兩次 `none` 有權限 → 權限「沒掃齊(收到 1 份答案,材料共 2 份)」 | 第 8 點;S5 | 第 1 輪正確性席的重現 | t_sd_category_parts「同一份交兩次」 | AI 把 part 寫成別份的號碼(天花板) |
| G2 | repair | 兩份都講沒有、第 1 份重交改成沒講 → 沒掃;第 1 份先沒講、重交補上 → 這類沒有 | 第 8 點;S5 | 取代要真的蓋掉舊紀錄 | t_sd_category_parts 兩案 | — |
| G2 | repair | 分份材料的新格式答案沒寫 part、part 是 0/3/字串/true → 整份不收、清單不動 | 第 7 點;S5 | 份號是取代的鍵,錯了就數錯 | t_sd_category_parts 退件那段 | — |
| G2 | preserve | 單份材料不寫 part 照收;重交整份換掉 | 第 8 點;S5 | 12-17 起的單份交法不能壞 | t_sd_category_parts 單份那案、t_sd_category_record | — |
| G2 | preserve | 舊格式陣列照收、六類印沒掃 | 第 6 點 | 舊清單要讀得懂 | t_sd_category_parts「先交舊陣列」、spec_decisions 一族 | — |
| G2 | repair | 權限那題答過之後六類狀態仍是「有 1 題」 | S4 | 第 1 輪測試與文件席指出沒測試守 | t_sd_category_order | — |
| G1 | repair | tried 只有兩段、四段、改壞前後不同、含雙向覆寫或零寬字元 → 退那一筆 | 第 9 點;S7 | 等價=前後看不出差別 | t_choice_layer_equiv_evidence 的 S7 退件表 | 工具驗不了 AI 真的試過 |
| G1 | preserve | 三段、前後相同(含只差空白)、剛好 8 項、剛好 300 字 → 收 | 第 9 點;S7 | 合格的證據不能被誤退 | t_choice_layer_equiv_evidence 的 ★對照★ | — |
| G1 | repair | 一組 93 字的證據在 choice-points 那一行底下與〈要人處理的〉整句印出 | 第 12 點;S6 | 第 1 輪正確性席的重現 | t_choice_layer_equiv_evidence 的 S6 兩條 | — |
| G1 | repair | 判讀待複核那一行用「等價」放行 → 提醒工具標記是待複核、照樣印試過的輸入、tool_mark 記待複核 | 第 12、13 點;S8 | 兩處顯示要一致 | t_choice_waive_tool_mark 最後一案 | — |
| G1 | preserve | 附證據、不待複核的那一行放行 → 不提醒、印試過的輸入、tool_mark 等價;未決那一行 → 提醒未決 | 第 13 點;S8 | 既有三案 | t_choice_waive_tool_mark | — |
| G3 | repair | `r.shouldNotBeNull() should beGreaterThan(3)`、`assertNotNull(r)` 加 `check(…)`/`require(…)`/`expect(…) {…}` → 不列 tq/presence-only | 第 16 點;S10 | 第 1 輪正確性席的重現 | t_tq_guard_presence_detect n18–n21 | 其他自寫的驗值輔助函式(計劃明寫不判) |
| G3 | preserve | 只有 assertNotNull、isNotNull 鏈、shouldNotBeNull、assertTrue(x != null) 的新測試照列;`r shouldNot beNull()` 加 `checkNotNull(r)` 照列 | 第 16 點;S10 | 該報的不能變漏報 | t_tq_guard_presence_detect p1–p12 | — |
| G4 | preserve | 一般(非選擇點)的 lint-waive 放行照舊:同一指紋放行兩次第二次失敗、訊息相同 | 既有行為 | `_lint_waivers_add` 多了 extra 參數 | lint_waive 一族 | — |
| G4 | preserve | 改名後所有呼叫端都換到新名字 | — | 純改名 | `grep` 舊名 0 筆;choice_layer、choice_waive 一族 | — |

修補自己的改壞驗證原始輸出在 r1-repro.txt。
