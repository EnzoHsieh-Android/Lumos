severity: major

審查範圍:逐節讀完整份 spec。對照了 `scripts/lumos` 的產生器、`scripts/templates/csharp-arch-target.md`、`scripts/test_lumos.py`、夾具 JSON、`Systems/csharp-arch-template`、`Systems/android-arch-template` 與採用文件。我只讀了 repo,沒有跑 dotnet,也沒有跑任何測試。

### 摘要、為什麼、用詞
已讀,無 finding。調研第 41、65 行和 E8 都對得上;誠實層計劃與守衛計劃 S22 也存在。

### 範圍 1 到 3(產生器、資料檔、夾具情境)

1. 範本自己規定的位置在模組之外,模組邊界守衛有一條現成的繞路。
severity: major
   blocking: 是,承重的宣稱「模組之間只准碰對方的 Contracts」照範本寫法就守不住。
   - 位置:摘要〈模組是誰〉、〈不做〉第四條、〈實務隱患〉第一條。
   - 引句:「模組放在根與層之後那一段以外的位置」
   - 引句:「已排除機械擋:哪些型別該屬哪個模組程式看不出,寫成規則會一直誤報。」
   - 問題:
     - N02 規定事件處理要放在 `<根>.Application.EventHandlers`(OrBelow),N04 規定領域服務要放在 `<根>.Domain.Services`。這兩個位置的「根與層之後那一段」是 `EventHandlers` 和 `Services`,不是模組名,所以都不屬任何模組。
     - 範本 G05 說跨聚合連動「由用例或領域事件協調」。夾具的 `PaymentSucceededHandler` 同時用 Orders 與 Payments 的倉儲和領域型別,`RefundPolicy` 也同時看 Order 與 Payment。這兩支都留在非模組命名空間,M01 看不到。
     - 事件處理若搬進模組(例如 `Application.Orders.Handlers`),N02 又會紅。所以採用者照範本做,跨模組耦合最後一定落在規則管不到的地方。
     - 實務隱患那條說「規則看不出型別該屬哪個模組」,但這裡是範本自己的規則把型別逼出模組外,spec 沒講。
     - S4 把 `Payment.StartFor` 和 `PayOrderHandler` 修掉之後,同樣的耦合會移到 `EventHandlers` 而全綠。
   - 佐證:
     - file: `scripts/templates/csharp-arch-target.md:104`
     - file: `scripts/templates/csharp-arch-target.md:110`
     - file: `governance/fixtures/csharp-ddd-template.json:876`

2. S1 條款跟預期值表對「只給一個壞名字」的錯誤訊息順序互相矛盾。
severity: major
   blocking: 是,同一條條款依實作的檢查順序,會出兩種結果。
   - 位置:範圍 1 判錯清單、S1、預期值表 S1 各列。
   - 引句:「`--context Shop.Orders`、`--context class`、`--context Contracts`、`--context Api` 其中之一時,應 rc 2、不印產出,訊息點名那個名字與原因」
   - 問題:
     - 條款照字面讀,`--context class` 單獨給一個,訊息要點名 class 是保留字。
     - 範圍 1 同時規定「只給一個 → 至少兩個」。檢查順序 spec 沒定。
     - 預期值表只有 `Shop.Orders` 那一列是單給,class、Contracts、Api 都配了 `--context Orders`。
     - 實作若先判個數,`Shop.Orders` 單給會得到「至少兩個」,跟表上「點名 Shop.Orders 不是單段識別字」不符。
   - 佐證:file: `scripts/lumos:75702`(`_arch_tpl_args_error` 現有的檢查順序是 alien、miss、off、root,新判錯要插在哪裡 spec 沒寫)。

3. 預期值表沒有夾具情境測試要斷言的過數,而且現有表的期望值來源規定不准抄產出。
severity: major
   blocking: 是,S4 到 S7 的預期值表缺一個承重欄位。
   - 位置:範圍 3、預期值表 S4 到 S7。
   - 引句:「| S4 | 夾具、Orders+Payments | 只紅 M01,點名 Payment、PayOrderHandler | 為什麼:夾具實例 |」
   - 問題:
     - 情境表每列有 `want_pass`(期望過數),執行端斷言 `passed == want_pass`。表頭註解寫明期望值來自計劃預期值表,不是抄產生器輸出。
     - 現有基線過數是 26、23、19、17 加 new-only 的 27、24、20、18,加了 M00、M01、M02 之後都要加 3,S4 起各列再減紅掉的支數。
     - spec 沒給任何一格,實作者只能拿跑出來的值填。
   - 佐證:
     - file: `scripts/test_lumos.py:121883`
     - file: `scripts/test_lumos.py:121511`

