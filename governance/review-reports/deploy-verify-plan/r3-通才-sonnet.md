severity: major

本報告用三種方式核對:兩遍走查(佇列名打錯加 KEDA 擴容的事故、日常使用)、spec 內部交叉引用,以及對 repo 程式碼的查證。查證到的程式碼事實:`scripts/hooks/claude/stop-lint-hook.py` 裡確有 `_outer_budget`、`_inner_budget`、`stop-block` 佔名額和 prompt_id 去重;`scripts/hooks/claude/bypass-ask-hook.py:329` 有 `_Normalizer`;`scripts/lumos:18722` 有 `_KNOWN_GATES`。`scripts/` 底下沒有任何 `PostToolUseFailure` 字樣,這是 spec 說的新事件。

## 走查一:佇列名打錯、KEDA 擴容中的升級事故

1. 下 `kubectl set image` 後,鉤子記一筆待驗收,時刻為 T1。
2. 收工被擋,agent 跑 `start`。`start` 記下基準後以結束碼 3 結束,這是正常路徑,收據不寫。
3. KEDA 在觀察期間擴容。
4. `finish` 判出 S1,寫沒過收據,批指紋改變,第二批再擋。
5. 之後同批放行,並用 `systemMessage` 把「沒過」顯示給使用者。

主線走得通,AKS 實測也支撐。下面逐條列出銜接壞掉的地方。

**Finding 1:`start` 與 `finish` 之間的輔助指令讓收據作廢,沒有任何提示**
- 位置:〈收工擋怎麼接〉「收工時」一般組、〈驗收指令怎麼判〉流量提示、S11、S19
- 問題:
  - 部署指令清單包含 `run`、`create`、`delete`、`label`、`annotate`、`scale`。非正式環境的流量提示叫 agent「送一筆測試訊息再跑 finish」,而用臨時 pod 或 Job 送訊息(`kubectl run`、`kubectl create job`),或順手 `kubectl delete pod`,都會記新的待驗收,時刻 T2 大於 `start` 時刻 S。
  - 這些指令不改 Deployment 範本,revision 不變,所以 S19 的版本檢查放行。`finish` 以結束碼 0 結束並寫通過收據,收據的 `start` 時刻仍是 S。
  - 通過條件要求 S 不早於組內最新待驗收時刻,所以這張收據無效。收工鉤子照擋,而且 `finish` 沒有任何訊息告訴 agent 這張收據作廢了。
  - 擋下訊息只印「沒驗」的 `start`/`finish` 兩行。agent 重跑 `start` 後再送測試訊息,又觸發一次,形成迴圈。S11 D 只涵蓋沒有新收據的情形,沒涵蓋 `finish` 剛通過卻無效。
- 重現:非正式環境、有佇列。依序執行 `kubectl set image …`、`lumos deploy-verify start`、`kubectl run probe --rm -- publish …`、`lumos deploy-verify finish`。`finish` 回 0,收工仍被擋。
- 引句:「有效收據指 `start` 時刻不早於組內最新待驗收時刻的那些。」
severity: major
- blocking: 是。照字面實作,spec 自己建議的測試訊息流程在某些送法下永遠過不了閘。

**Finding 2:純標籤、純註記、縮到 0 副本、刪除、解除安裝也走完整驗收,而且只能判沒過**
- 位置:名詞〈部署指令〉、〈不做〉、S8、S3
- 問題(日常可用性,對應 label 與沒寫清單兩個情境):
  - 只改一個 label 或 annotation 的部署(`kubectl label deploy/x tier=y`、`annotate`)不改範本、不換 Pod,但仍記待驗收並要求 `start`、等 60 秒、`finish`。
  - 正式環境流量稀疏時,`finish` 判出「觀察期間沒有流量」,結束碼 1,寫沒過收據,並印正式環境那句「不要自己退版,先問人」。這個部署沒有任何東西可退。
  - 正式環境的放棄指令要求寫「人怎麼說」,所以 agent 被迫停下來問人,只為了一個 label。
  - 刻意的拆除也一樣。`scale --replicas=0`、`delete deploy`、`helm uninstall` 對有清單的目標,不是宣告的工作負載 NotFound 判沒過,就是縮到 0 後送入大於 0 而處理等於 0 判沒過。使用者明明要求拆除,驗收卻只能判沒過。
  - `kubectl label node`、`kubectl run` 等也一樣被當成應用部署。
  - 這種指令沒有 `-n` 時取 context 預設 namespace(`default`)。spec 沒定義該 namespace 沒有任何工作負載時「只驗就緒」是通過還是沒過。
