severity: major

邊界與輸入鏡頭,最後一輪。我用系統的 ast-grep 0.51.2(`sg`)在臨時目錄自造規則包與樣本實跑,臨時目錄已刪。計劃沒給 `tg-constraint` 的規則 YAML,所以我照表上寫法自擬了兩種形狀去試。

1. `tg-call` 改成「敘述層」後,宣告、指派、lambda 運算式本體裡的斷言全收不到,期望值被改會靜默放過
severity: major
blocking: 是 — 不改,實作者照字面做出來的規則包對常見斷言寫法瞎掉,而條款與準度數字仍宣稱「照原型」。
引句:「敘述層的呼叫(`invocation_expression`,父節點是運算式敘述、`return`、箭頭本體 `=>`、`await` 這類;鏈內部的子呼叫與當引數的呼叫不另收)」
- 我用 `kind: invocation_expression` 加 `inside: expression_statement | return_statement | arrow_expression_clause | await_expression`(`stopBy: neighbor`)實跑,結果如下。
  - 沒收到的有:`var ex = Assert.Throws<ArgumentException>(...)`、`bool ok = Assert.True(x)`、`x = Assert.Single(list)`、`var r = Assert.IsType<Foo>(x)`。
  - 沒收到的還有 lambda 運算式本體裡的斷言:`Assert.All(items, i => Assert.Equal(1, i.X))` 只收到外層 `Assert.All`,內層沒收;`Assert.Multiple(() => Assert.That(y, Is.EqualTo(2)))`、`list.ForEach(i => Assert.That(...))` 同樣。
- 後果有三個。
  - 範圍 3 的期望值清單裡沒有 `Assert.All`、`Assert.Multiple`,所以內層的 `Equal(1, …)` 改成 `Equal(2, …)` 不會報(`tq/expected-changed` 靜默漏)。
  - 範圍 6 的「沒有斷言」對只有 `var ex = Assert.Throws…` 的新測試會誤報。
  - 斷言句數與相等比對數對兩版不對稱時,`tq/assert-weakened` 會算錯。
- 原型 `cs_tg_v3b.py.txt:42` 的 `as` 規則收的是「呼叫頭符合 `AHEAD` 的所有 invocation,扣掉在別的斷言呼叫裡面的」,不看父節點種類。範圍 6 說「斷言的定義照原型」,但 r3 收窄後兩者不再相同。
- 「這類」沒列舉,實作者無從知道清單。同一條還自相矛盾:「當引數的呼叫不另收」,但我實跑 `Assert.That(await Foo(), Is.EqualTo(1))`,`await` 這條讓 `Foo()` 被當敘述層收進來,而它是引數。
- 要補的是明列父節點種類(至少加變數宣告、指派、lambda 本體),並把「抓不到清單」寫進 `_TG_LIMITS`。

2. `tg-constraint` 的深度沒定:收最外層會丟掉期望值,收任意深度會把剛修掉的平方輸出帶回來
severity: major
blocking: 是 — 兩種自然寫法各有一個壞法,計劃又沒指定哪一種,範圍 3 的期望值位置與分組鍵做不出來。
引句:「NUnit 約束式在 `Assert.That` 的引數裡,另由 `tg-constraint` 收(約束鏈在實務上很短,極端輸入由輸出上限擋,歸 `cs-scan-timeout` 子類 `output`)」
- 形狀甲:只收引數的最外層呼叫(`inside: argument` → `argument_list` → 呼叫頭是 `Assert.That`,`stopBy: neighbor`)。
  - `Assert.That(x, Is.EqualTo(5).Within(0.1))` 回來的 `HEAD` 是 `Is.EqualTo(5).Within`、引數清單只有 `0.1`。
  - 範圍 3 要的期望值 `5` 不在任何帶回的變數裡,只能對 HEAD 原文再用正則切,而計劃明寫「拿掉原型 `NU_EQ` 那條正則」、引數要用語法樹。
  - 這個形狀還收不到:`Is.EqualTo(5).Within(1).Percent`、`Is.EqualTo(5) | Is.EqualTo(6)`、`(Is.EqualTo(5))`、`cond ? Is.EqualTo(1) : Is.EqualTo(2)`、`Assert.That<int>(x, …)`。
  - 另外,約束式收到了、斷言本身卻沒被 `tg-call` 收(lambda 本體或當引數,見第 1 條),約束式就成孤兒,沒有斷言頭可以組分組鍵。
