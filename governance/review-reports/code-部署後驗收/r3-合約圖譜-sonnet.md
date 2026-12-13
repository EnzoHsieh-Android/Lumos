severity: minor

### G1 計劃條款 S32 說「Deployment 名不合規則記未定」,程式與既有測試是「目標照記、名字丟掉」
severity: minor
blocking: 否
引句:「鉤子從設定檔讀到不合規則的 namespace 或 Deployment 名時應記」
file: `docs/lumos-toolchain-knowledge/Projects/部署後驗收_計劃.md`(條款 S32)
1. 輸入:`kubectl -n dev rollout restart deploy/-x deploy/ok`,或設定檔裡 Deployment 名不合規則但 namespace 合規。
2. 走到 `_emit`:`names = [n for n in names if _K8S_NAME.match(n)]` 之後,ctx 與 nss 都合規就寫 `named`。
3. 條款與 Systems 筆記(該行是既有的上下文行)都說 Deployment 名不合規則時「目標記未定」。實際是 scope 為 named、`deployments == ["ok"]`,既有測試 `t_deploy_hook_manifest_edges`「指令上的 Deployment 名不合命名規則的不收」守的就是這個行為。新測試 `t_deploy_name_rules_reject_trailing_newline_and_match` 的 C 案例把 namespace 與名字同時弄壞,記未定其實是 namespace 造成的。條款的 Deployment 名那一半沒有任何測試守。
4. 行為本身偏安全:名字丟掉後收據必須涵蓋整個 namespace。所以只是條款文字不準,照條款操作不會出錯。
重現:拿掉 `names = [n for n in names if _K8S_NAME.match(n)]` 那行,`-k t_deploy_` 會紅在 `t_deploy_hook_manifest_edges` 與 `t_deploy_name_rules_...`(437 passed, 2 failed)。這證明名字被丟掉有測試守,「記未定」沒有。
歸因:有證據的原有漏查。Systems 的同句是修前就有的上下文行;S32 是新增條款,把同一句不準的話寫進來。未判定是否存在更早的行為差異。

### G2 密碼遮罩漏掉反斜線跳脫空白的值,後半段照存進待驗收檔
severity: minor
blocking: 否
引句:「用別的寫法帶進指令的密碼(環境變數指定、位置參數)照存」
file: `scripts/hooks/claude/deploy-verify-hook.py:_SECRET_FLAGS`(筆記這行在 `Projects/部署後驗收_計劃.md` 的〈實務隱患〉)
1. 輸入:`helm upgrade w ./c --set a=my\ secretpw`,或 `kubectl create secret generic d --from-literal=p=a\ bsecret`。這是列出的旗標、合法的殼層寫法,值是一個參數。
2. `_redact` 的值樣式是 `(?:'[^']*'|"[^"]*"|[^\s'"])+`,不認 `\ `。
3. 實際輸出是 `--set a=*** secretpw`、`--from-literal=p=*** bsecret`,後半段原樣留在待驗收檔(本機快取 7 天),擋下時還會印給代理。條款 S37 寫「帶的值應換成遮罩」,測試只測了引號包住的寫法,沒測反斜線。
重現:`python3.14 -I` 載入鉤子後對上述兩條呼叫 `_redact`,輸出如上。
歸因:有證據的原有漏查。修前的鉤子完全沒有 `_redact` 或 `_SECRET_FLAGS`(grep 計數 0),整條指令原樣存;修補把範圍縮小,但這種寫法沒清乾淨。這屬於「只遮列出的寫法」的既有宣告邊緣,所以只算 minor。

