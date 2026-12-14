severity: major

我把 spec 逐節讀完,並對照 `deploy-verify-hook.py`、`scripts/lumos`、`merge-claude-settings.py` 查證。下面是從極端輸入走出來的洞。

## 範圍/做法(收工:補記)

1. 補記一行待驗收會超過一行上限(`_LINE_MAX` 3500),變化會被靜默丟掉
severity: major
blocking: 是(大批量部署時保底整段失效,而且沒有任何訊號)
- 輸入:一個 namespace 裡一次有 40 個以上的 Deployment 版本變了,例如 helm 全量升級或網格注入器更新。
- spec 段落:〈做法/收工:比版本、補記〉的補記欄位,和〈名詞/收據版本表〉。
引句:「`revisions` 是 `{名字: 收工時讀到的版本註記}`」
- 問題:補記沿用現有的序列化與截長(`_fit`)。`_fit` 超長時只會截 `command`,再把 `deployments` 清空並標 `truncated`。`revisions` 不在它處理的欄位裡,所以變了 N 個名字,`revisions` 就有 N 筆,長度隨 N 增長。
- 佐證:`_fit` 最後回 None,`_write` 記「待驗收一行超過上限,沒寫」,這次變化就不補記、不擋。
- 佐證:`_write` 在 `names[:50]` 截名字,spec 沒說 `revisions` 與 `cluster_key` 用全部名字還是截後的名字。
- 佐證:`_LINE_MAX` 的 3500 位元組換算下來,約 40 個名字就會超過。
- 另外:版本註記值沒有長度與型別上限。annotation 值可以很長,單一個值就能撐破這一行,也能撐破快照的 256 KB。
- 佐證:`file: scripts/hooks/claude/deploy-verify-hook.py:615`,另見 `_fit` 與 `_write`(約 1291-1332 行)。

2. 同一回合同一個名字版本變兩次,同組的兩筆補記不可能同時滿足
severity: major
blocking: 是(照字面做會卡死,只能放棄或等三批用完)
- 輸入:收工被擋,agent 驗收時發現壞了,接著 fix-forward 再部署。a 的版本從快照的 3 變成 4(補記 1),再變成 5(補記 2)。`cluster_key` 含版本,兩筆互不去重。
- 走法:`_problems` 以 (repo, 叢集, namespace) 分組,兩筆落在同一組。
引句:「還要那張收據的版本表裡,這筆每個名字的版本都等於補記記下的版本」
- 問題:「每筆」要求版本表 a 同時等於 4 和 5,不可能成立。補記 1 只能放棄。
- 另一個歧義:「叢集補記那一組」其實是讀指令記的和叢集補記的混在同一組。版本表規則套在整組、只套叢集那幾筆、還是每筆分開判,spec 沒說。
- 這也影響帳:`via_cluster` 要記「組數」還是「筆數」,混合組時沒有定義。
- 去重的前提也錯了:`cluster_key` 假設同一個變化只出現一次,版本中途再變就產生新 key。
- 佐證:`file: scripts/hooks/claude/deploy-verify-hook.py:1548-1587`(分組與 `since`),`file: scripts/hooks/claude/deploy-verify-hook.py:1597-1602`(`_batch_of`)。

3. 大 namespace:kubectl 輸出沒有上限,快照超過 256 KB 就整份不寫,而且沒有存活事件
severity: major
blocking: 是(「1000 個 Deployment」這種極端,整道保底靜默關掉,連 RETIRE-IF 的量測都量不到)
- 輸入:namespace 底下 1000 個 Deployment,或 6 個目標合起來很多。
- 問題:spec 用 `kubectl get deployment -o json`,輸出含 managedFields,1000 個約 10 MB 以上。
  - 子程序讀整段、沒提讀取上限。現有類別有 `_read_capped` 與 `_OUT_MAX`(4 MB),spec 沒說要沿用。
  - 單次逾時快照 8 秒、收工 3 秒,大叢集多半逾時。
- 快照檔大小:每個 Deployment 約 90 位元組,1000 個約 90 KB。3 個這種目標就超過 256 KB。
引句:「超過 256 KB 不寫」
- 這句是整份丟棄,沒有截斷退路。spec 沒說要記存活事件,下一個收工看到「快照不存在」會當成沒讀到,原因不留痕。
- 這與 spec 自己的原則矛盾:〈範圍 2〉要求「讀不到或來不及比的目標跳過、不擋,記一筆存活事件」。
- 佐證:`file: scripts/hooks/claude/deploy-verify-hook.py:616`,`file: scripts/hooks/claude/deploy-verify-hook.py:1075-1093`。

## 範圍/做法(信任邊界與預算)

4. 收工用快照檔裡的 context 與 namespace 組 kubectl 參數,沒說要重新驗證
severity: minor
blocking: 否(要先能改寫 `~/.cache/lumos`,同帳號才做得到,威脅模型有限)
- 輸入:快照檔被改成 `targets[].context = "-bad"` 或帶選項的字串,或 `repo` 被改成別的路徑。
- 問題:〈範圍 2〉說「重讀同一批目標」。spec 在開子程序前才濾「不合第一批字元規則」,收工讀快照時沒說要再濾。
- 佐證:spec 自己的 S2 範例就有 `-bad` 開頭的 context。收工若直接把它放進 `--context <值>` 就是選項注入。
- 另外:收工用快照裡的 `repo` 去讀專案設定與 `_gate_of`,只驗「收工擋沒關」,沒驗 repo 是否為當前事件的 repo。
- 對固定席節點 [[Systems/hook信任邊界]]:這份設計會碰到「讀快取檔的內容當輸入」這條,要補寫收工讀快照時重驗字元規則、並先過 `_stop_dir_ok`。

