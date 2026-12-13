severity: major

我讀完整份 spec,也跑了 dotnet 驗證 ArchUnitNET 0.13.5,結果是 1 條 major、5 條 minor。

交叉引用都核對過:調研第 41、65、64 行,架構守衛計劃的 S22、H1、H2,`Systems/csharp-arch-template`、`Systems/android-arch-template`,以及 `Projects/CSharp誠實層_沒檢查要講_計劃` 都存在,內容也對得上。實跑的是 ArchUnitNET 單獨小專案,沒跑 `LUMOS_ARCH_DOTNET` 的夾具測試。

## 逐節結果

- 摘要、為什麼、用詞:見 F1、F2。
- 範圍 1(產生器):見 F4、F5、F6。
- 範圍 2(資料檔八塊):見 F1、F3。
- 範圍 3(夾具情境):已讀,無 finding。
- 範圍 4(文件):已讀,無 finding。`target-arch-csharp-template.md` 的節名都在,另起一節不會動到 `先問人三題` 與 `採用步驟` 的比對。`CSharp架構守衛_計劃` 的 status 確實還是 todo。
- 不做、舊否決比對、依據來源、驗收條款、預期值表、合約候選、回退、要人裁:已讀,無 finding。預期值表 S1 的矛盾列在 F4。

## findings

### F1
severity: major
blocking: 是。守衛會讓人以為整層受保護,但範本自己規定的位置全在模組外,跨模組相依漏得最兇的地方不報。

- 對應 spec:摘要「模組是誰」與「不屬任何模組的型別不受模組規則管」,為什麼的夾具實例,以及照實講的限制。
- 問題:範本現有規則把事件處理、倉儲實作、領域服務、控制器釘在不屬於「層後一段=模組」的位置。
  - N02:實作 `IDomainEventHandler` 的類別必須在 `Application.EventHandlers` 或其底下。
  - N01:倉儲實作必須在 `Infrastructure.Persistence` 或其底下。
  - N04:領域服務必須在 `Domain.Services` 底下。
  - 因此 `Application.EventHandlers.Orders` 這種位置依這份 spec 的定義,模組段是 `EventHandlers`,不是 `Orders`。
  - 想把事件處理放進 `Application.Orders.EventHandlers`,N02 會紅。使用者無法合規地把這些型別放進模組。
- 重現:夾具 `Shop.Application.EventHandlers.PaymentSucceededHandler` 同時注入 `IOrderRepository`、`IPaymentRepository`,還呼叫 `order.MarkPaid`。`Shop.Domain.Services.RefundPolicy.Decide(order, payment)` 同時收兩個聚合。宣告 Orders、Payments 後,這兩處的型別全名都不符合 `^Shop\.(Domain|Application)\.(Orders|Payments)(\.|$)`,M01 完全不看。
  - 夾具裡最直接的跨模組連動(事件處理改訂單、領域服務同時碰兩個聚合)全在模組外。
  - 跨模組的領域事件(`Shop.Domain.Payments.Events.*`)被 `EventHandlers` 裡的處理器消費,這條路也不受管。
  - spec 把這寫成作者自己的「搬走就躲過」(實務隱患第一條),但這不是搬走,是範本規定的位置。限制清單和 S4 都沒講。
- 後果:S4 只紅 `Payment` 與 `PayOrderHandler`,看起來守衛有效。把這兩處改合規後,`PaymentSucceededHandler` 照樣直連 Order 與 Payment,三支測試全綠。節點的 `node bizmod=on` 段只寫「不屬模組的型別不受管」,沒點名事件處理、倉儲實作、領域服務,使用者不知道最常見的耦合點沒被查。這違反 spec 自己引用的〈沒檢查要講〉。
- 佐證:
  - file: `scripts/templates/csharp-arch-target.md:802`(N02 的 `ResideInNamespaceOrBelow("{{ROOT}}.Application.EventHandlers")`)
  - file: `scripts/templates/csharp-arch-target.md:788`(N01)
  - file: `docs/lumos-toolchain-knowledge/Projects/CSharp架構守衛_計劃.md:221`(H1 把 `Application.EventHandlers.Orders`、`Domain.Services.Pricing` 列為合規位置)
  - 夾具檔:`src/Shop.Application/EventHandlers/PaymentSucceededHandler.cs`(`governance/fixtures/csharp-ddd-template.json` 的 files 內)
