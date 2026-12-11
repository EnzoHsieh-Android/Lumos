severity: major

### E1 驗收提示叫人用 `--workload` 跑,可是這樣跑出的收據永遠清不掉那一組
severity: major
blocking: 是
引句:「whole = any(not [n for n in (r.get("deployments") or []) if isinstance(n, str)] for r in g["recs"])」
file: `scripts/hooks/claude/deploy-verify-hook.py:_problems`(`_verify_cmds` 同檔)
1. 輸入:同一會談先 `kubectl apply -f m/cm.yaml`(只有 ConfigMap,記到的工作負載名是空清單),再 `kubectl apply -f m/d.yaml`(Deployment web),兩筆都是 ctx1/prod。
2. 修補後 `_problems` 算出 `whole=True`:有一筆沒記到名字,只驗指名工作負載的收據(`workloads` 非 None)一律不算。
3. 但 `_verify_cmds` 沒跟著改。它仍從同組各筆收集名字,印出 `lumos deploy-verify start/finish ... --workload deployment/web`。照抄執行寫出的收據正是 `workloads=["web"]`,不算數。要過只能跑不帶 `--workload` 的整個 namespace 驗收,或放棄。
4. 實際效果:提示要求一條永遠清不掉的指令。因為同一批只擋一次,第二次 Stop 只剩 systemMessage 警告。使用者拿到錯的指示,AI 白跑一輪驗收。
5. 範例裡的組合(先只套 ConfigMap 或 Service,再套 Deployment)很常見,`kubectl apply -f 目錄 -n ns` 也會記到空名單。
重現:用假 HOME、假 kubectl 餵兩次 PostToolUse,再寫 `workloads=["web"]` 的收據,然後送 Stop。
- 修前:輸出空字串,放行。
- 修後:輸出 `{"decision": "block", ...--workload deployment/web ...}`。
- 修後改寫「不帶 workloads 的收據」:放行。
歸因:有證據的修復回歸;修前:`stop(v=old)` 帶 `workloads=["web"]` 收據,輸出空;修後:同輸入,輸出 block 且指令含 `--workload deployment/web`。載入的版本是 `git show 186c89ca` 與 `git show ee42076e` 各自存成檔再跑。

### E2 殼層 `-c` 後面又接選項時,程式位置抓錯,變數形式的部署指令被當成沒事
severity: minor
blocking: 否
引句:「code = rest[k + 1] if k + 1 < len(rest) else ""」
file: `scripts/hooks/claude/deploy-verify-hook.py:_shell_code_unknown`
1. 輸入(同一次呼叫裡別處有部署字樣,預篩才會過):
   - `bash -c -- "$DEPLOY"; kubectl rollout status deploy/web`
   - `bash -c -x "$DEPLOY"; ...`
   - `bash -c -o pipefail "$DEPLOY"; ...`
   - `bash -ceo pipefail "$DEPLOY"; ...`
2. 遇到含 c 的詞就把下一個詞當程式。bash 實際上 `-c` 之後的選項還會繼續解析,真正的程式在後面。這裡 `code` 被設成 `--`、`-x`、`-o` 或 `pipefail`,沒有 `$`,所以回 False。
3. 壞在哪:變數裡的部署指令完全沒記。修前每個參數只要 `_lit(a) is None` 就記未定,這幾種寫法都記了。
重現:`kinds()` 走 `_classify`,修前是 `['unknown', None]`,修後是 `[None, None]`。對照 `bash -c "$DEPLOY"` 兩版都是 `['unknown', None]`。
歸因:有證據的修復回歸(僅限選項接在 `-c` 後面的寫法)。
- 另有原有漏查:`bash -c '$CMD'; kubectl rollout status deploy/x` 與 `bash -c 'eval "$CMD"'; ...` 兩版都是 `[None, None]`。單引號內的 `$` 被換成占位字元,`"$" in code` 為 False。docstring 寫「程式本身是變數」,實際沒涵蓋這種寫法。
- 兩條寫法都罕見,所以只標 minor。

