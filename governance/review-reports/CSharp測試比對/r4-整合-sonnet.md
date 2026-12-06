severity: major

**r4 差異審查(整合與證據鏡頭)**

先講結論:放行率、事件與回退三塊的程式依據都對得上主線,有一個 major 和四個 minor 在 `tg-call` 規則與撤除判斷上。

1. `tg-call` 的 ast-grep 正則只比原始呼叫頭文字,換行、空白與 `global::` 的呼叫收不到,後面的 Python 正規化補不回來
severity: major
blocking: 是 — 照字面實作會讓常見的多行 FluentAssertions 斷言整句不進 `tg-call`,`tq/expected-changed` 靜默漏報,而 S4 與 S24 的樣本都沒有多行寫法,測試抓不到。
引句:「錨點照原型原樣(原型就是拿 `AHEAD` 當 ast-grep `regex` 用);前面另容 `global::` 與命名空間前綴」
- 重現:我照計劃的形狀在臨時目錄自造規則包,`kind: invocation_expression`、`pattern: $HEAD($$$ARGS)`,`constraints` 放原型 `AHEAD` 的正則,對樣本用 ast-grep 0.51.2 實跑。
- `result.Should()⏎    .Be(1);` 只收到內層的 `result.Should()`(引數是空的),外層 `.Be(1)` 沒收。
  - 原因:呼叫頭文字是 `result.Should()⏎    .Be`,`\.Should\(\)\.\w+` 被換行隔開。
  - `Assert⏎.Equal(1, x)` 與 `Assert.⏎Equal(1, y)` 同樣整句收不到。
- `global::Xunit.Assert.Equal(1, x)` 也沒收到,因為原型的 `^([\w.]+\.)?` 吃不下 `::`。
  - 計劃寫了「前面另容 `global::`」,但沒給改後的正則形狀,S4 的 `global::` 預期列要靠實作者自己改對。
- 這個正則在 ast-grep 那層就篩掉了呼叫,範圍 3 的「斷言頭先正規化」是收回來以後才做,救不了。
- 多行寫法在真實語料裡有:Sonarr 主線有 35 行以 `.Should()` 結尾、下一行才接 `.BeNull()`、`.Be(2014)` 之類。
  - file: `/private/tmp/claude-501/s/634972713162/scratchpad/corpus-cs/Sonarr.git` 的 `src/NzbDrone.Core.Test/Datastore/DatabaseFixture.cs:20`
  - file: 同倉庫 `src/NzbDrone.Core.Test/Datastore/Migration/075_force_lib_updateFixture.cs:44`
- 後果:這類斷言的期望值被改成別的數字,不會報;只會報 `Should()` 那一筆,引數是空的。
- 這不會誤擋,只會漏報,但計劃把 FluentAssertions 列為已支援,〈`_TG_LIMITS`〉卻沒有承認這個缺口。
- ⚠ 我沒看到 r3 的 Python 端判頭怎麼處理空白,「r4 才退步」是推論。

2. 「長流暢串裡的非斷言呼叫不收」對頭文字含斷言片段的串不成立,S24 的樣本剛好沒覆蓋
severity: minor
blocking: 否 — 只有極長的特殊鏈才會超限,超限走 `cs-scan-timeout` 只報不擋,不會做出壞系統。
引句:「長流暢串裡的非斷言呼叫不收」
- 原因:`AHEAD` 第一個分支 `^([\w.]+\.)?\w*Assert\w*\.\w+` 右邊沒收尾,第三、五個分支左邊也沒錨定。
  - 呼叫頭只要以 `Assert.X` 開頭,或含 `.Should().X` 子串,串上每一節都比得中。
- 實跑 `var v = Assert.IsType<Foo>(x).A().A()…;`,串長 50、100、200 節時輸出是 63KB、177KB、552KB,收到 51、101、201 筆,成長明顯超過線性。
- 同樣長度的 `b.A().A()…` 收到 0 筆,所以 S24 現有那個樣本會過,但這句保證不成立。
- 影響範圍:xunit 常見的 `Assert.Single(xs).Prop.Select(…)…` 類寫法。S24 條款寫「串裡的非斷言呼叫一筆都不收」,範圍與條款都該只對呼叫頭不含斷言片段的串成立。

