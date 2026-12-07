severity: major

**子一範圍:** 沒有要交編排者的項目。`TEST_METHOD_RE` 與 `_cs_test_attr_pattern()` 這輪沒發現問題。

**圖譜鏡頭:** 附上的固定席是 `Systems/bound-tests-gate`,它的 ★INVARIANT★ 是「證不出跑過(unfilterable)也要擋」。判不影響:本篇把證據來源換成結果檔,證不出仍判沒證據,同一條路擋下。〈舊否決比對〉把「尾巴」那行 KEY(`bound-tests-gate.md:29`)標為正式翻案,這個判斷成立。

1. 〈回退〉宣稱的「單一專案的出口」其實是整次推送、整道閘都跳過
severity: major
blocking: 是 — 不改,運維者會以為某個 C# 專案過不去時有專案級的退路,實際只能關掉整個 repo 這次推送的所有合約測試,而且每次推送都要重關。
引句:「只有某個專案過不去時不必整半退,用既有旁路 `lumos bound-tests --skip --note "<為什麼>"`(留痕)。」
file: `scripts/lumos:79013`:`_bound_tests_check` 一看到 `skip` 就直接回 `skipped`,不跑任何平台,只記一筆 `skipped-flag`,`nodes=[]`。它沒有「只跳某個平台」的參數。
- 同一個 repo 若還有別的平台(python、kotlin 等),也一起不跑。
- 每次推送都要重帶 `--skip`,沒有持續性。
- 因為 `no-reader`(配套沒部署)或新測試平台而每次都擋的 C# 專案,實際出路只有「整個閘每次關掉」。
- 〈實務隱患〉的「新測試平台一律沒證據」那條引的也是同一個旁路。

2. 〈回退〉要靠說明點名舊設定,但消費專案沒有名冊,回退又會立即到達
severity: minor
blocking: 否 — 受影響的是已用新骨架的消費專案;而且 MTP 本來就在〈不做〉裡,所以這是已知代價,只是沒給出偵測辦法。
引句:「上線期間才接入、設定裡存著無尾巴指令的消費專案,由回退那次的說明點名、不替人改」
- 無尾巴的指令存在各消費專案自己的 `.lumos/config.json`。工具鏈沒有消費專案名冊,也沒有 doctor 檢查會找「C# 指令沒尾巴」。說明沒有送達的管道。
- 全域記憶說 lumos 以軟連結分發,回退一旦合進來就即刻生效,說明趕不上。
- 回退後,舊讀法 `Passed:\s*[1-9]`(`scripts/lumos:78393`)加上無尾巴指令的結果如下:
  - 中文語系或對不到篩選:每次推送判 unproven。`fix_hint` 會教人加回尾巴,有出路。
  - 新測試平台印 `Passed: 3`:靜默判綠。這個假綠正是新碼會擋下的那一類。
- 〈回退〉第 1 項只討論「只拿掉讀結果檔」會假綠,沒講「全退後遺留的無尾巴設定」同樣會。
- `guard kill` 對這些專案的退化(〈不做〉所述)在回退後也不會好。

3. 借用 `_ChoiceCsRun.run` 與 `_BOUND_CS_RESULT_PREFIX` 對不上,殘骸清理會落空;`_BtProcs` 收尾也會漏掉
severity: major
blocking: 是 — 照字面實作,S6 的殘骸清理測試無法同時成立,而且「一支出錯收掉同批」的既有保證退化。
引句:「值不得是別的既有前綴的開頭、也不得以別的既有前綴開頭」
file: `/Users/enzo/harness/lumos-csharp-l2b/scripts/lumos:29815`:`_ChoiceCsRun.run` 把結果夾前綴寫死成 `lumos-trx-`,沒有前綴參數。
- 計劃說結果夾「借 `_ChoiceCsRun.run`」建,又要 `_isolated_worktree_sweep(repo, _BOUND_CS_RESULT_PREFIX)` 清同前綴殘骸。
- 如果常數另訂,清理對不到那些 `lumos-trx-` 夾,SIGTERM 與 SIGKILL 留下的永遠不會被清。
- 如果常數就用 `lumos-trx-`,就違反計劃自己寫的「不得是別的既有前綴的開頭」。
- 計劃的〈依賴項〉沒有列「改 `run` 加前綴參數」。
- 總綱 O1 說的是「借 run 的實作範圍」,沒有點到這個具體缺口。
file: `scripts/lumos:78734` 的 `_one` 現在把 `started=procs` 傳給 `_kill_run`,這是 `_BtProcs.reap` 能收同批子程序的前提。
file: `/Users/enzo/harness/lumos-csharp-l2b/scripts/lumos:29813-29816` 的 `run` 呼叫 `_kill_run(..., extra_env=env)`,沒帶 `started`、也沒有可傳的參數。
- 借用後,C# 綁定的 dotnet 子程序不在 `_BtProcs` 的登記裡。
- 並行時別支出錯或 Ctrl-C,這些子程序不會被 `reap`,留成孤兒。
- 計劃沒有寫要補這個參數。

