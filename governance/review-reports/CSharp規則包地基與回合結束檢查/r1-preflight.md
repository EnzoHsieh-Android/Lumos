**前掃結果(只讀,未改任何檔,沒建臨時目錄)**

最大的發現:第 2 層合進主線後,計劃裡有一整塊關於 `_RULEPACK_SAMPLE_RE`、`node_home.ignore`、`Systems/csharp規則包` 的前提已經不成立。這些命中大多落在決策與撤除段(見每節末的標記)。

## ① 未定義的詞

1. **L404-L420(附錄 B)缺工作代號對照。**
   - 原文:「用詞對照(『工作 N』= 編排者第 N 次派工…」。表裡沒有「工作四十七」(w47)、「工作二十七」(w27)、「工作四十八」(w48)的列。
   - 這幾個代號在別處用到:L129「工作四十八」、L224 與 L429「w47/out」、L319「w27/work/authtpl」。L405 只在路徑裡提到 w48,不是列。
   - 建議:在附錄 B 表補三列。
2. **L215 `REVISIT` 與 L212「代號待核對」。**
   - 原文:「就刪掉改指分析器(代號待核對)」。沒說明待核對什麼、由誰核對。
   - 建議:寫明是哪個 Roslyn 分析器代號,或改成可執行的回頭條件。
3. **L71 的「L4 調研」、L173 的「10 條測試防竄改規則」。**
   - 原文:「調研產物本身的位置沒查到」,而且「10 條規則」沒有任何連結或內容。
   - 這是決策依據(〈舊否決比對〉用它),但讀者讀不到內容。屬核心裁定相關,不由前掃改。
4. **L180「草稿 2」只連到不存在的筆記。**
   - 見②第 1 條。「SEC01」雖在文中就地解釋(端點授權行為測試),但依附的筆記不存在。
5. **L294、L350 等處的 `RETIRE-IF` 量法、「d3」。**
   - 「d3」有連到筆記,可以接受。
   - 但「一成線」「10 處線」第一次出現在 L53,沒有就地一句說明。

## ② 壞引用

1. **`[[Projects/CSharp資安靜態檢查_計劃]]`(L180、L218、L236、L275)不存在。**
   - 我查了 `docs/lumos-toolchain-knowledge/Projects/`,只有 `Android資安靜態檢查補齊第二批_計劃`、`第三批_計劃`。
   - 計劃自己承認「尚未合入主線」。
   - L218 的 `REVISIT:[when-status:Projects/CSharp資安靜態檢查_計劃=done]` 指向不存在的節點,on-by-date 以外不會觸發。
   - `lumos lint` 對不存在的 when-status 節點很可能報錯。建議改成純 `by:` 日期,或等該計劃合入。
   - 這一條連到 S19 與〈核心裁定〉的「拿掉 RequireAuthorization 不寫規則」,屬決策相關。
2. **CS 型錄列號上限寫錯(L159、L241、L276)。**
   - 原文:「CS-1…CS-76」。
   - 實際:`checks-catalog.md` 最大是 `CS-75`,`CS-76` 在 `skills/csharp-idioms/checks-catalog.md` 裡 0 筆。`Projects/CSharp型錄與業務選擇點_計劃` L237 明寫「不出現 `CS-76`」,CS-57、49、66、69、70、71 是空號。
   - 建議:改成「CS-1…CS-75(含空號)」。L159 還寫「主線 c555d354e 裡搜不到 `CS-數字`,沒能自己核對」,現在可以核對了。
3. **函式與常數名都找得到,沒有壞引用。**
   - 在 `scripts/lumos`:`_lint_wt_allow`、`_lint_wt_cfg_inside`、`_LINT_WT_MAX_FILES`、`_PITFALL_DIFF_TEST_PAT`、`_kt_toolchain_root`、`_stack_changed_ok`、`_cochange_excluded`、`_lint_sarif_claims`、`_lint_new_record_stop_block`、`_lint_new_classify`、`_rg_grep`、`_rg_hunks`、`_rg_triggered`、`_tg_kind`、`_kt_sit_path_ok`、`_pitfall_diff_collect`、`_lint_new_tools`、`_lint_wt_pairs`、`_LINT_MSG_SHOW`。
   - 另外:`_prefiltered` 與 `_reason` 在 `stop-lint-hook.py`,`HOOK_BUDGET` 在 `merge-claude-settings.py`,`stop-lint` 在 `_KNOWN_GATES`。
   - 其餘 `[[...]]` 都存在:`Systems/kotlin規則包`、`test-guard`、`回合結束寫法檢查`、`linter精選目錄`、`room-guard`、`pitfalls-code-loop`、`Projects/CSharp後端平移總路線_計劃`、`Android寫法回合結束檢查與改檔前推列_計劃`、`CSharp檢查閘真的擋_計劃`、`規則包覆核兩級接新增告警閘_計劃`、`規則包語意覆核級命中走盲判_計劃`。
   - 附錄 B 的 `/private/tmp/.../scratchpad/...` 路徑屬暫存位置,我沒逐一查。

## ③ 範圍自相矛盾

1. **「樣本排除多認 `.cs`」整組自相矛盾(見④第 1 條)。**
   - 〈範圍 4〉L185:「還沒認就各補一行」。
   - 〈撤除清單〉L77 與〈回退〉L363:「是本計劃補的、而且當時沒有別的 C# 規則包,就一起還原」。
   - 〈驗收〉S14 的 `t_csharp_rulepack_sample_dir_skips_risk_scan` 與〈要人裁〉第 10 項。
   - 現在主線兩處都已認 `.cs`,而且 `csharp-choice` 就靠它。「一起還原」會把第 2 層的樣本排除拆掉。這條屬撤除與回退決策,屬核心裁定相關。
2. **「第 2 層還沒合」多處與現況相反。**
   - L60:「由第 2 層新開(在對方的第 2 層分支裡,還沒合進主線;c555d354e 沒有這篇)」。
   - L60:「主線上還沒有,工作二十八在 Systems/ 搜過沒有命中」。
   - L194:「第 2 層還沒合時本項等它合了再做,不先開節點」。
   - L445〈要人裁〉第 8 項:「落地前用 lumos impact --file 確認第 2 層已合」。
   - 現況:`Systems/csharp規則包.md` 已存在(`status: doing`、`about_code` 含 `SKILL.md`、`checks-catalog.md`)。
   - 這是前提改變,不是範圍本身矛盾,但整份文件的「條件句」都要改成現在式。
3. **「型錄檔還不存在」與現況不符(L55、L192、L446、S11、S16)。**
   - `skills/csharp-idioms/checks-catalog.md` 已存在,有〈情境決策表〉、〈選擇點表〉、〈乾節點規則〉,沒有〈告警型錄〉節。
   - 所以 S11 的「型錄檔不存在 → 印沒比對」,現在變成「型錄在、沒有那一節 → 印沒比對」。
   - L192 與〈要人裁〉第 9 項(「本計劃先合」「等對方先合會被卡住」)的協調順序已過時,現在是在既有檔裡新增〈告警型錄〉節。
   - 〈要人裁〉第 9 項屬決策。
4. **SGC-5 的歸屬在摘要與範圍之間有張力。**
   - 摘要 L27:「首批 4 條規則(接閘 1、停放 3)」。
   - 範圍 3 本文寫的還是 SGC-1、2、3、再加移來的 SGC-5。
   - 附錄 A 只列 3 條,SGC-5 靠「見現行補丁」,規則本體沒放進計劃。
   - 數字一致(1+3=4),只是附錄不完整。
5. **「CS-1…CS-76」與主線事實衝突**,見②第 2 條。
6. **以下數字自洽(已逐項核對):**
   - 測試支數 16:S1–S20 清單去重後為 16,與 L186、L77、L362 一致。
   - check.py「七件事」:數出 7 項。
   - SGC-1、2、3 訊息長度 58、57、61:我用 Python 實算,與 L191 一致;SGC-5 的 120 無法驗,補丁不在主線。
   - S18 的「8 行」(第 5–12 行):命中 4、不命中 3、第 12 行 1,共 8。

## ④ 機械宣稱驗語意(文件說 → 程式實際)

1. **`_RULEPACK_SAMPLE_RE`(L185、L243–L255、L269、L292、附錄 C L425)。**
   - 文件說:「主線 c555d354e 只有一個定義,只認 .kt、.kts;補丁多認 .cs」;「定義那一行(緊接在 `_stack_changed_ok` 上方)」;「副檔名從 `kts?` 擴成 `kts?` 或 `cs`」。
   - 程式實際:定義在 `scripts/lumos` L84757,在 `_CHOICE_LANGS` 之後。副檔名是 `{r"\.kts?"} | {各語言 _choice_lang_exts}`,**已含 `.cs`**。`_stack_changed_ok` 在 L70503,兩者相隔約 14000 行,L70500 的註解說明了這點。
   - 既有測試 `t_cs_choice_r1fix_single_defs`(test_lumos.py L165363)已釘「只定義一次、`.cs`/`.kt`/`.kts` 都排除、`.py` 不排除」。
   - 影響:L243–L255 整張六處表的第 1 列描述與「補丁要補」都過時。其餘五處(`_rg_grep` L57689、`_rg_hunks`、`_rg_triggered`、`_tg_kind`、`_stack_changed_ok`)的用法本身仍如表所述,所以表的結論(只有 `_stack_changed_ok` 改變行為)對「C# 樣本被排除」仍成立。
   - 屬撤除與回退決策,不由前掃改。
2. **`node_home.ignore`(L185、L255、L292)。**
   - 文件說:「主線只認 Kotlin」,補丁「另加一行」。
   - 程式實際:`.lumos/config.json` 已有 `"configs/ast-grep/*/samples/*.cs"`(由 commit 4a965b052 加入)。
   - 同上,屬撤除與回退決策。
3. **管 `_RULEPACK_SAMPLE_RE` 的筆記(L60、L196、L269)。**
   - 文件說:「`lands_in` 裡的 `Systems/kotlin規則包` 是暫填:管它的那篇沒查」;範圍 6:「(主線已先改就不加)」。
   - 程式實際:`Systems/kotlin規則包.md` L139、L144 確實在講它。
   - 但 L144 寫的是「樣本目錄排除只認 `.kt/.kts`」,對照現在的程式已經過時。若照範圍 6 的「主線已先改就不加」就會跳過,留下過時筆記。
   - 建議:改成「更新那行過時描述」。
4. **`_LINT_MSG_SHOW`、120 字(L149、L191、L237)。**
   - 文件說:「新增告警閘解析 SARIF 與鉤子印擋下理由都截在 120 字(`_LINT_MSG_SHOW`)」;「鉤子 `_reason` 先印規則 id、再印訊息,訊息最多印 120 字」。
   - 程式實際:
     - SARIF 解析端的截斷在 `_lint_sarif_text` 的 `text[:120]`,是硬寫的 120,不是 `_LINT_MSG_SHOW`。
     - `_LINT_MSG_SHOW = 120` 用在 `_lint_show_item`(文字輸出)與 JSON 輸出的 `message[:_LINT_MSG_SHOW]`。
     - 鉤子 `_reason` 本身**不截訊息**,只在 `lint-new` 傳來的 JSON 已截過後印出,整段上限是 `_REASON_CAP=1500`、最多 `_REASON_SHOW=10` 條。
   - 結論:行為(超過 120 字看不到尾巴)成立,但歸因要改成「`_lint_sarif_text` 與 `_LINT_MSG_SHOW` 兩處各截一次」。屬措辭,可由前掃改。
5. **Kotlin `check.py` 的 `MSG_MAX`(L149、S20、L272)。**
   - 文件說:`MSG_MAX = 120`,「同一道、同一個數、同一種算法(Python `len`)」。
   - 程式實際:`kotlin-android/check.py` L31 定義、L2039 `len(msg) > MSG_MAX` 判斷。成立。
   - 補充:Kotlin 同一段還另外要求「`;` 且含『改用』或『改成』」與「id 以 `kt-` 開頭」。計劃的 C# `check.py` 七件事沒提「要有分號與改用/改成」。這是未列為對齊項的差異,可能是刻意不同,值得在 PRIOR-ART「刻意不同」處補一句。
6. **`_lint_wt_allow` / `_lint_wt_cfg_inside`(L184、L224)。**
   - 成立:`--config` 要在 `configs/ast-grep/` 的真實路徑底下(`realpath` + `commonpath`,不要求檔案存在);白名單只看目錄,不分哪一份設定檔(`sgconfig-unwired.yml` 也會過)。〈實務隱患〉L233 成立。
   - `--config` 找不到設定檔(rc 6、stdout 空)落入 `env-unavailable`:程式註解寫的是「跑不出可解析結果→`env`」,與文件一致,但我沒實跑 ast-grep。
7. **stop-lint-hook 與 lint-new 的其他語意。**
   - 成立:`_prefiltered` 只看 `.lumos/lint.json` 有沒有「ast-grep」字樣,是預篩;`env-unavailable` 的 rc 是 3(`_lint_new_classify` 與 rc 對照表);`_lint_new_record_stop_block` 記 `stop-lint`,只記批次、條數、prompt_id,不記規則名與語言;宣告檔不乾淨時那回合不檢查(`lint_wt_unready`「宣告檔不乾淨」);超過 50 支回 deliberate。
   - `_lint_wt_pairs` 帶 `keep_test_ext=cfg["include_test_paths"]` 呼叫 `_stack_changed_ok`,成立(L46485)。
   - 對 `_rg_grep` 與 `_rg_hunks`:輸入限 `*.kt` `*.java`,成立。`_tg_kind` 的 `_TG_SRC_EXTS=(".kt",".java")`,`.cs` 回 `None`,成立。
8. **第 2 層 `csharp-choice` 現況。**
   - 文件說:「第 2 層 `csharp-choice/` ... 並新開 `Systems/csharp規則包`,型錄自檢共用 `kotlin-android/check.py` 的參數化讀表」。
   - 程式實際:成立。目錄含 `rules-arid`、`rules-choice`、`rules-syntax`、`samples`、`sgconfig.yml`。
   - 但「新開」「還沒合」的時態已過時(③第 2 條)。
   - `csharp-choice` 的目錄結構(`rules-choice`、`rules-arid`、`rules-syntax`)與計劃新增的 `rules/`、`rules-review/`、`rules-unwired/` 並存,不衝突。
9. **SKILL.md 相關宣稱。**
   - 〈機檢接線〉節尾、`## 檢查閘接法`(L123)之前放置的建議,仍可行。
   - 現在主線 SKILL.md 另有 `## 選擇點`(L160),在〈檢查閘接法〉之後。計劃說的「不能撞〈選擇點〉」不再有衝突風險,但〈檢查閘接法〉(L123–)已改講 `.lumos/lint-project.json`,與計劃的「不是下一節那支 lint-project.json」描述一致。
   - L234 的測試路徑判法:L144 只認 `tests/`、`test/`、`__tests__/` 與幾種檔名,`Shop.Tests/` 不算。但 `_cs_choice_test_name`(語言表的 C# 額外判法)已把 `*.Tests/` 算測試檔。
   - 這個額外判法只在選擇點鏈上用,不在 `_PITFALL_DIFF_TEST_PAT`。所以〈實務隱患〉L234 的結論(`Shop.Tests/` 在回合結束檢查會被掃)仍對,但最好註明「選擇點鏈判成測試、回合結束檢查不判」,避免讀者混淆。
10. **以舊主線為前提的句子,一併列出。**
    - L35、L115、L119、L243、L425 的「c555d354e」:是提交記錄的基準點,現在主線 HEAD 是 `b8434b27a`,c555d354e 是它的祖先,事實上仍正確,但「主線最新是 c555」的語氣要改。
    - L68:「主線複本(51b8c7b11)…只有 kotlin-android、kotlin-choice,沒有 C#」,現在多了 `csharp-choice`,L68 後半「c555d354e 再核對一次,一樣」也已過時。
    - L185:「主線複本 51b8c7b11 上兩處都還只認 Kotlin」。

## 落在〈核心裁定〉或決策相關的命中(要交正式審查,不由前掃改)

- **撤除與回退:** ③第 1 條與④第 1、2 條(`.cs` 樣本排除「補了就一起還原」在現況下會拆掉第 2 層)。
- **要人裁第 8、9、10 項:** ③第 2、3 條(第 2 層已合、型錄檔已存在、協調順序過時)。
- **S19 與 L218 的 `when-status`:** ②第 1 條(`Projects/CSharp資安靜態檢查_計劃` 不存在)。
- **L71、L173:** ①第 3 條(依據的調研產物無法查證)。

**可由前掃直接改的純措辭類:**
- ①第 1 條補附錄 B 三列。
- ②第 2 條 `CS-76` 改 `CS-75`。
- ④第 4 條改 120 字的歸因。
- ④第 3 條 `kotlin規則包` L144 過時描述。
- ④第 5 條補 `check.py` 的對齊差異。