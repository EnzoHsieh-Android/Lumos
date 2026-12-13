severity: major

### E1 認不出的寫法完全沒記(沒有落到「未定」),部署指令因此漏過
severity: major
blocking: 是
引句:「if exe not in _EXES:」(這份 patch 只有 `if exe not in _EXES:` 帶縮排的原句,抄的是 `_classify` 裡的 `exe not in _EXES` 分支)
file: `scripts/hooks/claude/deploy-verify-hook.py`(`_classify`、`_bare_exe_then_deploy`、`_Normalizer._drop_bodies`)
1. 預篩過了(指令裡有 kubectl 或 helm,也有部署字樣),可是第一個詞不是字面的 `kubectl` 或 `helm`。實測輸入如下:
   - `K=kubectl; $K apply -f x.yaml -n prod`
   - `$(which kubectl) apply -f x.yaml -n a`
   - `${KUBECTL:-kubectl} apply -f x.yaml -n a`
   - `./kubectl-1.28 apply -f x.yaml -n a`
   - `helm3 upgrade foo ./c -n a`
   - `cmd="kubectl apply -f x.yaml -n prod"; eval "$cmd"`
   - `bash <<'EOF'` 後面接 `kubectl apply -f x.yaml -n prod` 再接 `EOF`
   - `helm secrets upgrade foo ./c -n a -f secrets.yaml`(helm 外掛,真的會部署)
2. 路徑如下:
   - 變數開頭的詞:`_classify` 取 `basename`,不在 `_EXES`,`_bare_exe_then_deploy` 也找不到字面執行檔,回 `None`。
   - 賦值那一段(`K=kubectl`):`_skip_prefix` 吃掉後 `i >= len(words)`,回 `None`。
   - `bash <<EOF`:`_drop_bodies` 把本文剝掉,`exe in _SHELLS` 但 `words[i:]` 只剩 `["bash"]`,`_mentions_deploy` 為假,回 `None`。
   - `helm secrets upgrade`:`sub="secrets"` 不在 `_DEPLOY_WORDS["helm"]`,回 `None`。
3. 檔頭宣稱「讀不出部署到哪裡、或寫法認不出來的,一律記成未定,不往寬鬆那邊猜」,但這幾種不是記成未定,而是整個沒記。待驗收檔不存在,收工時 `_stop_entry` 直接放行,等於這道關對這些部署形同不存在。
4. 反例是 `ssh host "kubectl apply …"`。測試 S31 明寫「已知不記」,所以這條我只當已知範圍。
重現:`HOME` 指到臨時目錄,把事件餵給鉤子。上面八種輸入的待驗收清單都是 `[]`,對照 `kubectl apply -f x.yaml -n prod` 會記一筆 `('ctxA','prod','named')`。

### E2 多文件 YAML 用 CRLF 換行時只記到最後一個 namespace
severity: major
blocking: 是
引句:「_DOC_SPLIT = re.compile(r"(?m)^---[ \t]*(?:#.*)?$")」
file: `scripts/hooks/claude/deploy-verify-hook.py`(`_DOC_SPLIT`、`_scan_manifest`)
1. 輸入:`crlf.yaml` 內容是兩份文件,第一份 Deployment 在 ns1,第二份 Service 在 ns2,行尾全是 `\r\n`。指令 `kubectl apply -f crlf.yaml`。
2. `_DOC_SPLIT` 的 `$` 在 `\n` 前比對,中間隔著 `\r`,`---\r` 對不上,整個檔被當成一份文件。`_scan_yaml_doc` 逐行覆蓋,後面的 `kind` 與 `namespace` 蓋掉前面的。
3. 只記 `ns2`,漏掉實際被改到的 `ns1`。收工時 ns1 沒有任何待驗收,擋不住。同一個檔改成 LF 行尾會正確記 ns1 和 ns2。
重現:`kubectl apply -f crlf.yaml` 記 `[('ctxA','ns2','named')]`,LF 版本記 `[('ctxA','ns1',…),('ctxA','ns2',…)]`。