4. 〈為什麼〉的 RETIRE-IF 其實是「擴張觸發」,沒有任何撤掉這個機制的條件
severity: major
blocking: 是 — 專案規則要求 RETIRE-IF 寫「看到什麼就該把這條機制撤掉」。這份的 RETIRE-IF 只會導出「開計劃替新測試平台寫專屬指令」,〈回退〉卻引它當「這一半自己的 RETIRE-IF」。
引句:「RETIRE-IF: 帶 `no-trx` 的事件依頂層 `root` 去重達 2 個,而且人工確認那兩個是新測試平台 → 開計劃替它寫專屬內建指令」
- 達標只會開新計劃,不會回退本篇。
- 本篇最可能出問題的原因碼不在任何門檻裡:`over-limit`、`no-reader`、`not-executed`(同名跨類別被跳過、教人改綁)。誤擋率過高時沒有數字能判該退。
- 〈到期重看〉兩行 REVISIT 只是「量」與「開計劃」,同樣沒有「誤擋多於真擋就退」的判準。
- 〈回退〉的「這一半自己的 RETIRE-IF:見〈為什麼〉下的 RETIRE-IF 行」因此指向一條不會觸發回退的條件。

5. RETIRE-IF 的量法對不上事件形狀,帳也不在工具鏈這邊
severity: minor
blocking: 否 — 後面還有「人工確認」把關,不會自動開錯計劃,但數字會誤導。
引句:「同一筆有多個 C# 平台根證不出時寫成排好序的清單,量時逐個攤開」
file: `scripts/lumos:79123`:`unfilterable` 事件是整次檢查寫一筆,`nodes` 是全部結果的集合。計劃的 `reasons` 是整筆合計的 dict,`root` 是清單。
- 一筆事件裡根 A 是 `no-trx`、根 B 是 `over-limit` 時,逐個攤開會把 B 也算成 `no-trx` 的根,「去重 2 個 root」會被灌水。
- 要改成每個根各帶自己的 `reasons`,或每個根各寫一筆。
- `no-trx` 還包含別的成因:S3 的 `#if` 排除、`--logger console`、`--results-directory`、容器跑。它們都是「一份結果檔都沒有」。只靠人工確認,兩個根達標很容易被這些灌滿。
file: `scripts/lumos:2012-2013`:事件寫進呼叫端 repo 的 `docs/.governance-log.jsonl`(版控帳)。
- 工具鏈沒有跨消費專案彙整治帳的指令(`cmd_gov` 只讀本 repo)。
- 〈到期重看〉沒寫「在哪個 repo 的帳數」。
- 回退後,已寫進版控帳、無法改寫的帶 `reasons`、`root`、`lang` 的舊事件仍在。計劃沒說它們無害,也沒說再次落地時要從哪個日期起算。

6. 〈回退〉用 `decision-add` 記翻回,會讓落地那筆決策仍是有效
severity: minor
blocking: 否 — 只影響決策紀錄的可信度,不影響程式行為。
引句:「決策紀錄用 `lumos decision-add` 在 `Systems/bound-tests-gate` 記一筆翻回;」
file: `scripts/lumos:34736`:程式自己寫「決策新增/翻案用 lumos decision-add / decision-supersede」。
file: `scripts/lumos:68101`:已推上去的決策不能 `decision-amend`,只能 `decision-supersede`。
- 落地時用 `decision-add`(目前沒有舊決策可翻,這步合理)。
- 回退時若也只用 `decision-add`,落地那筆仍是 valid、沒有 `superseded_by`,也不會開連鎖帳。
- 之後 `lumos decisions` 會同時看到兩筆有效的、方向相反的決策。
- 〈回退〉應該改成對落地那筆跑 `lumos decision-supersede`。

