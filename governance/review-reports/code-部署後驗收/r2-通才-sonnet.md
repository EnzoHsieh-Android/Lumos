severity: minor

### T1 名稱驗證用 `$` 收尾,尾端帶一個換行的名字也會過
severity: minor
blocking: 否
引句:「_DV_K8S_NAME = re.compile(r"^[a-z0-9](?:[a-z0-9.-]{0,251}[a-z0-9])?$")」
file: `scripts/lumos:46989`(`_DV_K8S_NAME`),`_DV_CTX_NAME` 同形,鉤子的 `_K8S_NAME` 與 `_CTX_NAME` 是同樣的複本
1. 輸入:`--namespace $'dev\n'`、`--context $'ctx\n'`,或清單裡 JSON 的 `"dev\n"`。
2. 走到 `_DV_K8S_NAME.match` 與 `_DV_CTX_NAME.match`。Python 的 `$` 會在結尾換行之前也算符合。
3. 壞在:註解與筆記宣稱「不合命名規則的名字一律在開子程序前拒收」,但尾端換行的名字會被放行。它會原樣變成 kubectl 的參數和待驗收檔裡的欄位。
- 我用 python3.14 跑了這兩條正規式,`match('dev\n')` 與 `match('ctx\n')` 都回真。
- 這個缺口只能夾帶一個換行,碰不到旗標注入(那需要 `-` 開頭)。所以只是不變式沒守嚴,不是可利用的洞。
- 改法是改用 `fullmatch`,或把 `$` 換成 `\Z`。主程式與鉤子兩份要一起改,鉤子那份有「一字不差」的守衛測試。
重現:只重現了正規式層級,沒有跑完整指令;測試總檔的名字測試沒有帶換行的案例。
歸因:有證據的原有漏查(修前完全沒有名字驗證;修補新增的驗證沒收嚴);修前:`git show 69c49875:scripts/lumos` 裡沒有 `_DV_K8S_NAME`,任何名字都放行;修後:上述正規式對 `'dev\n'` 回真。

### T2 SIGHUP 的新行為沒寫進筆記,資源那一行還只寫 SIGTERM
severity: minor
blocking: 否
引句:「資源:port-forward 開在驗收指令自己的程序群組,正常結束、例外、SIGTERM 都收(S21)」
file: `docs/lumos-toolchain-knowledge/Projects/部署後驗收_計劃.md`(〈實務隱患〉的資源那一行)
1. 這次主程式新加了 SIGHUP 處理,測試 `t_deploy_verify_port_forward_lifecycle` 也加了 SIGHUP 的情境。
2. 筆記的 S21 條款 D 只寫「送 SIGTERM」,資源那一行也只寫 SIGTERM。
3. 照筆記讀,會以為關終端不收 port-forward,與程式不符。另外 4MB 的回應上限(`_DV_HTTP_MAX`)沒有任何筆記寫到,只在程式註解裡。
- 這是文件精度問題,照著做不會做出錯的操作。
重現:未能重現(純文件比對)。
歸因:有證據的修復回歸(修補新增行為而筆記沒跟);修前:修前版本沒有 SIGHUP 處理,筆記與程式一致;修後:程式有 SIGHUP,筆記沒寫。

### T3 收據的 workloads 限制,對沒有記到 Deployment 名的待驗收等於不檢查
severity: minor
blocking: 否
引句:「沒有驗收清單、靠指名工作負載驗的收據會記下實際驗到的名字,收工時要涵蓋待驗收記到的 Deployment 名才算數」
file: `scripts/hooks/claude/deploy-verify-hook.py:1419`(`_latest`,依序讀真檔)
1. 輸入:同一個 namespace 先下 `kubectl -n dev apply -f dir/`。檔案內容讀不出 Deployment 名,所以待驗收的 `deployments` 為空。接著只驗 `--workload x`,收據 `workloads=["x"]`。
2. 走到 `_latest`:`need` 為空,`any(n not in c["workloads"] for n in need)` 恆為假,這張收據算數。
3. 壞在:實際被部署的服務沒被驗到,收工擋卻放行了。這正是「同 namespace 先後部署兩個服務、只驗其中一個」那個補洞要防的情形,只是換成認不出名字的寫法就漏。
- 這是補洞的邊界,不是補洞造成的新錯。認不出名字的寫法照原本設計該記未定,而未定的一組靠綁定編號才對得上,所以實際影響小。
重現:只靠讀碼推論,沒有實跑。
歸因:未判定;修前沒有 workloads 欄位,所以沒有可比的行為。

## 其他角度
- 逐行:新增的 `_dv_mgmt_get` 例外集合、`step_hpa` 的先驗後用、`SIGHUP` 還原迴圈,我讀過都成立。
- 被刪行為:原本的 `scaledobject` 與 `namespace` 非空字串檢查,已被 `need_name` 涵蓋(它更嚴)。`port` 的下限檢查是新加的。
- 跨檔:主程式寫的 `workloads` 欄位,鉤子 `1376-1377` 與 `1419` 這一端對得上,不是字串的項目會被濾掉。
- 重用、簡化、效率、慣例:沒有達到要報的具體失敗情境。

## 圖譜鏡頭
這次沒附固定席節點,不逐條答。

## 檢核清單
5 條我這席不逐條判。

## 三問
1. 原問題修好了嗎?
   - 主要證據是主程式兩處:名字驗證與 `kubectl get 類型/名字` 的寫法,以及 `_dv_mgmt_get` 接住 `http.client.HTTPException`。
   - 以上是讀 patch 與真檔得出的,沒有實跑。
   - 修前版本沒有名字驗證,任何名字都放行。
   - 名字驗證有 T1 的缺口。
2. 修補處的正常、錯誤與相鄰路徑還成立嗎?
   - 我讀到的路徑都成立:合法清單照跑、`--workload` 的錯誤路徑照舊回 2、錯誤輸出改到 stderr 後測試仍以合併輸出判斷。
   - 我沒有跑過任何測試。
3. 新發現在修前、修後各是什麼結果?
   - T1:修前沒有驗證,所以兩邊都放行。
   - T2:只有修後才不一致。
   - T3:修前沒有 workloads 欄位。

未驗範圍:所有測試都沒跑。

最高等級是 minor:沒有找到會讓驗收做出錯結論的缺陷,只有名字驗證留了一個換行的小縫,以及一處筆記沒跟上新行為。
