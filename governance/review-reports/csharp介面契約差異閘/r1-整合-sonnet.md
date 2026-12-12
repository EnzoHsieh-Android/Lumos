severity: major

我只讀 spec、程式與筆記,沒有改任何檔,也沒有實跑 oasdiff,因為這台機器沒裝(`oasdiff not found`)。機械排查說過的檔案存在性我沒重驗。

〈重用〉表列的 40 幾個函式、常數都在 `scripts/lumos` 裡。簽名我只逐支核了影響判斷的幾支:`_push_range_start`、`_push_mainlines`、`_push_no_mainline`、`_push_pick_base`、`_residual_blob_at`、`_lint_spawn`、`_lint_wait`、`_ss_*` 設定函式。`_push_range_start` 全零舊值時的 a、b、c、d 四種回傳,跟 spec 的描述對得上。

## G1
severity: major
blocking: 是——照 spec 實作,主線 CI 會紅;S30、S31、S34、S35 的「沒裝就跳過」在 CI 會被判紅,實作者得自己發現要加 CI 步驟。

位置:〈驗收條款〉開頭,與〈每樣接在哪一道〉、〈不做〉的「線上檢查」。
問題:spec 說真 oasdiff 的測試「機器沒裝就跳過並印出來」,又說 CI 不接、CI 機器多半沒裝 oasdiff。專案的 CI 規定跳過零支,否則判紅,秘密掃描上線時剛好撞過一次。要避免,得在 `ci.yml` 的 prep 與 shards 兩個工作都加「裝釘版本的 oasdiff」步驟(版本與 sha256 釘死,用 `gh release download`、帶 token、重試)。同時要改兩支簽名過的測試:`_CI_TEST_TOOL_STEPS` 要加第五支,`t_ci_yml_release_downloads_authenticated` 的「6 個步驟」要改成 8 個。spec 的〈落地順序〉和〈回退〉都沒提這件事。
引句:「S30、S31 用真 oasdiff,機器沒裝就跳過並印出來。」
引句:「**線上檢查**:提交已在遠端;CI 機器多半沒裝 oasdiff。」
file: `.github/workflows/ci.yml:146` 註解「沒裝時那幾支算跳過,CI 規定跳過零支、會判紅;2026-12-11 第一次推就撞到」,以及 gitleaks 在 prep 與 shards 各一步。
file: `scripts/test_lumos.py:94339` `_CI_TEST_TOOL_STEPS` 是四支工具的清單。
file: `scripts/test_lumos.py:94380` 前後有「真 ci.yml 有 6 個用 gh release download 的步驟」的前置檢查。

## G2
severity: minor
blocking: 否——掛鉤新增的 `pp_stop_if_signaled` 沒登進清單,測試會紅,現場就能補。

位置:範圍 6、S26。
問題:spec 要求掛鉤「128 以上 → `pp_stop_if_signaled`」,但沒要求在掛鉤註解區塊加一行「中斷就停:contract-diff|…」。`t_prepush_interrupt_stops_every_gate` 會比對清單筆數與呼叫行數,不一致就紅。這支測試也只替假 lumos 補了 secret-scan 的註冊字樣(`_SS_PPC_REG`),新清單項要有 contract-diff 的註冊字樣才會被叫到。掛鉤註解寫的是「11 道閘裡的 10 支」,也得改。這是簽名檔,spec 的簽名提醒沒點出這支測試。
引句:「128 以上 → `pp_stop_if_signaled`;其他非零 → 印一行「介面契約差異閘這次沒檢查」放行」
file: `scripts/hooks/pre-push:89` 起的清單與 `scripts/test_lumos.py:91777` 的清單比對。

## G3
severity: minor
blocking: 否——新增頂層指令會踩到的守衛是現成的,紅了就知道要補。

位置:範圍 8。
問題:加第 107 個頂層指令,spec 的文件清單漏了這幾處:
- `ARCHITECTURE.md` 與 `skills/lumos-project-notes/reference.md` 寫著「106 個頂層命令」(reference.md 兩處,含「106 個指令的總目錄」),`t_docs_command_count` 會紅。
- 指令的「什麼時候用」說明要補進 `scripts/lumos` 約 95344 行那張說明表(secret-scan 就有一筆)。
- `commands/INDEX.md` 現在 4498 字元,上限 4500(`t_command_index_complete`)。spec 只寫「06 加一列」,守衛本身過得了,但 INDEX 第 38 行的指令清單幾乎不能再動。
引句:「`skills/lumos-project-notes/commands/06-代碼審與推送.md` 加一列指令。」
file: `scripts/test_lumos.py:11343` 起的 INDEX 檢查與 `scripts/test_lumos.py:42039` 的指令數檢查。

