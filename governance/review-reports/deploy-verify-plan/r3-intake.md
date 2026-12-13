# deploy-verify-plan r3 收貨紀錄

preflight-4: ran(首輪 r1 已跑;本輪照手冊只做機械排乾:refcheck、prose-lint、pitfalls --check)

## r3 收貨(2026-12-11)

這一輪是上限內最後一輪。起因是 r2 通過之後,AKS 實測改了計劃四處,r2 的處置閘因此失效,所以重審。

四席全數交回後一次存檔(從逐字稿取,不用完成通知的文字)。兩份報告的格式問題由該席本人重交,編排者沒改他們的字:架構對齊席的 F1 寫 major 但 blocking 否,退回後重判為 blocking 是;邊界席檔首寫 major 但 F1 是 blocker,退回後檔首改成 blocker。四份都過 report-normalize(正確性搬 14 處、通才 11 處、架構對齊 1 處,只搬等級放在哪一行;邊界不用改)。

- quote-check:四席引句全數錨定在 r3-snapshot.md,沒有錨不到的。
- refcheck:四席引的檔與行都對得上(正確性 5、邊界 2、通才 4、架構對齊 10)。
- seat-check:各席標一到兩份派工材料「沒提到」,只觀測不擋。
- git reflog 與 git status:只有編排者自己的提交,席位沒動工作樹。

編號:正確性 c1–c14、邊界 b1–b14、通才 g1–g11、架構對齊 a1–a6,共 45 條;blocking 20(正確性 5、邊界 9、通才 5、架構對齊 1,來源是各席總結句)。邊界席 b1 是 blocker,所以這一輪所有發現都折入、沒有放行。

### 機械重現(quote-check 錨不到的引句)

沒有錨不到的引句,這一節沒有條目。

refuted:無。

### 編排者自查(佐證通道)

| 項目 | 命令/做法 | 結果 |
|---|---|---|
| 鉤子時限表是不是一支檔一個值(c8) | 讀掛鉤註冊合併程式的時限表與組指令那段 | HIT:以檔名為鍵、一個整數,同一支檔的每個事件共用;計劃改成這支填 15 秒 |
| 切段函式是不是 `_Normalizer` 的依賴(c2 b5) | 讀繞閘鉤子:`_split_cmdsubs`、`_tokens`、`_strip_redirects` 是類別外的函式,由判讀入口依序呼叫;超過 `MAX_LEN` 時不做結構分類 | HIT:它們不在類別的依賴閉包裡;計劃改成明列四個入口 |
| `_cache_dir_under_home` 會不會擋不可信目錄(b10 c11 a2) | 讀共用模組:它回傳路徑,信任檢查是另一支 `_stop_dir_ok`,佔位用的 `_claim_mark` 內部會呼叫 | HIT:計劃改成寫入前另呼叫 `_stop_dir_ok` |
| 佔名額函式在哪(a4 b11) | 讀收工寫法檢查那支鉤子:佔位函式是它自己的,前綴寫死 `.lint-`,沒有回合編號時用 `_` 當前綴 | HIT:計劃寫明新鉤子自己一份、前綴 `.deploy-`、沒有回合編號的回合共用一個桶 |
| 會談環境變數會不會停在舊值(b9) | 圖譜有 Issues/會談編號環境變數接續後停在舊值 這一篇 | HIT:收據與基準改成不綁會談 |
| S5 G 照字面算出來是什麼(b1 c3) | 手算:partition=1、replicas=3、updatedReplicas=2 時,「updatedReplicas 小於 spec.replicas」成立 | HIT:字面判「還在進行」,跟預期值「通過」相反;整類拿掉 |

### 分組與去向

