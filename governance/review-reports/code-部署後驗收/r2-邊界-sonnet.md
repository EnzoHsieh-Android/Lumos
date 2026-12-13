severity: minor

我拿被審版本(186c89ca)和修前版本(69c49875)的鉤子,在隔離的 HOME 和假 kubectl 下各餵了約 150 個指令字串、十幾種清單檔與收據檔。結果是找不到會讓守衛被繞過的新洞,但有三處多擋或漏判,另有一處名字驗證沒擋到換行。四條都是 minor。

### E1 唯讀的 `helm diff upgrade` 被記成未定,收工會被擋
severity: minor
blocking: 否
引句:「return _UNKNOWN_SEG if sub not in _READONLY_SUBS[exe] and any(x in _DEPLOY_WORDS[exe] for x in pos) else None」
file: `scripts/hooks/claude/deploy-verify-hook.py:837`
1. 輸入:`helm diff upgrade web ./chart -n dev`。helm-diff 外掛是部署前最常跑的唯讀比對。
2. `_classify` 走到 `sub="diff"`。唯讀名單 `_READONLY_SUBS["helm"]` 沒有 `diff`,`pos` 又含 `upgrade`,於是回 unknown。
3. 只讀、沒動叢集的指令被記成待驗收。收工時實測被擋:「讀不出部署到哪裡」。`helm diff rollback r 3` 同樣。
重現:修後 `unknown`,收工 `decision: block`;修前 `NOREC`(沒記)。
歸因:有證據的修復回歸;修前:同指令記 0 筆,收工不擋;修後:記 1 筆 unknown,Stop 擋下。
測試缺口:`t_deploy_hook_indirect_exe_is_unknown` 只涵蓋 `helm secrets upgrade`(該擋),沒有唯讀外掛的反例。

### E2 殼層帶了任何變數參數就記未定,和有沒有部署字樣無關
severity: minor
blocking: 否
引句:「if any(_lit(a) is None or _mentions_deploy(a) or _inner_var_deploy(a) for a in rest):」
file: `scripts/hooks/claude/deploy-verify-hook.py:808`
1. 輸入:`eval "$(minikube docker-env)" && kubectl rollout status deploy/x`。同族的還有 `kubectl get pods -n asset; bash ./run.sh $X` 和 `helm lint ./chart --set a=b; bash check.sh "$HOME"`。
2. 預篩只要整串有 kubectl 或 helm,加上任一部署字樣的子字串就放行。`rollout`、`set`(`asset`、`--set` 都含)都算。接著 `_classify` 對 eval 或 bash 這一段,只要任一參數是變數就回 unknown。
3. `rollout status` 是收工前最常跑的查看指令,卻因為同一串裡有 `eval "$(…)"` 被記成待驗收。實測收工被擋。程式裡「殼層的參數有變數但沒有部署字樣」那個測試用例只守住 `bash -c 'echo $HOME done'`。
重現:修後這三串都記 `unknown`;修前都是 `NOREC`。
歸因:有證據的修復回歸;修前:三串都記 0 筆;修後:各記 1 筆 unknown,第一串收工擋下。

### E3 變數當子指令(`kubectl $v`)仍漏記,跟本次補的「變數當執行檔」同一類
severity: minor
blocking: 否
引句:「if sub not in _DEPLOY_WORDS[exe]:」
file: `scripts/hooks/claude/deploy-verify-hook.py:835`
1. 輸入:`for v in apply delete; do kubectl $v -f x.yaml; done`、`ACTION=apply; kubectl $ACTION -f x.yaml`、`V=upgrade; helm $V r ./c`。
2. 預篩過了,因為整串有 kubectl 和 apply。`_classify` 的 `sub` 是 `$v`,不在部署字樣內,也沒有部署字樣出現在 `pos`,於是回 None。
3. 整串沒有記任何一筆,守衛被繞過。這次修補只處理了變數當執行檔,漏了變數當子指令。
重現:修前修後都是 `NOREC`。
歸因:有證據的原有漏查;修前:`NOREC`;修後:`NOREC`。

### E4 名字驗證的 `$` 放過結尾換行,等於沒做到「帶換行就拒絕」
severity: minor
blocking: 否
引句:「_K8S_NAME = re.compile(r"^[a-z0-9](?:[a-z0-9.-]{0,251}[a-z0-9])?$")」
file: `scripts/hooks/claude/deploy-verify-hook.py:577`
1. 輸入:`-f nl.json`,內容是 `{"kind":"Deployment","metadata":{"name":"x\n","namespace":"ns\n"}}`。
2. `$` 會比對在結尾換行之前,`_emit` 的驗證放行,記成 `named`、ns 是 `'ns\n'`、names 是 `['x\n']`。`_CTX_NAME` 的 `{0,199}$` 同理。主程式的同名正規式 `_DV_K8S_NAME` 也有同樣寫法。
3. 後面的 `_plain` 擋住了,收工訊息退回「叢集代號、namespace 或路徑含不能照抄的字元,自己組驗收指令」,沒有注入。但驗證本身沒做到宣稱的「換行當場拒絕或記未定」,是後面那道在補。結尾只能多一個換行,構不成注入。
重現:修後 `named ns\n`;修前也是 `named ns\n`(修前根本沒驗證)。
歸因:未判定,修前沒有這道驗證,只能說修補沒擋到換行。

