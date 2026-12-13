# csharp模組邊界守衛 r1 收貨紀錄

preflight-4: ran

## 前掃(2026-12-13,一席 sonnet 便宜代理,四項固定清單)

最高等級 minor;核心裁定(參數名、模組位置、Contracts 位置、三支測試定義)沒被推翻。直接修進真檔(未定義詞、壞引用、範圍矛盾、存在類不算 findings):

- 未定義詞:主詞、夾具、塊頭、組樣式的函式、整合事件、舊鄰居審 → 各補一句解釋或改寫。
- 壞引用:調研〈照實講的限制〉節名不存在 → 改指〈一、架構邊界〉。
- 範圍矛盾:資料檔「三塊/六塊」與實列八塊 → 一律寫八塊並列出組成;「第三段」在根帶點號時不準 → 改寫成「根與層之後的那一段」。

語意類命中(修改前→後):

1. 衍生開關怎麼進塊頭驗證:前「棧別表 csharp 那列多一欄衍生開關 bizmod,資料檔的塊頭可以寫 bizmod=on」(沒說 `_arch_tpl_render` 要併進驗證表,照現況會被判「塊頭的條件寫錯」)→ 後:寫明 render 把衍生開關併進交給 `_arch_tpl_blocks` 的開關表與交給 `_arch_tpl_compose` 的開關值,衍生開關不進 `row["switches"]`。
2. `--context` 怎麼傳:前沒說(放進 switches 字典會被 csharp 自己判成外來開關)→ 後:`cmd_arch_template` 加獨立參數 contexts;夾具情境另加模組清單欄,由 `_arch_tpl_cs_fixture_install` 轉交。
3. M01 收齊訊息的寫法:前「每次的失敗訊息收齊後一次斷言」(模板沒有先例)→ 後:每個模組的 `.Check(Arch)` 包 try/catch 收例外訊息,最後一次斷言;實作時 dotnet 實跑確認訊息點名違規型別。
4. 文件節名與兩支既有文件測試:前「訪談加一題」(會讓〈先問人三題〉節名與 `t_arch_template_csharp_doc_adoption_steps`、`t_arch_template_csharp_doc_matches_switches` 的「剛好四列」打架)→ 後:另起〈有業務模組時〉一節,`--context` 不列進開關表。

另補:實務隱患加一條「宣告成技術分類名(Services、Shared、SeedWork)」不擋的理由。

動到核心裁定的:無。
