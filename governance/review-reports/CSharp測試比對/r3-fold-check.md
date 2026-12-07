# r3 折入後核對(CSharp測試比對)

改稿代理照 `r3-fold-spec.md` 折入;編排者核對:spec-gate rc0、兩篇 lint 0、殘字只留在〈審計修正紀錄〉、計劃 808→843 行、條款 51、預期值表 156 列。

改稿代理照程式改寫、編排者採用的地方(r4 席位照這些審):
1. `Assert.All` 與原型 `as` 規則相抵:外框例外由 `Assert.Multiple` 擴成外框類(`Assert.Multiple`、`Assert.MultipleAsync`、`Assert.All`),註明是比原型新增。
2. 只收斷言頭後輔助方法呼叫收不到,範圍 6 遞移改照原型 `calls_any` 從方法本體原文取呼叫名。
3. 輸出量照實寫成「跟斷言呼叫原文總長成正比」;FluentAssertions 長串多節斷言仍可能平方,歸輸出上限。
4. `_tg_cand` 加選填語言參數。
5. 事件名選 `blocked`(版控帳、hard=True)與 `noted`(本機帳);鄰居 `no-baseline` 本就帶連字號,改照「不帶前綴的單詞」。副作用:治理報告「閘的動作」會數到 C# 擋下。
6. 原 S44「版控帳不得多一個位元組」與主線 warn 模式記 `warned` 衝突,改成 C# 事件不進版控帳、既有事件照舊。
7. `_isolated_worktree_sweep` 不看 `.lumos`,原「放在 .lumos 早退之前」「不跟符號連結」兩句拿掉。

留待後續:兄弟計劃 `Projects/CSharp綁定測試讀結果檔_計劃` 仍寫擴充 `_lint_new_clean_stale`,子三開審前照本篇改成各自呼叫 `_isolated_worktree_sweep`。
