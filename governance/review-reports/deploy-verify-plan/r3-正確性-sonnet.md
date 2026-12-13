severity: major

我把這份投稿當第三方稿審。逐節讀完全文,並用本機 `kubectl`(v1.36.1)和 repo 程式碼驗證了其中幾項假設。已驗證成立的:
- `kubectl diff` 出錯時結束碼是 2、有差異是 1,跟稿中的假設一致。
- `kubectl --dry-run` 的值規則(見 F7)。
- Stop 事件會帶 `prompt_id`,既有的 `stop-lint-hook.py` 就這樣用。
- `_codex_entries` 對收工事件確實是同名同形複製,所以 S18 的前提成立。
- 稿內的交叉引用(〈審計修正紀錄〉r1/r2、〈收工擋怎麼接〉子代理那點、〈要人裁〉、S1 到 S30 與預期值表各列)目標都存在。

## findings

**F1. 指令段辨識漏掉 shell 關鍵字和常見包裝,會靜默放過部署**
- 段落:名詞〈執行檔辨識〉、S9、S10、〈實務隱患〉守衛面
- 引句:「前綴指令 `timeout`(連同它的選項與秒數)、`env`(連同它的選項與賦值)、`sudo`、`command`、`nice`、`nohup`、`time`」
- 問題:前綴清單沒有 `do`、`then`、`else`、`if`、`while`、`!`、`{`、`exec`。切段後 `do kubectl ...` 這一段的第一個詞是 `do`,不是 `kubectl`,整段被判成不是部署指令。已知記不到的清單(`./deploy.sh`、別名、`$KC apply`、外掛等)也沒列這一類。
- `nice -n 10 kubectl apply` 和 `sudo -u x kubectl apply` 的選項沒有定義跳過規則。第一個詞變成 `-n` 或 `-u`,同樣漏掉。
- 包裝只認 `bash -c`、`sh -c`、`xargs`。`bash -lc '...'`、`zsh -c '...'`、`eval "kubectl apply ..."` 不會被記成「未定」,是完全不記。
- repo 的 `scripts/hooks/claude/bypass-ask-hook.py` 有 `_KEYWORDS = {"if","then","else","elif","do","while",...}`,但它在 `_Walker` 的 git 專用路徑裡,稿的複製範圍沒有涵蓋。
- 重現輸入 A:`for ns in dev prod; do kubectl -n $ns apply -f x.yaml; done`。預期該記「未定」,字面實作什麼都不記,收工直接放行。
- 重現輸入 B:`bash -lc 'kubectl -n dev apply -f x.yaml'`,結果同上。
severity: major
- blocking: 是。照字面實作,迴圈部署和 `bash -lc` 部署都繞過收工擋,而且稿沒有把它列為已知漏網。

**F2. 「逐字複本加守衛」的範圍定義錯了:`_Normalizer` 的依賴閉包不含切段與斷詞**
- 段落:名詞〈指令段〉、做法 PRIOR-ART ⑤、S26
- 引句:「切段與斷詞用 [[Systems/代理繞閘問人]] 那支鉤子既有的指令正規化類別(`_Normalizer`)與它依賴的全部函式、類別與常數的逐字複本」
- 問題:file: `scripts/hooks/claude/bypass-ask-hook.py:329`。`_Normalizer` 只負責一趟掃描,輸出遮罩後的文字。
- 真正切段和斷詞的是下游的 `_split_cmdsubs`(約 485 行)、`_paren_pairs`、`_cmdsub_at`、`_placeholder`、`_tokens`、`_Sep`、`_Redir`、`_is_sep`、`_is_redirect`、`_strip_redirects`(約 474 到 592 行),還有 `_unmask`。
- `_Normalizer` 不依賴這些。稿的「它依賴的全部」閉包會算出一份沒有切段功能的複本。
- 實作者只剩兩條路:漏抄切段函式而自己再寫一套,違反 PRIOR-ART ⑤「不另寫一套」,S26 也守不到;或者超出條款字面去多抄。
- 另外 `_KEYWORDS`、`_ENV_VALUE_OPTS`、`_prefix_skip` 這些前綴跳過邏輯在 `_Walker` 附近,稿沒有要求複製,F1 的缺口也由此而來。
- 重現輸入:依稿的閉包定義列出複本名單,再用 `grep -n "^def \|^class "` 比對 `bypass-ask-hook.py`,`_split_cmdsubs` 與 `_tokens` 都不在閉包內。
severity: major
- blocking: 是。S26 守衛名單依字面算出來,不涵蓋「切段」,稿的核心依據無法兌現。

