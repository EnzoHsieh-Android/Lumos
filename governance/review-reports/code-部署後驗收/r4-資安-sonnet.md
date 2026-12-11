severity: minor

我跑了鉤子的新舊兩版(修前 `ee42076e`、修後 `8ab72c29`)。每次都用假 kubectl,`HOME` 和 `XDG_CACHE_HOME` 指到臨時目錄。沒有找到 blocker 或 major。下面四條都是縱深防禦或部署指令記不到的漏洞,不是能直接執行任意碼的洞。

### S1 helm 的 `--kube-apiserver` 與 `--kube-token` 沒被當成「指到別的叢集」,收據可以被頂替,token 也沒遮
severity: minor
blocking: 否
引句:「elif not helm and name in _OTHER_CLUSTER_FLAGS:」
file: `scripts/hooks/claude/deploy-verify-hook.py`(`_scan_args`)
1. 誰:照常操作的 AI 或使用者。從哪:`helm upgrade rel ./chart --kube-apiserver https://prod:6443 --kube-token SECRETTOKEN123`。
2. 這一輪新加的「換叢集」判斷只在 kubectl 生效(`not helm`),helm 的直連旗標完全不看。
3. 結果:這筆被記成 kubeconfig 當下的 `ctx1`、`named`,不是「不確定哪個叢集」。於是 `ctx1` 的驗收收據就能讓收工放行,但實際部署到了別的叢集(拿別的目標的收據頂替)。`--kube-token` 的值也不在 `_SECRET_FLAGS` 裡,原文留在 `~/.cache/lumos/deploy-verify/<會談>.pending.jsonl`(權限 0600)。計劃已寫明不遮「沒列到的旗標名」,所以 token 這半條只是提醒,不算違規。
重現:實跑修後版,待驗收檔內容為 `[('named','ctx1','default',[],'')]`,command 欄位是 `... --kube-apiserver https://prod:6443 --kube-token SECRETTOKEN123 --set a=***`。
歸因:有證據的原有漏查;修前:同一指令也記成 `named ctx1`(修前沒有「其他叢集」這個判斷);修後:結果相同,所以這一輪的修補沒有補到 helm。

### S2 kubectl 的 `-s` 接值寫法(`-shttps://…`)沒被認成指到別的叢集
severity: minor
blocking: 否
引句:「elif not helm and name in _OTHER_CLUSTER_FLAGS:」
file: `scripts/hooks/claude/deploy-verify-hook.py`(`_scan_args`)
1. 誰:照常操作的 AI。從哪:`kubectl delete deploy/foo -shttps://prod:6443`。
2. 這個判斷用旗標名完全比對。`-s URL`、`-s=URL`、`--server`、`--cluster` 都擋得到,黏在一起的 `-sURL` 對不上,會落到「用掉一個詞」的分支。同一個函式裡 `-nprod` 這種黏寫是認得的。
3. 結果:這筆被記成 `named ctx1/default`,拿 `ctx1` 的收據就能收工。
重現:修後版回 `[('named','ctx1','default',['foo'],'')]`;`-s https://…` 與 `-s=https://…` 都回 `unknown`。
歸因:有證據的修復不完整;修前:`-s` 的各種寫法都記成 `unknown ctx1`(只是「讀不出 namespace」);修後:空格與 `=` 兩種寫法改記未定,黏寫仍記成 `ctx1`。

### S3 遮密碼的樣式還有兩種常見寫法遮不到
severity: minor
blocking: 否
引句:「r"(?:'[^']*'|\"(?:[^\"\\]|\\.)*\"|\\.|'[^']*$|\"[^\"]*$|[^\s'\"\\])+", re.S)」
file: `scripts/hooks/claude/deploy-verify-hook.py`(`_SECRET_FLAGS` 與 `_redact`)
1. 輸入一:`helm upgrade x . --set \<換行>  db.password=Sup3rSecret`(旗標和值之間有行尾續行)。輸出:`--set ***  db.password=Sup3rSecret`,值原樣留下。
2. 輸入二:`--set db.password=$'it\'s Sup3r Secret'`(ANSI-C 引號,值裡有轉義的單引號)。輸出:`db.password=*** Sup3r Secret'`,後半截漏出。
3. 漏掉的字存進待驗收檔(0600)。只有「讀不出部署到哪裡」那一類,擋下訊息會再印出 `safe(原始指令)`。這些字本來就是 AI 自己打的,所以只算縱深防禦。
4. 已確認有效:`\"` 跳脫、沒閉合的 `"` 或 `'`、`\ ` 跳脫空白、`--set=…`、`--from-literal pw="$(…)"` 都遮得掉。
重現:`_redact()` 直接餵上面兩串,輸出如上。
歸因:有證據的原有漏查;修前:沒有跳脫與沒閉合引號的處理,這兩種同樣漏;修後:仍漏。

