severity: major

我只做靜態比對:讀了被審快照和 `scripts/lumos` 裡對應的函式、`sbr.yml`、`arid.yml`、型錄與三篇 Systems 筆記,沒有跑任何實驗,也沒有改動任何檔案。

## 1. 分層與依賴方向:大致對齊,有兩處小偏差

範圍 1 只改 `_choice_push_round` 裡 `guard["live"]` 為空的那一支,呼叫既有的 `_choice_push_waivers`,依賴方向跟鄰居一樣。範圍 3 改 `_nodehome_render`,不碰 `_nodehome_evaluate` 的判定,也對得上。有兩處偏差。

**finding 1.1**
severity: minor
blocking: 否
引句:「在那一支裡呼叫 `_choice_push_waivers(rr, at_sha)` 讀被推版本的放行檔。回 unverified(時限用完)→ 走現行 `_choice_push_unverified` 只提醒、記 unverified;回 block(放行檔讀不了)→ 擋「放行檔讀不了」(訊息與事件照 `_choice_push_read` 現行那一句)。」
file: `scripts/lumos:87260`(`_choice_push_read`)
- 現行做法是讀放行檔、處理 unverified 和 block 兩種結果,全部集中在 `_choice_push_read`,round 本身不碰。
- 計劃在 round 裡另寫一份處理,訊息和事件只能照抄。
- 這是同一段錯誤處理的第二個站點,日後改一邊容易漏另一邊。
- 結構沒壞,所以不到 major。建議抽成共用小函式,或讓 `_choice_push_read` 多收一個「只讀放行檔」的呼叫方式。

**finding 1.2**
severity: minor
blocking: 否
引句:「拿到放行集合後,把掃描結果裡狀態為 mutant 或 not_unique、而且 `(檔, 行指紋)` 不在放行集合裡的行數當 N」
file: `scripts/lumos:87060`(`_choice_push_judge` 內 `if key in waived: continue`)
- 「放行過的行不算」的扣除,現行只在 `_choice_push_judge` 這一處做。
- 計劃在 round 裡另寫一次集合扣除。
- 計劃自己的 PRIOR-ART 寫「只把它提早到判無規格之前」,但實作是複製一份判定,不是提早呼叫同一支。
- 兩處的鍵都是 `(檔, 行指紋)`,目前語意一致。這一條只是提醒,別讓兩處日後分叉。

## 2. 命名與錯誤處理:大致對齊

**finding 2.1**
severity: minor
blocking: 否
引句:「`lumos new system 建置設定 --code <檔1> --code <檔2> … --responsibility "負責 Gradle 建置腳本(模組清單、相依版本、SDK 與編譯設定、gradlew);不負責產品程式與測試"`」
file: `scripts/lumos:53650`(`_nodehome_render`)
- 現行擋下訊息一律印 `<名>`、`<負責什麼、不負責什麼>` 這種待填樣板,沒有任何預填的節點名或負責範圍文字。
- 新做法預填了節點名「建置設定」和一整句負責範圍。
- 這是訊息風格上的新做法,結構沒壞。「專案已有同名節點會被 `lumos new` 拒建」那條計劃已自己列為隱患。

**finding 2.2**
severity: minor
blocking: 否
引句:「新常數 `_NODEHOME_BUILD_SCRIPT_RE`(單一來源):檔名(路徑最後一段)等於 `gradlew`,或以 `.gradle.kts` 結尾。」
file: `scripts/lumos:52557`(`_NODEHOME_STACK_TEST_DIRS`、`_nodehome_stack_test_dirs`)、`scripts/lumos:52442`(`_NODEHOME_CODE_EXTS`)
- 鄰居「依檔案種類另認」的例子是從 `TEST_PROFILES` 推導,註解寫「不另寫清單」,並有漂移守衛釘住。
- 計劃是手寫一組字串常數,沒有推導來源,也沒提漂移守衛。
- 建置腳本不在 `TEST_PROFILES` 裡,沒有現成表可推導,所以只算命名和單一來源慣例的小差異。
- 測試名前綴 `t_skelpush_` 是以這份計劃的主題命名,鄰居用 `t_choice_*`、`t_nodehome_*`、`t_spec_gate_*` 這種按功能區命名,也算小偏差。

錯誤與放行分法(擋下、提醒、unverified)沿用現行,只有 1.1 提到的複製問題。

## 3. 第二種做法:有兩處

