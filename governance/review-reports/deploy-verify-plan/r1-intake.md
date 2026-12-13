# deploy-verify-plan r1 收貨紀錄

preflight-4: ran

## 前掃(2026-12-10,sonnet 一席,固定四類清單)

結果:①未定義的詞 7、②壞引用 3、③範圍自相矛盾 7、④機械宣稱驗語意 13(相符 2、不符 3、部分不符或不全 4、未驗 4)。①②③與存在類全數直接修進計劃真檔,不算 findings。④語意類命中逐條如下(修改前 → 後);都沒有動到〈要人裁〉的三項裁定。

| 編號 | 前掃發現 | 修改前 | 修改後 |
|---|---|---|---|
| P4-3 | Codex 其實有工具呼叫後事件;合併程式會把新事件原樣複製給 Codex | 「不給 Codex 註冊工具呼叫後掛鉤:這個 repo 既有紀錄寫過 Codex 沒有對應的工具呼叫後事件」 | 改寫成 Codex 有事件、本計劃選擇不註冊;新增 S18 要求轉 Codex 註冊表時跳過這支 |
| P4-4 | 還原提交不會刪掉已安裝的鉤子副本 | 「還原這個功能的提交;重跑安裝,掛鉤註冊合併程式會清掉指向不存在檔案的註冊」 | 改成照既有兩階段撤除(先換空殼、下一版再撤註冊) |
| P4-6 | 新鉤子的登記點沒列;工具呼叫後槽有撤除前科 | 〈做法〉沒有登記點 | 〈收工擋怎麼接〉加登記點一條(照回合結束寫法檢查的清單);REVISIT 補上前科與這支的差別 |
| P4-7 | 治理帳在沒 init 的專案不寫;閘名要登記 | 「清掉本會談所有待驗收、記一筆治理帳」 | 改成有治理帳的專案才記,閘名 deploy-verify 登記進已知閘名全集;S14 同步 |
| P4-8 | kubectl diff 不是 RBAC 唯讀;有差異時結束碼 1 | 「全程只讀叢集」;S7「唯讀類」 | 改成「全程不改叢集狀態(含試跑)」;S7 改「不改叢集狀態的子指令」;判法表與 S15 寫明 diff 回 1 不當錯誤;實務隱患加權限一條 |
| P4-9 | Bash 非零結束可能只觸發工具呼叫失敗事件 | 只註冊工具呼叫後 | 工具呼叫後與工具呼叫失敗後都註冊;S9 同步 |
| P4-10 | ack 不含自動回報;message_stats 可能不存在;縮到 0 的服務消費者本來就是 0 | 處理數只取 ack;消費者 0 一律沒過 | 處理數取 ack 加 deliver_no_ack、缺欄當 0;擴展規則最少副本 0 時不判消費者數;新增 S17 |
| P4-12 | Flux 自動跑 helm test 未驗;keda-hpa 命名未驗 | PRIOR-ART 與 RETIRE-IF 提 Flux | 刪掉 Flux;keda-hpa 命名在〈名詞〉註明是 kind 實驗看到的名字 |
| P4-13 | kustomize 遠端 base 會連網;清單指定的 Secret 會被讀 | 「已排除:對外送出:只連消費專案自己的叢集」 | 補例外說明;實務隱患加信賴一條(照單人威脅模型不另防) |

③類裡改到設計語意的兩條也列在這裡備查:
- ③-1「沒驗收就不准收工」跟 S11「同批只擋一次」矛盾 → 摘要與範圍 2 改成照實寫「每回合同一批擋一次、還有待驗收下一回合再擋、擋不住刻意繞過」。
- ③-2 沒清單時「全部」怎麼對收據沒定義 → 新增 S16 與預期值表一列。

## r1 收貨(2026-12-10)