| 組(根因) | 條目 | 去向 |
|---|---|---|
| 指令辨識靠列舉認得的寫法,新寫法就漏記(連三輪有 major) | c1 c6 c7 b5 b6 | 折,換形狀:預篩命中後認不出的段一律記「未定」(S31);殼層關鍵字進前綴;旗標與前綴名單漏列只會多一筆要指名的待驗收;超過長度上限或斷詞失敗整個呼叫記未定;試跑值只認等號寫法、照字面比對 |
| 切段複本的範圍講不清 | c2 | 折:明列四個入口加 `MAX_LEN`,守衛從這四個名字起算依賴閉包(S26) |
| 不改 Pod 範本的指令也走完整驗收;輔助指令讓收據作廢 | g1 g2 b14 | 折:`annotate`、`label`、`run` 從動詞清單拿掉;流量提示寫明用 `kubectl exec` 或 `kubectl run` 送測試訊息;擋下訊息固定加一行「本來就是要停掉服務的話用放棄指令寫明」;「驗過之後又部署」的訊息不分通過或沒過;多擋的情形寫進〈實務隱患〉 |
| StatefulSet 的完成判法(blocker) | b1 c3 | 折,整類拿掉:第一版只驗 Deployment,清單寫 statefulset 算格式錯(S5、S20) |
| 卡住跡象抓到不該算的 Pod 與條件 | b2 g3 b12 | 折:卡住只看目前版本 ReplicaSet 的 Pod、只在控制器已讀到新設定時才判;含 init 容器;`ErrImagePull` 不列;剛好 5 分鐘不算;容量不足的原因寫明「不一定是這次部署造成」;暫停的部署另印一行(S5) |
| 結果怎麼合、哪些情況不寫收據 | c4 g4 c12 c14 g6 | 折:新增「結果怎麼合」一點——`finish` 基準無效直接回 3,基準有效時部署還在進行不擋佇列檢查;kubectl 失敗只認 NotFound 字樣當不存在、其餘一律驗不了;放棄指令成功 0、拒收 2;`start` 回 3 的訊息寫明不是失敗、不要用 `&&` 串(S19、S27、S14) |
| 指名綁定在 `finish` 斷掉 | c5 b8 | 折:`start` 帶的編號記進基準,`finish` 的收據沿用(S19 I) |
| 沒有總時限、漂移與收據的順序 | b4 g8 | 折:每段總時限 90 秒、連不上當場中止;漂移在收據寫完後才做、時間不夠就略過(S27 F、S15 E) |
| 縮到 0 的工作負載與統計延遲 | b3 g9 g11 | 折:有訊息在等而 Pod 還沒被擴起來,5 分鐘內回 3、超過回 1;有積壓時原因改印「有 N 筆積壓」;觀察秒數下限 15;沒過訊息加一句統計每 5 秒更新(S17 C D E、S3 C) |
| 空集合照樣通過、種類寫法 | b7 | 折:要看的 Deployment 一個都沒有回 2;`--workload` 幾種寫法視為相同(S13 F G H) |
| 鉤子與驗收指令的會談編號來源不同 | b9 g5 | 折:收據與基準不綁會談;放棄指令用編號跨檔找;子代理 session_id 與 systemMessage 的實測改成綁在鉤子檔出現那一刻、寫鉤子之前先量(S12 B、S14 ⑦⑧) |
| 跨回合每回合都擋、沒有回合編號時的名額 | g7 b11 a4 | 折:同一會談同一批只擋一次;沒有回合編號的回合共用一個桶、合計三批;佔位函式是新鉤子自己的(S25 C D、S11 F) |
| 鉤子端寫入、截斷、時限表、proxy、收程序群組 | c8 c9 c10 c11 a2 a3 b10 | 折:時限表一支檔一個值填 15;寫入前呼叫 `_stop_dir_ok`、鉤子自己的附加函式;截斷有終止條件;不走代理的 opener;收群組沿用主程式既有函式(S21 E) |
| kubeconfig 多檔、含變數 | b13 | 折:旗標值與環境變數值分開記,環境變數值印在驗收指令最前面;含變數記未定(S10 ⑭⑮、S30 B) |
| 有效收據的定義與訊息、排序鍵、設定檔壞掉 | c13 b14 | 折:有效最新收據取寫入最晚的一張、它是通過才放行;訊息用任何早於最新待驗收的收據判;設定檔讀不了或值不認得當 block(S11 G) |
| 純 HPA 每次都報漂移 | g10 | 折:任何 Deployment 只差 replicas 都不列為漂移,不限有寫擴展規則的(S15 D) |
| 第二種鉤子輸出管道 | a1 | 折:留下 systemMessage,寫明為什麼不沿用 stderr、納為第二種對人輸出管道並寫進新系統筆記;實測綁在實作第一步,沒顯示就退回 stderr |
| 找 repo 根的起點、lands_in | a5 a6 | 折:寫明為什麼用事件的 cwd;lands_in 補 Systems/回合結束寫法檢查 |