**F3. 部署完成判法對 StatefulSet 設了 partition 時,字面實作永遠回 3,S5 G 的預期自相矛盾**
- 段落:〈驗收指令怎麼判〉第一列、S5、預期值表 S5 G
- 引句:「(設了 `rollingUpdate.partition` 的改看 `updatedReplicas` 不小於 `spec.replicas` 減 partition)」
- 問題:這句括號只掛在「StatefulSet 的 currentRevision 不等於 updateRevision」那一條上。前面的通用條件仍然成立,包括 `status.updatedReplicas` 小於 `spec.replicas`,以及 `status.replicas` 大於 `status.updatedReplicas`。
- 設了 partition 的 STS 在 canary 狀態下,真實 status 永遠是 `replicas=3`、`updatedReplicas=2`。兩個通用條件都成立,於是永遠是 3,「部署還在進行」。
- S5 G 的輸入是 `spec.replicas=3`、`updatedReplicas=2`,預期「部署完成這項通過」。字面套用「`updatedReplicas` 小於 `spec.replicas`」就是 3,跟預期矛盾。
- G 的輸入還沒有給 `status.replicas`,剛好把第二條失敗藏住。
- 補充:`updateStrategy: OnDelete` 的 STS 在 Pod 沒被手動刪除前,`currentRevision` 永遠不等於 `updateRevision`,也永遠回 3。`kubectl rollout status` 對 OnDelete 本來就不支援,稿沒有交代。
- 重現輸入:STS `spec.replicas=3`、partition=1,`status.replicas=3`、`updatedReplicas=2`、`readyReplicas=3`、`availableReplicas=3`、`currentRevision=r1`、`updateRevision=r2`,跑 `start`。
severity: major
- blocking: 是。稿自己宣稱要支援的 partition 用法,依字面算出的結束碼與 S5 G 預期不符。

**F4. 結束碼優先序 1>2>3>0 與 S5、S19 的「3 不寫收據」互相矛盾**
- 段落:範圍 1、S5、S19、S27
- 引句:「多項檢查各有結果時取 1 > 2 > 3 > 0 的第一個」
- 引句:「`finish` 應以結束碼 3 結束、印原因且不寫收據」
- 問題:S19 說基準過期或版本變了,`finish` 回 3 且不寫收據,沒有任何前提條件。S5 說「部署還在進行」回 3 且不記基準、不寫收據,前提只有「沒有卡住跡象」。
- 這兩條又沒有排除同時有別項回 1 的情況。「佇列有人接」這項只看 `finish` 當下的 consumers 與處理增量,不管部署是否還在滾動。
- 重現輸入:`start` 後又換了版,revision 從 2 變 3,新 Pod 還沒起來。此時跑 `finish`,consumers=0(舊 Pod 已走、新 Pod 未起),觀察期間處理增量=0,工作負載沒寫擴展規則。
- 依 S19 F 是結束碼 3 且不寫收據。依 S2 加優先序是結束碼 1,並寫沒過收據,正式環境印「不要自己退版,先問人」。
- 這正是 r2 紀錄 ⑤ 說要避免的誤導。再加上版本不同時,基準是舊版的計數,增量本身就沒有意義。
- 兩種字面讀法給出不同結束碼,稿沒有規定「基準無效或部署未完成時,佇列檢查是否跳過」。
severity: major
- blocking: 是。收工擋依收據判定,結束碼和收據是否存在直接決定放行或擋下。