- 重現:正式環境、清單有 `queues`、無即時流量,執行 `kubectl label deploy/order-worker owner=team-a -n prod`。
- 引句:「改節點或除錯用的 `drain`、`cordon`、`uncordon`、`taint`、`debug`、`cp`、`certificate approve|deny` 不算部署指令」
severity: major
- blocking: 是。常見操作會被判沒過、再叫 agent 去問人,正是「誤擋到只能放棄」的路徑。

**Finding 3:「排不進節點超過 5 分鐘」的判卡住沒綁新版本,擴容後的 Pod 會讓健康的部署判沒過**
- 位置:〈驗收指令怎麼判〉部署完成列、S5 H
- 問題:
  - 判卡住用的是工作負載選擇器選到的任何 Pod 的 PodScheduled=False 且 Unschedulable 超過 5 分鐘,沒限定是新版 ReplicaSet 的 Pod。
  - 有 KEDA 且節點池達上限時(aks-escapes.md 第 1 點的場景),上一波擴容留下的 Pending Pod 會讓每一次後續驗收都判卡住、寫沒過收據。正式環境再加印「不要自己退版」。
  - 退版救不了容量問題,agent 只剩放棄一條路。事故當下堆積導致的擴容就是這個條件。
- 重現:節點池已達上限、KEDA 擴到 8 副本、4 個 Pod 排不進節點已超過 6 分鐘,之後用健康的新映像檔升級。`start` 以結束碼 1 結束。
- 引句:「選到的 Pod 排不進節點(PodScheduled 條件為 False、原因 Unschedulable)已超過 5 分鐘」
severity: major
- blocking: 是。有自動擴展的叢集一碰容量上限,驗收就永遠不能反映新版本好壞。

**Finding 4:部署完成(結束碼 3)與沒過(結束碼 1)的合併規則自相矛盾,事故可能被顯示成「沒驗」**
- 位置:〈驗收指令怎麼判〉部署完成列、範圍 1、S5、S27
- 問題:
  - 表格與 S5 寫「還在進行(結束碼 3,不記基準也不寫收據)」。範圍 1 與 S27 另寫多項檢查取 1 > 2 > 3 > 0。
  - 沒說清楚 3 是早退,還是等全部檢查跑完才合併。若 3 早退,S1 就跑不到。
  - 事故當下佇列持續堆積,KEDA 每約 30 秒加 Pod。`finish` 落在「`updatedReplicas` 小於 `spec.replicas`」或「`availableReplicas` 小於 `updatedReplicas`」的短暫窗口,機率不低。
  - 若實作成早退,`finish` 回 3、不寫收據,收工放行時 `systemMessage` 顯示「沒驗」而非「沒過」,事故被說成沒驗完。
  - S19 H 只測了擴容後 `spec.replicas` 已追上的穩定情形,沒測擴容進行中。
- ⚠ 判不準:spec 沒說哪一種,兩種字面讀法都成立。
- 重現:觀察期間 `spec.replicas` 4→5,`finish` 當下 `updatedReplicas=4`,同時 orders 送入 +40、處理 +0。
- 引句:「多項檢查各有結果時取 1 > 2 > 3 > 0 的第一個」
severity: major
- blocking: 是。事故路徑的判定結果取決於一個沒寫清楚的順序。

