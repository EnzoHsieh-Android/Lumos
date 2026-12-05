severity: minor

審查結果(正確性/邏輯鏡頭)。我讀完全文,對照 `scripts/lumos`、`check.py`、型錄與 `test_lumos.py` 查證。

我挑具體帳況把〈做法〉4 的「優先候選」走了一遍,沒有找到會讓已有帳的行該重跑卻沒重跑、或不該重跑卻重跑的路徑。只有下列 minor 精度與覆蓋缺口,沒有 major 或 blocker。

**②必答:逐種帳況走一遍**

- **殺掉且測試仍綁**:`_choice_disposition` 回 "killed",`_choice_kill_pick` 算入 done、不重跑,不看 new_sha。結論:不重跑,與 spec 一致。file: `scripts/lumos:82208-82234`、`scripts/lumos:82508-82511`
- **殺掉但測試換了(stale)**:`_choice_disposition` 回 "stale",`_choice_kill_pick` 放進 `first` 重跑,而且重跑用的是新挑的邊界候選。這是既有行為。結論:不是額外重跑。spec 的 S10 沒列這個帳況,見 finding 2。
- **放行**:`_choice_disposition` 第一行就回 "waived",與壞法無關。結論:不重跑。但放行是針對舊壞法判的,不會因為新壞法換了而失效,見 finding 4。
- **依測試雜湊判的存活**:帳上 `new_sha` 與新挑的不同時 `_choice_disposition` 回 None,`_choice_kill_pick` 放進 `first`,推送閘判成缺紀錄,與 spec 一致。file: `scripts/lumos:82225`、`scripts/lumos:82523`、`scripts/lumos:85868-85873`
- **依覆蓋判的存活**:`_choice_disposition` 不看 new_sha,但 `_choice_cov_sha` 含 `new_sha`(`scripts/lumos:82923`),所以 cov 指紋對不上,這行進 `again` 重跑。
  - spec 沒寫清楚:推送閘不會因此判缺紀錄,這行仍算存活(`_choice_disposition` 仍回 "survived"),只有 choice-kill 會重跑。
  - 這個差別不會造成錯判。
- **跑不出結果(含逾時)**:`no_result` 一律放進 `again` 重跑,與帳上 reason 字樣無關。結論:不受影響。
- **不唯一**:不受 `first` 影響,但有一個罕見例外,見 finding 1。
- **已記判讀層的存活**:判讀會作廢,見 finding 3。
- **撤回過判讀的存活**:`_choice_layer_state` 對 layer 0 本來就回 None。結論:不受影響。
- **回報上限抽樣**:種子是「曾經存活過的行」集合。換壞法的行本來就在集合裡,不會新增成員,所以不會重抽。file: `scripts/lumos:85862`、`scripts/lumos:85834-85846`
- **平行分份與 `--only`**:各子程序用同一份規則包重算,挑法是確定的。`--only` 時 `_choice_kill_pick` 不套 carried,存活行會重跑。結論:無衝突。

**逐 finding**

1. 〈做法〉4「壞法數增加:0,只換同一行挑哪個候選」漏了一條狀態翻轉路徑。(⚠ 輸入很刻意,發生機率低)
   - 輸入:一行比較式跨多行,運算子行 ±2 行的文字在檔內重複,但節點起始行往上的文字不同。
   - 走法:`true` 候選換掉整個節點,`old` 涵蓋多行所以唯一。`>=` 候選只換運算子記號,`old` 只從運算子那一行起往外帶 ±2 行,整個窗就是行指紋窗,不唯一。
   - 結果:`_choice_pick` 遇到 identity 為 None 的候選照樣回傳,不會往下找唯一的候選。行狀態從 mutant 變成 not_unique,推送閘擋「不唯一」,只能放行。
   - 佐證:file: `scripts/lumos:81637`(`_choice_swap_edits` 只換運算子記號)、`scripts/lumos:81790-81797`、`scripts/lumos:81661-81700`(`_choice_identity` 的 old 取編輯落到的行)
severity: minor
   - blocking: 否。發生條件很窄,不會讓實作者做出壞系統。

2. 〈驗收條款〉S10 只涵蓋三種帳況(殺掉且仍綁、放行、依測試雜湊判的存活),但〈做法〉4 的一次性成本還主張了其他帳況。
   - 依覆蓋判的存活會重跑,這一條沒有任何驗收條款或測試。
   - 殺掉但測試換了(stale)、跑不出結果(no_result)也沒有案例。
   - 這幾條的行為全是既有程式本來就有的,沒有照字面實作會做錯的風險,只是主張沒有對應的紅燈。
severity: minor
   - blocking: 否。缺的是覆蓋,不是行為。

3. 〈做法〉4 一次性成本漏算「已記判讀層」的作廢。
   - `_choice_layer_state` 在 `ev["new_sha"] != new_sha` 時回 None(`scripts/lumos:83953`),判讀檔綁的是當時挑到的壞法。
   - 非 cov 存活:壞法一換,這行在 `_choice_disposition` 就不再是存活,判讀立刻作廢。
   - cov 存活:`_choice_disposition` 仍回 "survived",但判讀立刻作廢。choice-points 與推送閘顯示「存活·未判讀」,要重新跑 `choice-layer --template` 重判。
   - 〈做法〉4 的「實際重跑 0 行」只算了重跑,沒算判讀作廢的行數。實驗專案 21 行全放行過,所以沒影響。消費專案裡「有判讀、沒放行」的存活行會全部作廢。
severity: minor
   - blocking: 否。作廢是既有設計,spec 只是沒寫進成本。