**finding 3.1(對應你問的「放 C-18 不刪清單、不放乾節點列」)**
severity: major
blocking: 是
⚠ 交編排者:這條有真實的技術理由,但仍引入了專案原本沒有的放法,請裁。
引句:「加乾節點列(A-15):乾節點範圍是整個命中節點,`setContent { … }` 要判乾就得整個呼叫判乾,lambda 裡整棵畫面程式(條件、清單、事件處理)全部不產生壞法——真分支被誤排除的量最大。」
引句:「PRIOR-ART:(範圍 2)PIT 的 `avoidCallsTo` 與 Google 論文的不可刪節點清單:排除「呼叫本身」的刪除壞法,不排除整段範圍;我們放在刪陳述規則的不刪清單,跟附錄 A.1.12 同一處」
file: `configs/ast-grep/kotlin-choice/rules-choice/sbr.yml:22-46`(`not: any:` 現有項目全是位置或結構判斷:lambda 最後陳述、當值用的區塊最後陳述、只有一個陳述的函式本體,沒有一項靠名稱)
file: `skills/kotlin-idioms/checks-catalog.md:1757`(〈乾節點規則〉)
- 現行分工是兩條路:
  - 結構性的不可刪(A.1.12)放在 C-18 的 `not` 清單,靠位置判斷。
  - 靠名稱認的呼叫(`Log`、`Timber`、`require`、`delay`、`close` 等)放乾節點列。這類列的乾範圍是整個呼叫。
- A-4 的「乾的範圍」欄明寫「陳述本身也乾,SBR 不刪 delay」,代表專案已用乾節點列處理「這個名稱的呼叫陳述不要產生刪除壞法」。
- 計劃把靠名稱認的 `setContent`、`setContentView`、`enableEdgeToEdge`、`super.on*` 放進 sbr.yml 的 `not` 清單。這是第二個放靠名稱排除的地方。
- 計劃說「跟附錄 A.1.12 同一處」只對了一半:放的位置同一個檔,但判斷方式(名稱對位置)不同。
- 現行機制確實表達不了「只排除刪除、保留引數與 lambda 內部」。乾範圍是整個命中節點,`_choice_iv_cover` 又要求壞法整個節點落在乾範圍內。
- 計劃已看到這一點,並在型錄〈乾節點規則〉說明段補一句「不是乾節點列」。這個緩解有用,但「查的人要看兩個地方」這個代價(計劃自己列在不選理由裡)並沒有消掉。
- 兩種處理:
  - 接受這是新增的第二種做法,在 Systems/kotlin規則包 與型錄把「靠名稱的僅刪除排除」立成正式類別。
  - 或擴充乾節點機制,支援「只乾陳述本身、不乾內部」。

**finding 3.2**
severity: minor
blocking: 否
⚠ 判不準,交編排者:算不算第二種「歸屬判定」。
引句:「快照(被檢查那一版的檔案樹與節點:提交前是提交索引、推送前是被推提交,`_NodehomeSide`)裡有任何建置腳本已經有家 → 候選家列那幾篇(最多 3 篇,同 `_nodehome_candidates` 上限),每支檔一行 `lumos append <那篇真名> about_code <檔>`。」
file: `scripts/lumos:53636`(`_nodehome_candidates`:只看同資料夾其他檔的家,或全文寫出檔路徑或反引號寫出檔名的節點)
- 計劃在 `_nodehome_render` 裡另寫一套「按檔案種類找候選家」,沒有擴充 `_nodehome_candidates`,同一個函式裡會有兩套候選規則。
- 它只影響訊息排版,不影響判定(`_nodehome_evaluate` 不動),所以不算「另一種歸屬判定」。
- 但這是同一件事(替沒家的檔找候選家)的兩套邏輯。更對齊的寫法是在 `_nodehome_candidates` 加一條「同種類(建置腳本)其他檔的家」。

放行檔的讀取沒有第二條路:範圍 1 用的仍是 `_choice_push_waivers`,沒有另寫讀檔的路。

## 4. 落點:合理,不必另開

- `Systems/規格閘`(`updated: 2026-12-05`,299 行)已大量涵蓋 `_choice_push_*`,檔內 `_choice_` 出現約 87 次,放範圍 1 的 WHY 合適。
- `Systems/kotlin規則包`(166 行)已管 `sbr.yml`、型錄和 `samples/*.kt`。`about_code` 列了既有樣本,新樣本 `android-boilerplate.kt` 要記得補進這份 `about_code`(每支檔有家)。計劃只寫「新樣本」,沒明說補 `about_code`,是小疏漏。
- `Systems/每支檔有家`(120 行)是 `_nodehome_*` 的家,放範圍 3 合適。
- 若採 3.1 的「正式立類別」處置,`Systems/kotlin規則包` 與型錄要補一段說明,落點不用變。

不對齊共 6 條,其中 major 1 條。
