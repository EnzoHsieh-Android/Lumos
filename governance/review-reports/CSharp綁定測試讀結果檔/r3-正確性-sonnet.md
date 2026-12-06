severity: minor

我沒找到會讓綁定測試閘假綠或假紅的情境,只有 4 條 minor。判定表我整張核對過,也拿 w17 的 `.trx` 樣本和複製出來的 `_choice_trx_read`、`_choice_cs_bound_hit`、`_choice_cs_no_result` 實跑過:巢狀類別、同名跨類別、Theory 一列紅、靜態略過、篩選對不到都落在預期格。

1. 判紅的原因碼只列三個,C# 平台上的懸空、偽證據、壞名那幾條紅沒有原因碼
severity: minor
blocking: 否 — 不改,實作者得自己發明一個原因碼或漏記;不會做出假綠假紅,只影響事件欄位的完整。
引句:「每條 C# 證不出或判紅的綁定一個物件」
file: `scripts/lumos:78684`(`_run_bound_tests` 的 `plan` 迴圈)。懸空、偽證據、壞名在這裡直接寫成 `plan.append((..., ("red", ...)))`,走 `len(how)==2` 的提前 `continue`,不進 `results` 迴圈裡判 C# 的那段。
- 〈事件原因〉說判紅的原因碼只有 `failed`、`timeout`、`exit-code`。
- 但 `_bound_tests_check` 的 `red` 清單會收到這些靜態紅。
- 這些紅屬 C# 平台時,照字面「每條判紅的都要進 `cs_items`」,卻沒有對應的碼。
- 〈到期重看〉與 RETIRE-IF 的抽樣要「照明細重跑那一支」,對一支根本不存在的測試做不到。
- 要補一句:靜態紅不進 `cs_items`,或另給一個碼。

2. `hints` 印出點沒落到「帶尾巴的多專案方案回 1」這個最需要提醒的情境
severity: minor
blocking: 否 — 不改,提醒在它設計要解釋的那個紅燈上可能不出現;判定本身不受影響。
引句:「由 `_cl_say_bound` 在各狀態都印到標準輸出」
file: `scripts/lumos:79225`、`scripts/lumos:79257`、`scripts/lumos:89705`
- `cmd_bound_tests` 的 `red` 與 `unfilterable` 兩個分支各自印到 stderr 後直接 `return`。
- `_cl_say_bound` 只有 `unfilterable`、`green`/`red`、`no-config` 四個分支,沒有「各狀態」可言。
- 舊設定帶 `TreatNoTestsAsError=true` 時,多專案方案的 rc=1 會落在 `red`,正是這條提醒要解釋的情境。
- 實作者把 `hints` 印在函式尾端,這個情境就看不到提醒。
- 要寫明 `red` 與 `unfilterable` 兩個分支也要印,以及它們各自的通道。

3. 〈落地順序〉引用〈到期重看〉「第一行」,實際第一條 REVISIT 是另一件事
severity: minor
blocking: 否 — 壞引用,手驗結果出來後要改的計數行會找錯。
引句:「〈到期重看〉第一行把 `no-trx` 當新測試平台訊號的計數要改成逐個人工確認」
- 〈到期重看〉的第一條 REVISIT 是「決定要不要讓修正關卡把事件寫回主工作目錄的帳」。
- 講 `no-trx` 訊號的是第二條。
- 這是 r2 在最上面插入寫回那條時沒同步的舊引用。

4. 平台根在 repo 外時把絕對路徑寫進版控的治理帳,〈實務隱患〉沒列這一類
severity: minor
blocking: 否 — 不改,版控帳會帶本機絕對路徑,跨機器的去重鍵也不穩;不影響判定。
引句:「在 repo 外寫解析後的絕對路徑」
- 場景:平台設定 `"root": "../shared-tests"`。
- 事件的 `cs_reasons` 鍵與 `cs_items.root` 會寫成 `/Users/<帳號>/.../shared-tests`。
- 〈依據來源〉說這本帳是呼叫端 repo 的版控治理帳,路徑(含使用者名)會進提交。
- 同一專案在不同機器或 CI 上解析出不同絕對路徑,RETIRE-IF 與〈到期重看〉用的「專案+平台根」去重鍵就會分裂。
- 〈實務隱患〉只排除了金流、對外送出、不可逆,沒答個資與路徑洩漏。
- 要答一句,例如 repo 外時只寫設定裡的原相對字串。

子一範圍:無。我對照的範圍內沒看到 `TEST_METHOD_RE`、`_cs_test_attr_pattern()` 會讓判定表出錯的地方。`_classify_test_refs` 選擇點版本已帶 `profile_of`,`外層+內層.方法` 過得了靜態檢查,和〈落地順序〉的依賴項說法一致。

〈實務隱患〉三條「已排除」(金流、對外送出、不可逆):
- 理由成立。
- 但不可逆那條漏提 `_isolated_worktree_sweep` 會對系統暫存區 `前綴*` 且超過一天的目錄做 `rmtree`。
- 範圍只受前綴約束,〈審計修正紀錄〉已有「前綴值不得與既有前綴互為開頭」的限制,我判可接受。

圖譜節點 `Systems/bound-tests-gate` 的 INVARIANT:不影響。
- 紅、懸空、方法名不合法、證不出跑過(unfilterable)仍擋。
- 讀取配套或語言表缺失時 fail-closed,也還是擋。
- rc 為 0 但結果檔有 Failed 判紅,比現況更嚴。
- 沒 run_cmd、沒綁定時不擋的行為不變。

最嚴重:minor。blocking 共 0 條。