4. S4 到 S7 與殺傷力配方都靠 dotnet 實跑,預設閘看不到,spec 沒承認。
severity: major
   blocking: 是,條款綁的測試名在預設閘只驗「步驟套得上」,rc=0 不代表 M01、M02 有抓到。
   - 位置:範圍 3 末句、驗收條款 S4 到 S7、回退〈殺傷力〉。
   - 引句:「M01 的對象拿掉「Contracts 以外」那個條件,S5 第一列要紅」
   - 引句:「`{{NEW}}` 從 M01 拿掉,S7 第一列要紅」
   - 問題:
     - 這兩個殺傷力在沒設 `LUMOS_ARCH_DOTNET` 時不會紅,預設測試只比對產出文字。
     - 現有 `rule_shapes` 那組文字守衛(新舊檔模式下 `.Check(Arch)` 數等於 `.WithoutRequiringPositiveResults()` 數、命名空間樣式以 `(\.|$)` 收尾)都只跑沒給 `--context` 的八組,碰不到 M01、M02 的 try/catch 迴圈。
     - spec 沒要求補一道文字守衛,也沒把「殺傷力要設 `LUMOS_ARCH_DOTNET=1`、約 6 分鐘」寫進回退節。
     - try/catch 收訊息、訊息點名違規型別這件事,spec 自己寫「實作時用 dotnet 實跑確認」,沒有備案;訊息不含型別全名時 S4 的斷言就破了。
   - 佐證:
     - file: `scripts/test_lumos.py:121883`
     - file: `scripts/templates/csharp-arch-target.md:9`(檔頭自己寫「預設的測試驗不到」)

5. S2 的「逐字相同」和合約候選沒有比對基準。
severity: major
   blocking: 是,不可驗證的條款。
   - 位置:摘要〈宣告〉、S2、合約候選。
   - 引句:「應 印出跟加這個功能之前除了節點多一行「沒宣告業務模組」之外逐字相同的四段」
   - 問題:
     - 功能加進去之後,「功能之前」的輸出只存在 git 歷史。C# 這邊沒有像 Android 的 `t_arch_template_android_output_unchanged` 那種小資料檔加手寫期望值。
     - spec 沒說基準從哪來:是存八種組合乘四段共 32 份,還是存雜湊,還是剝掉那一行再比。
     - 這條又是合約候選的唯一依據,基準沒定就不能蓋章。
   - 佐證:
     - file: `docs/lumos-toolchain-knowledge/Systems/android-arch-template.md:58`(Android 用手寫期望值守不變)
     - file: `scripts/test_lumos.py:120715`(csharp 的 basic 測試沒有固定快照)

6. 衍生開關的接線有幾處說不通。
severity: minor
   blocking: 否,實作時會撞到、能就地補。
   - 位置:範圍 1 最後兩條。
   - 引句:「給了 `--context`:棧別表 csharp 那列多一欄衍生開關 `bizmod`(on/off)」
   - 問題:
     - `node bizmod=off` 是沒給 `--context` 時才出的塊。衍生開關若只在「給了」時併進開關表,`_arch_tpl_blocks` 驗塊頭就會對 `bizmod=off` 報「條件寫錯」。所以必須對 csharp 一律併進去,spec 的措辭像是有條件。
     - 新欄位只加在 csharp 那列時,`_arch_tpl_render` 對 android 那列取這個欄位會 KeyError,要寫成 `.get`,spec 沒提。
     - 「棧不是 csharp 時給了 → android 不收」寫成棧名判斷。android 節點明寫「產生器本體不認棧名,只查一張每棧一列的表」,應該用那一欄存不存在來判。
     - 新欄與新常數要遵守名字規矩:棧專屬常數以 `_ARCH_TPL_CSHARP` 開頭,現有測試掃 `dir(m)` 擋 `_ARCH_TPL_CS` 縮寫。
     - 這跟「舊否決比對」第三條說的「產生器本體照查表」不一致。
   - 佐證:
     - file: `scripts/lumos:75564`
     - file: `scripts/lumos:75970`
     - file: `scripts/test_lumos.py:121502`
     - file: `docs/lumos-toolchain-knowledge/Systems/android-arch-template.md:48`