### 圖譜固定席逐條回答
- `guard-kill`(INVARIANT:rc 優先序、`--json` 純度):不影響。diff 沒有動 guard kill 的任何函式,`scripts/lumos` 只動 `_DvRun`、`_dv_mgmt_get`、`cmd_deploy_verify`。
- `lumos-cli-read`(search 預設排除 superseded):不影響,沒碰 search。
- `pitfalls-code-loop` 與 `loop-convergence-recording`(RISK):不影響,diff 沒有碰到這兩個模組。
- `bound-tests-gate`:不影響。這次只新增了 `t_deploy_*` 測試,沒有改既有 INVARIANT 綁定的測試名。
- `lumos-cli-lifecycle`(re-inject):不影響。修補沒動 `merge-claude-settings.py`、注入或 sentinel 邏輯。
- `design-loop`(處置閘):不影響,條款 S32 到 S39 都有 `[S數字]` 與 `[test:]`,綁定的測試名全部存在。
- `測試假綠形態`(還原翻紅釘要有前置斷言):有守到。新測試都有現場成立的前置斷言(`started`、`pid`、`kustomize_rc` 要真的跑出不信輸出),見下面的翻紅實驗。
- 其餘「超出上限只列名」的節點:這份 diff 只動 deploy-verify 專屬函式與測試,沒有共用 helper 被改。`_situation_rule_handlers_install` 在修前修後一字未改(用 `git diff` 確認),它的其他呼叫端不受影響。
- 「這次新增的殘留」:材料寫算不出來,我沒有材料可答。
- 筆記格式:新增的 WHY 都有 `[出處:]` 與 `[因:]`,新增的 PITFALL 都有 `[出處:]`、`[根因:]` 與 `[test:]`。`REVISIT:2027-01-31` 格式正確。

### 測試是否守得住(改壞實驗)
我把修後版本 `ee42076` 的 scripts 複製到臨時目錄,各做一處改壞,只跑 `-k` 子集。除 m6 要補跑 `t_deploy_hook_retarget_and_same_target` 才紅外,其餘都在原子集裡紅。

| 改壞 | 跑的子集 | 結果 |
|---|---|---|
| 主程式 `_DV_K8S_NAME` 的 `\Z` 改成 `$` | `t_deploy_verify_untrusted_names` | 紅 3 條 |
| 鉤子 `_CTX_NAME` 的 `\Z` 改成 `$` | `t_deploy_name_rules` | 紅 2 條 |
| 拿掉鉤子 `names` 過濾 | `t_deploy_`(含 `t_deploy_hook_manifest_edges`) | 紅 2 條 |
| `_listed` 不驗命名規則 | `t_deploy_stop` | 紅 |
| 拿掉 HPA 名驗證 | `t_deploy_verify_untrusted` | 紅 |
| `--workload` 缺名字不攔 | `t_deploy_verify_drift` | 紅(例外 `KeyError 'typo'`) |
| `_dv_mgmt_get` 不擋轉址 | `t_deploy_verify_mgmt` | 紅(`/steal` 被打到) |
| 拿掉整段讀取時限 | `t_deploy_verify_mgmt` | 紅(took=20.8) |
| kubectl 逾時不取 min | `t_deploy_verify_kubectl_call` | 紅 |
| 拿掉總時限下限判斷 | `t_deploy_verify_kubectl_call` | 紅 |
| kubectl 不自成程序群組 | `t_deploy_verify_kubectl_call` | 紅(孤兒活著) |
| 不尊重進來前忽略的 SIGHUP | `t_deploy_verify_hangup` | 紅 |
| 拿掉 SIGINT 判斷 | `t_deploy_verify_hangup` | 紅(rc=143) |
| 拿掉 `set-file` 遮罩 | `t_deploy_hook_redacts` | 紅 |
| 拿掉輸出上限 | `t_deploy_hook_big` | 紅(peak=2709MB,took=20.4) |
| 同路徑不快取 | `t_deploy_hook_big` | 紅 |
| 拿掉 SIGTERM 處理 | `t_deploy_hook_big` | 紅(孤兒活著) |
| 拿掉讀檔迴圈時間檢查 | `t_deploy_hook_big` | 紅 |
| `killpg` 失敗 | `t_deploy_hook_kustomize` | 紅 |
| `_kill_group` 不接 `AttributeError` | `t_deploy_hook_kustomize` | 紅(例外) |
| kustomize 不看結束碼 | `t_deploy_hook_kustomize` | 紅 |
| 從只讀表拿掉 `diff` | `t_deploy_hook_indirect` | 紅 |
| 從只讀表拿掉 `events` | `t_deploy_hook_indirect` | 紅 |
| `"$" in code` 改成 `"$" in " ".join(rest)` | `t_deploy_hook_indirect` | 紅 2 條 |
| `_latest` 拿掉 `whole or` | `t_deploy_stop` | 紅 3 條 |
| `whole = False` | `t_deploy_stop` | 紅 2 條 |
| `any(n not in workloads)` 改成 `all(...)` | `t_deploy_stop` | 全綠(67 passed) |
| 同上 | `t_deploy_hook_retarget` | 紅,守在 `t_deploy_hook_retarget_and_same_target` |