逐條去向(記帳用):c1–c14、b1–b14、g1–g11、a1–a6 全部折入;放行 0;重現不到 0。

### 需要人裁的地方(無人值守,照建議自己定,逐條記)

使用者 2026-12-11 指示「啟動無人值守」;下面三件原本會攤給人,我先查了外部做法再照建議定,回報時會列出來讓使用者翻案。

1. 指令辨識要不要換形狀:定為換(認不出就記未定)。依據見下面〈先查世界〉第一組。代價是認不出的寫法都要 agent 多指名一次。
2. StatefulSet 要補判法還是拿掉:定為拿掉。補的話要多三種策略分支,而實驗與目標場景都是 Deployment;拿掉之後清單寫 statefulset 會明確報不支援,不會假通過。
3. systemMessage 要留還是改走 stderr:定為留,並把實測排在收工擋實作的第一步;沒顯示就退回 stderr。

## 先查世界(r3)

PRIOR-ART:指令辨識連三輪被新寫法打穿怎麼辦——查「shell command allowlist AI agent fail closed wrapper bash -c bypass」。lean-ctx 的指令白名單把指令解析成結構、預設拒絕、每一段都要通過才放行;Trail of Bits 的研究指出巢狀 `bash -c` 與包裝指令是白名單最常被繞過的地方;DEV 上一篇講 AI 工具做 Bash 安全分析的文章,做法是先剝掉 timeout、env 這類包裝,認不得的寫法一律問人。三者共同點是「認不出就不放行」,不是把認得的清單列全。採用:認不出的段記「未定」要 agent 指名。排除:繼續補旗標與前綴清單(三輪都證明補不完)。來源:https://docs.rs/crate/lean-ctx/3.7.0/source/src/core/shell_allowlist.rs ;https://blog.trailofbits.com/2025/10/22/prompt-injection-to-rce-in-ai-agents/ ;https://dev.to/oldeucryptoboi/how-bash-command-safety-analysis-works-in-ai-systems-2nn2
方向:對 — 這組(部署指令判讀)連續三輪有 major。放的位置(工具呼叫後鉤子讀 Bash 指令)沒有更簡單的既有做法可換:改看叢集稽核紀錄要叢集管理權限,消費專案不一定有;改用 RBAC 擋又回到攔截,本計劃不做。業界同類工具也是在這個位置判,差別在認不出時的處理,所以方向不換、形狀換:從「列舉認得的寫法」改成「認不出就當未定」。來源:https://docs.rs/crate/lean-ctx/3.7.0/source/src/core/shell_allowlist.rs ;https://blog.trailofbits.com/2025/10/22/prompt-injection-to-rce-in-ai-agents/
PRIOR-ART:StatefulSet 怎樣算部署完成——查 kubectl 的 rollout status 原始碼與同類追蹤工具。kubectl 對 RollingUpdate 以外的策略直接報錯,分段更新另用 `updatedReplicas` 對 `replicas` 減 partition 判;kubedog 明寫 OnDelete 無法追蹤。採用:第一版不驗 StatefulSet(連官方工具都要分三種策略處理,其中一種判不了)。來源:https://apache.googlesource.com/cloudstack-kubernetes-provider/+/1cc34054ea052bb43bb9057b0b09ab4b03d5acc8%5E/vendor/k8s.io/kubernetes/pkg/kubectl/rollout_status.go ;https://beta.pkg.go.dev/github.com/werf/kubedog/pkg/tracker/statefulset
PRIOR-ART:怎麼只看新版的 Pod——查 Deployment 控制器怎麼標版本。控制器在它的 ReplicaSet 上用 `deployment.kubernetes.io/revision` 註記記上線順序;找新 ReplicaSet 的正式做法是比 Pod 範本,要自己算雜湊,用註記相等比較省事。採用:註記相等的 ReplicaSet 擁有的 Pod 算目前版本;找不到時當成沒有目前版本的 Pod(只靠 Deployment 的條件與數字判)。來源:https://pkg.go.dev/k8s.io/kubernetes/pkg/controller/deployment/util ;https://kubernetes.io/docs/concepts/workloads/controllers/deployment/
PRIOR-ART:縮到 0 的服務送完測試訊息要等多久——KEDA 規格的 pollingInterval 預設 30 秒,副本數是 0 時每個週期查一次觸發來源;RabbitMQ 管理介面的統計間隔(collect_statistics_interval)預設 5 秒,這次只搜到維護者在郵件群組的回覆與設定檔註解,沒搜到官方文件頁。採用:Pod 還沒被擴起來時 5 分鐘內回「還不能判」;觀察秒數下限 15。來源:https://keda.sh/docs/2.18/reference/scaledobject-spec ;https://groups.google.com/g/rabbitmq-users/c/lDNtm14zXQQ
PRIOR-ART:urllib 會不會走代理——Python 官方文件:預設 opener 讀環境的代理設定,傳空字典的 ProxyHandler 可以關掉。採用。來源:https://docs.python.org/3/library/urllib.request.html
PRIOR-ART:會談編號用哪個來源——沒有上網查,依據是本 repo 自己記過的事故(環境變數在接續後停在舊值)。採用:收據不綁會談,繞開兩個來源要不要相等的問題。來源:圖譜 Issues/會談編號環境變數接續後停在舊值

