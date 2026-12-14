severity: major

先講結論。這份設計在多數順序下成立,但有五處照字面實作會判錯(F1 到 F5),另有五條 minor(F6 到 F10)。已讀並對照 `deploy-verify-hook.py` 的 `_fit`、`_latest`、`_problems`、`_batch_of`、`_on_stop`、`_gate_of`,以及 `scripts/lumos` 的 `cmd_deploy_verify`、`_dv_rollout_one`、`cmd_deploy_waive`、`_dv_record_stop_block`。固定席節點判「不影響」,理由在最後。

## 逐條 finding

**F1. 清單外服務的收據規則自相矛盾,待驗收名字只增不減,最終無法滿足**
- spec 段落:〈做法〉對收據第 93 行,與〈清單外服務〉收工比對第 108、111 行。
- 引句:「清單外不是空的:要一張有效的指名收據,`workloads` 涵蓋全部清單外的名字(或一張舊版整區收據)。」
- 問題:第 93 行說每個名字各自挑收據。第 108 行卻要求一張指名收據涵蓋這一組全部清單外名字,兩條不能同時成立。
  - 待驗收檔在會談內不會自己消掉,同一個 {叢集, namespace} 組的清單外名字會一路累積。
  - 例:agent 滾動發版,先後讓 worker1 到 worker12 各自換版,而且每個都驗過、各有一張指名收據。
  - 到第 11 個時,`_latest` 的涵蓋判斷(`any(n not in c["workloads"] for n in need)`)找不到一張涵蓋全部的收據。
  - 單張指名收據受 `_WORKLOAD_MAX = 10` 限制,而新規則又讓整區收據不再涵蓋清單外名字(舊版整區收據除外),所以沒有任何收據能滿足。
  - 第 111 行的出口只是印「把它們加進清單」,沒有可執行的路徑。結果是該組永遠「沒驗」,每次新變化都再擋,只能 `--waive`。
- S13 只測一個清單外名字,蓋不到這個情形。
- 佐證:``file: `scripts/hooks/claude/deploy-verify-hook.py:1537` `` 的 `_latest` 是整體涵蓋判斷。``file: `scripts/hooks/claude/deploy-verify-hook.py:591` `` 的 `_WORKLOAD_MAX = 10`。
severity: major
- blocking: 是(照字面實作後,清單外服務超過 10 個時,已驗過的部署永遠擋不掉也解不開)

**F2. 先記下再被刪除或改名的 Deployment,版本要求永遠無法滿足**
- spec 段落:第 93 行與第 58 行。
- 引句:「收據版本表缺那個名字算不等於。」
- 問題:「被刪的不算」只管比對那一刻。已經補記進待驗收檔的名字,之後在叢集上消失了,待驗收檔仍留著它。
  - 臨時的 canary 或 blue-green 版本先被補記(例如 `tmp` 版本 "1"),agent 照訊息清掉它後驗收。
  - 新收據的版本表沒有 `tmp`,依「缺名字算不等於」該組永遠「沒驗」,而且訊息還會錯印「收據驗的是舊版本」。
  - 同一個 namespace 之後任何新變化都會把這個死名字一起帶進新批次再擋一次(`since` 往前移,批指紋換新)。
  - spec 沒有「叢集上已不存在的名字從要求中剔除」的規則。
- 佐證:``file: `scripts/hooks/claude/deploy-verify-hook.py:1566` `` 的 `_problems`,`need` 取自全部 recs,待驗收檔不會過期。
severity: major
- blocking: 是(合法的刪除或改名流程會被誤擋,而且沒有機械出口)

**F3. 補記一行放不下 `_LINE_MAX`,會被靜默丟掉或變成沒有名字**
- spec 段落:第 85 行與 S12。
- 引句:「一筆最多 20 個名字,超過就拆成多筆(每筆都在一行上限內)。」
- 問題:現有一行上限 `_LINE_MAX = 3500` 位元組,Deployment 名字最長 253 字元,補記一筆還要加 `revisions`(名字再重複一次)。
  - 20 個 80 字元的名字,`deployments` 加 `revisions` 約 3.4k,再加 repo 路徑等欄位就超過 3500。
  - 共用的 `_fit` 超長時先砍 `command`,再把 `deployments` 清成 `[]`。`revisions` 沒被處理,下一輪迴圈兩個條件都不成立,回傳 None。
  - 呼叫端只記一筆 `mark("error")`,待驗收沒寫,等於變化被丟掉,沒有擋、也沒有補記。
  - 即使 `revisions` 夠小而寫成沒有名字的補記,`_whole(g)` 會變真,要求退化成任何整區收據,版本核對失效。