四席全數交回後一次從逐字稿存檔;report-normalize 只改了正確性席(15 處格式搬移);quote-check 四席全錨;refcheck 只有架構對齊席引的 deploy-verify-hook.py 不存在(計劃要新增的檔);seat-check 四席都標「沒提到快照檔名」,只觀測不擋,引句全錨表示有讀。git status、reflog 確認席位沒動工作樹。

編號:正確性 c1–c15、邊界 b1–b14、通才 g1–g12、架構對齊 a1–a4,共 45 條;blocking 27(9+10+7+1)。

### 分組與去向

| 組(根因) | 條目 | 去向 |
|---|---|---|
| 部署指令判讀:動詞清單太窄、整串判試跑、沒有切段規則、另寫第三套解析 | c1 c2 b1 g3 a1 | 折:名詞〈指令段〉〈部署指令〉逐段判、沿用繞閘鉤子解析(S9、S26) |
| namespace 與叢集代號判定:-f -、多 namespace、-n 各種寫法、KUBECONFIG 前綴、use-context 串接、鉤子內 kustomize 時限 | g2 b4 c15 | 折:〈收工擋怎麼接〉namespace/叢集代號兩點、「未定」值(S10、S16) |
| 時刻比較:待驗收與收據取哪個時刻 | c3 b6 | 折:收據記 start 時刻、比「不早於」;同呼叫部署加 start 的提示(S11、S12) |
| 擋一次 vs 要通過;沒有回合編號 | g1 c13 b7 | 折:批指紋含最新收據結果;沒 prompt_id 用會談加指紋去重(S11、S25) |
| 沒流量的指示:死循環、引導往正式環境送訊息 | c4 c5 b10 | 折:start/finish 兩段;流量提示依正式環境分兩句(S3、S19) |
| 觀察耗時、port-forward 埠與清理、管理介面失敗路徑、vhost 編碼、計數倒退 | c6 g6 b8 b9 c12 | 折:兩段各幾秒、自選埠、程序群組清理、結束碼 2、整段網址編碼(S21、S22) |
| 儲存、併發、會談取得、回合起點檔衝突、收據不綁會談 | c7 b5 b12 g11 a2 | 折:附加寫入、收據一張一檔、會談取環境變數(實測子代理同值)、不註冊送出提示(S14、S23) |
| 預篩與效能、全域預設 | c8 g4 a4 | 折:預篩加動詞、判讀在鉤子內、收工無檔即退、只在消費專案生效(S23) |
| 清單缺項、空 workloads、格式錯 | c9 g7 b2 | 折:缺項與空陣列當沒清單、格式錯結束碼 2、範例改掉空陣列(S13、S20) |
| 就緒判準 | c10 g5 b3 | 折:照 rollout status 四條件、缺欄當 0、start 要求完成(S5) |
| 處理數不綁工作負載 | c11 | 折:〈不做〉與〈實務隱患〉明寫限制;負增量併入上面 |
| S7 與預期值表不一致 | c14 b14 | 折:S7 與表對齊,config 只准 current-context、view |
| 擋下不記帳 | a3 | 折:擋下呼叫可信 lumos 記一筆(S24) |
| 放棄範圍太粗、agent 自行放棄正式環境 | g9 b11 | 折:非正式環境預設清、正式環境要指名並印先問人(S14) |
| PostToolUseFailure 新事件與 Codex 跳過 | g12 | 折:登記點三項明寫(S18) |
| 常見包裝呼叫記不到 | g10 b13 | 折:〈實務隱患〉守衛面列出已知記不到的形狀 |
| 更簡單做法 | g8 | 放行:使用者已裁沒流量算沒過;消費者連上但全部拒收的情形只看消費者數抓不到 |

refuted:無(所有引句錨得到,現象都在快照字面可見,不需另做機械重現)。

### 編排者自查(佐證通道)

