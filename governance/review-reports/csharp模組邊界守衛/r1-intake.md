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

## r1 席報告收貨(2026-12-14)

四席全交回後一次存檔;四份 quote-check 全數錨定、refcheck 全部對得上;整合席報告的嵌入式 severity 行用 report-normalize --write 純格式搬移。編號:正確性 c1–c10、邊界 b1–b6、整合 i1–i13、架構對齊 a1–a4(照各報告 finding 順序)。

### 依根因分組與處置(全部折入,無放行、無重現不到)

| 組 | 發現 | 根因 | 處置 |
|---|---|---|---|
| G1 技術段 | c2、b1、i1(major,三席獨立一致) | 範本 N01、N02、N04 把事件處理、倉儲實作、領域服務釘在技術段,只認「層之後那一段」的成員樣式看不到 | 折:成員加 `<層>.<技術段>.<模組>`;不受管的位置在節點逐一列出;夾具情境加 EventHandlers.Catalog 兩列;不做清單寫明不強制技術段再分模組的理由 |
| G2 公開型別打架 | c1、c3(major)、i8(minor) | 整合事件與 G07、DTO 名稱與 D01 衝突 | 折:公開型別改成 Contracts 加 `Domain.<模組>.Events`;Contracts 型別避開 Request、Response、Dto 結尾 |
| G3 只有 dotnet 才驗 | c4、i4(major) | S4–S7 與部分殺傷力在預設閘不翻紅 | 折:新 S8 文字層守衛(樣式收尾、技術段、new-only 主詞條件、doctor、文件字樣);回退節寫明哪些殺傷力要 `LUMOS_ARCH_DOTNET` |
| G4 命名空間邊界 | c5(major) | 樣式在執行期組出,既有 S42 守衛掃不到;情境沒放兄弟命名空間 | 折:S5 加 ContractsLegacy 一列、S6 加 Order 少一個 s;S8 驗樣式以 `(\.|$)` 收尾 |
| G5 判錯順序 | c7、b4、i2(i2 major) | 個數與名字檢查同時違反時先報哪個沒定 | 折:範圍 1 固定四步順序;S1 與預期值表改成單給壞名字報名字 |
| G6 預期值與基準 | i3、i5(major) | 預期值表沒有過數;S2「逐字相同」沒有比對基準 | 折:表頭寫過數算法並逐列給值;S2 改成「等於拿掉 bizmod 塊後的產出」 |
| G7 第二種做法 | a3(major) | M01 用 try/catch 收例外,範本沒有先例 | 折:改照 N03 依序 `.Check`,第一個紅就停,寫進限制 |
| G8 接線與落點 | a1、a2、a4、c6、i6、i7、i12(minor) | 棧別表欄位、輔助函式參數、情境表欄數、lands_in | 折:兩列都加 `derived` 與 `context_reserved` 欄(查表不比棧名)、contexts 放開關改動 dict 的鍵、輔助函式加參數、S37 表與慣例表、lands_in 加 android-arch-template |
| G9 文件與說法 | c8、c9、c10、b2、b3、b5、b6、i9、i10、i11、i13(minor) | 排序、限制位置、看不到的相依、保留名、文件步驟、回退殘留、基準線追蹤 | 折:名字排序、限制改指三處同步、隱患加 const 與列舉內嵌、領域層改法、context_reserved 加範本固定名、採用文件步驟與規則數、回退列殘留、基準線 REVISIT |

### 先查世界

- PRIOR-ART: G1、G2——Spring Modulith 的模組 API 含命名介面與模組發布的事件(命名介面:https://docs.spring.io/spring-modulith/reference/fundamentals.html ;模組對外提供的介面含它發布的事件、事件型別要標成領域事件才算:https://docs.spring.io/spring-modulith/docs/1.0.8/reference/html/ ;官方沒有專頁定義「哪些事件算 API」,這句是從兩頁合讀);kgrzybek 的 ModuleTests 放行事件處理器、模組間靠整合事件(https://github.com/kgrzybek/modular-monolith-with-ddd/blob/master/src/Tests/ArchTests/Modules/ModuleTests.cs )。採用:事件算公開型別。不採:kgrzybek 以名字尾碼(IntegrationEventHandler)放行——字面判斷,改用位置(技術段加模組)。
- PRIOR-ART: G7——既有範本 N03 依序多個 `.Check`;ArchUnitNET 官方範例也是逐條 `Check`(https://github.com/TNG/ArchUnitNET 的 README)。採用既有寫法,不引入收例外。
- G3–G6、G8、G9 是本計劃內部的條款、接線與文件問題,沒有對應的外部做法可查。
- 方向:對 — 兩個來源(Spring Modulith 事件即模組 API、kgrzybek 事件處理器例外)都支持「事件是模組間合法通道」;第一輪首次出現,不是連兩輪同類。

### 鏡像核對

折完由編排者逐節對照:摘要、用詞、範圍、不做、隱患、限制、條款、預期值表、回退、要人裁對「技術段」「公開型別」「N03 依序」三個新定義的說法一致;舊說法「Contracts 以外」已全數改成「公開型別以外」。
