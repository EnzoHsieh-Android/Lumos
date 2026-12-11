severity: major

### G1 「唯讀子指令清單」沒有任何測試守:拿掉照綠,而且會多記未定
severity: major
blocking: 是
引句:「("用管線裝 helm", "curl -fsSL https://get.helm.sh/install.sh | bash", []),」
file: `scripts/test_lumos.py`(`t_deploy_hook_indirect_exe_is_unknown` 的案例表);被保護的實作在 `scripts/hooks/claude/deploy-verify-hook.py` 的 `_classify` 末段,即 `return _UNKNOWN_SEG if sub not in _READONLY_SUBS[exe] and any(...) else None`。
1. 輸入:`kubectl -n dev wait --for delete pod/x --timeout=60s`,或 `kubectl -n dev get cm apply`。
2. 走到 `_classify`:子指令 `wait`、`get` 不在部署字表,位置參數裡有 `delete`、`apply` 字樣。
3. 壞在哪:`_READONLY_SUBS` 是修補新增的,修前版本沒有這個名字,記載它存在的就是筆記 WHY 的「代價」那句。我把那個 `sub not in _READONLY_SUBS[exe] and` 條件拿掉,`-k t_deploy_hook_` 整組 167 項全綠。我把兩個案例補進案例表後,拿掉條件才紅:兩個都被記成未定,也就是收工時會多擋。
重現:
- 改壞:把上述回傳句改成 `return _UNKNOWN_SEG if any(x in _DEPLOY_WORDS[exe] for x in pos) else None`。
- 指令:`python3.14 scripts/test_lumos.py -k t_deploy_hook_`
- 輸出:`167 passed, 0 failed`
- 補兩案例後:`✗ S31 PROBE 等刪除完成 ... → [(None, None, 'unknown')]`、`28 passed, 2 failed`。對照組(不改壞)是 `30 passed, 0 failed`。
歸因:有證據的修復回歸(測試缺口隨修補新增);修前:`git show 69c49875:scripts/hooks/claude/deploy-verify-hook.py | grep -c _READONLY_SUBS` 為 0,沒有這個機制;修後:同指令為 2,測試照綠。

