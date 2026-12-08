severity: minor

我在 `/tmp/lumos-seat-work/CSharp架構守衛/邊界-sonnet/` 建了假專案,用 `scripts/lumos arch-template csharp` 實跑,再用 dotnet 9 編譯產出、用 ArchUnitNET 0.13.5 探針驗型別全名格式。整份看完,沒有 blocker 或 major。下面 6 條都是 minor,每條都有具體輸入與具體結果。臨時目錄已用字面路徑刪掉。

### Finding 1:`--root` 只驗識別字樣式,不擋 C# 關鍵字
- 位置:〈範圍〉1、`_ARCH_TPL_STACKS` csharp 列的 `root_re`。
- 輸入:`--root class --scope src/Shop.Domain --modules multi --legacy all --ddd full --events outbox`。
- 結果:rc 0,產出 `namespace class.Architecture.Tests;`。我把產出存成檔、拿掉專案參考後 `dotnet build`,報 `error CS1041: Identifier expected; 'class' is a keyword`,另有 CS1001、CS1022、CS1513。
- 其他輸入:`Shop.string`、`namespace`、`int` 同理。
- 長度:3000 字元的 `--root` 也 rc 0,產出的目錄名超過檔名上限,存檔時才失敗。
- 對照:`--root System` 編得過;`1Shop`、`Shop.`、`a..b`、`Shop-X` 都正確被擋。
- 為什麼不是 major:編譯錯是明著紅,不是靜默放行。
- 建議:`root_re` 後加一道保留字檢查和長度上限,讓壞檔在產生器就被擋下。
- file: `scripts/lumos:70395-70413`(csharp 列的 `root_re` 與 `root_hint`)
引句:「給了該棧不收的選項、`--root` 不合法,全部查表」
severity: minor
blocking: 否。實作者照做只會多一個編譯期報錯,不會做出會放行的守衛。

### Finding 2:frag 佔位字的驗證有兩個洞,正好是 S19 與 `_arch_tpl_fill` 文件說要擋的「表外佔位字漏進產出」
- 位置:範圍 1 的 frag 點、S19、`_arch_tpl_compose` 與 `_arch_tpl_fill`。
- 洞 A:塊頭樣式 `_ARCH_TPL_FRAG_RE` 的名字允許數字(`[A-Z][A-Z0-9_]*`),替換用的 `_NOTE_TEMPLATE_SLOT_RE` 只認 `[A-Z_]+`。
  - 輸入:資料檔寫 `=== frag * NEW2`,測試塊裡寫 `{{NEW2}}`,叫 `_arch_tpl_compose` 組合。
  - 結果:回 `(…, None)`,產出測試檔原樣留著 `x{{NEW2}}y`。frag 塊沒作用,也沒拒絕。
- 洞 B:frag 的內文是被當成字串直接塞進 `slots`,事後不再掃描。
  - 輸入:`=== frag * Z` 內文寫 `{{ROOT}}`,或寫 `{{Y}}`(`Y` 是另一個 frag)。
  - 結果:同樣 rc 無錯,產出原樣留著 `{{ROOT}}` 與 `{{Y}}`。
  - 原因:`_arch_tpl_fill` 的缺名檢查只掃替換前的 `part`,掃不到 frag 內文。
- 現況:目前資料檔的 4 個 frag 內文沒有佔位字,所以現在不會出壞檔。這是新增 frag 時才會踩的洞。
- 建議:S19 補兩條,frag 名字限 `[A-Z_]+`(或把兩個樣式對齊),frag 內文出現 `{{…}}` 時拒絕或遞迴驗證。
- file: `scripts/lumos:70120-70121`(`_ARCH_TPL_BLOCK_RE`、`_ARCH_TPL_FRAG_RE`)與 `scripts/lumos:60892`(`_NOTE_TEMPLATE_SLOT_RE`)
引句:「資料檔格式多一種塊 `=== frag <條件> <大寫名>`(照開關換一段字)」
severity: minor
blocking: 否。只影響之後寫資料檔的人,而且不補的話 S19 的承諾比實作寬。

### Finding 3:範圍內「沒列在清單上」的 `.cs` 若有兩個以上 namespace 宣告,整個 `LegacyList` 初始化失敗,訊息卻叫人「移出舊檔清單」
- 位置:範圍 4 末兩點、S21。
- 輸入:`--legacy new-only` 的產出,範圍內有一支新檔 `d.cs`,內容 `namespace N1 { }` 加 `namespace N2 { class Z {} }`。
- 同類輸入:一支檔用 `#if A namespace One … #else namespace Two … #endif`。`CommentOrString` 不處理前處理指令,兩個宣告都被數到。
- 結果(我把產出的 `LegacyList.cs` 拆出來,在 stub 專案裡跑):`TypeInitializationException`,內層是 `d.cs 有 2 個 namespace 宣告,…:把檔拆開,或把它移出舊檔清單`。
- 為什麼誤導:`NewTypes` 是掃範圍目錄、不看清單的,所以這支檔根本不在清單上,「移出舊檔清單」做不到。
- 影響範圍:靜態初始化只拋一次,之後凡是碰 `LegacyList` 的測試(new-only 的所有用到清單的規則)全紅,並不局限於這一支檔。
- 建議:S21 的例外訊息依檔案在不在清單上分兩種寫法。若要對新檔更寬容,就只在清單內的檔拋例外。
- file: `scripts/templates/csharp-arch-target.md:300-313`(`TypeNames` 的 `namespaces.Count > 1` 那段)
引句:「清單上的檔有多個命名空間宣告時丟例外讓測試紅,訊息叫人拆檔或移出清單。」
severity: minor
blocking: 否。是明著紅,只是建議的修法不對。

