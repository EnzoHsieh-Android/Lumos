severity: major

### E1 遮密碼:結尾是跳脫引號的未閉合值整段漏遮
severity: minor
blocking: 否
引句:「r"(?:'[^']*'|\"(?:[^\"\\]|\\.)*\"|\\.|'[^']*$|\"[^\"]*$|[^\s'\"\\])+", re.S)」
file: `scripts/hooks/claude/deploy-verify-hook.py`(`_SECRET_FLAGS`,修補檔 r4-repair-hook.patch 約第 24 行)
1. 輸入:`helm upgrade w ./c --set password="abc\" -n prod`。雙引號沒閉合,最後一個引號被反斜線跳脫。
2. 值的各個選項都吃不下 `"abc\" -n prod`:
   - 閉合的雙引號選項找不到收尾引號。
   - `"[^"]*$` 要求引號後面沒有別的引號,但這裡還有一個。
   - 單字元選項排除了 `"` 與 `\`。
   結果是 `password=` 被當成值吃掉,後面整段不遮。
3. 修後輸出 `helm upgrade w ./c --set ***"abc\" -n prod`,密碼 `abc` 明文存進待驗收檔。
4. 這種寫法會斷詞失敗而記成未定,所以指令原文一定會被存下來。
重現:把兩版的 `_redact` 載入後,餵上面那條指令。修後得 `--set ***"abc\" -n prod`。修前得 `--set password=*** -n prod`。短版 `--set password="abc\"` 也一樣(修前 `password=***`,修後 `***"abc\"`)。
歸因:有證據的修復回歸;修前:hook_old 的 `_redact` 回 `--set password=*** -n prod`(已遮);修後:hook_new 回 `--set ***"abc\" -n prod`(漏遮)。
同組另一個漏洞:ANSI-C 引號 `--from-literal pw=$'it\'s secret' -n dev` 修前修後都輸出 `pw=*** secret' -n dev`,`secret` 明文。單引號選項在 `\'` 就收尾了,屬原有漏查。
效能:20 萬字的各種病態輸入(連續 `\"`、`'a'"b"` 交錯、整串反斜線)都在 0.25 秒內,沒有回溯卡住。

### E2 單引號變數只認「那一段的第一個詞」,常見的包裝前綴都漏
severity: minor
blocking: 否
引句:「heads = [piece.split() for piece in re.split(r"[;&|\n]+", code)] if is_code else []」
file: `scripts/hooks/claude/deploy-verify-hook.py`(`_shell_code_unknown`)
1. 輸入:`bash -c '<前綴> $K $A' # kubectl apply`。執行檔和子指令都是變數,所以外層沒有部署字樣。`$K`、`$A` 在 `bash -c` 的單引號裡,由內層殼層展開。
2. 只有 `h[0].startswith(_LIT_DOLLAR)` 或 `h[0]=="eval"` 會判成未定。段首是下列任何一種,`$K` 都排在第二個詞以後。
3. 實測修後回 `[]`(不記)的前綴有:`(`、`if true; then`、`! `、`time`、`sudo`、`env`、`env -i`、`X=1`、`nohup`、`command`、`timeout 5`、`{`、`while true; do`、`for i in 1; do`、`case x in x)`、`"$K"`。
   - 前綴加上 `$(` 與反引號也漏。
   - `exec $K $A`、`xargs $K $A` 也漏。
   - 這些正是派工詞列的「子殼層括號、if/then、!、time、env/sudo、賦值前綴、$(...)」。
4. 計劃 S39 寫的是「站在指令位置」,這個實作只做到「站在某一段的第一個詞」。
5. 前提很窄:`$K` 和部署字樣得不在同一個參數裡,否則 `_inner_var_deploy` 會先攔下。實測 `bash -c 'sudo $K apply -f a'` 會被記成未定,所以只有「兩個都是變數」才漏,因此是 minor。
6. 反向沒有誤擋:`echo $HOME`、`ls $D`、`cd $D && ls`、`export X=$Y`、`grep "$" f`、`awk '{print $1}'`、`sed 's/a/$1/'`、`test -n "$X" && echo ok` 都回 `[]`。
重現:`bash -c 'sudo $K $A' # kubectl apply` 修後 `[]`。對照 `bash -c 'echo hi; $K $A' # kubectl apply` 修後回未定。
歸因:有證據的原有漏查(修補只補了第一個詞);修前:這些輸入全回 `[]`(修前單引號的 `$` 整個不算);修後:前綴那些仍回 `[]`,第一個詞與 `;`、`&&`、`||`、`|`、換行之後的段首改成回未定。

