severity: minor

我只讀程式、用修前與修後兩份鉤子檔在臨時目錄做離線分類實驗。沒跑測試子集,也沒連叢集。實驗目錄已用指定的字面指令刪除。

### T1 `eval` 吃指令替換的輸出時,部署不再記未定
severity: minor
blocking: 否
引句:「return "$" in code」
file: `scripts/hooks/claude/deploy-verify-hook.py`(`_shell_code_unknown` 的結尾)
1. 輸入:`eval "$(echo kubectl apply -f x.yaml)"`,或同樣內容的反引號寫法。
2. 走到 `_classify` 的殼層分支,再進新的 `_shell_code_unknown`。外層參數被換成佔位符 `__LUMOS_CMDSUB__`,已不含 `$`。內層段只有 `echo`,在不執行名單裡。
3. 壞在兩邊都判成 None,整條不記待驗收,收工的擋下不會觸發,但 `eval` 實際會執行 kubectl apply。修前拿「參數不是字面」當依據,會記未定。新碼為了讓 `eval "$(minikube docker-env)"` 不誤報,把這一類整個放掉,內層是 echo、printf 這類的也一起漏掉。
重現:用修前與修後的 `_classify` 各跑一次,結果如下。

| 指令 | 修前 | 修後 |
|---|---|---|
| `eval "$(echo kubectl apply -f x.yaml)"` | `unknown` | `None` |
| 反引號寫法 | `unknown` | `None` |
| `eval $(printf "kubectl apply -f x")` | `unknown` | `None` |

歸因:有證據的修復回歸(修的是 `eval "$(minikube docker-env)"` 的誤報,代價是這一類漏判)。修前:`dv-r2-reviewed` 的鉤子檔回 unknown。修後:`dv-r2-fixed` 回 None。載入的版本是我用 `git show` 取出的兩份檔。兩個版本都不帶 `LUMOS_SKIP_*` 跑。
補充:計劃書明寫這是取捨,所以只標 minor。

### T2 子指令是變數時,只要整串別處有部署字樣就記未定
severity: minor
blocking: 否
引句:「子指令是變數(kubectl $ACTION -f x.yaml):不知道做什麼」
file: `scripts/hooks/claude/deploy-verify-hook.py`(`_classify` 的 `_lit(sub) is None` 分支)
1. 輸入:`kubectl $OPTS get cm asset-config -n dev`。這是純查看,只是旗標放在變數裡,而 `asset-config` 含「set」。
2. 預篩只看整串有沒有部署字樣的子字串("set" 在 "asset" 裡就算),過了就往下走。新分支只判子指令是否為字面,不看這一段自己有沒有部署字樣。
3. 壞在純查看被記成未定,收工被擋一次,要求驗收或放棄。修前同一條回 None。
重現:修前 `[None]`,修後 `['unknown']`。
歸因:有證據的修復回歸。修前:`dv-r2-reviewed` 回 None。修後:`dv-r2-fixed` 回 unknown。代價是多一次假擋,不是漏判。

### T3 指令原文遮蔽只擋旗標,有幾個明顯漏口
severity: minor
blocking: 否
引句:「(?:'[^']*'|\"[^\"]*\"|[^\\s'\\\"])+」(取自 `_SECRET_FLAGS` 的第二行)
file: `scripts/hooks/claude/deploy-verify-hook.py`(`_SECRET_FLAGS`、`_redact`)
1. 輸入與實測輸出如下。

| 輸入 | `_redact` 輸出 |
|---|---|
| `kubectl apply -f - <<EOF` 後面接 Secret 的 `stringData: password: hunter2` | 原文不變 |
| `DB_PASSWORD=hunter2 helm upgrade w ./c` | 原文不變 |
| `--set pw=it\'s-secret` | 留下 `'s-secret` |
| `--from-literal=k=v\ w ith` | 留下 ` w ith` |
| `--password 'unterminated`(引號沒閉合) | 整段原文不變 |

