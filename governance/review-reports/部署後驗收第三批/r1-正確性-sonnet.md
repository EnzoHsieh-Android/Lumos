severity: major

審查對象:`部署後驗收第三批_計劃`(凍結提交 edcf7002)。已核對交叉引用,計劃連到的四篇 Systems 筆記與前兩批計劃都存在。以下 finding 都對照了 `scripts/hooks/claude/deploy-verify-hook.py` 的 `_problems`、`_latest`、`_batch_of`、`_claim`、`_fit` 與 `scripts/lumos` 的 `cmd_deploy_verify`。

## 逐節

- 名詞、範圍、不做、回退、依據來源:已讀,無 finding。
- 做法〈回合開始:快照〉:無 finding。「回合編號變成插話時快照基準後移」只是 ⚠ 存疑,見 5。
- 做法〈收工〉、〈清單外服務〉、〈帳〉:有 finding 1 到 4。
- 驗收條款與預期值表:有 finding 6。

## Finding

1. **叢集補記的批指紋看不出同回合的新變化,補記後被放行(該擋沒擋)**
   - spec 段落:〈收工〉「同一批只擋一次的規則不變…叢集補記的 `ts` 固定為快照時刻,同回合重複收工指紋穩定」
   - 引句:「批指紋含每組的最晚 `ts` 與狀態,叢集補記的 `ts` 固定為快照時刻,同回合重複收工指紋穩定」
   - 重現:
     - 同回合收工第一次,c1/dev 因 a 版本變了被擋,指紋是 `[repo, c1, dev, since=快照ts, 沒驗]`。
     - agent 放棄那筆(或另驗過後)再用腳本部署 b 或 a 的下一版。
     - 第二次收工補記新一筆。群組鍵相同、`since` 仍是快照 ts、狀態仍是「沒驗」,`_batch_of` 算出同一個指紋。
     - `_claim` 檢查「這個會談擋過同一批(不管哪一回合)」,回 None,只印 systemMessage,不擋。
   - 壞在哪:`_batch_of` 的輸入只有 repo、context、namespace、`since`、`result`,不含 Deployment 名或版本。讀指令記的待驗收每次 `ts` 都變,所以沒有這個洞;叢集補記把 `ts` 釘死,指紋反而失去分辨力。
   - 佐證:file: `scripts/hooks/claude/deploy-verify-hook.py:1593`,`_batch_of` 只用 `g["since"]` 與 `g["result"]`。file: `scripts/hooks/claude/deploy-verify-hook.py:1706`,`_claim` 以批指紋比對。
severity: major
   - blocking: 是,同回合第二次部署在叢集補記路徑上不被擋,違反保底的目的。

2. **同一目標疊多筆叢集補記,同一個名字版本不同時,沒有任何一張收據能同時對上**
   - spec 段落:〈收工〉「去重」與「對收據」
   - 引句:「還要那張收據的版本表裡,這筆每個名字的版本都等於補記記下的版本」
   - 重現:
     - 收工第一次補記 `{a:"4"}`。
     - agent 又部署,a 變 "5"。
     - 第二次收工的 `cluster_key` 是對「現在整批變化」算的,指紋不同,於是補第二筆 `{a:"5"}`,舊的那筆不會消失。
     - 兩筆都被 `_problems` 併進同一個 `(repo, ctx, ns)` 組,而「每筆版本都等於」只有一個 a。"4" 與 "5" 不可能同時為真。
   - 壞在哪:spec 沒說舊的、已被超越的補記要不要參與比對。照字面實作,這一組永遠「沒驗」,出口只剩放棄。放棄前再被 finding 1 的指紋吞掉時,結果是不一致地放行。
   - 佐證:file: `scripts/hooks/claude/deploy-verify-hook.py:1566`,`_problems` 以 `max ts` 與整組 `recs` 合併判斷,沒有版本維度。
severity: major
   - blocking: 是,該擋的出口卡死或隨機放行,兩種結果都是判錯。

3. **清單內外混合的叢集補記,兩張收據各只涵蓋一半名字,版本表要求「每個名字」,永遠湊不齊**
   - spec 段落:〈對收據〉與〈清單外服務〉收工比對
   - 引句:「兩張都要時兩張都得通過或只驗就緒;狀態取「沒驗」優先於「沒過」」
   - 重現:
     - 清單 c1/dev 的 workloads 只有 api。
     - 收工時 api 與 worker 版本都變了,補記成一筆 `deployments:[api,worker]`、`revisions:{api,worker}`。
     - 比對時整區收據對清單內的 api,指名收據對清單外的 worker。
     - 整區收據(照清單驗)的版本表只含清單宣告的 Deployment,即 `{api}`。指名收據只含 `{worker}`。
     - 「這筆每個名字的版本都等於」套在任何一張收據上都不成立,因為各缺一個名字。
   - 壞在哪:spec 只對 `need` 名單說了要分內外,沒說版本檢查也要分。S10 與預期值表只測單一名字的情形。這類「清單有列 + 清單外也變」的混合,是第三批新增目標的主要情境。
   - 佐證:file: `scripts/lumos:48711`,清單有宣告時 `wanted` 只取宣告的 Deployment,所以 `revisions` 照清單驗時只含宣告名。