| 項目 | 命令/做法 | 結果 |
|---|---|---|
| 子代理會談編號是否同主會談(c7 b6 g11 稱未驗) | 派一個子代理在 Bash 執行 `echo "sid=$CLAUDE_CODE_SESSION_ID"` | HIT:輸出與主會談相同 |
| 收工事件是否帶回合編號(c7 稱可能不需註冊送出提示) | 讀收工寫法檢查鉤子收工段比對起點紀錄的寫法 | HIT:收工段從事件取 prompt_id 去比對 |
| 既有 Bash 解析能否沿用(a1) | 讀繞閘鉤子的遮罩、拆指令替換、斷詞、去導向函式 | HIT:四個函式只用標準庫,可逐字複本 |

## 先查世界(r1)

PRIOR-ART:部署指令判讀——查「AI agent kubectl 守衛 動詞白名單」;opskit-guard(PreToolUse 擋改動動詞)、kubectl-readonly/agent-callable(動詞白名單、預設拒絕)都看動詞清單,並提醒清單要隨 kubectl 維護;採用動詞清單加逐段判,不採 RBAC 取代(本計劃要記的是「有沒有部署」,不是擋)。來源:https://github.com/runopskit/opskit-guard ;https://sysdesign-wiki.pages.dev/patterns/allowlisted-read-only-agent-actions/
PRIOR-ART:就緒判準——查 kubectl rollout status 的完成條件;它先等 observedGeneration 追上,再比 updatedReplicas、舊副本、availableReplicas,進度逾期算失敗;採用同樣四條件,不直接呼叫 `rollout status --watch=false`(結束碼在未完成時也可能是 0,沒實測)。來源:https://kubernetes.io/docs/reference/kubectl/generated/kubectl_rollout/kubectl_rollout_status/ ;https://www.freecodecamp.org/news/how-to-debug-a-stuck-kubernetes-rollout-with-a-hands-on-lab/
PRIOR-ART:沒資料怎麼判——查 Argo Rollouts 分析範本;量測沒資料時判「無法判斷」而暫停、不當成功,count/interval 分次量;採用「沒流量不當通過」與分次取樣(start/finish),不採自動暫停(我們只擋收工)。來源:https://argo-rollouts.readthedocs.io/en/stable/features/analysis
PRIOR-ART:port-forward 埠——查 kubectl port-forward 官方範例;`:5000` 表示本機隨機埠;採用。輸出那行的確切格式網頁沒寫,實作時在 AKS 實測確認。來源:https://kubernetes.io/docs/reference/kubectl/generated/kubectl_port-forward/
PRIOR-ART:子代理會談編號——查 Claude Code 鉤子文件;官方寫子代理內的鉤子會多帶 agent_id,第三方文件說 session_id 沿用主會談,但有一則 issue 說子代理有自己的 session_id,說法衝突;改以實測為準(子代理環境變數同值),鉤子事件的 session_id 在實作時再對一次。來源:https://code.claude.com/docs/en/hooks ;https://github.com/anthropics/claude-code/issues/33049
REVISIT:2027-01-31 實作時用真的子代理跑一次部署指令,看鉤子事件的 session_id 是不是主會談的值;不是就改用環境變數或 agent_id 對回主會談。

## 折入後鏡像核對(r1)

派一個 sonnet 代理只看本輪計劃差異、凍結快照、四席報告與本檔去向表,核對鏡像段一致與去向兌現:16 組「折」都找得到改動;另抓 8 條不一致(major 1:沒寫 production 時 S8 與欄位表預設打架),已全部改進計劃——S8/不做改成「明寫 false 才算非正式」、S11/範圍 2/開頭認只驗就緒收據、失敗事件時限 15 秒、S5 補進度逾期與 StatefulSet 版本、S24 補有治理帳才記、依據來源殘留的 90 秒、沒宣告佇列時 start 一次做完不用 finish、沒寫 scaledobject 時消費者 0 照判。

## 編排者在 AKS 實測補的一條(r1 折入期間)

AKS 內建唯讀角色 Azure Kubernetes Service RBAC Reader 列 Secret 回 Forbidden(2026-12-10 實測);計劃〈實務隱患〉權限那行補:唯讀帳號跑驗收時佇列項以結束碼 2 結束、不會假通過。
