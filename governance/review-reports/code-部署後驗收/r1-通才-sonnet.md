severity: major

### T1 同一次呼叫裡的 `export KUBECONFIG=…`、`KUBECONFIG=…;`、`kubectx` 被忽略,鉤子把錯的叢集記成確定目標
severity: major
blocking: 是
引句:「if _ENV_ASSIGN.match(w):」
file: `scripts/hooks/claude/deploy-verify-hook.py`(`_skip_prefix`、`_resolve`)
1. 輸入是 `export KUBECONFIG=/etc/prod.yaml && kubectl rollout restart deploy/x`。分號寫法 `KUBECONFIG=/etc/prod.yaml; kubectl rollout restart deploy/z` 與 `kubectx prod2 && kubectl rollout restart deploy/q` 結果一樣。
2. `_skip_prefix` 只認同一段開頭的 `KUBECONFIG=… kubectl` 與 `env KUBECONFIG=…`。`export …` 與單獨一行的賦值會變成獨立的一段,`_classify` 回 None,賦值就被丟掉。鉤子在指令跑完之後才讀本機 kubeconfig,讀到的是會談原本的預設 context 與 namespace。
3. 三種寫法都被記成 `scope:"named"`、`context:"prod-ctx"`、`namespace:"web"`,不是「未定」。這違反檔頭寫的「讀不出部署到哪裡…一律記成未定,不往寬鬆那邊猜」。真正被改的叢集沒有任何待驗收。AI 只要驗那個預設目標,收工就放行。收工擋下時印出的驗收指令也指向錯的叢集。
重現:假 kubectl 的 `config view` 固定回 `prod-ctx/web`。分別餵上面三條指令的 PostToolUse 事件後,`s2.pending.jsonl` 三筆都是 `"context": "prod-ctx", "namespace": "web", "scope": "named"`,`kubeconfig_env` 是 null。

### T2 同一次 Bash 呼叫裡對同一個目標的第二段部署,工作負載名被丟掉,收工擋只驗第一個
severity: major
blocking: 是
引句:「if key in self.seen:」
file: `scripts/hooks/claude/deploy-verify-hook.py`(`_Recorder._emit`、`_verify_cmds`)
1. 輸入是 `kubectl rollout restart deploy/x; kubectl rollout restart deploy/y`。
2. 第二段解析出的 `(ctx, ns)` 已在 `self.seen` 裡,直接 `continue`。它的 `names`(`y`)沒有併進第一筆,也沒另寫一筆。
3. 待驗收只留 `deployments:["x"]`。沒有驗收清單時,`_verify_cmds` 印出 `--workload deployment/x`,驗過這個指令得到的收據就蓋掉整個 `(ctx, ns)` 組。`y` 沒被驗,收工卻放行。
重現:餵上述事件後,`s1.pending.jsonl` 的 `deployments` 是 `["x"]`。接著 `lumos deploy-verify start --context prod-ctx --namespace web --workload deployment/x` 回 0 並寫收據。再餵 Stop 事件,鉤子沒有任何輸出,也就是放行。