**Finding 5:子代理的會談編號只留到 2027-01-31 才查,而事故本身很可能就是子代理幹的**
- 位置:〈做法〉第二條 REVISIT、〈收工擋怎麼接〉「子代理執行的部署指令…」
- 問題:
  - 待驗收檔以鉤子事件的 `session_id` 命名,收據以 Bash 環境變數 `CLAUDE_CODE_SESSION_ID` 命名。spec 自己承認事件的 `session_id` 在子代理裡是不是同一個值,官方文件沒寫。
  - 實驗裡的 Haiku 就是由上層派出去部署的。如果子代理事件的 `session_id` 不同,待驗收就寫進孤立的檔,主會談收工時永遠找不到,事故被靜默放行。
  - 驗證被排到出貨之後七週,而核對只需派一個子代理印一次事件。
  - 另外,子代理結束事件沒註冊,所以不論這點對錯,子代理自己收尾時都不擋。
- ⚠ 無法在本機驗證 Claude Code 對子代理事件帶的欄位。
- 引句:「鉤子事件裡的 session_id 在子代理是不是同一個值,官方文件沒寫」
severity: major
- blocking: 是。核心保證(下過部署就擋)在最可能的使用形態上未驗證。

**Finding 6:成功路徑的 `start` 以結束碼 3 結束,會斷掉 `&&` 串接並被工具標成失敗**
- 位置:〈驗收指令怎麼判〉第二個要點、S19 B
- 問題:
  - 有佇列時 `start` 正常結束卻回 3。`start && sleep 60 && finish` 這種寫法會在 `start` 後中止,工具也會把這次呼叫標成錯誤。
  - 擋下訊息印兩行指令,agent 容易直接串起來。這個提醒只在文字裡,沒寫進條款。
- 重現:`lumos deploy-verify start … && sleep 60 && lumos deploy-verify finish …`。`finish` 不會跑。
severity: minor
- blocking: 否。agent 讀輸出後會重跑,只多一次來回。

**Finding 7:待驗收沒有失效,跨回合每一回合都會再擋一次**
- 位置:名詞〈收工擋〉、〈收工擋怎麼接〉「擋下」
- 問題:
  - 去重鍵含 prompt_id,新回合重新計算。同一會談裡早期為除錯下的一次 `kubectl run`,或失敗的 `apply`,如果一直沒有通過收據也沒放棄,之後每個無關回合收工都會被擋一次,直到 7 天快取過期。
  - 失敗指令(PostToolUseFailure)也算待驗收,同理。
- 重現:第一回合 `kubectl delete pod nonexist` 失敗,之後每個回合的收工都被擋一次。
severity: minor
- blocking: 否。每回合只擋一次,且有放棄出口。

**Finding 8:漂移比對與收據寫入的順序沒寫,可能超過 Bash 的 120 秒**
- 位置:範圍 1、範圍 3、「每一段的 kubectl 呼叫各自逾時 20 秒」
- 問題:
  - 漂移那一步(`kubectl diff -k`,在 AKS 上要建構 kustomize 並送伺服器端試跑)排在「寫收據的那一段」,沒說在收據之前還是之後。
  - 逐一呼叫上限 20 秒,串起多個工作負載,總時間可能超過 spec 說的「遠低於 120 秒」。若先診再寫收據,工具被 SIGKILL 時收據沒寫。
severity: minor
- blocking: 否。

**Finding 9:管理介面計數的更新延遲,對稀疏流量可能誤判 S1**
- 位置:〈處理數與送入數〉、S1
- 問題:
  - RabbitMQ 管理介面的統計是週期性更新的(`collect_statistics_interval` 預設 5 秒),spec 沒提這個延遲。
  - 觀察窗只有 1 到 2 筆訊息時,落在窗尾 5 秒內的那筆可能出現送入 +1、處理 +0,判沒過。正式環境還會加印「不要自己退版,先問人」。
  - spec 沒說這時可以直接重跑 `finish`。