- 形狀乙:收引數裡任何深度的呼叫(`stopBy: end`)。
  - 我造了 7.5KB 的測試檔:`Assert.That(b.M(1).M(1)…共 1500 層, Is.EqualTo(1))`。ast-grep 輸出 76MB,命中 1501 筆。
  - 「約束鏈很短」的前提不成立,因為引數區也包含實際值那一格,而實際值常是長流暢呼叫(LINQ、builder)。
  - 這正是同一個修正差異剛為 `tg-call` 拿掉的平方形狀(r2 資源席的 63KB 對 299MB)。後果是整支測試檔歸 `cs-scan-timeout`(`output`),整批失敗後退回逐檔。
- 要補的是在規則包表上寫死「約束頭的呼叫(含 `.And`、`.Or`、`.Within(..).Percent` 這種鏈)」要帶回什麼,以及深度怎麼限。範圍 3 要的是約束頭的第一個引數,規則得直接給它。
- 此外 `Assume.That(x, Is.True)` 同時被 `tg-call` 與 `tg-constraint` 收,判讀端要用位元組範圍去重,條款沒寫。

3. 放行率把 AI 自己放的未確認放行也算進分子,撤除判斷會被被防範的行為推動
severity: major
blocking: 是 — 放行率超過八成就降級或整段撤回,但分子不分誰放的,無人值守時 AI 為了讓推送通過而自放行,會直接把守衛撤掉。
引句:「有放行紀錄(放行檔 `.lumos/lint-waivers.json` 裡有那個指紋)的指紋數 ÷ 被擋下過的不重複指紋數」
- file: `scripts/lumos:47536`(`_lint_waivers_add`)。放行紀錄帶 `origin`(`human` 或 `ai`)與 `acked`;`origin == "ai"` 且 `acked` 不是 True 就是 `_lint_waiver_ai_unacked`(`scripts/lumos:46177`),專案另有「AI 放行還沒人看過」的提醒機制。
- 計劃引的 Tricorder 與 CACM 定義,分子是「人明示的負面回饋」。這份的分子卻是任何放行紀錄,含沒人看過的 AI 放行。
- 這個守衛防的就是 AI 為了讓測試過而改測試。AI 放行越多,放行率越高,越早觸發「降成提醒」。度量因此獎勵被防範的行為。
- 該改成:分子只算人放的(`origin` 不是 `ai`,或 `acked: true`);或另算「未確認的 AI 放行」,不併入撤除判斷。
- 小補:分母只讀 `guard-blocked` 的放行後清單。若有人先跑 `lumos lint-new` 或 `test-guard` 看到候選就放行,再推送,該指紋不會出現在任何 `guard-blocked` 事件裡,兩邊都漏。這個偏差只讓放行率偏低,可一併寫進 Verification 的限制。

4. 截斷事件的「減清單長度」可能把已放行的算進分母,而且每次推送重複算、還計入最小樣本
severity: minor
blocking: 否 — 只影響撤除量測的準度,方向是讓放行率偏低,實作者做錯也不會擋人或壞系統,到期判讀時會偏向不撤。
引句:「截掉的筆數(事件帶的該規則候選筆數減清單長度)計入分母、不去重」
- 範圍 9 說候選清單取「放行後」,但「各規則的候選筆數」是放行前還是放行後沒寫。
  - 若是放行前(分析結果的自然筆數),相減就把已放行的筆數也當成「被截掉」算進分母。
  - 那些指紋在分子裡永遠對不上,因為不在清單裡、查不到指紋。
- 不去重意味著同一批超大改動在 pre-push、`--keep-going`、`code-loop pass` 各記一次就乘以三。這些筆數是否計入「去重後至少 20 個指紋」的最小樣本也沒說。實際上沒有指紋可驗的筆數會讓樣本門檻虛達標。
- 要補的是寫明筆數取放行後,並寫明截掉的筆數不計入最小樣本。

5. 單條降級與三條整段撤回在同一天觸發時沒有先後,降級之後整段撤回又量不到
severity: minor
blocking: 否 — 到期那天由人讀,不會做出壞系統;但實作者與量的人會各讀成一種。
引句:「`tq/expected-changed`、`tq/skip-added`、`tq/not-run` 三條都超過八成 → 照〈回退〉比對那一半的逐項清單把 C# 這一段整個撤回」
- 「單一條超過八成就降成提醒」與「三條都超過八成就整段撤回」條件重疊。三條同時超過時要降三次還是撤回,沒寫優先順序。
- 一條降成提醒後不再有被擋下的事件,下一輪該條的分母為 0,「三條都超過」永遠算不成立。整段撤回的路只有在三條同一天一起越線才走得到。
- 要補的是寫明整段撤回優先,並寫明降級過的規則怎麼算。