7. 測試工具與分派的接線 spec 沒列全。
severity: minor
   blocking: 否,機械性補洞。
   - 位置:範圍 3 第一段、範圍 1。
   - 引句:「由 `_arch_tpl_cs_fixture_install` 轉給產生器的 contexts 參數」
   - 問題:
     - 那支函式經 `_arch_tpl_cs_call` 叫 `_arch_tpl_call`,後者直接呼叫 `m.cmd_arch_template(stack, root, scopes, sw, node=, section=)`,沒有 contexts 形參。
     - 分派端 `lumos:101045` 也要傳 `args.at_context`。
     - 情境表每列八欄,迴圈用八欄解構,加一欄要改約 27 列。
     - `--print legacy` 那次呼叫也要帶 contexts。
   - 佐證:
     - file: `scripts/test_lumos.py:119954`
     - file: `scripts/test_lumos.py:121883`
     - file: `scripts/lumos:101045`

8. Contracts 的定義含「DTO」,跟現有 D01 打架。
severity: minor
   blocking: 否,採用文件加一句就能避開。
   - 位置:用詞〈Contracts〉。
   - 引句:「模組給別的模組用的型別(介面、DTO、整合事件——模組發給別的模組訂閱的事件訊息)」
   - 問題:
     - D01 規定名稱以 Request、Response、Dto 結尾的型別只能放在 API 層的 `Contracts`,應用層任何 `*Dto` 都紅。
     - 採用者照 spec 把 `OrderDto` 放進 `Application.Orders.Contracts` 會先紅 D01。spec 的範例剛好用 `OrderSnapshot`,避開了這點,但文件沒寫命名規矩。
     - 整合事件走的範本管道是領域事件加 outbox;領域事件在 Domain 層,不能是 Application 層的 Contracts 型別(A01 擋)。整合事件怎麼接進現有事件處理,spec 沒說。
   - 佐證:
     - file: `scripts/templates/csharp-arch-target.md:98`
     - file: `scripts/templates/csharp-arch-target.md:66`

9. 節點正文的新段落可能觸發 doctor「查無此符號」。
severity: minor
   blocking: 否。
   - 位置:範圍 2 第一個子項(`node bizmod=on` 一段)。
   - 引句:「宣告了哪些模組、Contracts 在哪、不屬模組的型別不受管」
   - 問題:
     - 既有 S51 測試要求節點正文不能把帶點號的舉例命名空間寫成行內程式碼,否則 doctor 報「repo 查無此符號」。
     - 這一段天然要寫 `<根>.Application.<X>.Contracts` 之類的路徑。S51 只用預設開關跑,抓不到這一段。
     - spec 沒要求 S51 要涵蓋 `--context` 的節點。
   - 佐證:file: `scripts/test_lumos.py:120750`

### 範圍 4(文件)

10. 採用文件的流程與數字沒跟著更新。
severity: minor
    blocking: 否。
    - 位置:範圍 4。
    - 引句:「`--context` 不列進〈開關〉表(那張表是四個開關,`t_arch_template_csharp_doc_matches_switches` 要求剛好四列)」
    - 問題:
      - 步驟 1 寫「問完三題,跑預覽」,示範指令不帶 `--context`。新節放在三題與開關表之間,採用步驟沒指到它,照步驟走的 AI 不會問模組。
      - 開關節寫「四種組合的規則數:25、22、18、16」,有 `--context` 時是 27、24、20、18。Systems 節點的 responsibility 寫「25 條規則」,〈開關與規則數〉寫「兩支不對應規則行的測試」,都會對不上。spec 只補「一行 WHY 與指令範例」。
      - 節點與預覽稱它為「開關」(`{{SWITCHES}}` 尾端加「業務模組=…」),文件卻說它不是開關。
      - 新節沒有測試守指令字樣,`--context` 改名時文件不會紅。
    - 佐證:
      - file: `skills/lumos-project-notes/commands/target-arch-csharp-template.md:15`
      - file: `skills/lumos-project-notes/commands/target-arch-csharp-template.md:32`
      - file: `skills/lumos-project-notes/commands/target-arch-csharp-template.md:36`
      - file: `docs/lumos-toolchain-knowledge/Systems/csharp-arch-template.md:8`