### T3 收據不記驗了哪些工作負載,Stop 端只比叢集與 namespace
severity: minor
blocking: 否
引句:「data = {"repo": str(repo_root), "context": context, "namespace": namespace, "start_ts": start_ts, "written_ts": now,」
file: `scripts/lumos`(`_dv_write_receipt`)與 `scripts/hooks/claude/deploy-verify-hook.py`(`_latest`)
1. 待驗收有記 `deployments`,收據欄位只有 `checks`、`pending`,沒有驗了哪些 Deployment。
2. `_latest` 在 named 與 all 兩種組只比 `context` 與 `namespace`。
3. 部署了 `y` 之後,跑 `start … --workload deployment/x`(x 本來就健康)得到的 `ready-only` 收據,照樣清掉 `y` 的待驗收。
重現:同 T2 的後半段。只有 AI 自己改指令時才會發生,所以降為 minor。

### T4 清單裡的叢集範圍型資源(Namespace、ClusterRole、CRD)被記到會談預設 namespace
severity: minor
blocking: 否
引句:「if kind == "Deployment" and name and name not in names:」
file: `scripts/hooks/claude/deploy-verify-hook.py`(`_namespaces`)
1. 輸入是 `kubectl apply -f ns.yaml`,檔裡只有 `kind: Namespace`、`metadata.name: newns`。
2. `if not ns:` 這個分支不分資源是不是叢集範圍型,一律補成 kubeconfig 的預設 namespace。
3. 待驗收記成 `prod-ctx/web`,不是 `newns`。收工會要求驗 `web`。`web` 可能沒有 Deployment,驗收回 2,只能放棄。實際建立的 namespace 沒有被記到。
重現:`s1.pending.jsonl` 第一筆是 `"command": "kubectl apply -f ns.yaml"`,`"namespace": "web"`。

### T5 擋下訊息只列最新 5 個編號,放棄指令又只示範單一 `--pending`
severity: minor
blocking: 否
引句:「ids = "、".join(r["id"] for r in recs[-5:])」
file: `scripts/hooks/claude/deploy-verify-hook.py`(`_block_item`、`_FOOTER`)
1. 同一個目標累積超過 5 筆待驗收,例如多次部署都失敗後要放棄。
2. 訊息只印最後 5 個編號,`_FOOTER` 只示範一個 `<編號>`。照抄放棄前 5 筆後,剩下的待驗收讓 `since` 與批指紋改變,又擋一批(每回合最多三批)。
3. `--waive --context --namespace` 一次放棄整組的用法,擋下訊息裡沒提。

### T6 為了躲測試掃描,用 `next(iter(...))` 取 kubectl 子指令名,是在症狀上貼補丁
severity: minor
blocking: 否
引句:「_DV_KUBECTL_DIFF = next(iter(_DV_KUBECTL_VERBS))」
file: `scripts/lumos`
1. 註解寫明 `t_lumos_content_diffs_all_disable_external_drivers` 會把主程式裡每個直接寫成字串的 `diff` 都當成 git 取差異的呼叫。
2. 這裡的做法是讓字串不直接出現,而不是讓那道守衛認得 kubectl 的 diff。以後有人加第二個 kubectl 呼叫,又得再繞一次。
3. 同類的重複:`_Recorder._left` 與 `_record_block` 各自手算一次 `_outer_budget * _BUDGET_RATIO - 已耗時`,跟 `_inner_budget` 是三份相似的算式。

## pitfalls 檢核清單 5 條
- 第 1 條 `deploy-verify-hook.py:87`,共享狀態有沒有鎖保護:誤報。`global _BUDGET_START` 只在單程序單執行緒裡用,而且併發類在這個 repo 判範圍外。
- 第 2 條 `deploy-verify-hook.py:962`,檔案 handle 有沒有關:誤報。`_read_files` 用 `with open(f, "rb")`。
- 第 3 條 `deploy-verify-hook.py:1082`,檔案 handle 有沒有關:誤報。`_write` 用的是 `os.open`,`finally` 裡有 `os.close(fd)`。
- 第 4 條 `deploy-verify-hook.py:1186`,檔案 handle 有沒有關:誤報。`_read_text` 用 `with open`。
- 第 5 條 `scripts/lumos:47262`,檔案 handle 有沒有關:誤報。命中的是 `_dv_mgmt_get` 的 `with opener.open(req, ...)`,有 `with`。

## 圖譜鏡頭
這次沒附固定席節點,也沒有「圖譜沒有釘到節點」的備援段,所以不逐條答。我從 diff 讀到的跟既有合約相關的點如下。
- 鉤子裡逐字複本的三段(切指令、逾時預算、可信來源解析)沒有被改動,不影響 `Systems/hook信任邊界` 的逐字守衛。
- `_KNOWN_GATES` 新增 `deploy-verify` 與 `deploy-stop`,`_gate_event` 的名單檢查因此通得過。
- `enforcement_status` 新增的一列與 `_HOOK_NAME` 一致。`_hook_recent_ok` 是通用邏輯,沒有近期成功只回 stale,不影響其他列。
- `_dv_sid_name` 與 `_hookshared._mark_name` 規則一致:`[^A-Za-z0-9_.-]` 換底線、截 120 字、擋 `""`、`.`、`..`。待驗收檔名兩邊對得上。
- `merge-claude-settings.py` 的 `_equivalent` 以 matcher 加腳本檔名比對,新增的 PostToolUse、PostToolUseFailure、Stop 三筆互不衝突。`_codex_entries` 依檔名跳過這支鉤子,對 Claude 目標沒有影響。

派工詞指的鎖 `…0cd9f0caf.json.warming` 不存在(`ls` 回 No such file),沒有東西可處理。臨時目錄已用指定的那行清掉。

最高等級是 major:T1 與 T2 都重現了,AI 在同一次呼叫裡換叢集或一次部署多個 Deployment 時,收工擋會漏掉真正被改的目標。