**F5. 「未定」待驗收的擋下訊息只印 `start`,有佇列的目標依規則要靠 `finish` 才寫綁定收據**
- 段落:〈收工擋怎麼接〉「未定」那點、名詞〈指名綁定〉、S16
- 引句:「擋下訊息印它的原始指令與編號,要 agent 判斷部署到哪裡後跑 `start --context <代號> --namespace <ns> --pending <編號>`」
- 問題:名詞定義收據記下綁定編號,而收據在有佇列時是 `finish` 寫的。`start` 此時只回 3、不寫收據。
- 基準檔記的內容(時刻、版本、計數)不含 pending 編號。`finish` 沒有被要求重帶 `--pending`,印出的指令也沒提醒。
- agent 照訊息跑 `start --pending p3`,再跑裸的 `finish`,收據不綁 p3,「未定」組永遠對不到收據,連擋三批後只能靠放棄指令。
- 稿沒有說 `start` 的 `--pending` 會存進基準、再由 `finish` 帶入。
- 重現輸入:待驗收 {kind-lab, 未定, p3}。清單宣告該目標有佇列,依訊息跑 `start --pending p3`(3),隔 60 秒再跑 `finish --context kind-lab --namespace dev`(0,收據不綁 p3),收工。
severity: major
- blocking: 是。印出來的指令照做仍達不到放行條件。

