severity: major

**審查結論**:這份〈回退〉照著做,會留下 3 個會出錯的壞狀態,都是 major;另有 10 條 minor。

我把計劃在共用程式上做的改動,和回退清單逐條對過一遍,也用主線與選擇點那批的程式核對了這些宣稱。

1. 12 週 RETIRE-IF 與七類提醒的到期重看,量不到所需資料
severity: major
blocking: 是 — 照字面實作,只有擋下事件有帳,只產生提醒的推送沒有範圍紀錄,RETIRE-IF 第二個條件與七條提醒到期重看都無從量。
引句:「推送範圍從擋下事件的 `range_start`、`range_end` 取,不事後重算」
- 同一段又說要對「這 12 週的每個推送範圍」重跑 `lumos test-guard --json`,兩句互相矛盾。
- 只產生 `notes` 的推送不會被擋,也就沒有 `blocked-cs-candidate` 事件。
- 計劃沒有新增「每次推送記範圍」的事件,`notes` 也沒有任何一筆進帳。
- file: `scripts/lumos:47759`、`scripts/lumos:47770`、`scripts/lumos:47813`、`scripts/lumos:48194`。`lint-new` 現有事件只有 warned、no-baseline、relax-deferred、uncovered 等例外事件,沒有「這次推送跑過、範圍是 A..B」這種常態事件。
- file: `scripts/lumos:88459`:`_codeloop_lint_new_step` 只把 `lv["events"]` 的 `(kind, note)` 逐筆記進帳。
- 治理帳的度量讀取器只讀檔尾 24MB,註解寫約兩個月,`度量` 最多 8 週。12 週窗口超過它。
- file: `scripts/lumos:4522`、`scripts/lumos:4969`。
- 手讀整本帳可以繞過這個上限,但計劃沒寫。

2. 〈回退〉整段退的清單,漏了計劃自己在共用程式上做的改動
severity: major
blocking: 是 — 回退後 `--json` 形狀、誠實層參數和掃描器介面處於未定義狀態,實作者各憑判斷,可能把共用程式退到壞掉。
引句:「拿掉 `.cs` 的提前分流與 C# 比對入口(含 `_tg_analyze_full` 的 C# 那幾樣、分級表 `_TG_CS_RULE_LEVELS` 與 `blocked-cs-candidate` 事件)」
- 〈回退〉第 1 到 4 步只講 C# 專屬件、誠實層文字和兩支測試。
- 範圍 2、6、9 動了這些共用件,回退都沒有留下去留決定:
  - `_choice_scan_parse`、`_choice_scan_one`、`_choice_scan_each`、`_choice_pack_cfg`、`_choice_scan` 的暫存前綴參數。
  - `_ChoiceUnverifiable.kind`。
  - `_TG_WHY` 的鍵從規則改成(語言, 規則)。
  - `_unseen_files` 新增的 `seen_files` 參數,以及 cells 擴成四元組。
  - `_lint_new_clean_stale` 的目錄分支。
  - `_lint_new_guard` 結果字典新增的 `notes`、`unseen`、`stats`、比過清單四個鍵。
  - `_cl_say_lint_guard_notes` 加印提醒。
  - `--json` 頂層 `notes`、`stats`,以及 `unseen.files` 改成四欄。
- 第 3 步只提到 `_TG_LIMITS` 和標準文件,沒有提 `--json` schema。
- 〈回退〉也沒有一條測試釘「回退後 Kotlin 的 `--json` 形狀與回退前一致」。S30 只管落地後,不管回退後。