- 引句:「現在的 C# 架構範本只管「層」(領域、應用、基礎設施、API 誰能碰誰),不管「業務模組」——訂單模組的程式可以直接拿付款模組的領域物件來用,沒有任何一條規則會紅。」

### F2
severity: minor
blocking: 否。範本對違規的處理沒壞,只是 spec 沒交代怎麼改合規。

- 對應 spec:對外窗口(Contracts 只放 `Application.<X>.Contracts`),以及 S4。
- 問題:領域層永遠沒有合規的跨模組引用。M01 禁止碰別模組 Contracts 以外的型別,而唯一的例外在應用層。A01 又禁止領域層碰應用層。
- 重現:`Shop.Domain.Payments.Payment.StartFor(order: Order)` 紅了,改法只剩傳 Guid 或把型別搬進 `Domain.Shared`。強型別 ID 或列舉要跨模組共用,也只能搬進不屬模組的共用核心。
- 後果:spec 沒說這條出路,實作者會自己找。
- 佐證:file: `scripts/templates/csharp-arch-target.md:629`(A01 規則區塊起點)
- 引句:「模組 X 的 Contracts 是 `<根>.Application.<X>.Contracts` 或它底下。」

### F3
severity: minor
blocking: 否。這是靜態分析的通病,但 spec 的隱患清單漏了這一類,而且判錯方向是「假綠」。

- 對應 spec:實務隱患「反射、DI 字串註冊、動態 SQL、跨模組共用資料表」。
- 問題:編譯期內嵌常數和列舉值,ArchUnitNET 看不到相依。
- 重現:我在 Orders 命名空間寫了三個類別,分別是回傳 `Shop.Domain.Payments.Codes.Failed`(const string)、回傳 `(int)PayStatus.Ok`、以及帶 `new { Z = (Payment?)null }` 的匿名型別。
  - 對 `NotDependOnAny(Payments 的型別)` 三個全部 PASS。
  - 對照組:泛型欄位、`typeof`、attribute、lambda、async 狀態機、巢狀型別這些寫法都被抓到。編譯器產生型別沒有獨立載入,相依算回外層。
- 後果:Orders 讀 Payments 的 `const` 或列舉值不會紅。
- 佐證:實跑,ArchUnitNET 0.13.5,net9.0。
- 引句:「ArchUnitNET 看的是編譯後的型別相依,這些看不到。已排除:調研〈一、架構邊界〉同句」

### F4
severity: minor
blocking: 否。只是驗收條款與預期值表在判錯順序上沒寫死,但會讓 `t_arch_template_csharp_context_rejects` 的斷言不穩。

- 對應 spec:範圍 1 的判錯清單、S1、預期值表 S1。
- 問題:S1 條款把 `--context Shop.Orders`、`--context class`、`--context Contracts`、`--context Api` 各自單獨列為應 rc 2 且「點名那個名字與原因」。但範圍 1 另有規則「只給一個 → 至少兩個」。同時違反兩條時,先報哪一條沒寫。
- 預期值表自己也不一致:其他列都成對給(`class` 配 `Orders`),只有 `--context Shop.Orders` 那列單獨給,預期卻是「點名 Shop.Orders 不是單段識別字」。若實作先判個數,這列會得到「至少兩個」。
- 另一個沒寫的順序:android 給單一 `--context` 時,是先報「android 不收」還是先報個數。
- 佐證:file: `scripts/lumos:75702`(`_arch_tpl_args_error` 現有的判錯順序是先 alien 開關、再缺開關、再選項、再 root)。測試 `scripts/test_lumos.py:120778` 起直接以四個位置參數呼叫這支函式,spec 沒說驗證放進去還是放 `cmd_arch_template`。
- 引句:「只給一個 → 「至少兩個,一個模組沒有別的模組可以隔開」。」