### E3 「eval 或殼層吃進指令替換、裡面印字」的判斷只認 echo 等八個詞,且跟「誰吃進去」沒有綁定
severity: minor
blocking: 否
引句:「if any(_first_exe(w) in _SHELLS for w in outer) and any(_first_exe(w) in _INERT_EXES and _loose_deploy(" ".join(w)) for w in inner):」
file: `scripts/hooks/claude/deploy-verify-hook.py`(`_Recorder.run`)
1. 漏記(沒綁定測試)。派工詞點名 `cat`,但 `_INERT_EXES` 只有 echo、printf、grep、egrep、fgrep、rg、man。
   - `eval "$(cat <<< 'kubectl apply -f a -n dev')"` 修後回 `[]`。
   - `bash -c "$(cat <<'EOF'\nkubectl apply -f a -n dev\nEOF\n)"` 修後回 `[]`。
   - `eval "$(sed s/x/kubectl/ <<< 'x apply -f a')"` 也回 `[]`。
   - 同樣漏的還有 `source <(echo kubectl apply -f a)` 與 `. <(echo …)`(`source` 與 `.` 不在 `_SHELLS`),`echo kubectl apply -f a | xargs sh -c`。
   - `bash <(echo …)` 與 `eval "$(echo …)"` 有記到。
2. 誤擋:條件只要求同一條命令裡「任何一段」以殼層開頭,不要求這個殼層吃的就是那個替換。
   - `kubectl get cm apply -n dev; git commit -m "$(echo fix helm upgrade)"; bash t.sh` 修後記未定(修前 `[]`)。
   - `bash run.sh && echo "$(echo kubectl apply was run)"` 也記未定。
   - 收工會被擋到使用者用 `--waive` 為止。
3. 計劃 S39 寫「echo、printf 等」,所以名單不算違約。擋收工的前提是同一條命令裡也有部署字樣,不算常見,所以兩個方向都是 minor。
重現:對 hook_new 的 `Recorder.run` 餵上面的指令,結果如上。
歸因:漏記是有證據的原有漏查(修前也是 `[]`)。誤擋的第二組是有證據的修復回歸(修前 `[]`、修後未定)。

### E4 `-s` 黏值與 helm `--kube-apiserver` 沒歸入「換叢集」
severity: minor
blocking: 否
引句:「_OTHER_CLUSTER_FLAGS = ("--cluster", "-s", "--server")」
file: `scripts/hooks/claude/deploy-verify-hook.py`(`_scan_args`)
1. 輸入一:`kubectl -n dev apply -f a.yaml -shttps://x`。`-s` 後面直接黏值,pflag 吃得下。
   - 實測 `seg["other"]` 為 False。
   - 帶空白或等號的寫法都是 True。
2. 輸入二:`helm upgrade web ./c -n dev --kube-apiserver https://x`(等號寫法同)。
   - 條件是 `not helm`,所以 helm 完全不看。
   - `--kube-apiserver` 與 `--kube-ca-file`、`--kube-token` 實測都是 other=False,會用 kubeconfig 讀出的叢集與 namespace 記成「已定」。
3. 後果:待驗收綁到錯的叢集,收工只會要求驗那個叢集。
4. 計劃 S39 條款只寫 kubectl 的 `-s`、`--server`、`--cluster`,所以黏值是實作沒做到,helm 是條款外。這個旗標寫法很少見。
重現:兩條指令實測 other=False。
歸因:有證據的原有漏查(修前所有 `-s` 與 `--server` 都 other=False)。

### E5 守著「站在指令位置」的測試改壞照綠
severity: major
blocking: 是
引句:「return any(h and (h[0].startswith(_LIT_DOLLAR) or (h[0] == "eval" and _LIT_DOLLAR in " ".join(h))) for h in heads)」
file: `scripts/hooks/claude/deploy-verify-hook.py`(`_shell_code_unknown`)
1. 守著 S39 這條的是 `t_deploy_hook_indirect_exe_is_unknown`。
2. 測試裡單引號的案例只有 `bash -c '$CMD'` 與 `bash -c 'eval "$CMD"'`,都是第一段第一個詞。測試沒有 `;`、`&&`、`|`、換行之後才出現變數的案例。
3. 其他單引號案例(`bash -c '$K apply -f x.yaml -n prod'` 等)都有部署字樣,被 `_inner_var_deploy` 在前面攔下,沒走到 `heads`。
4. 具體改壞:把 `re.split(r"[;&|\n]+", code)` 改成 `re.split(r"[;]+", code)`。
5. 這代表 S39「有 -c 時單引號保護的變數站在指令位置也算」只被驗了最簡單的一種站位。
重現:
- 把修後的 scripts 與 docs 解到臨時目錄,把上面那行的切分改成 `[;]+`,在那裡跑 `python3.14 scripts/test_lumos.py -k t_deploy_hook_indirect_exe_is_unknown`。結果 `70 passed, 0 failed`,已用 grep 確認改動套上。
- 對照:把 `if is_code else []` 改成 `if False else []`,同一測試紅 2 條(單引號包的變數、單引號裡再 eval 變數)。證明測試有載入,但只守第一段第一個詞。
歸因:有證據的原有漏查(這組案例是這輪才加,測試從沒守過這個站位);修前:同一改壞對修前程式不適用(修前沒有這個判斷);修後:如上,測試照綠。