3. `_choice_scan` 第三回傳值改成 tuple,選擇點既有呼叫端沒列進去
severity: major
blocking: 是 — 不改呼叫端,Kotlin 選擇點的「沒檢查到」原因會從字串變成 tuple,或在取原因文字時出錯。
引句:「第三個回傳值 `bad` 現在是 `{檔: 自由文字}`,改成 `{檔: (種類, 文字)}`」
- 選擇點那批的 `_choice_compute` 呼叫 `_choice_scan`,拿 `bad_l` 後做 `bad.update(bad_l)`。
- 之後 `res["unverified"].append((rel, bad[rel]))`,把 `bad[rel]` 當自由文字存進 `unverified`。
- file: `/Users/enzo/harness/lumos-csharp-l2b/scripts/lumos:83952`、`:83970`。
- 範圍 2 的逐函式清單沒有 `_choice_compute`,條款與預期值表也沒有一條釘「Kotlin 選擇點的 unverified 文字不變」。
- 這也是回退的問題:改了選擇點的呼叫契約,而〈回退〉沒有任何一步把它退回去。
- 固定席「規格閘」(計劃連結):它宣稱選擇點整批掃、失敗退回逐檔。這條改動會讓該宣稱的輸出介面在落地後改變,因此判為「有影響」。

4. 落地時各行 REVISIT 改成帶日期,回退第 9 步卻按「綁 sgconfig.yml」去找
severity: minor
blocking: 否 — 落地推送與回退都可由人臨場補救,但計劃文字互相對不上,實作者要自己猜。
引句:「下面各行不寫死日期,綁這份落地的事件:`configs/ast-grep/csharp-test-guard/sgconfig.yml` 出現」
- 〈只提醒的類別到期重看〉共 12 行加上 RETIRE-IF 下面那行,落地時會被改寫成帶日期 REVISIT,不再帶 `when-file`。
- 〈回退〉第 9 步的清單寫「綁 `configs/ast-grep/csharp-test-guard/sgconfig.yml` 的各行」,落地之後這 13 行已經不符合描述。
- 範圍 1、範圍 5、〈回退〉尾這三行也是 `when-file:…sgconfig.yml`,條件在落地推送當下就成立。
- 落地改寫只涵蓋上面 13 行,沒涵蓋這三行,所以這三行在落地那次推送會被點名、預設擋下。
- 另一方面,整段退之後 `sgconfig.yml` 仍存在,任何漏加 `[closed:]` 的 `when-file` 行會每次推送都被擋。
- file: `scripts/lumos:63436`:`_revisit_all_lines` 以 `[closed:]` 判已結案。
- file: `scripts/lumos:55126`:訊息說條件已成立的 REVISIT 會被漂移檢查擋下。

5. RETIRE-IF 的放行比例把四類擋混算,「修掉」的判法偏向低估
severity: minor
blocking: 否 — 要整段撤回,卻用整體比例決定,一條噪音類(`tq/unparsable`)就可能拉高比例,與計劃自己提供的逐類退法衝突。
引句:「放行比例是放行除以兩者合計」
- `tq/unparsable` 的指紋是 `{path}:{new_sha}`,每改一次就是新指紋,在去重後的筆數與放行數裡權重最大。
- 計劃自己說 npgsql 這類專案一改就要重放行。
- 比例混算後,即使 `expected-changed` 這類準度 15/17 的規則運作良好,整體也可能超過八成。
- 「修掉」定義成「之後同指紋不再出現」。被擋後整個放棄的分支,指紋也不再出現,會被算成修掉,使比例偏低。
- 同一個測試本體先放行、日後換了理由再加跳過,指紋不變(指紋由規則、檔、識別名、序號組成,不含內容),也就是已放行。
- 「延到下一個到期日」沒有說下一個日期怎麼設。
- file: `scripts/lumos:58328`:`_tg_cand` 的指紋由規則、檔、識別名、序號組成。

6. 兩份兄弟計劃都擴充 `_lint_new_clean_stale`,「互不相依」不成立,回退順序也沒寫
severity: minor
blocking: 否 — 先落地的一份加分支,後落地的要擴充;任一份回退時,沒人說這個函式要不要退。
引句:「這份與 [[Projects/CSharp綁定測試讀結果檔_計劃]](兩者互不相依,都依賴共用清單那份)」
- 本計劃要加「系統暫存區目錄分支」。
- 兄弟計劃寫「擴充它認得結果夾前綴」,並且 S6 測的是同一個函式。
- file: `docs/lumos-toolchain-knowledge/Projects/CSharp綁定測試讀結果檔_計劃.md:66`、`:161`。
- 共用清單那份寫了回退順序:先退兄弟兩份,再退共用清單,最後退選擇點那批。
- file: `docs/lumos-toolchain-knowledge/Projects/CSharp測試屬性共用清單_計劃.md:239`。
- 本計劃只寫「選擇點那批被撤回時:這份要一起退」,沒有排序。
引句:「這份要一起退(〈回退〉)」

