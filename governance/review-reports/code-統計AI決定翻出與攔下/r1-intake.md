# code-統計AI決定翻出與攔下 第 1 輪收貨紀錄

席位:正確性-sonnet(單reviewer)、架構對齊-sonnet。審的是 r1-snapshot.patch(sha256 52ace247215eb8c58d7531103ecf32c4cc4487d062e84274593c0c6b7d1beaea,666 行)。外家否決席是條件席,這輪不派(小改、只加印字)。

## 依根因分組

1. 輸入沒驗就用、出錯讓整個指令當掉:正1(major,清單缺計劃欄位或型別不對時 KeyError/TypeError)、架1(minor,同一處加上計劃檔讀不到沒接)。
   - 統一規則:計劃欄位不是字串就算讀不懂;計劃檔讀不了(OSError、不是 UTF-8)算找不到計劃;整段再加一道防護,出任何意外只印「這段算不出來」。
   - 先紅測試:t_gov_ai_decisions_lists_bad_shape(缺欄位、型別是清單、計劃不是 UTF-8 三種路徑)、t_gov_ai_decisions_section_guard。
2. 誠實層:正2(minor,資料夾不安全印成沒有清單)。改成印算不出來與原因;同一支 bad_shape 測試釘住。
3. 測試漏洞:正3(minor,舊帳放行缺 origin 讀成人放行沒有測試)。補 t_gov_ai_decisions_old_waive_origin;改壞成 ai 會紅。
4. 資料重複存:架3(minor,waive_who 重複存標籤)。改成只存 origin,標籤從 row_waive 讀。
5. 架2(minor,在統計段外再算一次選擇點計數):接受。統計段已有直接收統計列自己算的子段先例(_render_gov_choice_ruled);共用要改統計段呼叫結構,超出小改範圍;整份 gov --stats 在工具鏈自己的帳上約 4.7 秒。

## 修補後驗證

- 逐道改壞(計劃欄位驗證、origin 預設、資料夾不安全、整段防護、UTF-8 例外)各自有測試紅。
- 效能:200 份清單(3.2 MB)整份 gov --stats 3.0 秒、對照 2 份 1.2 秒;最大記憶體兩者都約 500 MB(載入工具本身),這段沒有放大。
- 子集:gov_ai_decisions 17、gov_stats 134、choice_layer_gov 4、gov_choice 16、spec_decisions 380,全綠。

## 重現表

| 發現 | 重現 | 結果 |
|---|---|---|
| 正1 | 修補前跑 `python3.14 scripts/test_lumos.py -k gov_ai_decisions`(新加的 t_gov_ai_decisions_lists_bad_shape) | HIT:`gov --stats` rc=1(EXCEPTION: rc=1 預期 0);席位報告也附了 KeyError 與 TypeError 兩種追蹤 |