severity: major
   - blocking: 是,必然誤擋,出口只剩放棄。

4. **叢集補記一行放不下時整筆被丟掉,大規模部署變成沒被擋**
   - spec 段落:〈收工〉補記與抽共用寫檔函式
   - 引句:「寫檔把現在寫待驗收那段(序列化、截長、附加寫入)抽成模組層函式,讀指令那邊與這裡共用」
   - 重現:
     - 一次整個 namespace 的 helm 升級,變了 80 個 Deployment。
     - 補記一筆帶 `deployments`(上限 50)與 `revisions`(spec 沒設上限,每個名字約 40 位元組以上)。
     - `_LINE_MAX` 是 3500 位元組,現有 `_fit` 只會截 `command` 與清掉 `deployments`,不會動 `revisions`。
     - `_fit` 最後回 None,「待驗收一行超過上限,沒寫」,這個目標的變化就整筆消失。
   - 另一邊:若只是 `deployments` 被清掉,記錄剩 `truncated` 與 `revisions`,`_whole(g)` 變成需要整區收據,而 `revisions` 裡的名字比 `deployments` 多,兩個欄位不一致。
   - 佐證:file: `scripts/hooks/claude/deploy-verify-hook.py:1321`,`_fit` 的截法不含 `revisions`。file: `scripts/hooks/claude/deploy-verify-hook.py:1295`,`names[:50]`。
severity: major
   - blocking: 是,變化最大的那種部署反而 fail-open,而且沒記存活事件。

5. **補記記錄缺欄位定義、`stale` 提示與回合編號插話(minor)**
   - spec 段落:〈收工〉補記欄位、〈回合開始〉
   - 引句:「`scope: named`、`deployments` 是變了的名字、`revisions` 是 `{名字: 收工時讀到的版本註記}`」
   - 問題:
     - 補記欄位清單沒有 `id`、`repo`、`context`、`namespace`。`_read_pending` 要 `id`、`repo`、`ts`,`_problems` 要 `context`、`namespace`,缺了就被丟或被當「未定」。
     - 補記的 `ts` 取快照時刻,`g["stale"]` 會把上一回合的舊收據(`start_ts` 早於快照)判成「驗收之後又部署了」,擋下訊息多一行誤導。
     - ⚠ 若使用者在回合中插話、Claude Code 為插話另給 `prompt_id` 並再觸發 UserPromptSubmit,快照被覆蓋、基準後移,插話之前的部署被漏掉,而 spec 只寫了漏的原因是「搶在快照前」。我沒能驗證 Claude Code 對插話的行為,所以標 ⚠。
   - 佐證:file: `scripts/hooks/claude/deploy-verify-hook.py:1462`,`_read_pending` 要求 `id`、`repo`、`ts`。file: `scripts/hooks/claude/deploy-verify-hook.py:1566`,`_problems` 的 `stale` 判斷。
severity: minor
   - blocking: 否,補欄位與訊息誤導都屬可補正。

6. **預期值表沒覆蓋上面 1 到 3 的組合(minor)**
   - spec 段落:〈預期值表〉S3、S6、S8、S10
   - 引句:「A:同 S3 A 收工被擋;B:同 S6 對補記那筆放棄」
   - 問題:
     - S6 只測「同變化重複收工」與「放棄後」,沒有同回合第二次不同變化。
     - S8 只測讀指令記的清單外名字,S10 只測單名字。清單內外混合加叢集補記、版本表照清單驗,表裡沒有任何一列。
     - 結果是 finding 1 到 3 不會被這份 spec 自己的測試抓到。
severity: minor
   - blocking: 否,補預期值列即可。

## 實務隱患逐類

- 對外送出:已讀,唯讀 `kubectl get deployment`,無新增外送面。
- 不可逆與金流:無,全程唯讀、不碰付款。
- 守衛面與誤判風險:有,見 finding 1 到 4。擋下觸發面變大,而該擋沒擋與永遠擋不放兩邊都有出口問題。
- 效能與資源:已讀,收工單次 3 秒加 10.5 秒內層預算算得通,無 finding。補記一行上限見 finding 4。
- 併發與時鐘:已讀,回合編號對不上就跳過、版本改用版本表比,方向對。只剩 finding 5 的 ⚠。

最嚴重 severity:major。blocking 共 4 條(finding 1、2、3、4)。
