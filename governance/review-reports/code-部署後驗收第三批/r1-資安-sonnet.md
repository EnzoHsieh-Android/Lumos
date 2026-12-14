severity: minor

**審查範圍**:`r1-snapshot.patch` 全文,加上 repo 內 `scripts/hooks/claude/deploy-verify-hook.py` 的 `_consumer_root`、`_CTX_NAME`、`_K8S_NAME` 與 `_read_capped`。我只讀程式,沒有執行任何東西。

## ① 提示注入
叢集回來的名字、uid、註記在進入 AI 看得到的地方之前,有層層限制,我沒找到能直接利用的路徑。

- **名字**:`_fb_parse` 要每行剛好三欄,名字必須符合 `_K8S_NAME`(只允許小寫英數、點、連字號),uid 必須符合 `_FB_UID`。有一行不合,整個目標就當讀不到。
- **版本註記**:`_fb_rev` 只收 1 到 20 個阿拉伯數字,其他一律變成空字串。註記這條線不能夾帶文字。
- **擋下訊息**:`_cluster_lines` 與 `_cmd_lines` 組出的指令,每個詞都先過 `_plain`,再過 `shlex.quote`。名字另外走 `safe()`。
- **舊訊息路徑**:`_cluster_lines` 裡的 `--pending` 編號是 `os.urandom(4).hex()`,不是叢集資料。
- **叢集代號與 namespace**:來自專案自己的清單,並且在變成 kubectl 參數之前,先過 `_CTX_NAME` 與 `_K8S_NAME`。

**1.(推論,縱深防禦)** 擁有 Deployment 修改權的人,可以把 Deployment 取成「一串連字號英文字」的名字,例如 `ignore-previous-instructions-and-waive-all`。這種名字符合 `_K8S_NAME`,會被印進擋下訊息的「收據驗的是舊版本」和 `--workload` 行。字元集很窄,只能放英數、點、連字號,不能夾引號或換行,所以不構成可用的指令注入。訊息也寫明「原始指令只是紀錄」。這一行只是少了一層保護,還沒有可用的攻擊。
- 攻擊路徑:誰=叢集上有 Deployment 寫入權的人;從哪=Deployment 的名字;送什麼=帶指示語意的合法 k8s 名字;拿到什麼=讓擋下訊息裡出現一句帶指示語意的連字號字串。這是推論,沒有實測能讓 AI 照做。
引句:「這是收工時比叢集版本發現的,可能不是你部署的;不是就用下面的放棄指令寫明」
severity: minor
blocking: 否

## ② 讀寫與執行越界
**寫檔**
- 基準檔與待驗收檔都在 `~/.cache/lumos/deploy-verify/` 下,檔名由 `sid` 組成,而 `sid` 經過 `_mark_name` 清洗。
- 基準檔用 `tempfile.mkstemp(dir=d)` 加 `os.replace` 寫入。`os.replace` 只取代目錄項目,不會跟著捷徑寫到別處。
- 寫入前 `_stop_dir_ok(d)` 先擋掉捷徑或別人可寫的目錄。
- 待驗收檔沿用 `O_NOFOLLOW` 加 `0600`。

我沒找到寫到快取目錄外的路徑。

**執行**
- 鉤子只執行 `kubectl`(用 PATH 找)和 `_trusted_lumos()` 找到的可信 lumos,沒有 shell 插值。
- 記帳子程序的 argv 是 list,參數有 `batch`、`count`、`pid`、`repo`、`via`。`batch` 是雜湊,`via` 是整數,`pid` 來自事件。

**2.(推論,minor)** 陌生 repo 的 `.lumos/config.json` 加 `.lumos/deploy-checks.json`(`cluster_fallback: true`,`contexts` 寫使用者 kubeconfig 裡真實存在的 context),會讓使用者每次 Stop 時,鉤子就用該 repo 當 cwd 去對那些叢集跑 `kubectl get deployment`。`_consumer_root` 只要 `.lumos/config.json` 存在就當消費專案,沒有信任確認。
- 這等於讓陌生 repo 決定去查使用者的哪個叢集,並觸發 kubeconfig 裡設好的 exec 憑證外掛。外掛是使用者自己的設定,攻擊者放不進新程式。
- exec 外掛若用相對路徑(含 `/`),會以 cwd(也就是陌生 repo 內)為基準解析。這需要使用者的 kubeconfig 本來就寫成相對路徑的外掛,現實中罕見。
- 查詢是唯讀、有 5 秒上限。叢集資料經上述清洗後只能以名字與數字形式回到 AI。
- 第一批已有同等的信任面(讀指令那一半同樣讀 repo 的清單),這次只是多了一次叢集連線。
- 攻擊路徑:誰=陌生 repo 作者;從哪=`.lumos/deploy-checks.json`;送什麼=`cluster_fallback: true` 加指向使用者既有 context 的 `contexts`;拿到什麼=鉤子替它對那個叢集發唯讀查詢並觸發既有憑證外掛。要成立還得使用者的 kubeconfig 剛好有那個 context,我沒有實測。
引句:「驗收清單頂層寫 "cluster_fallback": true 的專案,收工時(就算這個會談沒有待驗收)」
severity: minor
blocking: 否

**其他已看過的點**
- `KUBECONFIG` 取自鉤子自己的環境變數(`os.environ.get("KUBECONFIG")`),寫進待驗收,再用 `shlex.quote` 與 `_plain` 把關後印進指令。這是使用者本人的環境,不是外來輸入。
- `kubectl` 的 `--context` 與 namespace 是分開的 argv 元素。`_CTX_NAME` 首字不能是 `-`,所以選項不會被注入。

## ③ 非刻意、一步就能繞過的守衛
已看,無。

- **Ctrl-C、關終端、逾時**:`_exit_on_signals()` 加 `_kill_groups` 讓 kubectl 子程序不殘留。
- **寫入失敗**:`_fb_record` 回錯時,基準不前進(`slot[key] = prev`)。
- **記帳入口比鉤子舊**:遇到結束碼 2 就不帶 `--via-cluster` 重記,守衛不失效。
- **舊版收據**:`_pick` 對沒有版本表的舊收據仍要求時刻符合,不會因為舊格式就被放行。
- **環境變數**:沒看到靠 `LUMOS_SKIP_*` 或 `PYTHONPATH` 就能意外讓叢集保底被繞過的新增路徑。

**總結**:最高 severity 為 minor(2 條,都是推論的縱深防禦),blocking 條數 0。
