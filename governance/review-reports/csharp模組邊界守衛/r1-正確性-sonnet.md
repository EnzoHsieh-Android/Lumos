severity: major

我讀完整份 spec,並對照 `scripts/lumos`、`csharp-arch-target.md`、`test_lumos.py` 和夾具 JSON。另外在臨時專案用 ArchUnitNET 0.13.5 實跑了 M01 的核心寫法。實跑結果如下:
- 主詞用 `ResideInNamespaceMatching`,對象用 `NotDependOnAny(provider)`,對象為空時不丟例外、回綠。S6 的 Catalgo 打錯字情境因此成立。
- try/catch 收到的訊息會點名違規型別。S4 的兩個名字會出現在訊息裡。
- 方法本體裡的 async 或 lambda 相依會算在外層型別上。

臨時目錄已刪(`rm -rf /tmp/lumos-seat-work/csharp模組邊界守衛/正確性-sonnet`)。

## 逐節

- 摘要、用詞、不做、回退、舊否決比對:已讀,除下列 finding 外無 finding。交叉引用都核對過:
  - 調研第 41、65 行、E8、第 3 機制、〈一、架構邊界〉都存在。
  - `Projects/CSharp架構守衛_計劃` 存在且 status 是 todo。
  - 守衛計劃的 H1、H2、S22 存在。
  - `target-arch-csharp-template.md` 存在。
- 範圍 1(產生器):對照現況,`row["switches"]` 剛好四個開關、`root_reserved`、`str_lit`、`_arch_tpl_blocks` 的塊頭驗證都符合 spec 的描述。
- 範圍 2(資料檔八塊):有 finding 1、2、3。
- 範圍 3(夾具):有 finding 4、5、6。
- 驗收條款:有 finding 4、7。

---

1. 整合事件放進 Contracts,會被既有 G07 擋下(M01、M02 與 G07 互相卡死)
severity: major
blocking: 是(照 spec 的定義放整合事件,在預設的 full/outbox 組合下沒有合法位置)
- spec 段落:〈用詞〉Contracts、範圍 2 的 M02。
- 引句:「模組給別的模組用的型別(介面、DTO、整合事件——模組發給別的模組訂閱的事件訊息)」
- 問題:
  - `events=outbox` 時,事件處理的泛型限制是 `where TEvent : IDomainEvent`。能走 outbox 的事件必須實作 `IDomainEvent`。
  - G07 規定實作 `Anchors.DomainEvent` 的型別必須是 sealed record,而且在 `Domain.<聚合>.Events` 命名空間。
  - 所以放在 `Shop.Application.Orders.Contracts` 的整合事件在 ddd=full、events=outbox 下必然 G07 紅。
  - 搬到 `Domain.Orders.Events` 的話,對別的模組來說它就是「Contracts 以外的型別」,M01 紅。M02 也不准 Contracts 引用它。
- 重現:套用 full/outbox 的產出,在 `Shop.Application.Orders.Contracts` 新增 `public sealed record OrderPlacedIntegrationEvent(Guid Id) : IDomainEvent`,跑 `G07_*`。
- 佐證:
  - file: `scripts/templates/csharp-arch-target.md:762-768`(G07 的 `ImplementInterface(Anchors.DomainEvent)` 加 `ResideInNamespaceMatching` Events)
  - file: `governance/fixtures/csharp-ddd-template.json`(`IDomainEventHandler.cs` 的 `where TEvent : IDomainEvent`)
- spec 沒有說跨模組事件在這個範本下怎麼放。

2. 事件處理被 N02、T03 強制放在 EventHandlers,模組規則看不到最主要的跨模組相依
severity: major
blocking: 是(spec 宣稱的保護範圍與實際不符,而且限制章節沒寫)
- spec 段落:摘要「不屬任何模組的型別不受模組規則管」、〈照實講的限制〉。
- 引句:「共用核心(`Domain.SeedWork`、`Domain.Shared`)、API 層的控制器與 `Api.Contracts`、基礎設施的 `Persistence` 照舊只受層規則管」
- 問題:
  - events=outbox 下,N02 要求事件處理類別在 `Application.EventHandlers` 或其底下,T03 也綁這個命名空間。
  - 所以事件處理不可能放進模組命名空間(`Application.Payments` 會違反 N02)。
  - 夾具裡同時碰 Orders 與 Payments 兩邊倉儲和聚合的 `OrderCancelledHandler`、`PaymentSucceededHandler` 就是這個形狀。
  - 這兩支在 S4、S5 的所有情境裡都不屬任何模組,M01 永遠綠。