### 檢核清單
- 「共享狀態有沒有鎖保護」:誤報。這份修補沒有動到任何共享狀態,且併發屬範圍外。
- 「檔案 handle 有沒有 with 或確定 close」(三條命中鉤子):誤報。
  - 修補只動 `_read_capped` 的例外類別,關閉的 `finally` 沒變。
  - `_Recorder._read_capped` 在 `finally` 關了 `proc.stdout`。
- 第五條命中 `scripts/lumos`,不在我這份 patch 內,沒有材料可判。

### 其餘已查項目(沒有 finding)
- 殼層選項的處理:`-c --`、`-x`、`-o`、`+o pipefail`、`-ceo`、`-eco`、`-c -o pipefail`、`-O extglob`、`--rcfile f`、`--rcfile=f`、`--norc`、`--init-file f -i`、`-l`、`-c` 後帶多餘參數、`-s`、腳本路徑是變數,正反例都符合 S39。
- eval:每個參數都算程式,`eval -- '$K $A'`、`eval x '$K'` 都記未定。
  - 附帶現象:`eval echo "$HOME"` 在同一條命令有部署字樣時也記未定,屬「每個參數都算」的設計後果,不另報。
- 「變數後面緊接唯讀子指令」:`kubectl $F get/wait/exec`、`helm $F list/status` 不記,`apply`、`delete`、`rollout`、`upgrade` 記未定。`kubectl $F delete get` 也記未定。
- `kubectl --server-side` 與 `-o yaml` 沒有被誤判成換叢集。
- `_NS_MAX` 與 namespace 用字典去重:邏輯正確,也有案例。
- 這輪沒有覆蓋到的範圍:名字驗證、清單檔讀取、收據與待驗收檔的壞格式、大型巢狀指令。這些程式不在 r4-repair-hook.patch 的差異內,我沒有另行實測。

### 圖譜鏡頭(固定席)
- 固定席列的是 `lumos-cli-read`、`guard-kill`、`bound-tests-gate`、`design-loop` 等節點的 ★INVARIANT★。這份鉤子修補不碰這些行為(search 過濾、guard kill 退出碼、綁定測試閘、處置閘),判不影響。
- 「這次新增的殘留」一段在材料裡沒有內容,沒有材料可答。

### 三問
1. 原問題的修復效果(用真鉤子實跑,修前修後同一輸入):
   - 修好:
     - `bash -c '$K $A'`(單引號的變數在指令位置)、`bash -c -- '$K $A'`、`bash +o pipefail -c`、`-ceo pipefail`、`--rcfile f -c`,修前 `[]`,修後未定。
     - `eval "$(echo kubectl apply …)"`、`bash -c "$(printf …)"`,修前 `[]`,修後未定。
     - `kubectl $F get`、`helm $F list`,修前未定,修後不記。
     - `-s`、`--server`、`--cluster`(含子指令後面)修後 other=True。
     - 未閉合引號的值,例如 `--set password="abc def -n prod`,修前輸出 `--set ***"abc def -n prod`(值露出),修後 `--set password=***`。
     - 跳脫空白、`"a\"b c"`,修前露出後半,修後遮乾淨。
   - 沒修好:E2、E3、E4。
2. 修補處的正常、錯誤與相鄰路徑:
   - 仍成立:`echo $HOME`、`ls $D`、`awk '{print $1}'`、`grep "$" f` 不誤擋。
   - 仍成立:`eval "$(ssh-agent -s)"`、`eval "$(minikube docker-env)"`、`eval "$(direnv export bash)"` 不記。
   - 仍成立:`bash $S`、`bash -s`、`echo … | bash`、`| sh -s`、`bash -x $S` 維持記未定。
   - 仍成立:帶版本號的執行檔名沒被這輪動到。
   - 變壞:E1(遮密碼回歸)。
   - 變壞:E3 的第二組誤擋(同命令有 bash 加上別處替換印字帶部署字樣)。
3. 同一案例修前修後:每條 finding 的「歸因」行已寫。方法是把兩個版本的鉤子檔(`git show` 取出)分別載入,用我寫的假 `_Recorder` 外殼餵同一條指令,量判斷結果。
   - 限制:這個外殼蓋掉了 `_write`、`_emit` 與 kubectl 呼叫,所以只能比「記未定」與「是否進入記錄」,不含實際寫檔內容。
   - 修前測試證據我沒另跑。

最高等級是 major:守著 S39「站在指令位置」的測試改壞照綠(E5),修補本身另有一個遮密碼的小回歸(E1)。