7. 整段退時規則包目錄「留著」,同一份清單又把它從節點的 `about_code` 拿掉
severity: minor
blocking: 否 — ⚠ 這會留下沒有家的程式檔;是否被 pre-commit 擋要看實作,我沒有跑,交編排者判。
引句:「規則包目錄 `configs/ast-grep/csharp-test-guard/` 留著不影響別人」
- 回退第 6 步把 `Systems/csharp規則包` 的 `about_code` 改回只管選擇點規則包。
- 目錄裡的 yml 與樣本 `.cs` 沒有任何節點管,每支程式檔要有家的鐵則、doctor S8 都會報。
- file: `docs/lumos-toolchain-knowledge/Systems/kotlin規則包.md`:這個範例把同類 yml 逐檔列進 `about_code`。
- file: `scripts/lumos:3501`:doctor S8 的段落標題是「每支程式檔有沒有一篇管它的節點」。

8. 放行檔清理沒有機械守衛,而且是手改一份壞了就擋人的檔
severity: minor
blocking: 否 — 計劃承認「沒有移除選項」,但沒有看到清理有沒有做、做壞了怎麼辦。
引句:「重開或升回擋之前必清(不然舊放行會預先放掉重開後的候選)」
- 「必清」只靠人,沒有任何檢查在重開或升回擋前確認沒有 `.cs` 的舊放行殘留。
- 放行綁指紋(規則、檔、識別名、序號),不綁內容,舊放行會預先放掉重開後同一支測試的候選。
- 手改 `.lumos/lint-waivers.json` 時,JSON 壞掉或缺 `waivers` 清單會回錯誤,且在有候選時擋下整道閘。
- file: `scripts/lumos:47518`:`_lint_waivers_parse` 回錯誤。
- file: `scripts/lumos:47620`:擋下理由含「放行檔壞掉而有候選」。
- `lint-waive --list` 存在(`cmd_lint_waive` 的 `show`),但沒有依規則或副檔名過濾的選項,「列出」要靠人自己篩。

9. 到期重看講「拿掉」一類,分級表只有擋與提醒兩級
severity: minor
blocking: 否 — 要拿掉一類時,S18 與標準文件的計數都寫死,實作者得另外決定怎麼做。
引句:「低於三成 → 那一類拿掉;中間 → 留著,再排 12 週」
- 計劃說要改的「照範圍 6 的實話:改分級表一列」,但表只有擋與提醒兩個值,沒有「關閉」。
- S18 寫死「共十一列」、「每條 C# 規則恰有一列」。
- S27 與標準文件的「四類擋、七類提醒」計數也寫死。
- 真的拿掉一類時要刪規則程式、條款與預期值表,這在「改一列」的描述裡沒有出現。

10. 沒有逐語言或逐規則的執行期關閉開關,`off` 模式也還在跑 C# 比對
severity: minor
blocking: 否 — ⚠ 這是設計取捨。現況退場手段只有:改程式表加簽測試檔、逐指紋放行、專案級改設 `warn` 或 `off`;其中後兩者影響範圍太大或沒有真的退場。
引句:「閘設成 off 時(`_lint_new_off` 在背後照跑比對)也把這個字典照放進 `out["guard"]`」
- `_lint_new_config` 的 `gate` 是整道閘的 block、warn、off,沒有按語言或規則的選項。
- file: `scripts/lumos:47268`、`scripts/lumos:47764`。
- 專案被 `tq/unparsable` 洪水擋住時,要退只有放行、整道閘降級,或等工具鏈改表發版。改表要簽 `test_lumos.py`。
- 設成 `off` 時 C# 掃描還是會在背後跑(ast-grep 子程序、暫存夾),不是退場。
- 範圍 9 還要求 `off` 時 `out["guard"]` 仍帶 C# 結果,所以 `off` 並不能把 C# 比對關掉。