### G2 總時限那段測試是另一道守衛在代打,`min(逾時, 剩餘)` 拿掉照綠
severity: minor
blocking: 否
引句:「check("每個查詢都慢、總時限用完 → 結束碼 2、說是超過總時限、不寫收據、有跑過查詢但沒有拖過總時限",」
file: `scripts/test_lumos.py`(`t_deploy_verify_result_priority_and_edges` 的總時限段);實作在 `scripts/lumos` 的 `_DvRun.kubectl`
1. 輸入:`_DV_TOTAL=8`、每個 `get` 睡 1.6 秒。
2. 實際停下的地方:測試只開了 2 個 kubectl 就在 `run.forward` 的「kubectl port-forward:超過總時限,沒跑」中止。`_DvRun.kubectl` 自己的 `left() < _DV_MIN_LEFT` 守衛根本沒走到。
3. 壞在哪:這違反測試品質第 4 條(不能讓另一道守衛代打)。我把 `_DvRun.kubectl` 那個守衛改成 `if False:`,這支測試仍全綠,`-k t_deploy_` 整組只有既有的 `t_deploy_verify_error_classes` 紅。把 `timeout=min(_DV_CALL_TIMEOUT, self.left())` 改成 `timeout=_DV_CALL_TIMEOUT`,這支和 `error_classes` 都綠(`11 passed, 0 failed`),沒有任何測試守這個 `min`。
重現:加除錯輸出後印出 `DBG 2 3.5 2 驗不了:kubectl port-forward:超過總時限,沒跑`,calls=2。
歸因:有證據的原有漏查(`min(...)` 在修前版本 `scripts/lumos` 就有,新測試想補這個缺口沒補到);修前:原有測試沒守它;修後:新測試也沒守。

### G3 管理介面回應是極深巢狀 JSON 時沒有測試守「驗不了」
severity: minor
blocking: 否
引句:「lab.queues["orders"] = {"name": "orders", "pad": "x" * (5 * 1024 * 1024)}」
file: `scripts/test_lumos.py`(`t_deploy_verify_mgmt_broken_response`);實作在 `scripts/lumos` 的 `_dv_mgmt_get`
1. 輸入:管理介面回 30 萬層 `[` 的 JSON(約 300KB,沒超過 4MB 上限)。
2. 筆記 PITFALL 寫「連同回應過大、巢狀過深一起歸到驗不了」,測試只測了「清單」巢狀,沒測「管理介面回應」巢狀。
3. 壞在哪:把 `_dv_mgmt_get` 的 `except` 拿掉 `RecursionError`,`-k t_deploy_verify_mgmt_broken_response` 仍是 `5 passed, 0 failed`。補一個 30 萬層回應的案例後,拿掉的版本會丟出 `RecursionError('Stack overflow ...')`,實作原版本則沒事。清單巢狀那段拿掉 `_dv_load_checklist` 的 `RecursionError` 則會紅,所以只有回應這條沒守。
歸因:有證據的修復回歸(修補新加的 `RecursionError`,測試漏它);修前:修前版本沒有 `RecursionError` 處理;修後:測試照綠。

### G4 筆記沒跟上修補:收據多記工作負載、擋 SIGHUP、四個新行為沒有條款
severity: minor
blocking: 否
引句:「- 收據與基準寫在使用者家目錄的快取裡,不寫進專案;只記 repo 根、叢集代號、命名空間與時刻,不綁會談。」
file: `docs/lumos-toolchain-knowledge/Systems/部署後驗收.md`(收據那節,為 `r2-repair-docs.patch` 的上下文行)
1. 修補後收據多記一個 `workloads` 欄位(`_dv_write_receipt(... workloads=state["only"])`),收工時 `_latest` 也要求涵蓋 `need`。這句仍寫「只記…」。「每組找一張算數的收據(同一個 repo、start 不早於…、目標相同…)」那行也沒提要涵蓋工作負載。
2. 計劃的 S21 條款與預期值只寫 SIGTERM,測試與程式已經多收 SIGHUP。
3. S9、S10、S20、S31 的條款文字與預期值表沒有更新:新增的名字驗證、換叢集記未定、變數或 helm 外掛記未定、收據涵蓋工作負載,這四項沒有條款或預期值列。新測試都只靠 Systems 的 WHY/PITFALL 綁定,沒綁到條款。
4. 照這些筆記操作不會做出錯的動作,只是描述不完整,所以是 minor。
歸因:有證據的修復回歸(修補改了行為,筆記沒同步);修前:修前筆記也是這樣寫,當時行為與描述一致;修後:行為變了,描述沒變。

## 檢核清單 5 條
這席不用逐條判,依派工詞略過。

## 圖譜固定席
派工詞說這次鏡頭計算超時,沒附固定席筆記,也沒有「這次新增的殘留」段,所以沒有材料可逐條答。我自己對照的結果:
- `Systems/部署後驗收` 的 WHY/PITFALL 摘要行格式都齊:WHY 有 `[出處:]` `[因:]`;PITFALL 有 `[出處:]` `[根因:]` 與 `[test:]`。
- 所有綁定的測試名都在 `scripts/test_lumos.py` 裡,實跑也都有對應的紅綠:`t_deploy_verify_untrusted_names`、`t_deploy_verify_mgmt_broken_response`、`t_deploy_hook_indirect_exe_is_unknown`、`t_deploy_hook_retarget_and_same_target`、`t_deploy_hook_kustomize_timeout_kills_children`、`t_deploy_stop_reads_tail_and_receipts_by_repo`、`t_lumos_content_diffs_all_disable_external_drivers`。
- `[[Issues/防護掃描把字典鍵diff當成git取差異呼叫]]` 存在,內容支持 WHY 說的「字典鍵是守衛明訂的排除」,程式裡 `_DV_KUBECTL_VERBS = {"diff": ...}` 也對得上。
- FACT 說「只有這支鉤子用 `systemMessage`」,grep 全 `scripts/` 確認屬實。
- S28 預期值改成「B 共 5 筆」,跟既有測試 `t_deploy_stop_release_tells_user` 的 `"5 筆" in msg` 一致,修前修後都是這個值。

## 三問

**1. 原問題的修復效果有何行為證據?**
- 方法:把實作檔複製到臨時目錄改壞一處再跑 `-k` 子集。
- 結果:新增測試大多抓得到。以下改壞各讓對應測試紅:
  - 名字驗證:規則放行開頭的 `-`、HPA 名稱驗證拿掉、叢集代號驗證拿掉、`get hpa` 改成分開兩個參數。
  - 管理介面:`HTTPException` 拿掉、4MB 上限拿掉。
  - 結果優先序:合成順序換、只有一邊倒退算倒退。
  - 時限與擁有者:`uid` 比對拿掉。
  - 閒置佇列與積壓:最少副本 0 的例外拿掉、1 筆積壓門檻改成大於 1。
  - 放棄理由:長度邊界差一。
  - 鉤子與收據讀取:換叢集偵測關掉、同目標新名字判斷、收據涵蓋工作負載、程序群組收掉、讀檔尾、別的 repo 的收據、收據欄位型別、編號列「等 N 筆」、`config view` 不算換叢集、非字面執行檔判斷、殼層標準輸入判斷、印出類指令排除、叢集級資源、CRLF、`-f` 黏寫、具名管道、2000 個子資料夾上限。
  - SIGHUP:拿掉 handler,`port-forward` 殘留,測試紅。
- 沒守住的是 G1、G2、G3 那三處。
- 每例都在修後版本(`186c89ca` 的 `scripts/`)上做,不是修前版本。修前版本我沒另外跑,因為這幾個機制在修前不存在,原測試本身就不存在。

**2. 修補處的正常、錯誤與相鄰呼叫路徑是否仍成立?**
- 既有測試 `t_deploy_hook_records_deploy_not_dryrun` 改了期望:舊的「同呼叫兩段都到 dev 只記一筆」拆成「沒新名字記一筆」與「有新 Deployment 名記兩筆」。
- 舊的去重行為仍被守:把去重整個關掉(`if False:`),新案例 `apply ... && delete pod p1` 紅,原因是記了兩筆。
- 既有測試 `t_deploy_verify_port_forward_lifecycle` 的 SIGTERM 情境保留,另加 SIGHUP。
- 假 kubectl 與假管理介面的形狀是簡化版:`get -o name` 回 JSON 而不是 `horizontalpodautoscaler.autoscaling/名`,NotFound 訊息不是真的 `scaledobjects.keda.sh "x" not found`。因為實作只看 `NotFound` 字樣與 `ok`,所以沒有造成漏測。

**3. 新發現的同一案例在修前、修後各是什麼結果?**
- G1:修前沒有 `_READONLY_SUBS`,`kubectl -n dev wait --for delete pod/x` 不會被記未定。修後原版同樣不記;把該機制拿掉的版本才會記未定,而測試全綠。
- G2、G3:修前修後都沒有對應的案例,所以修前沒有可比較的紅綠。
- G4:純文件,修前後的差別就是上面那句描述沒變。

整體:有 1 個 major(G1,新增的唯讀子指令排除沒有測試守)和 3 個 minor。