### Finding 4:`IsLegacy` 把泛型個數抹掉,同名同命名空間不同個數的泛型型別互相搶豁免
- 位置:範圍 4「清單收哪些檔」之後的三個補丁,以及 `IsLegacy` 的註解。
- 輸入:舊檔 `a.cs` 在 `Shop.Domain.Orders` 宣告 `Order<T>`,清單內。新檔 `e.cs` 在同一命名空間宣告 `Order<T,U>`,不在清單。
- 結果(stub 跑出):`LEGACY` 含 `Shop.Domain.Orders.Order`,`NEW` 也含 `Shop.Domain.Orders.Order`。`IsLegacy("Shop.Domain.Orders.Order`1")` 回 false,舊的 `Order<T>` 整個失去豁免。
- 同類:舊 `Foo` 加新 `Foo<T>` 同理。
- 為什麼不是 major:方向是偏嚴,舊帳會冒出來,不會漏判。我沒找到偏鬆的反例。因為新檔的宣告一定進 `NewTypes`,新型別不可能被誤認為舊。
- 為什麼要講:partial 補丁的文件只寫「partial 的另一半寫在清單外」會整型別失豁免,沒寫這種「不同型別、同名不同元數」也會失去。
- 建議:採用文件的 partial 那條補一句,或讓 `TypeDecl` 抽取時保留泛型元數。
- file: `scripts/templates/csharp-arch-target.md:231-246`(`IsLegacy`)
引句:「範圍內不在清單的檔宣告過同名型別,就不算舊。」
severity: minor
blocking: 否。後果是採用當天看到多餘的紅,不會漏擋。

### Finding 5:csharp 的 `--scope` 沒有「每層一個專案目錄」的約束,S2 的示範指令就只給一個範圍
- 位置:〈範圍〉3 的 `--modules multi` 說明、S2、S9。
- 輸入:`--root Shop --modules multi --legacy new-only --ddd full --events outbox --scope src/Shop.Domain`,也就是 S2 的指令把 `--legacy` 換成 `new-only`。
- 結果:rc 0,舊檔清單只含 `src/Shop.Domain/` 底下的檔。測試專案卻載入四個組件。Application、Infrastructure、Api 三層的舊檔全部不在清單上,採用當天這三層的既有違規全紅。
- 另一個後果:`arch_targets` 只宣告 Domain 目錄,架構對齊審查那邊少了其他三層。
- 對照:S9 說「清單列入全部既有檔」,實測的是 56 支,即四個專案都給了範圍。
- 建議:S2、S9 與採用文件明寫「multi 要一層一個 `--scope`」。若要機械擋,產生器可以在 new-only 時檢查四個 `<層>` 目錄是否都在範圍裡。
- file: `scripts/lumos:70470-70495`(`cmd_arch_template` 沒有範圍數量或層數檢查)
引句:「第一版只收 multi(一層一個組件;編排者裁定)」
severity: minor
blocking: 否。後果是明著紅,但訊息看不出是範圍給少了。

### Finding 6:`--events none` 的語意沒講清楚,N02 仍硬要求 `IDomainEventHandler`
- 位置:〈範圍〉3 第四個開關、S20。
- 輸入:`--legacy all --ddd lite --events none`。
- 結果:產出的 N02 裡有 `Classes().That().AreAssignableTo(Anchors.DomainEventHandler)`。`Anchors.DomainEventHandler` 找不到型別時會丟 `InvalidOperationException`,N02 就紅。
- 同樣情形:`events=none` 時 A03、A04、N04 等仍用 `InfrastructureRegistration`、`DomainException`、`ValueObject`。
- 原因:八種組合的基線全綠,是因為 C# DDD 範本本身有 `IDomainEventHandler`,不代表 `none` 的專案有。
- ⚠ 設計沒講 `none` 是「沒有 outbox(事件處理仍在)」還是「沒有事件機制」。若是前者,N02 沒問題;若是後者,N02 就會誤紅。
- 建議:S20 或採用文件明講 `none` 的定義,以及 `none` 時 N02 後半段是否保留。
- file: `scripts/templates/csharp-arch-target.md:194-207`(`Anchors`)
引句:「`--events outbox|none`:outbox 才有 T02、T03。」
severity: minor
blocking: 否。後果是採用當天明著紅,可以手改 `Anchors`。