- S12 用 40 字元名字,測不到。
- 佐證:``file: `scripts/hooks/claude/deploy-verify-hook.py:1321` ``(`_fit`)與 ``file: `scripts/hooks/claude/deploy-verify-hook.py:615` ``。
severity: major
- blocking: 是(長名字的服務會該擋沒擋,而且是靜默的)

**F4. 基準檔只有一個 `ts`,卻讓每個目標各自保留舊資料,時間下限會比實際變化晚而誤擋**
- spec 段落:第 79 行、第 83 行、第 87 行。
- 引句:「`ts` 換成這次讀叢集開始的時刻。」
- 問題:讀不到的目標保留舊內容,但檔案層的 `ts` 照樣前進。
  - 時序:T0 讀 n2 成功,基準 a="3"。T1 n2 讀不到,舊資料保留,`ts` 變成 T1。agent 在 T0 到 T1 之間部署了 a=4 並驗過(收據 `start` 在 T0 與 T1 之間)。T2 n2 讀得到,比出 a=3 到 4,補記的 `ts` 取基準 `ts` 也就是 T1。
  - 那張版本正確的收據因為 `start` 小於 T1 被排除,擋下並逼 agent 重驗。S5 的 C 情境只驗到「補記、擋下」,沒驗收據判定。
  - 同類:`repos` 裡的 repo 暫時關掉或被前 6 個濾掉、之後又打開時,基準裡的舊資料是更早的,但 `ts` 是別的 repo 剛更新的值。
  - 還有:第 87 行沒規定「這次沒嘗試讀的目標」(清單改過、掉出前 6 個)的基準是否保留。若保留,日後重新進入前 6 個時,會拿很舊的內容比出一堆變化。
- 修法方向:`ts` 要隨目標存,每個目標記自己最後一次成功讀取的開始時刻。
severity: major
- blocking: 是(讀失敗後的合法驗收會被誤擋)

**F5. 進入條件沒查 `deploy_verify.gate`,`off` 的專案仍會連叢集**
- spec 段落:第 70 行與〈回退〉第 209 行。
- 引句:「`deploy_verify.gate` 設 `off` 整道關掉。」
- 問題:收工那支現有的 `_on_stop` 只用 `_gate_of` 過濾「已有的待驗收」。第 70 行的進入條件只看「是消費專案且清單有 `cluster_fallback: true`」,沒有 `gate`。
  - `gate=off` 的專案每次收工仍會跑 `kubectl get deployment`,仍可能觸發憑證外掛,仍每次記存活事件,還會把補記寫進待驗收檔(只是之後被過濾)。
  - `gate=warn` 時也要讀,但只該顯示不擋。這點 spec 有提(第 117 行),`off` 卻沒提。
  - 使用者為了避開瀏覽器登入而把 gate 設成 `off`,這條對應失效,和〈回退〉及〈實務隱患〉推翻既有決定那段的假設矛盾。
severity: major
- blocking: 是(宣稱的緊急出口實際關不掉叢集連線)

**F6. 「放行訊息」在現有鉤子沒有對應路徑,而且會每次收工重複**
- spec 段落:第 94 行與 S10 的 C 情境。
- 引句:「用到舊版收據放行時,放行訊息與擋下訊息都註明」
- 問題:`_on_stop` 在 `probs` 為空時直接 `return 0`,不輸出任何東西。
  - 要印放行訊息得新增輸出路徑,spec 沒說用哪個通道,也沒說何時印。
  - 待驗收檔永不消失,每次收工都重新判一遍,舊版收據放行的提示會在這個會談的每次收工重複出現,直到 7 天清理。這和「會把別支鉤子的事件往視窗外擠」同類。
severity: minor
- blocking: 否(只是噪音與規格缺口,不改判定)

**F7. 後來讀指令記的同名待驗收,蓋不掉舊的版本要求**
- spec 段落:第 92 行。
- 引句:「一組裡同一個名字有多筆叢集補記時,以 `ts` 最晚那筆的版本為準」
- 問題:只比較叢集補記之間。同一名字先有叢集補記 a="4",之後 agent 又用 `kubectl apply` 部署了 a("5"),被讀指令記成較新的待驗收(無版本)。
  - 若這次收工 a 的讀取失敗,舊要求 a="4" 仍在,正確驗過 5 的收據被判「收據驗的是舊版本」而擋下。
  - 收工讀得到時下一筆補記會補救,所以只在讀不到、目標超過 500 個或被濾出前 6 個時發生。
severity: minor
- blocking: 否

