severity: minor

### C1 名字檢查的正規式用 `$` 收尾,結尾帶換行的名字會放行
severity: minor
blocking: 否
引句:「if not _DV_K8S_NAME.match(name):」
file: `scripts/lumos:47680`(`_dv_parse_workloads`;同一條正規式也用在 `cmd_deploy_verify` 的 namespace 檢查、`_dv_validate_checklist` 的名字欄位,鉤子端的 `_K8S_NAME`、`_CTX_NAME` 寫法相同)
1. 輸入:`--namespace $'ns\n'`。同樣的情形也出現在 `--context $'ctx\n'`、`--workload $'deployment/web\n'`,以及清單裡 `"deployment": "web\n"`。
2. 路徑:正規式是 `^[a-z0-9](?:[a-z0-9.-]{0,251}[a-z0-9])?$`,用 `.match`。Python 的 `$` 會在字串結尾的 `\n` 之前成立,所以 `'web\n'` 配得上。
3. 錯誤:`_DV_K8S_NAME.match("web\n")` 和 `_DV_CTX_NAME.match("ctx\n")` 都回真。這個名字真的被當成 kubectl 的參數傳出去。G1 的行為描述明寫「帶空白或換行要當場拒絕」,但 `t_deploy_verify_untrusted_names` 沒有測換行,所以測試抓不到這個縫。實際傷害不大:`-` 開頭的旗標注入已經被擋,換行只會造成名字對不上。
重現:用假 kubectl 記參數。`deploy-verify start --context ctx --namespace $'ns\n' --repo <repo>` 結束碼 2,但 kubectl 已被呼叫,收到 `-n ns<換行>`。把 `$` 改成 `\Z` 或用 `fullmatch` 就會拒絕。
歸因:有證據的原有漏查。修前(69c49875)與修後(186c89ca)都放行並呼叫 kubectl,輸出相同;這是修補沒補完整,不是修補造成的回歸。

### C2 掛斷訊號處理器蓋掉「忽略掛斷」的設定,nohup 風格的長跑會被殺
severity: minor
blocking: 否
引句:「old_hup = signal.signal(signal.SIGHUP, on_term)」
file: `scripts/lumos:47486`
1. 輸入:用 `nohup`,或是父程序先把 SIGHUP 設成 SIG_IGN,再跑 `lumos deploy-verify finish ...`。跑到一半收到 SIGHUP。
2. 路徑:`cmd_deploy_verify` 一律裝上 `on_term`,沒有先看原本的 SIGHUP 是不是 SIG_IGN。
3. 錯誤:處理器丟出 `SystemExit(143)`,驗收中斷、不寫收據。修前這個程序會照常跑完。
重現:用 Python 起子程序,`preexec_fn` 設 `SIGHUP=SIG_IGN`,假 kubectl 睡 4 秒,1.5 秒後送 HUP。
- 修後:`rc 143`,輸出空。
- 修前(`lumos_before.py`):`rc 2`,正常跑完並印出「找不到可驗的 Deployment」。
歸因:有證據的修復回歸。修前:rc 2、跑完;修後:rc 143。

### C3 `--workload` 指了多個名字、只有一部分存在時,不存在的被悄悄丟掉,仍然結束碼 0
severity: minor
blocking: 否
引句:「state["only"] = wanted if only else None」
file: `scripts/lumos:47520`
1. 輸入:`--workload deployment/a --workload deployment/typo`,叢集裡只有 `a`。
2. 路徑:`wanted = [n for n in only if n in deps]` 把 `typo` 濾掉。只有 `wanted` 全空才報「找不到可驗的 Deployment」。
3. 錯誤:結束碼 0,印「只驗就緒」,完全沒提 `typo` 沒驗。收據的 `workloads` 現在是 `["a"]`,所以收工鉤子遇到 `typo` 的待驗收仍會擋,實際傷害有限。但清單模式下缺 Deployment 是結束碼 1(`清單宣告的 … 不存在`),指令列模式沒有對應處理,兩邊不一致。
重現:假 kubectl 只回 Deployment `a`。修前跑完 rc=0、收據沒有 `workloads` 欄;修後 rc=0、收據 `"workloads": ["a"]`,兩版都沒有提到 `typo`。
歸因:有證據的原有漏查。修前與修後都是 rc=0 且不提 `typo`。

## 檢核清單
主程式只有一條:`scripts/lumos:47841` 的 open() 問檔案 handle。判誤報。

- 該行是 `_dv_*` 區塊之外的既有程式碼。
- `_dv_mgmt_get` 現在是 `with opener.open(...)` 之後才讀,資源有釋放。
- `HTTPError` 沒有明確 close,但它沒有佔著有意義的資源。

鉤子端三條(併發、open)不在我這包範圍,不判。

## 圖譜鏡頭
本席沒有收到固定席節點(LUMOS-LENS 鏡頭計算超時)。主程式這包的改動符合部署後驗收的唯讀合約:所有 kubectl 呼叫仍是 get/diff,只加了名字驗證。我沒有材料逐條判其他節點。

## 本案特定鏡頭
- **名字驗證**:除了 C1 的結尾換行,不會把 `-` 開頭的字串放過去。`type/名字` 的寫法也沒有改變 `notfound` 的判斷:NotFound 訊息照舊含 `NotFound`。
- **step_hpa 拆分**:行為不變。名字先驗再組指令,驗不過回 2;拆出前後的 kubectl 呼叫順序與分類相同。
- **管理介面回應壞掉**:IncompleteRead、過大的回應、深層巢狀 JSON 都落到分類 "fail",也就是結束碼 2。我把 `HTTPException`、`RecursionError`、4MB 上限三處各改壞一次,`t_deploy_verify_mgmt_broken_response` 都會紅。
- **收據 workloads 與鉤子對法**:`_latest` 對 `workloads is not None` 的收據才比名字,舊收據沒有這欄就當作涵蓋全部。這是向前相容的安全方向。我把 `workloads=state["only"]` 改成 None,對應測試會紅。
- **`_dv_drift` 的名字還原**:`apps.v1.Deployment.ns.web.api` 現在還原成 `deployment/web.api`。我把 `parts[ki+2:]` 的接回改壞,測試會紅。
- **角色卡**:
  - `be-api-compat`:收據只新增欄位,舊讀取端忽略;清單格式錯誤的輸出改走 stderr,收工鉤子沒有讀它。不受影響。
  - `be-authz`:本機工具、沒有端點,不適用。

## 三問
1. **原問題的修復效果有何證據**:
   - 旗標注入、管理介面斷線與過大回應、深層巢狀清單、掛斷訊號收掉 port-forward、drift 的帶點名字,各有對應測試。
   - 我在修後版本把對應程式行改壞,測試分別變紅:`m_hup`、`m_http`、`m_max`、`m_rec`、`m_only`、`m_dots`、`m_hpa`。
   - 修前沒有這些檢查,不能拿修前跑同一題。
2. **正常、錯誤與相鄰路徑是否仍成立**:大多成立,但有兩處例外。C2 是明確回歸(nohup 風格的長跑被殺)。C1 是修補沒補完整(結尾換行放行)。
3. **同一案例修前修後**:
   - C1:修前和修後都放行,kubectl 都收到 `-n ns<換行>`,結束碼都是 2。
   - C2:修前 rc 2(跑完),修後 rc 143。
   - C3:修前和修後都是 rc 0,且不提 `typo`。

最高等級是 minor:修補在主程式上大致守得住,只剩一個換行縫、一個掛斷處理的小回歸和一個原本就有的小缺口。
