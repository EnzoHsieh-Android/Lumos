severity: major

審查範圍:整合與證據鏡頭,r3 修訂稿。`tg-constraint` 我用 ast-grep 0.51.2 在自造規則包上實跑。放行率的資料來源與讀者,我逐一對照主線 `scripts/lumos` 查證。計劃沒給 `tg-call`、`tg-constraint` 的 YAML,下面的實跑規則是我依表格列的形狀寫的:`tg-call` 取父節點為運算式敘述、`return`、箭頭本體或 `await` 的 `invocation_expression`;`tg-constraint` 取 `Assert.That` 引數內的 `invocation_expression`。整份 808 行與 628 行的差異檔我沒有逐段讀完。差異檔只讀了前 74 行,其餘用指令抽查,所以「修正差異每一段」的驗收不完整。

1. `tg-constraint` 把 `Assert.That` 引數裡所有巢狀呼叫都收進來,輸出對串長是平方
severity: major
blocking: 是 — 照表格的形狀實作,r2 才修掉的平方級輸出會從 `Assert.That` 的實際值引數重新出現,實作者會做出壞系統。
引句:「NUnit 約束式在 `Assert.That` 的引數裡,另由 `tg-constraint` 收(約束鏈在實務上很短,極端輸入由輸出上限擋,歸 `cs-scan-timeout` 子類 `output`)。」
重現:
- 檔案:`class T{void A(){ Assert.That(a.B(1).B(1)…共 2000 層, Is.Not.Null); }}`,約 10KB。
- `tg-constraint` 的 JSON 輸出約 133MB。同一串放在敘述層,`tg-call` 只輸出約 61KB。
- 鏈在實際值引數(第一個引數)裡,不是約束鏈。「約束鏈很短」的前提不成立,LINQ 式長鏈放進 `Assert.That(...)` 很常見。
- 單行 2 萬字以內(`_TG_MAX_LINE_CHARS`)的檔就能讓輸出衝到數百 MB。行長限制是掃完之後在 Python 端才套,擋不到 ast-grep 的輸出。
- 輸出超限時這支檔列 `cs-scan-timeout`(`output`),只報不擋。「只報不擋」的出口因此可以被一個 `Assert.That(長鏈, …)` 打開,實測可行。
根因:規則表只寫「引數裡的呼叫」,沒有限縮成約束頭(`Is.`、`Has.`、`Does.` 開頭的鏈)與一層。

2. `tg-constraint` 多收非約束的呼叫,判讀端要怎麼挑沒定義;和 `tg-call` 也重複收
severity: minor
blocking: 否 — 判讀端自己能補過濾,但沒寫清楚,兩種實作會算出不同的分組鍵。
引句:「`tg-constraint` | `Assert.That`、`Assume.That` 引數裡的呼叫(NUnit 約束式;範圍 3 的分組鍵要用)」
實跑結果:
- `Assert.That(Foo(x), Is.Not.EqualTo(Bar(7)))` 收了 `Foo(x)` 與 `Bar(7)`。
- 訊息 lambda `() => Fmt(1)`、`Assert.That(() => Do(1), Throws…)` 的 `Do(1)` 也被收。
- `Is.EqualTo(5.0).Within(0.01)` 同時收外層鏈與內層 `Is.EqualTo(5.0)`。範圍 3 要的「約束頭第一個引數」在內層,「尾巴修飾鏈名字」在外層。
- 計劃沒定義取外層還是內層,也沒定義兩筆怎麼配成一個約束。取外層會把 `.Within` 的引數 `1` 誤當期望值。
- `Assert.That(await Get(), …)` 的 `Get()` 同時被 `tg-call`(父節點是 `await`)與 `tg-constraint` 收,重複。
- 這也和「`tg-call` ……當引數的呼叫不另收」自相矛盾,因為 `await` 子呼叫確實是引數。

3. `tg-call` 的「箭頭本體」沒說清楚,運算式 lambda 裡的 `Assert.That` 沒人收
severity: minor
blocking: 否 — 漏的是 lambda 內斷言的期望值比對,不是整個閘。
引句:「敘述層的呼叫(`invocation_expression`,父節點是運算式敘述、`return`、箭頭本體 `=>`、`await` 這類;鏈內部的子呼叫與當引數的呼叫不另收)」
實跑結果:
- 按 `arrow_expression_clause` 解讀時,`Assert.Throws<E>(() => Assert.That(x, Is.EqualTo(2)))` 與 `Assert.Multiple(() => Assert.That(...))` 裡的內層 `Assert.That` 不是 `tg-call`。
- 它的 `Is.EqualTo(2)` 卻被 `tg-constraint` 收到,成了沒有斷言頭的孤兒約束。
- 計劃應寫明箭頭本體是否含 lambda(`lambda_expression`),樣本補 HIT/MISS。