### E3 `-f` 與檔名黏在一起時不讀檔,記成 kubeconfig 的預設 namespace
severity: minor
blocking: 否
引句:「short_cluster = (not helm and not eq and not a.startswith("--") and len(a) > 2 and a[1:].isalpha()」
file: `scripts/hooks/claude/deploy-verify-hook.py`(`_scan_args`)
1. 輸入:`kubectl apply -fcrlf.yaml`(pflag 合法)。
2. `a[1:]` 含 `.`,`isalpha()` 為假,落到最後的 `else: used = 1`,`got["f"]` 沒收到。`_namespaces` 以為沒有檔,取 `view()` 的預設 namespace。
3. 記成 `defns`,實際在檔裡的 ns1、ns2 沒記,而且不是「未定」,是有把握的錯值。重現:記 `[('ctxA','defns','named')]`。

### E4 `-f` 指到具名管線(FIFO)時鉤子卡死,什麼都沒記
severity: minor
blocking: 否
引句:「with open(f, "rb") as fh:」
file: `scripts/hooks/claude/deploy-verify-hook.py`(`_read_files`)
1. 輸入:`kubectl apply -f ff.yaml`,`ff.yaml` 是 `mkfifo` 建的管線,沒有寫入端。
2. `_read_files` 的 `open(..., "rb")` 沒有逾時,也不檢查是不是一般檔案。實測鉤子 60 秒不結束。外層逾時預算只套在 `subprocess` 上,檔案讀取不受它管。
3. 實際上鉤子會被 Claude Code 的 15 秒時限砍掉,待驗收沒寫入,是「放行且沒記」。這個場景罕見。重現:餵鉤子 60 秒後 `TimeoutExpired`,待驗收為 `[]`。

### E5 不是部署的指令被記成「未定」,收工會被擋
severity: minor
blocking: 否
引句:「_LEAD_KEYWORDS = ("do", "then", "else", "elif", "!", "{")」
file: `scripts/hooks/claude/deploy-verify-hook.py`(`_LEAD_KEYWORDS`、`_bare_exe_then_deploy`、`MAX_LEN` 分支)
1. 輸入:`if kubectl rollout status deploy/x -n a --timeout=60s; then …; fi`、`until kubectl rollout status …; do sleep 1; done`、`while ! kubectl rollout status …`。這些只是查看進度。
2. `_LEAD_KEYWORDS` 漏了 `if`、`while`、`until`。第一個詞是 `if`,走 `exe not in _EXES` 分支,`_bare_exe_then_deploy` 看到 kubectl 後面有 `rollout`(在 `_KUBECTL_DEPLOY`),回 `_UNKNOWN_SEG`。
3. 結果是記一筆「未定」,收工被擋,要人工補驗收或放棄。同類的還有 `watch kubectl rollout status`、`echo kubectl apply done`、`grep -rn kubectl delete docs`(都實測記成未定)。另外,任何超過 2 萬字、又同時含「helm」子字串(例如 helmet)與「set」之類字樣的 Bash 指令,會被 `MAX_LEN` 那條整個記成未定。

### E6 「只看最新 400 張收據」沒有測試守,而且是對全部 repo 一起取
severity: minor
blocking: 否
引句:「for name in names[-_RCPT_MAX:]:」
file: `scripts/hooks/claude/deploy-verify-hook.py`(`_read_receipts`)
1. 改壞例:把 `names[-_RCPT_MAX:]` 改成 `names[:_RCPT_MAX]`,測試總檔裡 `t_deploy_*` 沒有任何案例超過 400 張收據(grep `_RCPT_MAX` 零命中),所以全綠。
2. 實測:一張通過的有效收據,加上 450 張較新、別的 repo 的收據,收工會被擋。取最新 400 張發生在按 repo 過濾之前。
3. 要累積 400 張以上才會發生,實際機率低。

### E7 收據裡 `repo` 欄位型別不對會讓整個收工擋放行
severity: minor
blocking: 否
引句:「if (isinstance(c, dict) and c.get("repo") in repos and _num(c.get("start_ts"))」
file: `scripts/hooks/claude/deploy-verify-hook.py`(`_read_receipts`)
1. 輸入:快取目錄裡一張 JSON 合法、`"repo"` 是 dict 或 list 的收據。
2. `c.get("repo") in repos`(`repos` 是 set)丟 `TypeError: unhashable type`,`_on_stop` 的例外被 `guard(swallow=True)` 吞掉,回 0。這個目錄所有待驗收都放行。
3. 實測:待驗收明明沒收據,輸出為空(沒擋)。其他欄位都有型別檢查,只有這行漏了。收據是 lumos 自己寫的,所以只在檔案被改壞時才發生。

沒有發現問題的項目:
- `gate` 設定寫錯字、不是字串、設定檔壞掉、`config.json` 是陣列,都走 block,與測試 S28 一致。
- 會談編號含 `/` 或 `..`,檔名被消毒;編號是 `..`、空字串或缺欄則不記、不崩。
- 事件 JSON 缺欄位或型別不對,結束碼都是 0、沒輸出。
- 3000 層巢狀與各種引號、heredoc 壓力輸入,耗時都在 0.15 秒以內。
- 批指紋與計數:第三批擋、第四批放行並給 `systemMessage`,有回合編號與沒有時行為一致。

pitfalls 檢核清單 5 條判定:
- 第 1 條(行 87,共享狀態鎖):誤報。`_BUDGET_START` 是單一程序、單執行緒的全域變數,不需要鎖。
- 第 2 條(行 962,`open`):誤報。有 `with` 包起來。但這行有 E4 的 FIFO 卡死問題,不是 handle 洩漏。
- 第 3 條(行 1082,`os.open`):誤報。`fd` 在 `finally` 裡 `os.close`,`os.open` 失敗時還沒有 fd 可關。
- 第 4 條(行 1186,`open`):誤報。有 `with`,並限制讀取量。
- 第 5 條(`scripts/lumos:47262`,`opener.open`):誤報。有 `with`,有逾時。

圖譜鏡頭:派工詞說這次沒附固定席節點(鏡頭計算超時),不必逐條答,也沒有附「新增的殘留」段。

臨時目錄已清除,只刪了自己那一層。

最高等級是 major:E1(認不出的寫法完全沒記)與 E2(CRLF 多文件 YAML 漏 namespace)都有實測重現,都會讓該擋的部署不被擋。
