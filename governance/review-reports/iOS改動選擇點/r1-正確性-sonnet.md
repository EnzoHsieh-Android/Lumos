severity: major

## F1 `?.` 鏈左邊的 `??` 被當成單一記號,換出 `a?.b!`,編不過或意思不同

severity: major

blocking: 是(照字面做,最常見的 Swift 空值寫法會產生錯的壞法)

引句:「除了 `??` 那一列,全部是原地換字,不加括號。`??` 要搬動左邊的字,左邊不是單一記號時照既有做法包括號。」

- **輸入**:`return u?.name ?? "guest"`,其中 `name: String`。`u?.count ?? 0`、`u?.t() ?? x`、`m?["k"] ?? 0` 也一樣。
- **走到哪**:「照既有做法」就是 `_choice_atomic`。它用 `[\w.?!]+` 判單一記號,而且會先丟掉成對括號裡的內容,所以 `u?.name`、`u?.t()`、`m?["k"]` 都算單一記號,`_choice_anchor_edits` 不加括號。
  - file: `scripts/lumos:104395`
  - file: `scripts/lumos:105254`
  - file: `scripts/lumos:105352`
- **壞在哪**(本機 `swiftc -typecheck` 實測):
  - `return u?.name!` 回 `cannot force unwrap value of non-optional type 'String'`。
  - `u?.name.count!`、`u?.t()!` 同樣編不過。
  - `m?["k"]!`(回傳型別是 `Int`)回 `value of optional type 'Int?' must be unwrapped`。
  - 正確寫法 `(u?.name)!` 編得過。
  - 成員本身是 Optional、而外層也收 Optional 時,`u?.nick!` 編得過,但只在 `nick` 是 nil 時當掉,`u` 是 nil 時照樣回 nil,不是型錄要的「拿掉預設值」。
- **後果**:這一行通常只有這一個候選,Swift 又不做合批編譯換候選,結果是每個 `a?.b ?? x` 都落成「壞法編不過」,要人處置。Kotlin 的 `a?.b!!` 與 C# 的 `!` 沒有這個問題,所以沿用既有做法會踩到。實測表的「13 編過、1 編不過」不能代表這種寫法。
- **建議**:Swift 這一列的左邊只要含 `?.`、`?[`、`?(` 就加括號(語言表加一個欄位)。S7 與預期值表補一列 `u?.name ?? "x"` 應換成 `(u?.name)!`。

## F2 沒空白的 `==` 原地換成 `!=`,Swift 會讀成 `x! =`

severity: minor

blocking: 否(這種寫法少見,多半落成編不過、交人處置)

引句:「語言表的編輯參數加「原地換字」:開著時,換運算子只換記號、不看兩邊的優先順序。」

- **輸入**:`if x==y {}`、`return x==nil`。
- **走到哪**:只換記號後得到 `x!=y`。
- **壞在哪**(實測):
  - `if x!=y {}` 回 `cannot force unwrap value of non-optional type 'Int'` 與 `use of '=' in a boolean context`。
  - 在敘述位置、左邊是 Optional 變數時更糟:`var o: Int?` 的 `o!=3` 編得過,意思是「指派 3 給 `o!`」,換到了別的東西。
- **建議**:原地換成 `!=` 或 `!==` 時,左邊緊貼著記號就在記號前補一個空白。S6 加一列沒空白的案例。

## F3 時限砍掉 Swift 壞法時,編譯子程序沒有一起收,而下一個壞法共用同一個建置資料夾

severity: minor

blocking: 否(本席不能跑 xcodebuild,沒有重現)

引句:「`swift-xctest` 平台再跟同一棵隔離樹量過最久的基準取大。」

- **輸入**:某個壞法逾時,例如 `..<` 換 `...` 之後編譯或執行卡住。
- **走到哪**:跑壞法叫 `_kill_run` 時用預設的 `tree=False`。該函式自己的說明寫「Xcode 的編譯程序各自一組,只收自己那一組的話它們會在背景繼續吃滿處理器好幾分鐘」,目前只有整專案檢查命令開 `tree=True`。
  - file: `scripts/lumos:35828`
  - file: `scripts/lumos:35845`
- **壞在哪**:範圍 5 讓同一棵樹的所有壞法共用旁邊那個建置資料夾。殘留的編譯程序可能跟下一個壞法搶這個資料夾,讓它被記成「沒跑成」或跟著逾時。這與範圍 4「不會害後面誤判逾時」的目標相衝。
- **建議**:`swift-xctest` 的壞法與基準呼叫傳 `tree=True`。

## 其他核過、沒出問題的

- **剖析實測**(ast-grep 0.51.2):
  - `>=`、`<=` 一律剖成 `infix_expression` 加 `custom_operator`,不是比較節點。`$A >= $B`、`$A <= $B` 這種樣式寫法照樣命中,記號位置正確;規則若改用節點種類寫,樣本自檢會擋。
  - `&+`、`>>`、`/regex/`、三元、`a<b` 沒有看到運算子位置取錯。
  - `$A ..< $B`、`...`、`+=`、`-=`、`??` 的樣式都命中。
  - `!isDigit(b)` 確實剖成呼叫 `!isDigit`,跟計劃講的一致。
- **紅燈多印一行**:行內同時有方法名與 `FAILED`,`_kill_attribute` 認得。列清單階段編不過時直接回非 0,不會走到這一行。Swift Testing 失敗行在 xcodebuild 下會不會帶「行:欄: error:」,本席沒有跑 xcodebuild,沒驗。
- **固定席節點**:本次派工詞只附節點清單,我沒有逐篇讀 `Systems/*` 的合約行,所以不下「會不會破壞」的判斷。
- **臨時目錄**:我的那一層 `/tmp/lumos-seat-work/iOS改動選擇點/正確性-sonnet` 已刪掉。

最嚴重等級為 major;blocking 1 條(F1)。