- spec 的〈實務隱患〉只寫「把型別搬出模組命名空間就躲過規則」,把它當成人為繞過。實際上這是範本自己強制的位置。
- 該補的是:〈限制〉明寫「outbox 模式下事件處理不受模組規則管」,或把 `EventHandlers.<模組>` 這一層也納入模組判定。

3. Contracts 放 DTO,會被既有 D01 擋下
severity: major
blocking: 是(spec 指定的用法與既有規則直接衝突)
- spec 段落:〈用詞〉Contracts、摘要「對外窗口」。
- 問題:
  - D01 規定名稱以 Request、Response、Dto 結尾的型別必須在 `{{ROOT}}.Api.Contracts` 或其底下。
  - spec 說 Contracts 放 DTO,採用者自然會取名 `OrderDto` 或 `OrderLookupResponse`,放在 `Shop.Application.Orders.Contracts`,結果 D01 紅。
  - spec 的夾具型別剛好都取名 `OrderSnapshot`、`IOrderLookup`,沒踩到。
  - 節點與文件也沒有寫 Contracts 內型別不能用這三個字結尾。
- 重現:套用任一產出,在 `Shop.Application.Orders.Contracts` 放 `OrderDto`,跑 `D01_*`。
- 佐證:file: `scripts/templates/csharp-arch-target.md:770-776`

4. S4–S7 綁在平常不跑 dotnet 的測試上,條款綁定與殺傷力配方都是空的
severity: major
blocking: 是(判準:條款宣稱的是 dotnet 實跑的行為,預設閘跑不到,配方列的變異在預設閘不會翻紅)
- spec 段落:範圍 3、驗收 S4–S7、〈回退〉殺傷力。
- 引句:「當夾具宣告 Orders、Payments 而程式照原樣時,dotnet 實跑應只紅 M01」
- 引句:「設了 `LUMOS_ARCH_DOTNET` 時用 dotnet 實跑」
- 問題:
  - `t_arch_template_csharp_fixture_scenarios` 沒設環境變數時只驗「步驟套得上、產生器產得出來、期望紅的編號是那組開關有的規則」。
  - M01、M02、M00 的行為(紅或綠)不會被檢查。
  - 〈回退〉殺傷力列的「M00 整支拿掉,S3 要紅;`{{NEW}}` 從 M01 拿掉,S7 第一列要紅」中,S7 第一列的紅只有 dotnet 實跑才看得到。預設閘下這個變異存活。
- 既有同類條款用的是 `[manual:…]`(守衛計劃 S22),這份改標 `[test:]` 會讓閘顯示已綁定。
- 佐證:file: `scripts/test_lumos.py:121855-121900`(`run_all or any(name.startswith(p) …)` 才跑 `_arch_tpl_cs_dotnet_test`),docstring 同函式。

5. 沒有任何情境測命名空間邊界(`(\.|$)`、兄弟名稱、Contracts 的兄弟)
severity: major
blocking: 是(判準:這是這類規則最容易寫錯的地方,而且既有守衛抓不到新樣式)
- spec 段落:範圍 2「樣式照既有規矩以 `(\.|$)` 收尾」、範圍 3 情境表。
- 問題:M01 與 M02 的成員樣式與 Contracts 樣式是在 Layers.cs 的函式裡執行期組出來的字串。
  - 既有 S42 的守衛只掃 `ResideInNamespaceMatching(@"…")` 字面值與 `public const string …Namespace = @"…"`,掃不到。
  - 情境表只有五個情境,沒有一個放:
    - `Shop.Application.Orders.ContractsLegacy`(不該算 Contracts);
    - `Shop.Domain.Orders.Events` 這種模組底下的子命名空間;
    - 前綴兄弟(模組 `Order` 與 `Orders`)。
  - 實作者把 Contracts 樣式寫成 `\.Contracts` 不帶收尾時,S4–S7 全部照過。
- 我實跑確認過:這類型別在 ArchUnitNET 的命名空間裡確實保留各自的全名(`Shop.Application.Orders.ContractsLegacy.L` 的 ns 就是它自己),所以邊界錯誤會真的產生誤判,只是沒人測。
- 守衛計劃的 H1、H2 就是這類 bug 的前例。

