severity: major

### C1 多 namespace 的部署,擋下訊息印的驗收指令照抄會驗不了
severity: major
blocking: 是
引句:「names = list(dict.fromkeys(n for r in g["recs"] for n in (r.get("deployments") or []) if isinstance(n, str)))[:10]」
file: `scripts/hooks/claude/deploy-verify-hook.py:1606`
1. 輸入:`kubectl apply -f two.yaml`,檔裡 namespace `a` 有 Deployment `web`,namespace `b` 有 `api`。
2. 鉤子 `_emit` 對 a、b 各寫一筆待驗收,兩筆的 `deployments` 都是 `['web','api']`。名字是整條指令共用的,沒按 namespace 分。收工時 `_verify_cmds` 為 a 印出 `--namespace a --workload deployment/web --workload deployment/api`,為 b 也印兩個名字。
3. 主程式 `scripts/lumos` 的 `step_rollout`(約 48090 行)在沒有驗收清單時,只要 `--workload` 指的名字不在這個 namespace 就結束碼 2「找不到可驗的 Deployment」。所以 a 裡沒有 `api`,照抄的指令必定驗不了。`_whole` 的說明寫著「不然照抄寫出的收據不算數」,這個情況沒涵蓋到。
重現:用測試場地 `_DsLab`、`_DhLab` 的假 kubectl 跑 `fire("kubectl apply -f two.yaml")` 再收工。修前版與修後版印出的指令一樣(ns a 與 b 都帶 web 與 api)。我沒有實際跑 lumos 看結束碼 2,這一步是照 `step_rollout` 的程式讀出來的。
歸因:有證據的原有漏查;修前(`ee42076e`):印出同樣兩個 `--workload`;修後(`8ab72c29`):同樣,`_whole` 為 False 時行為沒變。

### C2 同一組超過 10 個工作負載名時,指令只帶前 10 個,收據永遠對不上
severity: minor
blocking: 否
引句:「names = list(dict.fromkeys(n for r in g["recs"] for n in (r.get("deployments") or []) if isinstance(n, str)))[:10]」
file: `scripts/hooks/claude/deploy-verify-hook.py:1606`
1. 輸入:一筆待驗收記了 11 個 Deployment 名(`d0` 到 `d10`),namespace 沒列在驗收清單裡。
2. 指令只帶 `d0` 到 `d9`,跑完收據的 `workloads` 是這 10 個。收工時 `_latest` 的 `need` 有 11 個名字,`any(n not in c["workloads"] for n in need)` 為真,收據被丟掉。
3. 照抄一次再收工仍是「沒驗」。要超過 10 個名字才會碰到,而且同一批只擋一次,所以不會無限擋,只是指令教的救法救不回。
重現:`_DsLab` 場景,`pend` 11 個名字,再用 `rcpt(workloads=` 前 10 個`)`,收工後仍判未通過(`accepted: False`),修前修後相同。
歸因:有證據的原有漏查;修前:同樣不被接受;修後:同樣不被接受。

### 檢核清單 5 條
這一席不逐條判,歸邊界與資源席。

### 圖譜固定席
附的固定席節點(`lumos-cli-read`、`guard-kill`、`bound-tests-gate`、`design-loop`、`lumos-cli-lifecycle`、`測試假綠形態`、`pitfalls-code-loop`、`hook逾時預算` 等)和這份只動鉤子檔的 diff 無關,判不影響。`code-dv-r4-lens.txt` 沒有「這次新增的殘留」段,我沒有材料可答。

### 本案特定鏡頭走查結果
- **`_whole` 與驗收指令的一致性**:我用 `_DsLab` 在修前、修後各跑 11 種組合,再送收工比對。
  - 每筆都有名字、同一目標多筆、有一筆沒名字、名字是空清單、名字不是字串、部署到全部 namespace:印出的指令與收據是否算數,兩邊一致。
  - 修前「一筆沒名字、一筆有名字」會印 `--workload`,收據又不算數,修後已修好。
  - 清單檔有列工作負載時不帶 `--workload`,收據照常算數。
  - 兩種組合不一致:超過 10 個名字(C2),以及多 namespace 共用名單(C1)。
- **子指令是變數**:`kubectl $FLAGS get pods` 與 `kubectl $ACTION top pods` 不記,後面是部署子指令、旗標值、另一個變數或什麼都沒有時記未定,和程式一致。
- **`-s`、`--server`、`--cluster`**:等號與空白兩種接法、放在子指令前或後,都記未定。同一條指令又帶 `--context` 時也記未定,ctx 欄為 None。唯讀指令不誤記,`--server-side` 不誤記。
- **超過 50 個 namespace**:51 個時整筆記成一筆 unknown,ctx 保留、ns 為 None、名字最多 50 個,收工時用 `--pending` 綁定。剛好 50 個時各記一筆。
- **eval 與殼層選項**:`bash -eo pipefail -c "$CMD"` 修前漏記,修後記未定。`eval "$(echo kubectl apply …)"` 修前漏記,修後記未定。`eval "$(minikube docker-env)"` 不誤記。
- **測試抓錯證據**:我在臨時副本的鉤子上各改壞一處,再跑 `-k t_deploy_`、`-k t_deploy_hook`,都有測試翻紅。
  - `_whole` 拿掉「有一筆沒名字」那一支:`t_deploy_stop_receipt_scope_and_listed_names` 3 條紅。
  - `_verify_cmds` 不問 `_whole`:同一支 2 條紅。
  - `_OTHER_CLUSTER_FLAGS` 那支拿掉:`t_deploy_hook_indirect_exe_is_unknown` 的 S31 4 條紅。
  - `_NS_MAX` 判斷拿掉:`t_deploy_hook_big_inputs_stay_in_budget` 逾時紅。

### 三問
1. **原問題的修復效果**:
   - claim:「一筆沒名字、一筆有名字」時印出的指令帶 `--workload`,收據不算數。
   - input / expected:`_DsLab` 兩筆待驗收,一筆名字 `a`、一筆空,按印出的指令跑完收據;期望指令不帶 `--workload`,收據算數。
   - case_source:我自己的探針,即上面抽出的 `_DsLab` 場地,載入 `ee42076e` 與 `8ab72c29` 兩份 `scripts/hooks/claude/` 檔。
   - before:修前指令印 `--workload deployment/a`,收據 `workloads=['a']`,`accepted: False`。
   - after:修後指令不帶 `--workload`,收據 `workloads=None`,`accepted: True`。
   - comparison:同一案例、同一場地,可比。
   - attribution:有證據的修復效果。
2. **修補處的正常、錯誤與相鄰路徑**:
   - 名字齊全的 named 組、清單列了工作負載的組、`all` 範圍,指令與收據在修前修後行為相同(`accepted: True`)。
   - 相鄰路徑 C1、C2 在修前修後都壞,不是修補造成。
3. **新發現的修前修後結果**:C1、C2 在修前、修後結果相同,是原有漏查。其餘走查項目沒有發現修補造成的回歸。

最高等級 major:修補本身的兩處(`_whole`、其他叢集旗標)判斷正確且有測試守著,但「多 namespace 共用名字清單」讓擋下訊息的驗收指令照抄會驗不了,是同一條「照抄收據要算數」規則下尚未涵蓋的原有缺口。