### F5
severity: minor
blocking: 否。使用者可以改宣告,但 spec 寫「改宣告即可」對這幾個名字不成立。

- 對應 spec:實務隱患「宣告成技術分類名」。
- 問題:spec 只提 `Services`、`Shared`、`SeedWork`,說「不擋,改宣告即可」。但範本寫死了其他固定命名空間,這份資料檔本身就知道它們:`Abstractions`(`Anchors` 用全名找 `Shop.Application.Abstractions.IUnitOfWork`、`IMessagePublisher`)、`EventHandlers`、`Persistence`、`Controllers`、`Services`、`SeedWork`。
- 重現:`--context Abstractions --context Orders`。Orders 的每個用例都注入 `IUnitOfWork`、`IClock`,M01 對 Orders 永遠紅。改 `Anchors` 也修不好,因為規則 A02、T01 等認的就是那個位置。只剩重跑時不宣告。
- 後果:同一份計劃拒絕 `Contracts` 與層名,理由是「成員樣式會跟層與窗口打架」。範本固定命名空間是同一種打架,卻沒拒絕。
- 佐證:file: `scripts/templates/csharp-arch-target.md:437`(`Anchors` 起點,內含各固定全名)
- 引句:「不擋:這些名字在別的專案可能真的是業務模組;M01 紅的訊息會點名,改宣告即可。」

### F6
severity: minor
blocking: 否。只影響重跑時的穩定性,不影響檢查結果。

- 對應 spec:範圍 1 的 `{{SWITCHES}}` 尾端與 `{{MODULE_LIST}}`,S2。
- 問題:spec 沒說 `--context` 的輸出順序是保留輸入順序還是排序。
- 重現:`--context Payments --context Orders` 與 `--context Orders --context Payments` 語意相同,但 `Modules = { ... }` 與節點開關說明的字串不同。
- 後果:S2 只釘了 `Orders, Payments` 這一種順序。使用者換個順序重跑會多出無意義的 diff。
- 佐證:file: `scripts/lumos:76033`(`sw_text` 照 `row["switches"]` 的固定順序組,沒有排序可借用)
- 引句:「開關說明文字(`{{SWITCHES}}`)尾端加「、業務模組=Orders,Payments」。」

## 實務隱患逐類

- **效能**:無問題。我用 18,001 個型別、30 個模組實跑,與 M01 同形的規則(主詞=該模組,對象=其他模組並排除 Contracts)連續跑 30 次共 1.5 秒,約 50 毫秒一次;載入 3.3 秒。評估次數是 n 次線性,正規式把「其他模組」併成一條。spec 的「已排除平方級」成立。唯一缺口:「10 個模組約 1.5 秒」是從 E8 小專案推的,沒隨型別數換算,但實際影響不大。
- **空輸入**:目標集合為空(宣告的模組一個型別都沒有)時,`NotDependOnAny` 搭 `.WithoutRequiringPositiveResults()` 不丟例外。S6 的「只紅 M00」成立。
- **極端輸入**:
  - 模組名剛好是另一個模組名的開頭(`Payments` 對 `PaymentsArchive`),`(\.|$)` 收尾不會誤判。
  - 子命名空間(`Payments.Sub`)會被當成該模組。
  - 巢狀型別的命名空間算外層的,不會逃出模組。
  - 根命名空間帶點號,`{{ROOT_RE}}` 已跳脫。
- **不影響節點**:舊檔清單的 partial、巢狀與泛型,M01、M02 的主詞沿用既有 `{{NEW}}`,M00 不扣清單。行為與既有規則相同,我沒找到新的洞。

## 圖譜節點判斷

- `Systems/csharp-arch-template`:這份設計沒破壞它的現有行為。不給 `--context` 時只多一行節點文字,規則數維持 25、22、18、16,既有測試不會動到。
- `Systems/android-arch-template`:不影響。android 擋下 `--context`,資料檔與產出不變。
- 唯一要小心的是 `_arch_tpl_args_error` 與 `_ARCH_TPL_CS_SCENARIOS` 的現有呼叫端(見 F4)。

最嚴重 severity:major,blocking 共 1 條(F1)。
最高等級:major