11. 擋下事件每個候選記一筆進版控帳,沒有上限,回退後也不可抹
severity: minor
blocking: 否 — 場景:同一範圍在 pre-push、`--keep-going`、`code-loop pass` 各記一次,npgsql 類專案可能一次幾十到上百筆。
引句:「對每筆擋下的 C# 候選各記一筆 `blocked-cs-candidate`」
- `_GOV_LOCAL_PAIRS` 確實不含 `(lint-new, blocked-cs-candidate)`,所以進版控帳,與計劃寫的一致。
- file: `scripts/lumos:1638`。
- 版控帳是被追蹤的 append-only 檔,事件日後無法隨回退移除。
- 計劃只用 `fp` 去重(讀取端),寫入端沒有上限或合併。
- 〈實務隱患〉「已排除:不可逆」說只讀 git 物件、寫暫存夾,沒有提到這條永久附加。
- 〈實務隱患〉說擋下事件進版控帳,但寫入量沒有估。

12. 〈要人裁〉第四之二項的 REVISIT 日期與本計劃寫的不一致
severity: minor
blocking: 否 — 使用者裁定的日期被改成事件綁定加 2027-06-30,卻沒有註明差異。
引句:「數 `unseen` 各原因代碼(`cs-too-large`、`cs-unreadable`、`cs-scan-timeout`、`cs-no-tool`)實際觸發幾次」
- file: `docs/lumos-toolchain-knowledge/Projects/CSharp測試守衛_計劃.md:115`:「附 `REVISIT:2027-03-05` 看實際觸發次數」。
- 本計劃那行寫 `[when-file:…sgconfig.yml][by:2027-06-30]`。
- 兩者都是 REVISIT,但日期不同,計劃沒有說明。

13. 回退第 6 步提到的「KEY 行」在落地範圍裡找不到來源
severity: minor
blocking: 否 — 未定義的詞,實作者不知道要回退什麼。
引句:「`Systems/test-guard` 與 `Systems/csharp規則包` 這份加的 WHY 與 KEY 行改回或標作廢」
- 範圍 10 只寫補 WHY 行、`decision-add`、放寬責任文字與 `about_code`,沒有新增 KEY 行。
- 〈回退〉說的「KEY 行」找不到來源,可能是殘留字樣或漏列的新增項。

**各風險類**
- 金流:無。比對只讀 git 物件並寫暫存夾,不碰收費或扣款。
- 對外送出:無。ast-grep 與 `git` 皆在本機;推送時帶出的是既有的版控治理帳。
- 不可逆:有,見第 11 條。擋下事件追加進被追蹤的版控帳,回退後無法抹除;放行檔清理只能手改 JSON,有誤改風險(第 8 條)。
- 守衛面:本計劃就是推送前的閘。回退性、退場條件的量測與共用函式介面是這次的主要問題(第 1、2、3、5、10 條)。

**已讀,無 finding 的節**
摘要、白話、為什麼、PRIOR-ART、現況表、範圍 3 到 8 的判讀定義、〈不做〉、〈舊否決比對〉、〈驗收條款〉S1 到 S49、〈預期值表〉、〈用詞與出處〉、〈對不上〉、〈原計劃條款對照〉。這些節的內容與計劃自己的引用一致;我只核對到與回退或退場有關的部分。

**固定席節點判讀**
- `Systems/test-guard`:該節點 0 條合約,不影響合約。它記載的 WHY 行(比對出錯不 fail-open、超長行改成可放行候選)計劃都以「部分偏離」處理,並安排用 `decision-add` 記一筆,所以不構成破壞。
- `Systems/規格閘`:見第 3 條,選擇點掃描器的失敗原因型別被改,有影響。

最嚴重 severity:major;blocking 共 3 條(第 1、2、3 條)。