5. 收據版本表的缺值是 null,快照的缺值是空字串,兩邊永遠不相等
severity: minor
blocking: 否(只影響沒有 revision 註記的 Deployment,例如 `spec.paused` 或剛建立還沒有 ReplicaSet 的,罕見)
- spec 的〈名詞〉說「沒有這個註記記空字串」。
- 現有程式:`_dv_rollout_one` 取到的是 `.get(_DV_REV_ANN)`,缺值是 None。收據寫的是 `state["revs"]`,會是 JSON null。
- 結果:補記記 `""`、收據記 null,比對「等於」永遠為假,只能放棄。
- 佐證:`file: scripts/lumos:48014-48018`。

6. 「不靠時刻」與「補記仍要 start 不早於快照時刻」互相矛盾,時鐘倒退會誤擋
severity: minor
blocking: 否(誤擋可放棄,且現有規則已有同樣曝險)
引句:「版本是否驗過改用版本表比,不靠時刻。」
- 〈做法/對收據〉卻說除了版本還要「start 時刻不早於快照時刻」。兩段對不上。
- 時鐘倒退(NTP 校時、睡眠喚醒):收據 `start_ts` 早於快照 `ts`,版本對得上仍被當成「驗收之後又部署」,訊息誤導。
- 另:現有的 `_dv_clock()` 與子程序用的時鐘來源可能不同,spec 沒說快照 `ts` 用哪個。

7. 新鉤子配舊的已安裝 lumos 時,擋下帳會整筆丟失
severity: minor
blocking: 否
- spec 只處理一個方向:「舊鉤子不帶時當 0」。
- 反方向沒處理。lumos 是安裝版,可能比鉤子舊。新鉤子多傳的參數會讓舊 lumos 的 argparse 回 2。`_record_block` 只 `mark("error", ...)`,count 也跟著不記。
- 佐證:`file: scripts/hooks/claude/deploy-verify-hook.py:1718-1735`。

8. 快照子程序的參數與寫入細節沒定義
severity: minor
blocking: 否
- 觸發只要求 `session_id` 非空字串,沒要求 `_mark_name` 不為 None。像 `"."` 這種會談編號會開子程序卻寫不了檔,也沒有存活事件記錄。
- 子程序怎麼拿到目標沒寫:父程序已讀過清單,子程序只收 {會談、回合、repo},要不要重讀清單、清單此時壞了怎麼辦,spec 沒寫。
- 前一回合較慢的子程序可能晚寫完、覆蓋掉新回合的快照(spec 自承「後寫的贏」)。寫檔前比對檔內 `prompt_id` 比現在的新或相同才寫,就能避免,spec 沒採。
- 子程序逾時後 kubectl 本身有沒有殺程序群組,spec 沒說。

## 清單外服務

9. `--workload` 邊界
severity: minor
blocking: 否
- 已核對:`_dv_parse_workloads` 會去重,`deploy/`、`deployment/`、`deployment.apps/` 都被視為同一個 Deployment。
- 重複同名、清單外剛好 10 個與 11 個,都會走對:`_WORKLOAD_MAX = 10` 用 `<=` 判,10 個可指名、11 個改說太多。
- 剩下的洞:S7 沒涵蓋「`--workload` 混了清單內與清單外」之外的組合。同時給兩個不存在的名字時,輸出只列前 5 個(`missing[:5]`),spec 沒說。
- 另外「不分兩段」要在 `two_phase` 之前判斷,而不是只在 `finish`。現行 `two_phase = bool(queues or observes)` 是對清單算的,spec 沒點出要改這一行。

## 已讀無 finding

- 〈不做〉:Deployment 刪除不補記、不看其他種類、Codex 不接、不加預算,都跟現況一致。
- 〈回退〉:兩階段撤除與現況一致。
- 〈依據來源〉與 S1、S4 到 S6、S8、S9、S11 的預期值:已讀,與前述問題無額外衝突。

## 固定席節點判定

- [[Systems/回合結束寫法檢查]]:不影響。兩支鉤子各自註冊在 `UserPromptSubmit` 並行,各寫各的快取檔。deploy-verify 不動 `stop-lint-hook.py` 與它的回合起點檔。
- [[Systems/hook信任邊界]]:有影響,見第 4 條。
- [[Systems/hook逾時預算]]:收工段的預算算式自洽,保持 15 秒設定、內層 10.5 秒、留 3 秒的預留,與 `_inner_budget` 對得上。送出提示事件的父程序不呼叫 `_inner_budget`,影響不到收工的 `_BUDGET_START`。但慢叢集下前面的目標會吃光預算,spec 已自承。

## 實務隱患類別

- 對外送出:唯讀 `get deployment`,與 spec 說法一致。
- 不可逆與金流:無,全程唯讀、不碰付款。
- 守衛面:見第 2 條。
- 效能與資源:見第 3 條。
- 併發:見第 8 條。

最嚴重 severity:major;blocking 共 3 條(第 1、2、3 條)。