3. 外框類只列 `Assert.Multiple`、`Assert.MultipleAsync`、`Assert.All`,其他把斷言放進 lambda 的 API 內層會被扣掉,跟範圍 3 的總句矛盾
severity: minor
blocking: 否 — 只造成漏報,不造成誤擋。
引句:「lambda 引數裡的(`Assert.All(xs, x => Assert.Equal(1, x))` 的內層」
- 範圍 3 與 S4 的總句是 lambda 引數裡的斷言都照比。
- 實跑:`Assert.Collection(xs, a => Assert.Equal(1, a), b => Assert.Equal(2, b))` 與 `Assert.Throws<E>(() => { Assert.Equal(1, y); })` 兩者的內層 `Assert.Equal` 都被收到。
- 但依「落在另一筆斷言之內就扣掉」,外框不在三個例外名單裡,兩個內層都被扣掉。
- 後果:`Assert.Collection` 的 inspector 裡改期望值不報,拿掉一個 inspector 句數也不變。
- 兩種處理擇一:把外框判成「引數含 lambda 的斷言」,或把總句收窄成只講那三個名字,並把其餘寫進 `_TG_LIMITS`。

4. 放行率分子只認人確認過的放行,但沒寫「沒人看過的占多數」時的處理,八成門檻實際上可能永遠不會觸發
severity: minor
blocking: 否 — 只是撤除機制可能不動,不會做出壞系統;REVISIT 與 Verification 還能補看。
引句:「AI 自己放、還沒人看過的不算(量的人在 Verification 另列這類筆數,不併入撤除判斷)」
- 欄位對得上主線:`_lint_waivers_add` 每筆寫 `key`、`rule`、`file`、`origin`、`acked`,`_lint_waiver_ai_unacked` 的判法與計劃寫的一致,缺 `origin` 欄的舊紀錄照人放算。
- 場景:100 個被擋下的指紋,AI 非互動終端放行 95 個,沒人 `--ack`,人放 5 個,放行率上限 5%,規則再吵也不會被降級或撤回。
- 本專案流程裡放行主要由 AI 做,所以這個情形很可能是常態。
- 計劃只說另列筆數,沒寫「未看過的占比超過某值時這一輪不判、延期」。

5. 「三條都已降級或達標」沒要求本輪至少有一條達標,三條都曾降級後會直接整段撤回,連各自有到期重看的七類提醒一起收掉
severity: minor
blocking: 否 — 這是撤回時機的語意不明,觸發條件要多輪才會滿足,且人還要簽核回退。
引句:「單條降級過的規則之後不再有擋下事件,之後到期時整段撤回的判斷改成」
- 先決條件:這句只有在三條各自曾經達標而被降級後才會成立。
- 照字面,三條都降級之後,下一個到期日什麼量測都不需要就「都已降級」成立,整段撤回,連七類提醒一起退。
- ⚠ 這個語意可能是刻意的,交編排者確認。

**已讀,無 finding 的部分(逐項判斷)**
- `_isolated_worktree_sweep(repo, prefix)` 與 `_ISOLATED_WT_STALE_SEC` 主線都有。
  - 函式不看 `.lumos`,略過有保留標記的目錄,在系統暫存區找同前綴、超過一天的目錄。
  - `lumos-tg-` 與主線現有前綴(`lumos-wt-`、`lumos-choice-`、`lumos-ckshard-` 等)沒有互相包含。
  - 〈回退〉去留表與 S40 跟這個行為一致。
- `kind` 改名 `blocked`(`hard=True`)與 `noted`:
  - 主線讀者只有治理報告「閘的動作」那段(`kind == "blocked"` 跨閘計數),計劃已列。
  - `LOOP_NOT_CLOSE_EVENTS` 與 `t_loop_close_kinds_classified` 只看 `design-loop` 與 `code-loop`,`lint-new` 不受影響。
  - `_codeloop_read_from_ledger` 只認 `gate=code-loop`。
  - `_LINT_NEW_COUNTED_KINDS` 沒有被牽動。
  - 沒有現成筆記用 `度量 lint-new.blocked`。
- 主線 `_lint_new_guard_new` 的現況與計劃寫的一致:
  - 放行檔讀不了而有候選時回空清單並記 `waiver_err`。
  - 空樹起點只記 `no-baseline` 不擋。
  - 比對出錯記 `undone`。
  - 搭配 S44 新增的兩列預期值,三條路徑的記帳分工對得上。
- 回退「`no_baseline` 不退」的理由成立:`_lint_new_guard` 本來就建該鍵,`_lint_new_guard_new`、`_cl_say_lint_ok`、`_cl_say_lint_guard_notes` 三處都讀。`cmd_test_guard --json` 原本沒有頂層 `no_baseline`,計劃的說法也對。
- `_TG_WHY` 的讀者只有 `_tg_cand` 與 `tq_wiring_problems`。四條 C# 專用規則加成新列,`check.py` 與 `t_tq_catalog_rows_wired` 不用改的說法成立。
- `_choice_sample_marks(samples_dir, ext)` 在選擇點那批 `cdd0f361d` 的 `configs/ast-grep/kotlin-android/check.py:1704` 存在,標記正則 `[\w -]+?` 收得下 `tg-call`、`syntax-error`。
- 〈落地順序〉依賴行、`SEE:` 指到的 `CSharp測試約束式判讀_計劃.md` 存在,內容跟本計劃的 S5 那一列互相指涉一致。
- 約束式移出後本計劃沒有殘留依賴 `tg-constraint` 的條款或預期值列;`tg-constraint` 只在歷史〈審計修正紀錄〉裡出現。
- 本輪折入碰到的風險類:守衛面、新增告警閘、治理帳永久寫入。
  - 沒有碰金流、對外送出、不可逆(刪檔只在系統暫存區,只讀 git 物件)。
  - 〈實務隱患〉與〈不做〉的排除理由對得上。
  - 守衛面的剩餘缺口就是上面第 1 到 3 條。
- 子一範圍:無。

我自己造的臨時目錄已用編排者給的字面指令刪除。

最嚴重 severity:major,blocking 共 1 條(第 1 條)。