### 沒有發現問題的路徑(各挑具體輸入走過)
- **「不記」名單(echo、printf、grep、man、rg)**:`echo a |& xargs kubectl delete pod`、`echo a & xargs …`、`echo a || xargs …`、換行、`(echo a; xargs …)`、`echo \`kubectl apply\``、`printf "%s" "$(helm upgrade r c)"`。全部照記,沒有漏。
- **唯讀子指令與試跑旗標**:`--dry-run`、`--dry-run=client` 不記。`echo --dry-run; kubectl apply -f x` 照記。`kubectl wait …; kubectl delete deploy x` 照記。
- **新判斷**:帶版本號執行檔(`kubectl-1.28`、`helm3`)、`if`、`while !`、`until`、`$K apply`、`K=kubectl; bash -c "$K apply"`、heredoc 餵 bash、`| sh`、`| sudo bash -s`、`| env bash`、同次呼叫換叢集,正反輸入都對。
- **名字**:開頭減號、大寫、全形、空字串、過長(超過 200 字元)都落到未定。
- **清單檔**:CRLF、單獨 CR、`-fcrlf.yaml`、`-f=`、`--filename=`、非 UTF-8、4MB 以上檔都正確。具名管道修後立即回未定,修前版本掛到 60 秒逾時才被我砍掉。目錄 200 個檔記、201 個檔記未定。`-R` 深 30 層、`-k` 沒檔都記未定。
- **收據與待驗收檔**:空檔、`repo` 是整數、串列或物件,`workloads` 是空串列、字串或缺欄,`deployments` 是字串、整數或物件,都不當掉。收據涵蓋與不涵蓋的判定都對。
- **大輸入**:20000 字元內的 2400 個 kubectl 詞接在 xargs 後面、800 段 xargs、1500 段 kubectx、2000 層 `$(` 巢狀、500 個 scale,都在 0.2 秒內。超過 `MAX_LEN` 的走字面判。

### 測試能否抓到改壞
- 有守住:`S_ISREG`(管線檔測試)、`_DIRS_MAX`(2100 個子資料夾)、尾端讀取(超過 2MB 的 pending 檔)、別的 repo 的 450 張收據、`workloads` 涵蓋、`_RETARGET`(8 種換叢集寫法)。
- 守不住:`_INERT_EXES` 裡的 `man`、`printf`、`rg`(測試只用 echo 與 grep),拿掉不會紅,但被保護的行為影響很小。E1、E2、E4 的反例也沒有測試。這幾項沒有實際改壞後跑測試,是靠比對測試內容判的。

### 檢核清單(5 條)
- `deploy-verify-hook.py:90` 併發(共享狀態有沒有鎖):誤報。`_BUDGET_START` 是單程序內的全域,這個 repo 不審併發。
- `:1067` open 有沒有確定 close:誤報。實際是 `with open(f, "rb")`,前面的 `os.stat` 沒有留 handle。
- `:1204` open:誤報。`os.open` 的 fd 在 `finally: os.close(fd)`。
- `:1326` open:誤報。是 `with open`,並先用 `fstat` 取檔案大小。
- `scripts/lumos:47841` open:不在我這一包的檔案範圍,沒判。

### 圖譜鏡頭
派工詞說鏡頭計算超時、沒附固定席筆記,依派工詞不逐條答。我只從 diff 看到:修補的行為和計劃條款 S9、S10、S11、S31 對得上,沒看到破壞合約。E1、E2 的誤擋與 S31 寫的「只是查看進度的迴圈不記」有張力,見 E2。

### 三問
1. **原問題修復效果**:
   - 具名管道卡住:修前 `kubectl apply -f pipe.yaml` 掛到 60 秒逾時;修後立即回 unknown。輸入、指令和 `before`/`after` 見上面的清單檔一節;`comparison` 同輸入同環境可比,歸因為有證據的修復。
   - `-f檔名` 黏寫:修前 `-fcrlf.yaml` 記 `named default []`,修後記到 `['crlfdep']`,歸因為有證據的修復。
   - 變數當執行檔:`K=kubectl; $K apply -f x.yaml`、`cmd="kubectl apply …"; eval "$cmd"`、`bash <<EOF`、`| sh` 修前是 `NOREC`,修後都記 unknown,歸因為有證據的修復。
   - `while !` 與 `until`:修前記未定,修後記具名,歸因為有證據的修復。
2. **正常、錯誤與相鄰路徑是否仍成立**:
   - 該維持的路徑成立:`kubectl apply -f x.yaml`、`grep … && kubectl scale`、`--dry-run` 不記、`echo kubectl apply` 不記、`kubectl config use-context c2 && …` 記到 c2。
   - 相鄰路徑出問題:E1、E2 是新增規則誤判唯讀指令為部署;E3 是同族變數寫法仍漏。
3. **新發現的同一案例修前與修後**:
   - E1、E2:修前不記,修後記 unknown 並在收工被擋。
   - E3:修前修後都漏。
   - E4:修前沒有驗證,修後驗證放過結尾換行。

最高等級是 minor:守衛沒有新的被繞過路徑,只有兩種新增規則多擋唯讀指令,加一個漏記和一個驗證缺口,都有 waive 可以收尾。