**F8. 收據只記版本不記 uid,刪掉重建會讓舊收據過關**
- spec 段落:第 34 行(版本註記)、第 37 行(收據版本表)、第 84 行(判變了)。
- 問題:補記的判變條件含 uid,但收據版本表只記版本。用 `kubectl delete` 再 `apply` 重建的 Deployment 版本常回到 "1"。
  - 視窗內若先驗過舊的那個 a("1"),重建後的 a(uid 不同、版本也是 "1")會被那張舊收據滿足。
  - 重建走腳本時讀指令層看不到,是叢集保底本該補的情形。
severity: minor
- blocking: 否(需要驗收與重建剛好同版本的窄情境)

**F9. 補記的 `kubeconfig_flag` 恆為 null,擋下訊息的驗收指令可能漏掉 `--kubeconfig`**
- spec 段落:第 85 行。
- 問題:`_verify_cmds` 取 `g["recs"][-1]` 的 `kubeconfig_flag` 與 `kubeconfig_env`。叢集補記恆在檔尾,同組若有帶 `--kubeconfig` 的讀指令待驗收,這個 flag 會被洗掉。
  - 照抄訊息驗收會打到預設叢集。叢集補記本身讀的是鉤子環境的 `KUBECONFIG`,也可能和 agent 部署時用的設定不同。
- 佐證:``file: `scripts/hooks/claude/deploy-verify-hook.py:1617` ``(`rec = g["recs"][-1]`)。
severity: minor
- blocking: 否

**F10. 第一次收工只寫基準,會讓最典型的單回合會談得不到保護;基準寫不進去時會重複補記**
- spec 段落:〈範圍〉第 2 條,及第 87 行「超過 1 MB 不寫並記存活事件」。
- 問題一:使用者只下一句「幫我部署」、agent 用腳本部署的會談,第一次收工就是部署之後,基準直接記下新版,任何變化都比不出來。
  - 〈實務隱患〉有承認「漏」,但沒說這正好是白話段要補的那個洞(包在腳本裡的部署)的主要情形。
  - 補救方向:`get` 多取 `creationTimestamp` 或 Progressing 條件的 `lastUpdateTime`,第一次收工也能跟會談開始時刻比。
- 問題二:基準寫不進去(超過 1 MB、目錄不可信)時,`ts` 與內容都不更新,下一次收工同一批變化再補記一次,待驗收檔每次收工重複長出同樣的行。批指紋因 `since` 不變而不再擋,但待驗收檔無界成長,也沒有回頭條件。
severity: minor
- blocking: 否

## 實務隱患逐類

- **對外送出**:已有說明。補一點:`cluster_fallback` 和 `contexts` 名字都來自專案自己的 `.lumos/deploy-checks.json`。剛 clone 的陌生 repo 可以自己打開叢集保底,讓鉤子用使用者的 kubeconfig 對指定 context 跑 `kubectl`(連帶觸發憑證外掛)。
  - 〈實務隱患〉「專案自己決定」的前提沒處理 repo 是否可信,現有的 `_consumer_root` 也不負責信任。
  - 這和 hook信任邊界節點的「撿到的碼要先被信任」同向,spec 沒提。
- **不可逆、金流**:同意 spec「無」,唯讀。
- **併發**:多會談共用收據,有說明。F1、F7 的累積問題在多個會談都對同一個 namespace 部署時更嚴重。
- **資源**:基準檔 1 MB 上限已寫,寫入失敗的後果見 F10。

## 固定席節點

- `Systems/hook逾時預算`:該節點的 WHY(命中時最多開幾個不連叢集的 kubectl)會被改寫成「開了叢集保底時例外」,spec 第 122 行已列同步,屬有意取代。
  - 內層需小於外層的 KEY 不破壞:截止時刻取 `min(5, 內層剩餘 − 4)`,仍在 15 秒預算內。
  - 但 F5 的 `gate=off` 路徑會多開 kubectl,與該節點「命中才開」的描述不符,需一併處理。
- `Systems/hook信任邊界`:不影響其中的 KEY 與 RULE。
  - 新增的 kubectl 子程序沿用既有的程序群組、PATH 清理、`_trusted_lumos`。
  - 模組層函式放在逐字複本區塊之外,第 134 行已寫明。
  - 前述 repo 可信度只是補充,不構成對節點宣稱行為的破壞。
- 其餘 ★INVARIANT★ 節點(`lumos-cli-lifecycle`、`canary-audit`、`design-loop`、`測試假綠形態`):不影響。這份設計不碰 re-inject sentinel、canary 記帳、處置閘與還原翻紅釘,只改收工鉤子與驗收指令。

最嚴重 severity:major;blocking 共 5 條(F1、F2、F3、F4、F5)。