4. `Assume.That` 在 `tg-constraint` 收、在跳過呼叫頭正則也收,期望值表沒它
severity: minor
blocking: 否 — 只是規則收了卻沒有讀者。
引句:「跳過呼叫頭(乙丙相同):`^([\w.]+\.)?(Assert\.(Skip|SkipUnless|SkipWhen|Ignore|Inconclusive|Pass)|Assume\.That|Skip\.(If|IfNot))$`」
- `Assume.That` 在範圍 4 是跳過呼叫、不算斷言。
- 範圍 3 的 NUnit 約束式期望值只列 `Assert.That`。
- `tg-constraint` 卻收了 `Assume.That` 引數,沒有消費者。
- 另外 `Assert.That<int>(…)`、`NUnit.Framework.Assert.That(…)` 兩種頭,若規則用頭的字面比對,我的實跑會漏掉(我的 regex 是自己寫的,計劃沒給)。計劃應寫明頭的比法(去泛型、去命名空間前綴)。

5. 放行率的分子沒限定在分母集合內,而且不分放行者
severity: minor
blocking: 否 — 到期由人評估,但數字可能超過 100%,也可能被 AI 自放行灌高。
引句:「**放行率** = 有放行紀錄(放行檔 `.lumos/lint-waivers.json` 裡有那個指紋)的指紋數 ÷ 被擋下過的不重複指紋數」
- 分子是放行檔,分母是 `guard-blocked` 事件的候選清單,兩邊是兩本不同的帳。
- 單跑 `lumos test-guard` 會印放行指令。人或 AI 沒被擋下就先放行,這個指紋在放行檔、不在分母,比值可能超過 1。計劃沒寫「只算也在分母內的」。
- `file: scripts/lumos:46177`:放行檔每筆帶 `origin`、`acked`,`origin == "ai"` 且未看過的算「AI 放的還沒人看過」。這個專案裡 AI 自己放行是常態,`file: scripts/lumos:47536` 的 `_lint_waivers_add` 也寫入 `origin`。放行率不分來源,AI 為了推得過去而放行,和「開發者看了沒採取行動」(計劃引的 CACM 定義)不是同一件事。放行率因此偏高,可能觸發把運作正常的擋規則降成提醒。
- 這條只算 minor:撤回由人評估。建議分子至少排除 `origin:ai` 且 `acked` 不是 true 的紀錄,或另列一欄。

6. 最小樣本寫「去重後 20 個指紋」,沒說是整體還是逐規則
severity: minor
blocking: 否 — 實作者要自己猜。
引句:「**最小樣本:** 去重後擋下至少 20 個指紋、而且來自至少 2 個專案才判;不足或分母為 0 → 這次不判、延到下一個到期日」
- 前文說「逐規則算」,四條擋規則各算各的。
- 若 20 是逐規則,三條規則各 20 個指紋很難湊到,整段撤回條件實務上永遠不判。
- 若 20 是整體,單條規則的放行率可能只有幾筆指紋。兩種讀法會做出不同的撤回決策。

7. 〈依據來源〉引的 Tricorder 門檻是一成,計劃用八成,沒說明為什麼不同
severity: minor
blocking: 否 — 設計選擇,但依據欄寫的和採用值對不上。
引句:「Tricorder 以使用者點「沒用」的比例當有效誤報率,超過一成就要改或撤」
- 同一列的引文說一成就該改或撤,RETIRE-IF 卻寫「超過八成」才降級。
- 計劃只把「20 筆、2 專案」標成設計者定,沒標八成這個值。
- 要嘛標明八成是設計者自定(Tricorder 的指標是「沒用」點擊,不是放行),要嘛調整。
- 引用網址我沒有連網核對(只能查指定的幾個網站)。