## G4
severity: minor
blocking: 否——read 端漏改只會讓文字或條數不對,測試多半抓得到。

位置:〈重用與抽共用〉第 156 列、範圍 5。
問題:spec 說分桶「多第五桶」,但沒說 `_lint_waivers_split` 回傳的元組從 4 份變 5 份,既有呼叫端怎麼辦。
- `scripts/test_lumos.py:159563` 是 4 元解包 `lint, sit, choice, _secret = …`,會直接炸。
- `scripts/lumos:47775` 與 `60910` 用 `[3]` 取秘密桶,桶順序要保住。
- 同一個放行檔還有幾個讀者沒列進〈重用〉:`_lint_waivers_doctor_bits`(doctor 分開數就在這支)、`_lint_waive_origin`(終端問句的 `what`)、`_lint_waive_ack` 裡的 `kind` 與 `left` 字串、`cmd_lint_waive` 的 `what` 與「AI 放的」提示。這幾處都寫死 `_SS_WAIVE_PREFIX`,只改 split 與 pending 不夠。
- S20 只驗 `--ack --all`、doctor、scope 三處。
引句:「分桶改成前綴對照表,現有四桶之外多第五桶 `contract:`」
file: `scripts/lumos:47826` `_lint_waivers_doctor_bits`。
file: `scripts/lumos:47864` `_lint_waive_ack`。
file: `scripts/lumos:47785` `_lint_waive_origin`。

## G5
severity: minor
blocking: 否——抽共用時要自己決定形狀,但有既有測試守住 secret_scan 那一邊。

位置:範圍 2、〈重用〉第 153 列、S28。
問題:`specs` 要取三版聯集,但 `_ss_cfg_parse` 回的是 `(值, 時間上限, 原因, 提醒)` 四元組,`_ss_settings` 回的字典也沒有 `specs` 欄。spec 只寫「抽成以區塊名與區塊內另外要驗的鍵為參數的共用版」,沒說 `specs` 怎麼從各版帶出來、聯集在哪裡做。
- 既有測試釘死四元組形狀:`_ss_cfg_parse(b"  \n") == ("off", None, None, None)`。
- 另有測試把 `_ss_cfg_at` 與 `_ss_settings` 替換掉。
- 共用版必須保留 secret_scan 的包裝,S28 才能「既有測試全綠」。
- `_ss_cfg_hint` 的近名比對把 `gate`、`budget_sec` 寫死,契約這邊要比的是 `gate`、`specs`。
引句:「秘密掃描傳 `secret_scan` 與 `budget_sec`,這裡傳 `contract_diff` 與 `specs`」
file: `scripts/test_lumos.py:190174` 與 `scripts/test_lumos.py:190195`。

## G6
severity: minor
blocking: 否——寫錯家只會讓三個月後的人找不到這一道的時間,不影響行為。

位置:範圍 8、〈實務隱患〉守衛面。
問題:spec 把「這一道的時間」寫進 `Systems/hook逾時預算`。那篇管的是 Claude 側 hook 的內外層時間天花板,`about_code` 只有 `merge-claude-settings.py`,而且沒寫負責範圍。pre-push 掛鉤的各道時間(drift 最壞 60 秒等)記在 `Systems/bound-tests-gate`,秘密掃描的預算記在 `Systems/secret-scan`。`hook逾時預算` 跟秘密掃描的關係只是 `_lint_wt_begin` 的訊號決策。
連帶:
- `bound-tests-gate` 的現有敘述寫著「rc1 擋、其他非零放行的八道閘」,加了 contract-diff 要改成九道,spec 只寫「補一行」。
- `csharp-idioms/SKILL.md` 第 227、448 行有「推送前掃秘密」的對照,spec 沒要求同步。
引句:「[[Systems/hook逾時預算]] 補這一道的時間」
file: `docs/lumos-toolchain-knowledge/Systems/hook逾時預算.md:7`(about_code 只有 `scripts/merge-claude-settings.py`)。