### S4 用變數同時代換執行檔和動詞時,鉤子完全沒記到
severity: minor
blocking: 否
引句:「return None if pos and pos[0] in _READONLY_SUBS[exe] else _UNKNOWN_SEG」
file: `scripts/hooks/claude/deploy-verify-hook.py`(`_classify` 與 `_shell_code_unknown`)
1. 誰:照常操作的 AI。從哪:`K=kubectl; ACT=apply; $K $ACT -f x.yaml`,或 `K=kubectl; ACT=apply; bash -c '( $K $ACT -f x.yaml )'`,或 `bash -c 'sudo $K $ACT …'`、`bash -c 'if true; then $K $ACT …; fi'`。
2. 這些寫法裡整串沒有任何一個詞是字面的部署動詞,所以 `_inner_var_deploy` 和「站在指令位置」的判斷都漏接。
3. 結果:`pending` 完全沒有記錄,收工不會被擋。
4. 這一輪新加的「變數後面緊接唯讀子指令不記」放寬,我試了 `kubectl $A get -f x.yaml`,只會放掉 `get` 這類唯讀子指令,動詞若是變數接寫入子指令仍記 `unknown`(`kubectl -n a $V delete deploy/x` 有記)。所以這個放寬本身沒放掉真的部署。
重現:四條都回 `[]`。
歸因:有證據的原有漏查;修前:同樣四條都是 `[]`;修後:`bash -c '$K $ACT …'` 這種寫法改記成 `unknown`,其餘三條仍是 `[]`。

### 其他逐類結論
- ① 提示注入:已看,無新洞。待驗收裡的名字、namespace 與指令字串都有過濾(`_K8S_NAME`、`_CTX_NAME`、`_plain`、`shlex.quote`、`_safe_path`)。「可照抄的驗收指令」的各個詞都經過 `shlex.quote`。清單檔裡的 namespace 名稱也限 `_K8S_NAME`。
- ② 讀寫與執行越界:已看,無新洞。`_trusted_lumos` 只收絕對路徑、屬於自己、別人不可寫的檔。會談代號經 `_mark_name` 消毒,不能帶路徑分隔。待驗收檔用 `O_NOFOLLOW`、0600。`kubectl config view` 不會執行 kubeconfig 裡的外掛。
- ③ 其他:`eval "$(echo kubectl apply -f x)"` 修前記不到,修後記成 `unknown`;`bash -c -x '…apply…'` 修前修後都記得到;`kubectl --server https://h apply` 修前記成 `ctx1`,修後改記未定。

### 我看過的檔
- 修補差異 `r4-repair-hook.patch`:全文逐行讀,上述行為都用修前、修後兩版實跑過。
- `scripts/hooks/claude/deploy-verify-hook.py`:`_trusted_lumos`、`_redact`、`_classify`、`_scan_args`、`_Recorder`、`_verify_cmds`、`_block_item`、`_on_stop`、`entry` 都讀了。
- `scripts/hooks/claude/_hookshared.py`:`_safe_path`、`_mark_name`、`_cache_dir_under_home`、`_claim_mark`。
- `scripts/lumos`:只看 `cmd_deploy_waive` 讀待驗收檔的地方。
- 其餘幾包只看了修補差異對它們的描述,沒有逐行讀:`merge-claude-settings.py`、測試總檔、筆記、`.lumos/lint-waivers.json` 和四本帳(`r4-repair-test.patch`、`r4-repair-docs.patch` 等,沒有實跑 `lumos deploy-verify` 本體)。

### 三問(修補鏡頭)
1. 原問題的修復效果:
   - 遮密碼:帶反斜線跳脫的 `"…\"…"`、沒閉合的引號,修後都遮得掉。
   - `-s` 與 `--server`、`--cluster`:除了 S2 的黏寫之外,修後都改記成「不確定哪個叢集」。
   - `eval "$(echo kubectl apply …)"`:修前 `[]`,修後 `unknown`。
   - 沒有 `--workload` 的收據:`_whole` 現在由收工比對與擋下訊息共用,我沒有另外實跑這條路。
2. 修補處的相鄰路徑:
   - `kubectl $FLAGS get pods` 不再誤記成未定(修前 `unknown`,修後只記 `named`),這是放寬。
   - 變數後面接寫入子指令仍會記。
   - 未涵蓋的相鄰路徑是 S1、S2、S4。
3. 新發現的同一案例修前修後:S1、S2、S4 兩版結果見上,都是原有漏查。S3 修後仍漏。這四條都沒有新引入的回歸。

整體只有 minor:沒有 blocker 或 major,四條都是縱深防禦或少見寫法漏記。