**F6. 全域旗標跳過清單不完整,漏的值旗標與布林旗標會讓子指令認錯**
- 段落:名詞〈執行檔辨識〉、S9
- 引句:「再跳過子指令前帶值的全域旗標(kubectl 的 `--context`、`--kubeconfig`、`-n`、`--namespace`、`--cluster`、`--user`、`-s`、`--server`、`--as`、`--request-timeout`」
- 問題:kubectl 還有帶值的 `-v`/`--v`、`--token`、`--as-group`、`--as-uid`、`--certificate-authority`、`--client-certificate`、`--client-key`、`--tls-server-name`、`--cache-dir`、`--username`、`--password`。
- 不帶值的全域旗標(`--insecure-skip-tls-verify`、`--warnings-as-errors`)稿沒說怎麼處理。
- 重現輸入:`kubectl -v 6 apply -f x.yaml` 會把 `6` 當子指令。`kubectl --insecure-skip-tls-verify apply -f x.yaml` 會把旗標本身當子指令,都不記。
severity: minor
- blocking: 否。出現頻率低於 F1,補表即可,但照字面實作會漏記。

**F7. 試跑旗標的布林寫法只認 `true`,其他合法寫法會被當部署記下,造成誤擋**
- 段落:名詞〈部署指令〉、S9 ⑨
- 引句:「kubectl 的 `--dry-run` 不帶值、或值是 `client`、`server`、`true` 才不算,值是 `none`、`false` 照算」
- 問題:本機實測 kubectl 1.36.1 用 `strconv.ParseBool` 解析布林值,`True`、`TRUE`、`1`、`t`、`T` 都被當成試跑(各印一行已棄用警告),`False`、`0` 被當成 none。
- 稿只認小寫 `true`,其餘「照算」,於是 `--dry-run=True` 會記一筆待驗收,收工被擋,但叢集沒有任何改動。
- helm 的布林寫法有沒有同樣情形,我沒驗,⚠。
- 重現輸入:`kubectl apply -f w.yaml -n dev --dry-run=True`。
severity: minor
- blocking: 否。只造成誤擋,有放棄指令可用。

**F8. 鉤子時限表是以檔名為鍵的單一整數,放不下稿要的 15/15/10**
- 段落:〈收工擋怎麼接〉最後一點
- 引句:「鉤子時限表給工具呼叫後與工具呼叫失敗後各 15 秒、收工 10 秒」
- 問題:file: `scripts/merge-claude-settings.py:110`(`HOOK_BUDGET`)是 `{檔名: 秒}`,同一支檔註冊多個事件共用一個值,例如 `stop-lint-hook.py` 的兩個註冊都用 `HOOK_BUDGET["stop-lint-hook.py"]`。同一檔也只能用一個 `--budget`。
- 稿沒有說明要改成以事件為鍵,還是取一個值。若三個事件都用 15,收工的內層預算是 10.5 秒,超過稿定的 10 秒時限,慢的時候鉤子在擋下輸出前就被殺,等於靜默放行。
severity: minor
- blocking: 否。多半不會觸發,但實作者必須自己決定,且依稿的 15/10 字面做不出來。

**F9. 待驗收每行 3500 位元組上限,只截原始指令不一定收斂**
- 段落:〈收工擋怎麼接〉快取那點、S29 C
- 引句:「整行以 UTF-8、不逃脫非 ASCII 字元序列化後超過 3500 位元組,就繼續截原始指令直到不超過」
- 問題:行內還有「讀得出的工作負載名」、kubeconfig 路徑等欄位,稿沒設上限。
- 一個 kustomize 輸出含 200 個 Deployment、名字各約 30 字元,光工作負載名就超過 6000 位元組。原始指令截成空字串後仍超過上限,迴圈沒有終止的定義。
- 結果要嘛違反 S29 的 3500 上限,要嘛無窮迴圈。
severity: minor
- blocking: 否。需要大型 overlay 才觸發,但條款字面不成立。

**F10. 管理介面請求走 urllib,會受 `http_proxy` 影響,結束碼誤判成 2**
- 段落:〈驗收指令怎麼判〉管理介面的連法
- 引句:「用 Python 標準庫 urllib 送 GET、每次逾時 10 秒」
- 問題:urllib 預設讀環境變數 `http_proxy`。若有設代理、`no_proxy` 又不含 `127.0.0.1`,打 `127.0.0.1:<埠>` 的請求會送去代理。
- 稿沒有要求建立不走代理的 opener。企業環境(含 AKS 使用者)常見這個設定,結果是結束碼 2 的「管理介面連不上」,叢集其實正常。
- ⚠ 沒有實機驗證,是依 `urllib.request` 的環境代理行為推斷。
severity: minor
- blocking: 否。結果是驗不了,不是假通過。

**F11. 鉤子端「單行附加寫入待驗收檔」的寫法沒指定,既有的 `_home_cache_append_line` 在主程式裡不能被鉤子 import**
- 段落:〈收工擋怎麼接〉快取那點
- 引句:「鉤子端用既有的 `_cache_dir_under_home` 取得並檢查目錄(它也負責清掉 7 天以上的檔),主程式端用既有的 `_home_cache_write` 與 `_home_cache_append_line`」
- 問題:`_cache_dir_under_home` 在 `scripts/hooks/claude/_hookshared.py:27`,只回目錄、做檢查和清理。附加寫入函式 `_home_cache_append_line` 在 `scripts/lumos` 的 76557 行,鉤子是獨立檔不能 import。
- 稿沒說鉤子自己怎麼開檔附加(是否拒絕 symlink、非自己擁有的檔、`O_APPEND`、0600)。既有的 `_regular_own_fd` 只在主程式。
- 實作者要自寫一份開檔邏輯,這是 repo 慣例會被抓的「防護工具先找既有」缺口。
severity: minor
- blocking: 否。

**F12. kubectl 失敗的分類只用名稱描述,沒有判法**
- 段落:〈驗收指令怎麼判〉kubectl 呼叫失敗的分法、S27
- 引句:「清單宣告的工作負載或擴展規則在叢集上不存在(NotFound,或叢集沒有 ScaledObject 這種資源),結束碼 1」
- 問題:kubectl 對「NotFound」、「the server doesn't have a resource type」、連線失敗、Forbidden 的結束碼都是 1,只能靠 stderr 文字分。稿沒有說判斷依據。
- 無法歸類的失敗(例如憑證外掛的錯誤輸出)是回 2 還是回 1,也沒定義。
- 稿也沒說 `get deployment,statefulset -o json` 這種多型別查詢,在其中一種型別不存在時如何分辨。
severity: minor
- blocking: 否。

**F13. 〈沒過之後又部署〉訊息所需的資料,被「有效最新收據」的定義排除**
- 段落:〈收工擋怎麼接〉擋下那點、名詞〈批〉、S11 D
- 引句:「沒過之後又部署的印「沒過之後又部署了,要重驗」」(原文含引號,此處為摘錄,對應〈擋下〉那點)
- 問題:批指紋的收據欄只取「有效」收據(`start` 時刻不早於組內最新待驗收時刻)。D 情境裡 14:02 的沒過收據在 14:05 又部署後已經失效,查「有效最新收據」會得到「無」。
- 訊息需要的是「失效的沒過收據存在」這個資訊,稿沒說怎麼取。
- S11 D 的預期「輸出含又部署」,依字面的有效收據定義算不出來。
severity: minor
- blocking: 否。需要補一句「沒過之後又部署」的判法。

**F14. `--waive` 與 `--record-stop-block` 的結束碼沒定義**
- 段落:名詞〈放棄指令〉、S14、S24
- 引句:「`lumos deploy-verify --waive [--pending <編號>]… [--context <代號> --namespace <ns>] --note "<理由>"`」
- 問題:拒收、成功、成功但沒有任何待驗收符合(例如只帶 `--note` 卻沒有 `production: false` 的組)各回什麼結束碼,稿沒說。
- 範圍 1 的結束碼表只覆蓋 `start`/`finish`。agent 從結束碼判斷是否真的放棄了,這個空白會造成誤判。
severity: minor
- blocking: 否。

## 各節確認

- 〈名詞〉其餘:已讀,除 F1、F2、F6、F7 外沒有別的 finding。
- 〈範圍〉:除 F4(優先序)外已讀,無 finding。
- 〈不做〉:已讀,無 finding。
- 〈驗收清單格式〉:已讀,無 finding。
- 預期值表:逐列核對。
  - S1、S2、S3(A 與 B)、S4、S6、S8、S17(A 與 B)、S19(A 到 H)、S20、S22、S27 的字面算出來與預期相符。
  - S19 H 的結束碼 1 因優先序 1>3 成立(`availableReplicas` 小於 `updatedReplicas` 讓部署檢查回 3,仍輸給 S1 的 1)。這同時說明 F4 的矛盾只在「佇列檢查本身也失敗」時出現。
  - S5 G 與字面不符,見 F3。S11 D 見 F13。
- r2 與「r2 後 AKS 實測補四條」的四處改動,逐條查有沒有跟其他段落打架:
  - ① 排不進節點超過 5 分鐘算卡住:S5 H 與 I 的算法自洽。
  - ② 基準改看 revision 註記:S19 H 成立,但產生了 F4 的衝突。
  - ③ 死信佇列不列進清單:欄位表與 S3 自洽。
  - ④ 有擴展規則時 replicas 差異不算漂移:S15 C 自洽。稿沒說如何從 unified diff 文字判「只差 replicas 與 generation」,但條款有對應測試,不列為 finding。

## 實務隱患鏡頭

| 風險類 | 結論 |
|---|---|
| 金流 | 無。驗收只讀叢集與管理介面;正式環境不引導送測試訊息(S3)。 |
| 對外送出 | 無新增。只連消費專案自己的叢集;唯一例外(kustomize 遠端 base)稿已說明。見 F10 的代理問題,影響連線結果,不影響送出內容。 |
| 不可逆 | 無。驗收全程唯讀(S7),鉤子只讀本機設定。 |
| 併發 | 無。附加寫入、一張一檔、獨占建檔的做法與既有收工擋相同。F11 只是寫法未定。 |
| 資源 | 無新增。port-forward 的收尾稿已交代(S21);F9 是行長邊界。 |
| 權限 | 無新增。AKS 唯讀角色與 `kubectl diff` 的限制稿已寫明。 |
| 信賴、憑證 | 無新增。稿依單人威脅模型處理,帳密不落地。 |
| 效能 | 已知。預篩排在寫檔之前,REVISIT 會量。F1、F2 的修補(補前綴、補切段函式)不改變這點。 |
| 漏網(稿沒列) | 有,見 F1。shell 關鍵字、`bash -lc`、`eval` 的部署不在已知漏網清單。 |

## 固定席節點對照

我只讀了稿與 repo 程式碼,沒有逐篇打開附上的固定席節點全文,下面的判斷以程式碼為依據,標 ⚠ 的是不確定。

- 代理繞閘問人:稿只複製 `_Normalizer`,沒有改動 `bypass-ask-hook.py`,正本行為不受影響。複本範圍的問題見 F2。
- hook信任邊界:複本守衛的概念延續既有做法,不破壞該節點的承諾。⚠ 如果該節點對複本範圍有明文規定,F2 的缺口就是違反。
- 回合結束寫法檢查:稿沿用同一個 `stop-block` 目錄,檔名前綴 `<會談>.deploy-` 與 `<會談>.lint-` 不同,獨占建檔共用 `_claim_mark`,不影響既有收工擋。
- hook逾時預算:`_outer_budget` 與 `_inner_budget` 的算式沿用,但時限表的鍵與稿的三個時限對不上,見 F8。
- codex-harness:`_codex_entries` 對收工事件同名同形複製,稿用檔名跳過的做法可行,不破壞該節點宣稱的行為。

最嚴重 severity:major,blocking 共 4 條(F1、F2、F3、F4,另 F5 也是 blocking,合計 5 條:F1、F2、F3、F4、F5)。
