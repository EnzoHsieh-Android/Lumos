severity: major

審查範圍:回滾與退場鏡頭,先讀修正差異再逐節核對。差異檔只在前 74 行(範圍 1、2 的表格)讀過;`tg-constraint` 以外的新段落(範圍 3 至 9)靠讀快照本文核對。`tg-constraint` 與暫存夾的部分,我在臨時目錄用 ast-grep 0.51.2 實跑過,臨時目錄已刪。

1. 〈回退〉共用件去留表要退掉 `no_baseline` 鍵,但主線 Kotlin 路徑正在讀它
severity: major
blocking: 是 — 照表退會讓 `_lint_new_guard_new` 讀 `g["no_baseline"]` 時丟 KeyError,新增告警閘 fail-open,實作者會把 Kotlin 的空樹處理一起拆壞。
引句:「結果的新鍵(`notes`、`unseen`、`stats`、`no_baseline`)」
- 表上理由是「只有 C# 填它們」,對 `no_baseline` 不成立。
- file: `/Users/enzo/harness/lumos-csharp-l3/scripts/lumos:47820` 的 `_lint_new_guard` 現在就建 `g = {"cands", "start", "no_baseline", "error"}`。
- file: `scripts/lumos:47785` 的 `_lint_new_guard_new`、`scripts/lumos:89612` 的 `_cl_say_lint_ok`、`scripts/lumos:89652` 的 `_cl_say_lint_guard_notes` 都在讀它。
- 範圍 9 自己也寫「現在是 `cands`、`start`、`no_baseline`、`error`」,回退表跟這句矛盾。
- 另一個缺口:`lumos test-guard --json` 頂層新加的 `no_baseline` 不在「`--json` 頂層 `notes` 與 `stats` 留」那列。
  - 回退時它留或退沒寫,Kotlin 的 `--json` 形狀會再變一次。
  - S30 只釘 `candidates` 與 `notes`,釘不到它。
- 該寫成:只退 `notes`、`unseen`、`stats`;`no_baseline` 留在 `_lint_new_guard` 的結果裡,頂層那個另外表態。

2. 撤除判法的「單條降級」與「整段撤回」會同時成立,最小樣本是逐規則還是合計也沒寫
severity: minor
blocking: 否 — 兩種都是可逆動作,而且沒有一條規則會誤傷 Kotlin;評估的人要自己猜,但猜錯可以再改回來。
引句:「`tq/expected-changed`、`tq/skip-added`、`tq/not-run` 三條都超過八成 → 照〈回退〉比對那一半的逐項清單把 C# 這一段整個撤回」
- 三條都超過八成時,「單一條超過八成 → 降成提醒」也同時成立,兩個動作沒寫先後。
- 一條規則降成提醒後不再有擋下事件,之後「三條都超過」就沒有新資料可判。
- 最小樣本那句(「去重後擋下至少 20 個指紋、而且來自至少 2 個專案才判」)夾在「逐規則算」之後,沒說 20 是每條規則各 20 還是三條合計。
  - 逐規則讀的話,`tq/skip-added`、`tq/not-run` 很可能湊不到 20,整段撤回的路徑永遠判不了,只會一直延 12 週。
  - 合計讀的話,某條規則 3 筆全放行就會被降級。
- 請寫明:最小樣本是逐規則;整段撤回的條件改成「三條都已降成提醒」,或規定同時成立時只做整段撤回。

3. 放行率的分子不分人放或 AI 放,而這個專案的放行大多是 AI 在無人值守時放的
severity: minor
blocking: 否 — 只會讓降級偏早,而降級可逆;但量出來的是「AI 為了推送放行的比例」,不是誤報率。
引句:「治理帳的放行事件不帶指紋(只有選擇點放行才帶),所以分子只看放行檔」
- file: `scripts/lumos:47536` 的 `_lint_waivers_add` 每筆放行帶 `origin`(`human` 或 `ai`)與 `acked`。
- 計劃沒說未經人看過的 AI 放行算不算分子。
- 依據列的 CACM 定義是「看了沒採取正面行動」,AI 為過閘而放行不等於「沒用」的明示回饋。
- 請至少要求 Verification 把 `origin`/`acked` 兩類分開列數。

4. 〈依據來源〉那一列只支撐量法,支撐不了八成這個門檻
severity: minor
blocking: 否 — 門檻本來就是設計者定的,缺的只是把話寫明。
引句:「Tricorder 以使用者點「沒用」的比例當有效誤報率,超過一成就要改或撤」
- 依據列寫的是一成就要處理,RETIRE-IF 用的是八成,差八倍,列裡沒說八成是設計者推定。
- 摘要只寫「門檻不改(代決 1)」。
- 請在那列或 RETIRE-IF 補一句「八成是設計者定,沒有量測依據」,跟 20 筆與 2 個專案同處理。