7. 〈回退〉第 7 項點名的到期重看行,落地後已經不是原來的樣子;RETIRE-IF 與計劃筆記本身也沒有退場動作
severity: minor
blocking: 否 — 回退者可以猜得出來,但清單與現況不符。
引句:「回退那次提交把綁定測試那一半自己的到期重看(綁 `t_bound_tests_cs_trx_evidence` 的各行與〈不做〉`guard kill` 那行)各加 `[closed:日期 理由]`」
- 〈到期重看〉說落地那次推送會把各行改成「上線日加 12 週」的帶日期 REVISIT。
- 改完之後那幾行不再綁 `t_bound_tests_cs_trx_evidence`,回退者要照那個名字找行會找不到。
- `[closed:]` 只對 REVISIT 行有效(`scripts/lumos:63349` 的 `_revisit_closed` 前提是「這行是 REVISIT 行」)。
- RETIRE-IF 那行不能這樣結案。回退後它還留在計劃筆記裡,清單沒寫要怎麼處理。
- 〈回退〉也沒寫計劃筆記本身要改什麼狀態(例如 abandoned 或 superseded)。

8. 〈回退〉第 2 項拿掉清理呼叫與前綴常數,但上線期間留下的結果夾沒人再收
severity: minor
blocking: 否 — 只是暫存區殘骸,每個最多約 64MB。
引句:「拿掉 `_BOUND_CS_RESULT_PREFIX` 常數與 `_run_bound_tests` 開頭那一處 `_isolated_worktree_sweep` 呼叫」
- 回退後再也沒有程式碼認得那個前綴。上線期間被強殺留下的結果夾,只能等作業系統清暫存區。
- 〈回退〉沒有一步叫人先清一次、或留一次性的清理。

**各節:**
- 摘要、白話、現況、範圍:除上述 3 以外,範圍 1 對函式的描述與選擇點批次的程式讀起來一致。
  - `_choice_trx_read` 取不到 `JUNIT_MAX_DEPTH` 時回空,見 l2b `scripts/lumos:29644`。
  - `_choice_cs_no_result`、`_choice_cs_bound_hit` 的行為與計劃描述相符。
  - `_secev_tq()` 在主線 `scripts/lumos:9150` 存在,回 None 時 `getattr` 的判法成立。
- 落地順序、不做、實務隱患、用詞與出處、依據來源、舊否決比對、驗收條款、預期值表:已讀,無新增 finding。
  - 引到總綱〈要人裁〉七、十二、十三、十七、十八都存在,意思對得上。
  - 兄弟計劃 S40、S29 也存在。
  - 〈實務隱患〉三條「已排除」的理由具體,我判斷成立。
  - 兄弟計劃兩處過期寫法依指示不報。
- 對不上、原計劃條款對照、審計修正紀錄:已讀,無 finding。

**風險類逐類答:**

| 類別 | 結論 |
|---|---|
| 併發 | 有隱患,見 3(`started` 沒帶)。同一個 `(root, cmd)` 共用一次跑與一個結果夾,這設計本身沒問題。 |
| 資源 | 有隱患,見 3 與 8。 |
| 資安(XML 外來輸入) | 無新隱患:沿用 `_choice_trx_read` 的 DTD 拒收、深度與筆數上限,不另開面。 |
| 金流、對外送出、不可逆 | 無:本篇只新增讀本機結果檔與寫自己的暫存夾,同意〈實務隱患〉的排除理由。 |
| 回退與相容 | 有隱患,見 1、2、4、5、6、7。 |
| 資料與帳 | 有隱患,見 5。 |
| 效能 | 〈實務隱患〉已有「變慢先撞逾時」一條,我沒有新發現。 |

最嚴重:major;blocking 共 3 條(第 1、3、4 條)。