### 已讀、無 finding 的部分
- **`--scope` 形狀**
  - 結尾斜線(`src/Shop.Domain/`、`//`)被去掉並與無斜線版本正確判重複。
  - 含空白、中文的範圍正確收下。
  - 不存在的路徑、指到檔案而非目錄的範圍,都以 rc 2 擋下。
  - 單段(`src`)、含萬用字元(`src/Sh*`)、含 `{{ROOT}}` 都有對應處置;含 `{{ROOT}}` 時沒有被再次替換。
  - 含 `"` 的範圍在 C# 字串被正確跳脫成 `\"`。
- **範圍底下的檔**
  - 只有 `.csproj`、只有 `.py`、只有 `.md` 的範圍都 rc 0,符合 S5 的字面行為(S5 實務隱患已列為已知)。
  - 混著 `.kt` 與 `.cs` 的範圍兩個棧都放行,符合 S5。
  - 路徑像測試的 `.kt` 不進 C# 清單,`Tests/T.cs` 進,與 S7 一致。
- **舊檔清單與 `LegacyList`**
  - 檔名含 `"` 或 `\` 時 `--legacy new-only` 被 rc 2 擋下並列出檔名。
  - 逐字字串、原始字串、字元字面值 `'"'`、`//` 註解、字串裡的 `class` 或 `namespace`,在 stub 跑下都被正確剝掉。
  - 全域命名空間型別以裸名收錄,泛型、巢狀型別的 `+` 與反引號截斷與 ArchUnitNET 0.13.5 的 `FullName` 一致:探針印出 `Outer+Inner`、`Outer+Gen`1`、`N.Out2+In2`。
  - 編譯器產生的匿名型別、閉包型別,ArchUnitNET 不載入,不是漏洞。
  - `delegate` 抽不到、`TypeDecl` 會多收 `where` 這類假名,都已在〈不做〉或〈實務隱患〉列為已知。
- **開關**
  - `--modules single`(csharp)、`--usecase`、`--interfaces`、`--ui-state`(csharp)都被擋下並列出收的開關。
  - 重複旗標、旗標縮寫沒有造成錯誤產出。
- **資料檔格式**
  - 同名 frag 兩塊同時成立、佔位字撞名、test 塊 0 支或 2 支測試函式、兩塊同名測試、`modules=single` 條件、條件重複鍵,全部被拒。
  - 塊頭行尾空白或 CRLF 也被拒。
- **預檢報告第 ④ 類**
  - 改前改後共 8 條,我逐條對過:#1(S2 補開關)、#2(S7)、#3(frag「沒被用到的名字不查」)、#4(`_csharp_str_lit` 三字元被前一道擋住)、#5(A、T、G、D、N、P 六組)、#6(用途說明兩句)、#7(函式簽章)、#8(S20 補規則編號比對),結論都成立。
  - #3 的「沒被用到不查」我實測也成立(`frag ddd=lite Q` 在 full 下被用到時回「不認得的佔位字:Q」)。上面 Finding 2 是 #3 沒涵蓋的另兩個洞。

### 守衛面追問(邊界輸入下產生器該拒絕卻產出壞檔、或產出的測試靜默放行)
- 產出壞檔:Finding 1(關鍵字根命名空間,編譯期報錯)、Finding 2(資料檔佔位字殘留,目前不觸發)。
- 靜默放行的反例:我找過,沒有找到。
  - 新檔的型別永遠進 `NewTypes`,不會被誤判成舊。
  - 泛型、巢狀、全域命名空間、partial、`record`、`struct` 都往偏嚴方向錯,不往偏鬆方向錯。
  - 範圍目錄不存在時 `ScopeFiles` 會靜默 `continue`,讓 partial 補丁失效。但範圍來自產生器的 `git ls-files` 檢查,不會是不存在的目錄,所以不算證據。

### 實務隱患逐類
- 併發:無,產生器唯讀、單人使用。
- 效能:無。1000 支以上的清單,產生器是 `sorted` 加 `json.dumps`。測試端 `HashSet` 加兩次逐檔讀取,是線性的。`CommentOrString` 的非貪婪加 `Singleline` 在我測的檔上沒有退化。
- 資源釋放:無,產生器不開檔案(只讀資料檔)。
- 回滾:無,產生器不寫檔。

### 計劃牽連節點
- `Systems/android-arch-template`:不影響。
  - 該節點已寫入計劃要做的事,L18 查表、L19 硬套防呆。
  - 我只驗了 csharp 這邊;android 輸出逐位元組不變,靠 S1 的 `t_arch_template_android_output_unchanged`,我沒有重跑 320 份比對。
  - 我確認過 android 對只有 `.cs` 的範圍被擋(訊息建議改用 csharp)。
- `Issues/架構對齊席與棧別檢核題可能相反`(status: resolved):不影響。
  - 本計劃不動架構對齊席與棧別檢核題的衝突裁定。
  - 本計劃只動 `arch-template` 產生器。

最嚴重 severity 是 minor,blocking 共 0 條。
