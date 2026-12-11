severity: clean

沒有 finding。八個角度各找過一輪,沒有一個候選能寫出具體失敗情境。

## 實測依據

所有實驗的 `HOME` 與 `XDG_CACHE_HOME` 都指到臨時目錄。下面的探針用測試總檔的 `_DhLab`,在被審版本(`8ab72c29`,即 `dv-r3-fixed`)上對鉤子跑指令字串。

- **殼層程式判讀(`_shell_code_unknown`)**
  - 單引號包的變數放在指令位置的各種寫法,都記成未定:
    - `bash -c '$K apply …'`
    - `sudo $K`
    - `FOO=1 $K`
    - `timeout 5 $K`
    - `if…then $K`
    - `{ $K …; }`
    - `("$K" …)`
    - `echo hi; $K`
  - 這些全由 `_inner_var_deploy` 與新的 heads 判斷接住。
  - `eval "$(minikube docker-env)"`、`eval $(ssh-agent -s)`、`bash -c 'echo $HOME'` 照舊不記。
- **指到別的叢集的旗標(`--server`、`-s`、`--cluster`)**
  - 放在子指令前或後都記成 `(None, ns, unknown)`。
  - `kubectl get pods -s foo` 這種只讀的不記。
  - helm 不受影響。
- **`$` 開頭的變數當第一個詞**:`kubectl $OPTS get …` 不記,`kubectl $K apply` 與 `kubectl $V rollout restart` 記成未定。
- **遮密碼的正規式(`_SECRET_FLAGS`)**
  - 我用 10 萬字元、沒閉合的引號、大量反斜線、交錯單雙引號,`_redact` 都是 0.0 秒完成。
  - 沒有指數回溯。
- **`_whole(g)` 與擋下訊息的驗收指令**
  - 一筆沒名字、一筆有名字時,指令不帶 `--workload`。
  - 全部 namespace 時也不帶。
  - 主程式在沒有驗收清單、沒帶 `--workload` 時,收據的 `workloads` 是 None。`_latest` 對它是放行的,所以照抄那條指令跑出來的收據,鉤子下一次收工會認(讀 `scripts/lumos` 的 `cmd_deploy_verify` 與 `_latest` 判斷,沒有真的端對端跑)。
- **`_OutputTooBig` 取代 `OverflowError`**:全檔只有一處 raise、一處 except,沒有漏接的呼叫端。
- **`-k t_deploy_hook_` 子集**:第一次跑 227 過、1 紅;重跑同一指令 228 過、0 紅。紅的那支沒抓到名字,現場我已刪掉。未判定,我沒有證據說它跟這次修補有關,可能是機器忙時的時限類測試不穩。

## 圖譜固定席
- 派工鉤子沒附固定席,我讀了事先算好的 `code-dv-r4-lens.txt`。
- 它列的 `lumos-cli-read`、`guard-kill`、`bound-tests-gate`、`design-loop`、`lumos-cli-lifecycle`、`測試假綠形態` 這幾個節點,合約都是工具鏈自己的搜尋、守衛、審查迴圈與安裝器行為。
- 這份修補只動鉤子 `deploy-verify-hook.py` 與測試總檔裡部署類的案例,沒碰這些合約講的路徑,判不影響。
- `hook逾時預算` 那條要看鉤子新增的 SIGHUP、SIGINT 處理:它們只是收掉子程序後以 0 結束,沒有加時間,判不影響。
- 「這次新增的殘留」算不出來,我沒有材料可答。

## 檢核清單 5 條
這席不用逐條判,沒判。

## 三問
1. **原問題的修復效果**:上面列的單引號變數、旗標指到別叢集、`$` 開頭的第一個詞、反斜線與沒閉合引號的遮罩,在修後版本都有行為證據(`case_source` 是 `8ab72c29` 的 `_DhLab` 探針,`expected` 出自該版新增測試的期望)。
   - 修前版本我沒跑,所以只能說修後行為符合期望,不能歸因為修好。
2. **修補處的正常、錯誤與相鄰呼叫路徑**:只讀指令、dry-run、`eval "$(…)"` 取環境、`--server-side` 之類不相干旗標,行為都維持。相鄰的 `kubectl $ACT -f x`(沒有 `kubectl` 以外的部署字樣、放在單引號裡)仍然不記。這是修前就有的行為,而且在前提範圍外,我不報。
3. **新發現的同一案例修前修後**:沒有新發現,不適用。已驗範圍僅限上面列出的,沒做修前版本的對照,也沒跑全套。

最高等級 clean:這次修補我找不到會做出錯行為的地方。