2. 這些指令原文會被寫進待驗收檔。
3. 壞在值還是留在家目錄快取裡。單人本機,風險低,所以只標 minor。
歸因:未定判斷範圍。這是新功能,修前沒有遮蔽,所以不算回歸。修前:`dv-r2-reviewed` 完全沒有遮蔽。修後:`dv-r2-fixed` 如上表。

### 檢核清單與固定席
- 檢核清單 5 條:我這席不用逐條判。
- 固定席(guard-kill、lumos-cli-read、bound-tests-gate、lifecycle、design-loop、測試假綠形態等):這份 diff 只動部署驗收的主程式區段、鉤子與測試新增,沒碰這些節點宣稱的 `KEY:★INVARIANT★` 行為。
  - 唯一牽連是測試總檔多了新測試。bound-tests 的綁定測試不受影響。
  - `lumos-cli-lifecycle` 的 re-inject 合約不在改動範圍。
- 「這次新增的殘留」段寫算不出來,我沒有材料可答。

### 三問(修補鏡頭)
1. **原問題的修復效果:**
   - 我讀程式確認的修補:
     - 名字規則改用 `\Z`(結尾換行會被拒)。
     - `--workload` 指了不存在的名字會回 2。
     - 管理介面讀取不跟轉址,並有整段時限。
     - kubectl 自成程序群組,逾時或被中斷時收掉。
     - 鉤子的 `_read_capped` 有輸出上限。
     - `whole` 讓只驗指名工作負載的收據不能充當整個 namespace 的收據。
     - helm diff 列入只讀名單。
     - 部署收據的清單鍵必須合名字規則。
   - 我沒跑對應的新測試,這些是讀碼判斷,不是執行證據。
   - 按主張列的證據:
     - `claim`:`eval "$(echo kubectl apply ...)"` 與 `kubectl $OPTS get cm asset-config` 的行為變化。
     - `input`:見 T1、T2 的指令。`expected` 出處:T1 的預期見鉤子 `_shell_code_unknown` 的 docstring(把指令替換內層另外判),T2 的預期見 `_classify` 該分支的註解。
     - `case_source`:`dv-r2-reviewed` 與 `dv-r2-fixed` 的 `scripts/hooks/claude/deploy-verify-hook.py`,用 `git show` 取出,存成臨時目錄 `a/dvh.py` 與 `b/dvh.py`。
     - `before`:`python3.14 drv2.py b …`。`after`:`python3.14 drv2.py a …`。載入哪一版由 `spec_from_file_location` 指定的路徑決定。
     - `comparison`:兩版用同一輸入、同一函式,可以比。`attribution`:T1、T2 的差異都來自 `_shell_code_unknown` 與 `_lit(sub)` 這兩處新碼,所以歸修復造成。
2. **修補處的正常、錯誤與相鄰路徑:**
   - 我測的相鄰路徑:
     - `bash -c "kubectl apply …"`、`eval kubectl "$ACT" …`、`bash "$S" apply`、`eval kubectl apply -f x`、`kubectl $ACTION -f x.yaml` 修前修後都記 unknown。
     - `eval "$(minikube docker-env)"` 與 `bash deploy.sh`,修前記 unknown、修後記 None;`bash deploy.sh` 兩版都是 None。
     - 反引號 `eval` 修前記 unknown、修後記 None。
   - 其餘路徑我只靠讀碼,沒跑:
     - kubectl 呼叫:`proc.communicate` 的逾時、`BaseException` 收尾、`_dv_reap` 都合理。
     - `_scan_files` 的快取在逾時時會把 None 也快取,但之後同一目標同樣會逾時,無害。
     - 信號處理改用既有的 `_situation_rule_handlers_install`,是對的重用。它對 SIGINT 的安裝和預設行為等價,屬多餘,但無害。
3. **新發現的同一案例在修前與修後各是什麼:** 見 T1、T2 的比較表。T3 是新功能第一版的涵蓋範圍問題,修前沒有對應行為,未定。

我沒找到會讓行為出錯的問題,三條都是 minor,其中 T1 是漏判、T2 是多擋一次,T3 是遮蔽沒蓋全。