6. 既有測試表與測試輔助函式沒列入範圍,會紅或變空殼
severity: minor
blocking: 否(實作時馬上看得到,不是設計錯誤)
- spec 段落:範圍 3。
- 問題:
  - `t_arch_template_csharp_rule_shapes` 的 S37 表 `want_all.get(rid,0)` 對每個測試要求「all 模式下 lenient 次數等於表值」。M01 一律帶 `.WithoutRequiringPositiveResults()`,表沒有 M01 就會算成 0 而紅。
  - `_ARCH_TPL_CS_CONVENTIONS` 只有 A00、L00。M00 要補。
  - `_arch_tpl_cs_fixture_install` 經 `_arch_tpl_cs_call`、`_arch_tpl_call` 兩層包裝才到 `cmd_arch_template`。兩層簽章都沒有 contexts 參數。
  - 情境表兩處 8 欄解構(`for name, clause, flip, pre, post, want_red, want_pass, note in …`)要改。
- spec 只寫「轉給 contexts 參數」,沒列這些。

7. S1 條款文字與預期值表矛盾,判錯優先順序沒定義
severity: minor
blocking: 否
- spec 段落:驗收 S1、預期值表。
- 引句:「當 `arch-template csharp` 給了 `--context Orders` 一個、`--context Orders --context orders`」
- 問題:
  - 條款說「`--context class`、`--context Contracts`、`--context Api` 其中之一」,單獨給一個時應 rc 2 並點名。
  - 預期值表這幾列都配了 `--context Orders`(兩個)。
  - 單獨給 `--context Contracts` 時,「至少兩個」與「撞到 Contracts」哪個先報,spec 沒定。測試依條款字面寫會跟實作對不上。

8. 輸出順序跟著指令列參數順序,沒有正規化
severity: minor
blocking: 否
- spec 段落:範圍 1、S2。
- 引句:「`--context Orders --context Payments`(可重複,至少兩個)」
- 問題:S2 的預期字串 `Modules = { "Orders", "Payments" }`、`、業務模組=Orders,Payments` 只對給定順序成立。`--context Payments --context Orders` 重跑會產出不同的節點與 Layers.cs。spec 沒有規定排序或維持輸入順序,重跑會多出無意義的差異。

9. 〈限制〉說的同步位置跟實作對不上
severity: minor
blocking: 否
- spec 段落:〈照實講的限制〉。
- 引句:「要重跑產生器(或同步手改 Layers.cs 的 `Modules` 與節點的 RULE 行)」
- 問題:範圍 2 的 M01、M02 RULE 行是固定文字,不含模組名。模組名只出現在節點的 `{{MODULE_TEXT}}` 與 `{{SWITCHES}}` 說明,以及 Layers.cs。手改時漏掉的是那兩處,不是 RULE 行。

10. 編譯期常數不產生相依,spec 沒列為看不到的類型
severity: minor
blocking: 否
- spec 段落:〈實務隱患〉第二條。
- 引句:「反射、DI 字串註冊、動態 SQL、跨模組共用資料表」
- 問題:我實跑發現,Payments 的型別只用 `Shop.Domain.Orders.OrderConsts.X`(`const int`)時,ArchUnitNET 只回報它依賴 `System.Object` 與 `System.Int32`,M01 風格的規則不會紅。原始碼層級的耦合是真的,編譯後消失。清單漏了這一類(`const` 與編譯期內嵌的列舉字面值)。
- 佐證:實跑結果,臨時專案已刪。

---

## 圖譜節點逐條判

- `Systems/csharp-arch-template`(0 條合約、管 `csharp-arch-target.md`):
  - 沒有合約被破壞。
  - spec 不改既有 25、22、18、16 條規則與測試名。
  - 但範圍 2 要加八塊,這篇節點的 WHY 與 PITFALL 要補。第一個新 PITFALL 就是 finding 1 與 3 的互相衝突,補完才能寫「不影響」。
- `Systems/android-arch-template`(產生器本體與棧別查表):
  - 判不影響。`--context` 對 android 在進產生器前就擋 rc 2,衍生開關只加在 csharp 那列。
  - 實作時衍生開關欄用 `row.get(...)`,不要讓 android 那列缺欄位。
  - 既有的 `t_arch_template_android_output_unchanged` 靠 android 資料檔不出現 bizmod 條件,仍成立。

最嚴重 severity:major,blocking 共 5 條(finding 1–5)。
最高等級:major
