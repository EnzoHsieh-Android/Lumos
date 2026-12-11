severity: minor

三類(提示注入、讀寫與執行越界、非刻意繞過)各看過一遍,沒有 blocker 或 major。留下兩條 minor,都不是這輪修補造成的新洞。實驗用假 kubectl,HOME 與 XDG_CACHE_HOME 都指到臨時目錄,不帶 `LUMOS_SKIP_*`。我沒跑 `-k` 測試子集。

### S1 帶 `-s`、`--server`、`--cluster` 的部署指令,待驗收記成預設叢集
severity: minor
blocking: 否
引句:「kubectl: ("--context", "--kubeconfig", "-n", "--namespace", "--cluster", "--user", "-s", "--server", "--as",」
file: `scripts/hooks/claude/deploy-verify-hook.py`(`_GLOBAL_VALUE_FLAGS`,快照 `+` 行)
1. 誰:照常操作的 AI(沒有 kubeconfig 的 CI 式用法)。從哪:Bash 裡的 `kubectl -s https://other:6443 rollout restart deploy/api`,或 `--cluster=other`。
2. 送什麼:這兩個旗標的值只被當成「吃掉下一個詞」跳過,沒有拿來決定部署目標。
3. 拿到什麼:待驗收記成 `ctx1 / ns1`(kubeconfig 目前的預設),實際部署到別的叢集。使用者對 ctx1/ns1 做一次驗收,收工守衛就放行,而真正被改的叢集沒驗過。
4. 同樣帶 `--server` 加 `--token` 時會記成「未定」,是安全的;只有單獨的 `-s`、`--server`、`--cluster` 走到錯誤目標。
重現:HOME 指到臨時目錄、PATH 放假 kubectl,把 PostToolUse 事件餵給鉤子。
- `kubectl -s https://other.example:6443 rollout restart deploy/api` 記成 `named ctx1 ns1 ['api']`。
- `kubectl --cluster=other rollout restart deploy/api` 同樣記成 `named ctx1 ns1 ['api']`。
- `--context=prod` 會記成 `prod`,所以只有這三個旗標漏掉。
歸因:有證據的原有漏查,不是這輪修補造成的。修前與修後的 `_GLOBAL_VALUE_FLAGS` 同一行都在,修補差異只動了 `_READONLY_SUBS`、`_SHELL_VALUE_OPTS`、`_SECRET_FLAGS`、`_K8S_NAME` 結尾等處。我沒另外把修前版本拿出來跑。
補一個旁證:`true || kubectl config use-context other; kubectl rollout restart deploy/api` 記成 `other`,但短路後那個 use-context 沒執行。這是刻意改寫的寫法,只順手提一句。

### S2 存待驗收檔前的密碼遮蔽有幾種寫法遮不到
severity: minor
blocking: 否
引句:「(?:=|\s+))([A-Za-z0-9_.\[\]-]+=)?(?:'[^']*'|\"[^\"]*\"|[^\s'\"])+")」
file: `scripts/hooks/claude/deploy-verify-hook.py`(`_SECRET_FLAGS`)
1. 誰:照常操作的 AI。從哪:帶密碼的 helm 或 kubectl 指令。
2. 送什麼:
   - 環境變數前綴:`DB_PASSWORD=hunter2 helm upgrade rel ./chart`,整串原樣留下。
   - 反斜線跳脫空白:`--set db.password=a\ b`,只遮到 `a\`,留下 ` b`。
   - 旗標名不在名單內,例如 `--password-file`、`--registry-password`。
3. 拿到什麼:明文落進 `~/.cache/lumos/deploy-verify/<會談>.pending.jsonl`。沒有直接攻擊路徑:
   - 檔案權限是 0600,只有本人讀得到。
   - 治理帳不記指令欄位;`_record_block` 只傳批次、數量、編號與 repo。
   - 只有「讀不出部署到哪裡」那種擋下訊息會把原始指令印給 AI,而那條指令本來就是 AI 自己下的。
   所以是縱深防禦,不是外洩路徑。
重現:同上實驗。環境變數前綴的指令,待驗收的 command 欄位為 `DB_PASSWORD=hunter2 helm upgrade rel ./chart`。`--set db.password=a\ b` 存成 `--set db.password=*** b`。
歸因:有證據的原有漏查。遮蔽是這輪修補才新增的,修前連 `--set` 都沒遮,所以這是新功能的涵蓋缺口,不是回歸。

### 其他逐類結果
- 提示注入:已看,無。
  - `lumos deploy-verify` 輸出的結果文字都先經 `_kill_esc`,截 600 字,控制字元換成可見寫法。
  - 擋下訊息裡的 context、namespace、deployment 名在寫入前過 `_K8S_NAME`、`_CTX_NAME`,改用 `\Z` 結尾,擋掉尾端換行。
  - 修補新增的 `_listed` namespace 過濾有生效。
  - 照抄指令走 `shlex.quote` 與 `_plain`,訊息開頭寫明「原始指令只是紀錄」。
  - 唯一沒過 `_kill_esc` 的是 `print(f"提醒:佇列 {name} 消化速度跟不上…")`。佇列名要在 broker 裡真的存在才走得到,所以只算推論,不報 finding。
- 越界與執行:已看,無。
  - 讀管理介面改成不跟轉址(`_NoRedirect`),且只連 `127.0.0.1`。帳密沒有進輸出、收據或錯誤訊息。
  - 鉤子只開 `kubectl config view` 與 `kubectl kustomize`,帶清過的 PATH。
  - 待驗收檔名走 `_mark_name`,不會帶路徑分隔字元。
  - `_trusted_lumos` 要求絕對路徑、本人擁有、群組與其他人不可寫。
  - 三本帳、放行檔、兩個設定檔:沒有密鑰或信箱。
- 非刻意繞過:S1 之外,我測了約 90 種部署寫法,漏記與錯記的只有:
  - 別名 `k apply`、`oc`,屬計劃已知限制。
  - `annotate`、`label`、`run`,計劃寫明不記。
  - `kubectl $ACTION …`,預篩沒有部署字樣。
  - 清單有列工作負載時,收據涵蓋整個 namespace,是計劃已接受的 s4。
  
  其餘寫法都記成對的目標或「未定」。
- 修補鏡頭:
  - SIGTERM 接住後收程序群組、`_read_capped`、`_scan_files` 快取、`whole` 旗標對 `_latest` 的處理,我只讀程式沒有另外重現。
  - `whole` 在 `named` 且沒讀出名字的待驗收上,會正確排除只驗指名工作負載的收據。
- 檢核清單的併發類題目:範圍外,標誤報。

### 三問
1. 原問題的修復效果:
   - 轉址與帳密:`_NoRedirect` 讓 `redirect_request` 回 `None`。
   - 名字規則:`\Z` 與 `_listed` 過濾,以 `_K8S_NAME.match("a\n")` 的行為為依據。
   - 以上兩項只靠讀程式判斷;密碼遮蔽用 regex 與鉤子端到端各跑一次,結果見 S2。
2. 修補處的相鄰路徑:密碼遮蔽的缺口見 S2,未發現修補自己開出新洞。`_shell_code_unknown` 與 `subcommand 是變數 → 未定` 在實驗裡把 `bash -c`、`kubectl $ACTION` 這類寫法導向「未定」或不記,方向都往保守那邊。
3. 新發現同一案例的修前修後:S1、S2 的相關程式行修前修後都在,歸因是原有漏查。我沒另外取修前版本逐一重跑,這部分未判定。

### 我看過的檔
- `scripts/hooks/claude/deploy-verify-hook.py`:讀修補全文,並通讀指令切分、`_Recorder`、`_problems`、`_block_item`、`_on_stop`、`_trusted_lumos`,另跑 90 多種指令實驗。
- `scripts/lumos`:讀修補全文,並讀 `cmd_deploy_verify`、`_DvRun`、`_dv_mgmt_get`、`_dv_queue_numbers`、清單驗證、`_dv_drift`、收據寫入、信號處理。
- `scripts/merge-claude-settings.py`:鉤子註冊與 Codex 略過。
- `scripts/test_lumos.py`:只掃修補差異與敏感字串,沒有逐行讀。
- `docs/lumos-toolchain-knowledge/Projects/部署後驗收_計劃.md`:讀已知限制與條款。
- `docs/lumos-toolchain-knowledge/Systems/部署後驗收.md`:掃過。
- `docs/lumos-toolchain-knowledge/Systems/hook信任邊界.md`、`Systems/hook逾時預算.md`、`Systems/codex-harness.md`、`Projects/K8s與RabbitMQ代理操作實驗_調研.md`:掃過,沒發現可執行內容或密鑰。
- `.lumos/lint-waivers.json`:掃過。
- `docs/.canary-log.jsonl`、`docs/.governance-log.jsonl`、`docs/.kill-log.jsonl`、`docs/.escape-log.jsonl`:掃過密鑰、信箱、可執行內容的關鍵字,無。
- `ARCHITECTURE.md`、`skills/lumos-project-notes/commands/04-自檢與健康.md`、`skills/lumos-project-notes/reference.md`:掃過。
- `governance/replay/deploy-verify-plan/verdict*.json`(三份):掃過。

資安面最高 minor:沒有可直接利用的洞,兩條都是縱深防禦與涵蓋缺口。