6. 條款把有效的 C# 語法判成語法錯誤:`x is [1, 2, .. var rest]` 等會讓「改到」的檔被擋
severity: minor
blocking: 否 — 可用放行檔過關,計劃已承認 `tq/unparsable` 另有量測行;但判法的假設「語法錯誤只代表檔真的有問題」不成立,且每次改檔物件碼一變,指紋就跟著變,得再放行一次。
引句:「**剖不出只由 ERROR 節點命中判**(`syntax-error` 命中 → `cs-parse-error`)」
- 實測 `kind: ERROR` 對下列合法 C# 回報語法錯誤。
  - C# 11 清單模式帶切片綁定 `var r = x is [1, 2, .. var rest];`。
  - C# 14 的 `extension(string s) { … }` 區塊。
  - C# 14 的 `a?.b = 1` 空條件指派。
- 同一組裡沒出錯的有:集合運算式、原始字串、主建構式、`required`、`field`、`scoped`、`list` 以外的 pattern、`u8` 字串。所以缺口集中在最新語法。
- 計劃只記了 `async`、`var`、`await` 當識別字那一條回頭條件,沒有涵蓋這幾種。測試檔含這些語法、這次又動到,就會被當成 `tq/unparsable` 擋下。
- 我也確認:含 NUL 的檔(NUL 在字串、註解、程式碼三處)ast-grep 都回 ERROR,與 S38 一致;純 CR 換行的檔行號全落在第 1 行,與 git 的算法一致。這兩項沒有問題。

7. `Assert.Pass()` 放在測試最後一句會被當成「無條件跳過」擋下
severity: minor
blocking: 否 — 可放行過關,但是個具體的誤擋輸入;⚠ 這是否已被〈要人裁〉第三項涵蓋我沒有查,交編排者確認。
引句:「本身不帶條件、看位置的那幾個(丙版修正後;乙版多跳脫一層成 `[\\w.]`、`\\.`,永遠比不中)」
- 輸入:新增 `[Test] public void T() { Assert.AreEqual(1, x); Assert.Pass(); }`。
- 走到:範圍 4 的「直屬」判定(跳過呼叫到本體之間沒有 `if` 等),`Assert.Pass` 在第二條正則的名單裡 → 直屬 → `tq/skip-added` 擋下。
- 這個寫法讓測試正常結束,等於沒寫。名單裡的 `Assert.Pass` 與 `Assert.Skip`、`Assert.Ignore` 語意不同。

已讀、無 finding 的部分如下。

- 範圍 1:`git grep -z -l -F -f <樣式檔> <版本> -- ':(icase)*.cs'` 我在自造 repo 實跑,`Foo.CS`、`x.Cs`、中文檔名、含 NUL 的 `.cs`、帶 BOM 的檔都被列出,輸出路徑原字(`-z`),回傳碼 0。`no.cs.txt` 沒被誤收。`_choice_lang_exts` 回傳帶點的 `.cs`,與 `_unseen_files` 內 `seen` 的比法相容。
- 範圍 1(UTF-16 與 UTF-32):BOM 判法(先 UTF-32 後 UTF-16)與嚴格解碼順序前後一致。
- 範圍 2:`<序號>/new`、`<序號>/old` 交錯鍵、`_choice_scan` 照 `sorted(texts.items())` 寫檔,與主線(選擇點那批)實況相符。
- 範圍 9:`_gate_event_fit` 的簽名、「list_key 可給一串鍵」、二分丟尾與 `<鍵>_truncated` 旗標都與程式相符;`_gate_event` 寫版控帳走 `_ledger_write_once`,不經 `_ledger_append` 的 4096 位元組硬拒,「再超過照寫」成立。
- 〈依據來源〉放行率那列有 Tricorder 與 CACM 兩個網址。我沒有取網址內容(不在允許的網域),所以那列引的「超過一成」我沒法驗。該列用的是一成的標準,計劃門檻是八成,計劃已自承「設計者定」。
- 子一範圍:無。

實務隱患逐類(金流、對外送出、不可逆):無,理由同計劃〈實務隱患〉已排除的說法——只讀 git 物件、寫自己的暫存夾與一筆只增不刪的彙總事件。守衛面的擋人風險集中在上面的第 3、6、7 條。

最嚴重 major,blocking 共 3 條。