- 兩支既有測試改了期望。
  - `t_deploy_verify_drift_names_and_receipt_workloads`:舊期望是「不存在的名字不算,rc 0 且 workloads 為 `['x']`」。舊行為會讓打錯名的服務拿到通過,新期望收緊成 rc 2,且保留 `--workload deployment/x` 單一名字的正常案例,沒有放掉該守的行為。
  - `t_deploy_hook_kustomize_timeout_kills_children`:只加案例,沒有刪斷言。
- 假資料的形狀:
  - 假管理介面的慢吐、302、無限送、30 萬層巢狀,與真實行為相符,而且比真實更嚴。
  - 假 kubectl 的 `kustomize_rc=1` 同時印出內容,比真實失敗(通常不印)更嚴。
  - 漏掉的真實情況只有 RabbitMQ 真正回的 `message_stats` 差異,那是修前就有的範圍,不在這次修補內。
- 測試的次要觀察:`t_deploy_hook_big_inputs_stay_in_budget` 的記憶體斷言用的是 `RUSAGE_CHILDREN` 的歷史最大值,不是增量。我講不出具體的失敗場景,所以沒有標成 finding。

### 三問
1. 原問題的修復效果:修補組 G1 到 G6 的 repair 測試,都在上面的改壞實驗裡翻紅,意思是這些測試真的守住了行為。我沒有跑修前版本,所以「修前會紅」只能由「改壞等於還原修補」間接說明。案例證據:`input`/`expected` 取自計劃 S32 到 S39 的預期值表,`case_source` 是 `ee42076` 的測試總檔,`after` 是在臨時目錄跑 `python3.14 scripts/test_lumos.py -k <關鍵字>`,`before` 是等價改壞版本的紅燈輸出,`comparison`:可比,`attribution`:修補造成。
2. 修補處的正常、錯誤與相鄰呼叫路徑:preserve 測試 `t_deploy_hook_manifest_edges`、`t_deploy_hook_namespace_resolution` 等,在 `t_deploy_` 全跑(只有拿掉 names 過濾的改壞版本會紅,正常版本未跑全套)。主程式修補唯一動到共用函式的是改用既有的 `_situation_rule_handlers_install`,它沒被改,其他呼叫端不受影響。
3. 新發現的同一案例:G1 修前修後行為相同(都是 named 加丟名字),歸因為原有漏查。G2 修前完全不遮罩(grep 計數 0),修後只漏反斜線寫法,歸因為原有漏查。兩條都附同一命令與輸出。
- 未驗範圍:我沒有跑不帶 `-k` 的全套,也沒有驗證計劃〈依據來源〉的外部網址內容(九個網址裡有八個回應 200,其餘一個逾時、一個 403,內容我沒有讀)。

這份修補的測試與筆記大致守得住,我找到兩條 minor:S32 條款文字與程式不符,以及密碼遮罩漏掉反斜線跳脫的寫法;沒有 major 以上的問題。

(臨時目錄已用派工詞指定的字面指令刪除。)