## G7
severity: minor
blocking: 否——正常情況 0.07 秒,只有大量逾時或大量 ref 才會拖長。

位置:範圍 1「不收 `--push-state`」、〈實務隱患〉大文件。
問題:spec 自己估最壞一個 ref 約 17 分鐘(50 支 × 20 秒),而且沒有整次推送的總預算。秘密掃描的決策是整次推送共用預算,因為一次推好幾百個 tag 會失控。這裡逐 ref 各跑一次,tag 或分支一多,最壞是 ref 數 × 17 分鐘。spec 用「實測 0.07 秒」帶過,沒有為不共用預算附回頭條件。
引句:「不收 `--push-state`:oasdiff 實測 0.07 秒,不需要整次推送共用的時間預算。」
file: `docs/lumos-toolchain-knowledge/Systems/secret-scan.md:45`(兩種上限分開、共用預算的決策與理由)。

## G8
severity: minor
blocking: 否——只是順序寫反,實作者看秘密掃描就會照做對。

位置:範圍 1〈判定順序〉。
問題:②「讀設定」要用被推那一筆的提交編號,但「解出被推那一筆」排在④。`_ss_main` 是先靜默解出 tip 與 base 再讀設定,到後面才報「解不開」。spec 的步驟順序跟這個做法對不上。「三版」詞條也沒說 base 餵的是遠端舊值(全零或本機找不到時為 None),不是 3.2 算出來的分岔點。
引句:「②讀設定(範圍 2),算出是關 → 推送前什麼都不印」
file: `scripts/lumos:60979` 起 `_ss_main` 的第 1、2 步。

## G9
severity: minor
blocking: 否——只影響訊息措辭。

位置:範圍 4〈判讀〉、〈依據來源〉。
問題:spec 把離開碼 103 寫成「找不到檔」。官方 ERRORS.md 原文是「`103` when a glob matches no specs」,也就是 glob 沒比對到任何 spec。這道閘不傳 glob,只傳兩個路徑,103 實際上不會出現,訊息字樣應照官方意思寫。
引句:「離開碼 101、102、103 → 沒比到,訊息分別帶「旗標錯」「文件載入失敗」」
file: `https://raw.githubusercontent.com/oasdiff/oasdiff/main/docs/ERRORS.md` 只列 101(invalid flags)、102(spec fails to load)、103(glob matches no specs)。

## 逐節結論
- 摘要、白話、為什麼、用詞、實測:已讀,無 finding。
- 範圍 3(基準與取檔):已讀,無 finding。推主線、推功能分支、推 tag、全零舊值我都對照 `_push_mainlines` 與 `_push_range_start` 的程式追過一遍,a、b、c、d 的分法成立。
- 範圍 5:見 G4。範圍 6:見 G2。範圍 7:見 G5。範圍 8:見 G3、G6。
- 範圍 2 與範圍 1:見 G5、G7、G8。
- 結果種類、沒裝沒比到、限制、自建機制、不做、舊否決比對:已讀,無 finding。
- 依據來源:每列出處跟它支撐的機制對得上,但 103 的描述見 G9。
- 落地順序、回退、驗收條款、預期值表、要人裁:除 G1、G2 外已讀,無 finding。

## 實務隱患(此功能碰到的風險類)
- 金流、個資:無。只比兩份文件的形狀,不碰付款或使用者資料。
- 對外送出:spec 的隔離做法(`--config` 空檔、移除 `OASDIFF_` 環境變數、不帶 `--open`)我對照了 `_lint_spawn` 的 `env_edit`,機制成立。
- 守衛面:有 finding(G1、G2、G3)。
- 資源與逾時:有 finding(G7)。
- 放行路徑:有 finding(G4)。
- 新舊版本混用:無。掛鉤用 `add_parser("contract-diff"` 字樣探測,跟秘密掃描同一套。

## 固定席節點
- `Systems/bound-tests-gate`(合約 `t_bound_tests_g…`):不影響。這份設計不碰合約測試閘的邏輯,只要在掛鉤順序那一段補一行。
- `Systems/secret-scan`、`Systems/room-guard`、`Systems/test-guard`:不影響。判定行為不動,只有抽共用時要保住既有測試全綠(見 G5)。

最高等級:major;blocking 共 1 條