- ⚠ 預設值依 RabbitMQ 文件記憶,未在本機查證。
severity: minor
- blocking: 否。重跑 `finish` 會自己好。

**Finding 10:有一般 HPA 但沒寫 `scaledobject` 的工作負載,每次驗收都報漂移**
- 位置:〈驗收指令怎麼判〉漂移列、S15 C
- 問題:replicas 差異的豁免只對清單有寫 `scaledobject` 的工作負載。純 HPA 管的工作負載,repo 的 replicas 對叢集必然不同,每次驗收都列一次「不要收進 repo、先問人」。不影響結束碼,但噪音會讓使用者無視這行。
severity: minor
- blocking: 否。

**Finding 11:最少副本數為 0 時(KEDA 預設)「佇列有人接」整項不判,積壓的證據不用**
- 位置:〈驗收指令怎麼判〉佇列有人接列、S17
- 問題:KEDA 預設 `minReplicaCount` 是 0,多數 KEDA 專案會落在這個分支。此時事故只能靠觀察期間有新流量才抓得到。正式環境沒有新流量就判「沒有流量」,要等人處理。佇列已經積壓(例如 messages_ready 為 40)且 consumers 為 0 的現成證據沒被使用。
severity: minor
- blocking: 否。仍會判沒過,只是原因與提示不精確。

## 走查二:日常好不好用

| 情境 | 結論 |
|---|---|
| 自動擴展 | replicas 與 generation 由基準 revision 與漂移豁免處理好。例外是 Finding 3、4、10。 |
| 死信佇列 | 清單只列要消費的佇列,S3 B 有覆蓋。已讀,無 finding。 |
| 沒寫清單 | 只驗就緒加提醒,出口是 `--workload` 與放棄。已讀,無 finding。 |
| 只改一個 label | 見 Finding 2,會被拖進完整驗收,可能只剩放棄。 |

## 逐節與交叉引用

- 對 spec 內部引用逐項核對,〈審計修正紀錄〉、〈實務隱患〉守衛面與誤判風險、〈收工擋怎麼接〉、〈要人裁〉、〈驗收指令怎麼判〉最後一點(找清單與 repo)、〈處理數與送入數〉、S18 與 S28 的指向都存在。
- `[[Systems/部署後驗收]]` 為計劃自己要新增的節點,目前不存在,符合 spec 的「新增」說明。
- `lands_in` 列了 `Systems/lumos-cli-lifecycle`,但正文沒有任何地方連到它,也沒說要往裡面寫什麼。這是 minor,不影響實作。
- 固定席節點(`代理繞閘問人`、`hook信任邊界`、`回合結束寫法檢查`、`hook逾時預算`、`codex-harness`)我沒有逐篇打開核對合約。計劃只新增一支鉤子與只讀的指令,沒有改動這些節點的既有程式行為。判定不影響只是依計劃自述,沒有逐條驗證。
- 〈名詞〉、〈範圍〉、〈不做〉、〈驗收清單格式〉、〈回退〉、〈依據來源〉已讀,無 finding。〈做法〉與〈收工擋怎麼接〉的 finding 見上。

## 實務隱患鏡頭

- 金流、對外送出:無。驗收只讀叢集與管理介面。流量提示會導向非正式環境送測試訊息,但這是 agent 的動作,與 Finding 1 有關。
- 不可逆:無。驗收唯讀,收工擋只擋收工。
- 守衛面:有。見 Finding 1、2、3、5。
- 誤判風險:有。見 Finding 2、3、9。
- 併發、資源、權限、信賴、憑證:無新增。附加寫入、收據一張一檔、port-forward 清理與帳密只在記憶體,spec 已覆蓋,我沒找到修訂弄壞的銜接。

最嚴重 severity:major,blocking 共 5 條(Finding 1、2、3、4、5)。