### 回退、限制、節點與合約

11. 回退節和限制節沒涵蓋所有殘留。
severity: minor
    blocking: 否。
    - 位置:〈回退〉整包還原、〈照實講的限制〉第二條。
    - 引句:「已用 `--context` 產過的消費專案要自己刪掉三支測試與 Layers.cs 的 `Modules`」
    - 引句:「同步手改 Layers.cs 的 `Modules` 與節點的 RULE 行」
    - 問題:
      - 產出的節點還留著 M01、M02 兩條 RULE 行和它們的 `[test:]` 綁定,測試刪了之後綁定懸空。`bizmod=on` 那段正文和 Layers.cs 的兩支正規式函式也都要刪,回退節沒列。
      - RULE 行是靜態文字,不含模組名,真正有模組清單的是節點的 `bizmod=on` 那一段(範圍 2)。限制節說要同步改「RULE 行」,指錯了地方。
      - 節點那份清單和 `Modules` 是兩份,沒有測試守同步。
      - 回退也沒提資料檔檔頭那句「規則數是 25、22、18、16」。
    - 佐證:
      - file: `scripts/templates/csharp-arch-target.md:10`
      - file: `scripts/templates/csharp-arch-target.md:104`

12. `lands_in` 漏了產生器本體的家。
severity: minor
    blocking: 否,但提交時會被「改到的每支檔都要有家、說明寫進它的家」卡住。
    - 位置:frontmatter `lands_in` 與範圍 4。
    - 引句:「[[Systems/csharp-arch-template]] 補一行 WHY 與指令範例」
    - 問題:
      - 範圍 1 動的是 `scripts/lumos`(棧別表、`_arch_tpl_render`、`cmd_arch_template`、argparse)。它的家是 `Systems/android-arch-template`(`about_code` 列了 `scripts/lumos`)。
      - 該節點記著棧別表有哪幾欄、「Android 輸出逐位元組不變」,新增衍生開關欄、`--context` 參數、兩個佔位字都該寫在那裡。
      - spec 只有 csharp 那篇進 `lands_in`。
    - 佐證:file: `docs/lumos-toolchain-knowledge/Systems/android-arch-template.md:8`(about_code 列了 `scripts/lumos`)

13. 「基準線另開一份計劃」沒有追蹤。
severity: minor
    blocking: 否。
    - 位置:〈不做〉第一條。
    - 引句:「**基準線**(以違規為單位凍結既有違規):另開一份計劃。」
    - 問題:
      - 調研把它列為機制 ③ 的後半,這份只做前半。現況找不到那份計劃,也沒有 `REVISIT` 或 `[when-…]` 這類回頭條件。調研那條不會因這份落地而標示「後半未做」。
      - 純散文承諾三個月後沒人會回頭。
    - 佐證:file: `docs/lumos-toolchain-knowledge/Projects/CSharp架構與流程補強_調研.md:19`

### 圖譜鏡頭(判「不影響」或「會破壞」)

- `Systems/csharp-arch-template`:沒給 `--context` 時產出行為不變,不破壞它宣稱的八種組合規則數;但 responsibility 的「25 條」與〈開關與規則數〉會不完整(見 10、12)。
- `Systems/android-arch-template`:有兩處風險。一是「產生器本體不認棧名」,被 6 的「棧不是 csharp」字面寫法牴觸。二是「Android 輸出逐位元組不變」,新增衍生開關欄若沒有 `.get`,android 列會 KeyError。

### 實務隱患逐類

- 資安:無。`--context` 名字限單段 ASCII 識別字,進 C# 字串字面值和正規式,沒有元字元可注入;前提是判錯在 `render` 之前,每條路徑(含 `--print`)都跑到。
- 併發、金流、不可逆:無。產生器只讀不寫,這幾類 spec 已寫明排除。
- 效能:無。n 次 M01 加 M00 的掃描相對現有基線(六萬型別約 18 秒)可忽略,spec 的算法對得上。
- 相容:有。ArchUnitNET 0.13.5 的 try/catch 收訊息寫法 spec 自己沒驗,屬 4 的範圍。
- 平行路徑:EventHandlers 與 Services 是明確的平行路徑(見 1)。

最嚴重 severity: major,blocking 共 5 條(1、2、3、4、5)
最高等級:major