### E3 存檔前遮密碼:逸出引號與反斜線空白會漏尾巴,`kubectl set env` 沒涵蓋
severity: minor
blocking: 否
引句:「(?:=|\s+))([A-Za-z0-9_.\[\]-]+=)?(?:'[^']*'|\"[^\"]*\"|[^\s'\"])+")」
file: `scripts/hooks/claude/deploy-verify-hook.py:_SECRET_FLAGS`
1. 輸入與遮罩結果(都是跑 `_redact` 的實測):
   - `--set pw="a\" b c"` 變成 `--set pw=*** b c"`,逸出的 `\"` 讓值提早結束。
   - `--set pw=ab\ cd` 變成 `pw=*** cd`。
   - `kubectl set env deploy/x PASSWORD=zzz` 原樣存下,不在旗標名單裡。
2. 經過 `_write` 的 `_redact(self.cmd)[:_CMD_KEEP]`。
3. 壞在哪:這些密碼片段會以明文存進 `~/.cache/lumos/deploy-verify/<會談>.pending.jsonl`。檔案權限 0600,單人環境,所以只標 minor。
重現:`_redact` 對上述字串的輸出如前。
歸因:未判定。修前根本沒有遮罩,不算回歸,也不是修補造成的新洞。

### E4 子指令是變數時記未定,平常的唯讀指令也可能被誤擋
severity: minor
blocking: 否
引句:「return _UNKNOWN_SEG                          # 子指令是變數(kubectl $ACTION -f x.yaml)」
file: `scripts/hooks/claude/deploy-verify-hook.py:_classify`
1. 輸入:`kubectl $KFLAGS get deploy -o name | grep -c create`。預篩因為整串有 `create` 就過了。
2. `sub = args[p]` 是 `$KFLAGS`,修補後一律回 `unknown`。修前回 None。
3. 壞在哪:一筆「未定」待驗收會讓收工被擋,使用者得放棄。要同時符合「kubectl 後第一個位置詞是變數」與「別處有部署字樣」,所以標 minor。
重現:`kinds()` 修前 `[None, None]`,修後 `['unknown', None]`。
歸因:有證據的修復回歸,但這是設計上的取捨。

### 已查過、沒問題的項目
- 名字規則:`\Z` 版本拒絕結尾的換行、回車、空白、全形空白、NBSP、U+2028、全形字、空字串、`-` 開頭。253 字元收,254 拒。
  - `_CTX_NAME` 200 字元上限成立。
  - 主程式 `_DV_*` 與鉤子字面相同。
- 清單 namespace 鍵過濾在 `_listed`:換掉過濾後有測試翻紅(M4)。
- 清單檔讀取:
  - CRLF、`-fm/d.yaml`、`-f=`、`--filename=` 都正確。
  - `-f -`、fifo 記未定;非 UTF-8 用 replace;UTF-16 記未定。
  - 目錄 200 個檔剛好收、201 個記未定。
  - 5MB 檔只讀前 4MB(這是修前就有的限制)。
- 殼層參數:`bash -lc`、`-ec`、`-o pipefail -c`、`--rcfile`、`-O`、多個 `-c`(後面的當位置參數)、`eval "$(minikube docker-env)"`、`bash -c "$CMD"` 都正確。
- 不記名單:echo、printf、grep、rg、man 的段落只在該段第一個詞時生效。管線、`&&`、`;`、`$(...)`、if/while/until 之後的部署指令照記。
- `helm diff` 當唯讀。
  - `helm diff upgrade ...` 之後再接 `&& helm upgrade` 照記。
  - 這不是漏記。
- 上輪守住的判斷沒壞:變數當執行檔、`stdin-shell`、同次呼叫換叢集、`kubectl-1.28`/`helm3`/`kubectl.exe`、if/while/until 開頭都和修前一致。
- 效能:20000 字元上限內的長指令、500 層巢狀替換、600 個 `bash -c` 段、80 個不同目錄、600 段同一支檔,每筆約 0.12 到 0.16 秒。`_redact` 對 20 萬字元輸入約 0.01 秒。
- 收據與待驗收壞資料:壞行、空檔、`repo` 不是字串、`workloads` 是字串、字典或混合型別、沒有 `workloads` 欄,都不崩。
  - `deployments` 是整數時,Stop 靜默放行(程式裡既有的 fail-open,只有手改檔才碰得到)。