8. 擋下事件在放行檔讀不了、比對本身出錯時的歸類沒寫
severity: minor
blocking: 否 — 影響量測缺口,不影響擋人。
引句:「**這次有 C# 候選被擋下**(模式是 block、而且扣掉放行後 C# 候選非空):kind `guard-blocked`」
- `file: scripts/lumos:47778`:`_lint_new_guard_new` 在放行檔讀不了而有候選時回 `[]`,另記 `waiver_err`,推送照擋。
- 這次推送被擋、候選清單也是空的,不符「扣掉放行後非空」的條件。
- 比對出錯(`g["error"]`)也擋,同樣不是候選擋。
- 這兩種情況事件歸 `guard-run` 還是不記,計劃沒寫。分母不受影響,但「擋下的推送都有事件」這個說法不成立。

9. 兄弟計劃(共用清單,已定案)仍寫 `git grep -E`,和本稿的 `-F -f` 樣式檔不一致
severity: minor
blocking: 否 — 兩份計劃已用 REVISIT 互相約定同步,但文字會讓人讀錯。
引句:「共用清單那份([[Projects/CSharp測試屬性共用清單_計劃]])的 S5 條款現在寫「常數裡每個名字都被這個樣式比中」」
- file: `docs/lumos-toolchain-knowledge/Projects/CSharp測試屬性共用清單_計劃.md:24` 與 `:67` 還寫「`git grep -E` 預篩樣式」。
- 同檔 `:46` 的 REVISIT 也還說「預篩改成只比以 `Attribute` 結尾的基底名」。
- 本稿實際是固定字串樣式檔。方向相容(超集、不窄於常數),但兩邊到落地時才會對齊。這份計劃的落地清單應列「同步共用清單 S5 與兩處 `-E` 字樣」。
- 我另外實測 `git grep -z -l -F -f <樣式檔> HEAD -- ':(icase)*.cs'`:
  - 子字串命中(`class A : FactAttribute` 命中)。
  - 非 ASCII 檔名在 `-z` 下照原字輸出。
  - 無命中 rc=1,樣式檔不存在 rc=128。與計劃寫的「0、1 算掃完,≥2 出錯」一致。

已讀,無 finding 的部分(都在我抽查範圍內):
- 12 行到期重看加 RETIRE-IF 下那行 = 13 行:我數 `^REVISIT` 行數對得上。〈回退〉第 9 步乙組五行(第四層繼承、xunit/NUnit、`lint-waive`、逐語言開關、CI)也都存在。
- `_TG_SRC_EXTS` 的三個讀者(`_tg_kind`、`_tg_rb_entry`、兩處 `_unseen_files` 呼叫)與計劃描述一致。`cmd_test_guard` 與 `_codeloop_unseen_step` 在 `file: scripts/lumos:59313`、`:88351`。
- `_cl_say_lint_guard_notes` 被 `_cl_say_ok_extras` 與 `_cl_say_lint_block` 兩處呼叫(`file: scripts/lumos:89596`)。pre-push 的轉印正則 `_cl_ok_forward_re` 含「提醒」,計劃要求的「提醒:」開頭能通過。
- 事件寫入:`_gov_routes_local` 只認 `_GOV_LOCAL_PAIRS` 且 `hard` 為 False,和計劃的分流一致。`_lint_new_kind_counts` 只數固定幾種 kind,新 kind 不影響健檢。`_gate_event_fit` 的丟棄順序與旗標寫法和計劃一致。
- `_lint_waivers_add` 同一個指紋第二次放行會被拒絕,所以「放行後改動又改回」與「同指紋多次擋下」不會多算分子。
- 分母為 0:計劃寫「不判、延期」,已涵蓋。

圖譜鏡頭:
- `Systems/test-guard` 的 WHY「比對自己出錯記成沒跑完並擋下,不 fail-open」:本稿讓 `cs-no-tool` 與 `cs-scan-timeout` 只報不擋,是部分偏離。計劃已寫要用 `decision-add` 記,這條不破壞既有行為(Kotlin 與規則包壞仍擋),但 finding 1 的輸出超限就是靠這個偏離繞過的。
- `Systems/test-guard` 的 WHY「off 只有有候選或出錯才記帳」:本稿保留,不影響。
- `Systems/pitfalls-code-loop`:誠實層對 `.cs` 一律不印,改由新增告警閘那段印。我看過的兩處呼叫端與 `_cl_say_*` 讀者都對得上,不影響既有合約。

風險類:
- 資源:finding 1,平方級輸出。
- 守衛面(新增告警閘會擋):finding 1 的繞過路徑、finding 5 的量測偏誤。
- 金流、對外送出、不可逆:計劃逐行排除的理由我讀過。唯一的永久寫入是只增不刪的彙總事件,可逆性理由成立。無新增隱患。

最嚴重 severity:major,blocking 共 1 條(finding 1)。