5. 放行檔清理沒有依「被降級的那一條規則」收窄,只降一類也會被整批列出
severity: minor
blocking: 否 — 最後仍由人決定刪不刪,但清單口徑太寬,會把仍在擋的規則的放行一起刪掉。
引句:「降成提醒後,舊放行照〈放行檔清理〉列出由人決定」
- 〈放行檔清理〉的篩法是「規則 `tq/` 開頭、檔 `.cs`」,涵蓋全部 C# 規則。
- 只降 `tq/expected-changed` 時,另外幾條仍在擋的規則的放行也會被列進同一份清單。
- 手改刪掉那幾筆,會讓仍在擋的候選當場復活,同時抹掉那幾條規則的放行率分子。
- 部分回退應該只篩被降級的那個 `rule` 值。

6. `tg-constraint` 的收錄範圍沒寫死,實跑會連實際值引數裡的每一層呼叫都收
severity: minor
blocking: 否 — 輸出超限時歸 `cs-scan-timeout`、只報不擋,不會誤擋;但那支檔會整支略過全部 C# 規則。
引句:「`Assert.That`、`Assume.That` 引數裡的呼叫」
- 我自造規則:`invocation_expression` 在 `argument_list` 內,該 `argument_list` 屬於 `Assert.That`。
- 照這個形狀實跑的結果:
  - `Assert.That(x.Foo(1), Is.EqualTo(5).Within(0.01))` 收 3 筆:`x.Foo(1)`、外層 `Is.EqualTo(5).Within`、內層 `Is.EqualTo(5)`。
  - `Is.Not.EqualTo(5)` 取得到,呼叫頭是 `Is.Not.EqualTo`。
  - `Is.True` 這類無括號成員不會被收。
  - 字串與註解裡的假呼叫不會被收。
  - `MyAssert.That` 不會被收(前綴錨定時)。
  - `Assert.Multiple` 的 lambda 內的 `Assert.That` 有被收。
  - 呼叫頭文字會夾著內層呼叫原文,例如 `Is.EqualTo(1).And.GreaterThan`。
- 實際值引數裡一條 2,000 層的流暢呼叫串(約 21KB 單行),輸出 283MB、常駐記憶體約 300MB,超過 64MiB 讀取上限。
  - 這正是範圍 2 為 `tg-call` 拿掉的平方級放大,在 `tg-constraint` 重新開了。
  - 文字寫的「約束鏈在實務上很短」只對約束引數成立,對 `Assert.That` 的第一個引數(實際值)不成立。
- 請規定只收約束位置(第二個引數起)的呼叫,並寫明內外層巢狀的歸屬規則。

7. 兄弟「共用清單」計劃的 S5 與〈回退〉還寫著 `git grep -E`,這份已改成 `-F -f`
severity: minor
blocking: 否 — 兄弟那份已定案、不是審查對象,它的 REVISIT 負責落地時同步;這裡只是交叉引用的措辭已經對不上。
引句:「`git grep -F` 樣式檔的名字清單」
- file: `docs/lumos-toolchain-knowledge/Projects/CSharp測試屬性共用清單_計劃.md:185` 與 `:237` 仍寫「`git grep -E` 基底名樣式」。
- 照這份〈回退〉第 5 步拿掉斷言時,兩邊找的字面不同,要靠兄弟 `:46` 那條 REVISIT 同步。
- 兄弟那條 REVISIT 的條件綁 `sgconfig.yml` 出現,那是這份落地才發生的事,時間上來得及。

已讀,無 finding 的部分:
- 〈回退〉其餘項目逐項核對過,沒有 finding:
  - 19 條 REVISIT 的清單與計數(甲 13、乙 5、丙 1)。
  - `[closed:]` 作廢寫法。
  - `lint-new` 的帳種類計數(`_LINT_NEW_COUNTED_KINDS` 不收新種類,舊事件留著不影響判定)。
  - `_codeloop_read_from_ledger` 只認 `gate=code-loop`,不會把 `guard-blocked` 當成留痕。
  - `_gov_metric_events` 只讀檔尾 `_GOV_TAIL_CAP`(24MB)的說法為真;版控帳沒有輪替或壓縮。
  - 放行檔每筆以指紋為鍵,所以「分子只看放行檔」可行;`ck_waive` 才帶指紋的說法也對。
  - 回退引用的函式與測試在主線都存在。
- 放行率量法的邊界:
  - 分母為 0 時延期。
  - 同一指紋多次擋下時,有按 `fp` 去重。
  - 放行後改回,指紋不變,只算一次。
  - 截斷事件以筆數入分母、不進分子,偏低方向已在計劃寫明。
  - 擋下事件進版控帳,所有讀者讀得到;提醒事件進本機帳,提醒類那條的限制也已寫明。

子一範圍:無。

最嚴重 severity:major。blocking 共 1 條(第 1 條)。