- 測試能抓到改壞(逐項改壞、跑 `-k t_deploy_hook_`、`t_deploy_stop_`、`t_deploy_name`):
  - 全部翻紅:`-o` 值選項略過、`whole` 兩處、`_listed` 過濾、子指令變數、`helm diff`、`\Z`、遮密碼整個拿掉、遮密碼引號分支、`token` 旗標、`_INERT_EXES` 縮減、`code` 的 `$` 檢查。
  - 沒有「改壞而測試照綠」的反例。

### 檢核清單
- 鉤子 `:90` 併發(`global _BUDGET_START`):誤報。單程序的惰性初始化,屬範圍外。
- 鉤子 `:1140` open:真但已安全。`with open(f, "rb")` 包住讀取,先 `S_ISREG` 擋掉 fifo。
- 鉤子 `:1280` open:誤報。`os.open` 搭配 `try/finally os.close(fd)`,有 `O_NOFOLLOW`。
- 鉤子 `:1402` open:誤報。是 `with open`。
- `scripts/lumos:47863` 不在我這一席範圍。

### 圖譜固定席(逐條)
- 逾時,沒有附到「這次新增的殘留」材料,也沒有逐條合約內文可核對。這一項我答不了,只能照實說沒有材料。
- 附上的固定席有 guard-kill、lumos-cli-read、bound-tests-gate、lumos-cli-lifecycle、design-loop、測試假綠形態、pitfalls-code-loop、loop-convergence-recording。它們的牽連檔是 `scripts/lumos`、`scripts/merge-claude-settings.py`、`scripts/test_lumos.py`,不含鉤子。
- 我只審鉤子的修補,判這幾條合約都不受影響:
  - guard kill rc 優先序與 JSON 純度、search 預設排除 superseded、CLAUDE.md re-inject 的 byte-equal、處置閘第五步(計劃要有 `[綁定測試:有]`),都跟鉤子的判讀、收據比對、遮密碼無交集。
  - bound-tests-gate 只看合約綁的測試真跑。這份 diff 沒動合約或綁定測試。
  - 「測試假綠形態」要求還原翻紅釘要有前置斷言。上面 M1 到 M13 逐項改壞測試都翻紅,沒有第一個改壞就全綠的情況。

### 三問
1. 原問題修好了嗎?
   - 名字結尾換行:已修。字串 `a\n` 修後被拒,測試在 `$` 版本翻紅(M7)。
   - 殼層只看程式位置:一般寫法已修(`bash -lc`、`-o pipefail -c`、`bash script.sh "$X"` 不再誤記)。但選項接在 `-c` 後面的寫法是新的漏記(E2)。
   - 遮密碼:主要寫法已修,輸入是 `--set db.password=hunter2` 這類,逸出引號有尾巴(E3)。
   - `whole`:規則本身生效(`cm+deploy` 修前放行、修後擋,見證據),但擋下時提示的指令無法清除(E1)。
   - 子指令是變數、`helm diff` 唯讀、清單鍵過濾、`_read_capped`:都成立。
2. 修補處的正常、錯誤、相鄰路徑?
   - 正常路徑成立,證據是上面的 diff 對照:`kubectl apply -f m/d.yaml`、多段指令、`-f` 黏寫、版本號執行檔、`if/while/until`。
   - 錯誤或相鄰路徑有三處不成立:E1、E2、E4。
3. 新發現的同一案例,修前修後?
   - E1:修前放行(輸出空),修後 block。
   - E2:修前 `['unknown', None]`,修後 `[None, None]`。
   - E4:修前 `[None, None]`,修後 `['unknown', None]`。
   - E3 修前沒遮罩,修後部分遮罩。
   - 驗證方式:修前與修後兩份鉤子用 `git show` 各自存成檔,用同一個 harness(`kinds()` 走 `_classify`,以及假 HOME 加假 kubectl 的真跑)餵同一輸入。
   - 負向邊界(證據不足或沒判):沒有跑 `scripts/lumos` 端的名字規則,只讀程式比對字面相同。

最高等級是 major:收工擋下時印的驗收指令在「同組有一筆沒記到工作負載名」時永遠清不掉那一組。