## 鏡像核對(折入後)

折入後派一個沒參與的代理(sonnet)只看這一輪的差異、折入後全文與席報告,核對同一件事在不同段落有沒有講成兩樣。它逐列走過 S5、S9、S10、S11、S12、S14–S17、S19、S25、S28、S31 的預期值,回報 8 條確定不一致、5 點拿不準,全部在記帳前修掉(一點不改):

| 編號 | 不一致 | 修法 |
|---|---|---|
| m1 | 有積壓又符合縮到 0 例外時,S3 判 1、S17 E 判 3 | 寫明例外先於「整個目標」的規則,S3 條款加除外 |
| m2 | 清單宣告的 Deployment 全不存在,判法表是 2、S27 是 1 | 有清單時宣告的名字不在結果裡算 1;「一個都沒有回 2」只限沒清單這一邊 |
| m3 | 清單列了但 workloads 空,照判法表字面會回 2 | 併進「沒有清單」那一邊,驗整個 namespace |
| m4 | 同呼叫去重會把兩筆未定併成一筆,跟 S29 A 預期兩行不合 | 寫明未定不去重 |
| m5 | 當場中止的條件,做法寫三種、S27 寫兩種 | S27 補憑證錯與一個案例,中止條件寫出判別字樣 |
| m6 | 名詞列的未定成因少了 kubeconfig 含變數 | 補上 |
| m7 | S20 只寫 ⑩ 含「不支援」,⑦ 也該含 | 改成 ⑦ 與 ⑩ |
| m8 | start 記基準要讀管理介面,失敗怎麼算沒寫進「結果怎麼合」 | 補一句:失敗算 2、不記基準 |

拿不準的五點:剛好 5 分鐘(改成「滿 5 分鐘起是 1」)、叢集代號讀不出算不算未定(名詞補一句)、長度上限的數值(寫出現值 20000)、S5 幾個案例沒寫 observedGeneration(表頭補一句預設相等)都修了;S11 B 沒要求 systemMessage 不改,同情境 S28 A 已有要求。