4. REVISIT 的比例指標被舊放行污染。
   - 放行事件只記列號(`_choice_waive_target` 回傳的 row),不記壞法或候選。
   - 〈做法〉4 又明寫「不讓已放行的舊行改挑」。
   - 結果:2027-02-28「C-1 到 C-4 行存活被放行成等價的比例」算出來混了上線前針對 `true`、`false` 等候選做的放行。spec 沒寫日期切口或機器式口徑。
   - 佐證:file: `scripts/lumos:86156`、`docs/lumos-toolchain-knowledge/Systems/規格閘.md:81`(gov --stats 依列號算放行,同一行只取最大時間那筆)
severity: minor
   - blocking: 否。

5. 「上限約 13 行」的算式與口徑有誤。
   - 引句:「上限約 13 行,實際重跑 0 行」
   - 17 × 4/5 = 13.6,上限應寫約 14。
   - 17 行裡含殺掉與放行的行,這兩種不會重跑,所以「上限」其實是「換壞法的行數上限」,不是重跑行數上限。
   - 「實際 0 行」的前提(那範圍存活 21 行全放行過)在私有實驗專案裡,我不得讀,⚠ 無法查證。
severity: minor
   - blocking: 否。

6. 〈做法〉1 沒定義「給了」,可能繞過 S1 要擋的案例。
   - 現行 `cmd_choice_layer` 用 `part is not None` 判斷(`scripts/lumos:84699-84715`)。
   - 輸入:`choice-layer r.json --list L --part 0`。若實作者用真假值判「給了」,`--part 0` 被視為沒給,整個走記判讀路徑,S1 防的靜默忽略原樣重現。
   - 同類:`--withdraw ""`、`--reason ""`。
severity: minor
   - blocking: 否。實作者照現行 `is not None` 寫就不會踩,但 spec 沒寫。

7. S3 預期值表的 `timeout_s 2` 在負載下會抖。
   - `m_timeout = max(b_elapsed * 5, floor)`(`scripts/lumos:29482`)。
   - `LUMOS_KILL_TIMEOUT_FLOOR=2` 時,只要基準超過 0.4 秒,`ceil(m_timeout)` 就是 3,測試期望的 2 會紅。
severity: minor
   - blocking: 否。

8. S4「最後輸出:」標籤與實際內容不符。
   - `_kill_fail_excerpt` 先挑錯誤行(`e: `、`error:`、` FAILED` 結尾、`What went wrong` 區塊),挑不到才取結尾 800 字(`scripts/lumos:28159-28175`)。
   - 逾時的 Gradle 輸出若含先前失敗測試的 ` FAILED` 行,摘錄就是那些行,不是「最後輸出」。
severity: minor
   - blocking: 否。只是標籤字面不精確。

**各節**

- 〈白話〉、〈根因〉1:已讀,無 finding。模式優先序與 `scripts/lumos:84699-84715` 一致。
- 〈根因〉2、3:已讀,無 finding。`_kill_fail_excerpt` 的挑法、`m_timeout` 公式、`finish` 的固定字串都與程式一致。
- 〈根因〉4:已讀,無 finding。型錄 C-1 到 C-4 各有 5 個候選,`CHOICE_FIRST_CAND` 的四個映射對得上 PIT CONDITIONALS_BOUNDARY。
- 〈查世界〉、〈實測〉、〈用詞〉:已讀,無 finding。
- 〈做法〉1:見 finding 6;表本身與現行讀選項的情形一致。
- 〈做法〉2:已讀,無 finding。
  - 三處白名單我都找到了:`_KillHooks.flush` 的 on_row dict、`result_out["rows"]`(`scripts/lumos:29543`)、kill-log。
  - `_choice_kill_judge` 唯一呼叫端是 `scripts/lumos:83354`。測試用 `got[0]` 這類索引取值,擴成 6 元素不會壞。
  - 治理帳用 `reason.split(":")[0]` 當鍵,新字樣把秒數放冒號後,不會拆鍵。
  - 逾時一律是單支逐跑,合併快篩不判掛住,所以不會漏掉 `timeout_s`。
- 〈做法〉3:已讀,無 finding。N 的算法(`p["order"]` 扣基準不綠)成立。
- 〈做法〉4:見 finding 1、2、3、5。
- 〈不做〉、〈驗收條款〉、〈預期值表〉:見 finding 2、7。
- 〈回退〉:已讀,無 finding。
- 〈實務隱患〉:已讀,無 finding。
  - 併發:本鏡頭範圍外。
  - 效能與資源:挑壞法只多一次查表,不新增子程序,成立。
  - 守衛面:模式互斥的逃生口寫得夠,多帶的選項拿掉重下即可。
- 〈依據來源〉:已讀,無 finding。
- 跨引用:related 裡 7 個節點只在凍結提交裡存在,我沒法核對,但引用的 `[S9]`、範圍 8 等已對上其他篇的描述。

**固定席節點判定**

- `[[Systems/guard-kill]]` 的 KEY「guard kill rc 優先序」:不影響。spec 只在 timed_out_weak 的列上加欄位與 detail 前綴,verdict 與 rc 邏輯不動,逾時仍是弱證據。
- `[[Systems/guard-kill]]` 的 KEY「--json 成功跑完時 stdout 恰一行合法 JSON」:不影響。rows 多兩欄不改 JSON 純度;診斷訊息都走 stderr。
- `[[Systems/規格閘]]` 的挑壞法、有效處置、回報上限三條 WHY:不破壞。
  - 有效處置:殺掉與放行不看 new_sha。
  - 依測試雜湊判的存活:缺 new_sha 當沒紀錄。
  - 回報上限:種子只看行指紋集合,換壞法不會讓已抽中的行重洗。
- `[[Systems/kotlin規則包]]`:`CHOICE_FIRST_CAND` 的自檢沿用 `CHOICE_TIERS` 的整張表判壞慣例,不衝突。

最嚴重 severity:minor;blocking 共 0 條。
