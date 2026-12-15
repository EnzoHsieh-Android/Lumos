preflight-4: ran

# r1 收貨紀錄

## 前掃(2026-12-14,haiku 一席,四項固定清單)

命中後直接修真檔(凍結之前),語意類逐條留痕:

| 類 | 前掃查到 | 修改前 → 修改後 |
|---|---|---|
| ①未定義的詞 | 分岔點、被推送提交、e2e 段、exclude、指紋範圍、工作樹模式、整專案任務、`{LINT_SARIF_OUT}`、狀態名沒定義 | 〈名詞〉沒有這幾項 → 補四條名詞 |
| ②壞引用 | 「只改設定也要驗」不在端到端驗收計劃〈推送前怎麼按功能判〉,出處在守檔筆記與 `_e2e_gate_fps` 的說明 | 依據來源第 4 列出處指向計劃那一節 → 改指 Systems/android-e2e-acceptance 與函式說明 |
| ③範圍矛盾 | 做法寫工作樹模式不算,範圍 5 與 S5 沒有這個限制;`_lint_new_wt_verdict` 也經同兩支函式 | 「工作樹模式不算」→ 兩條路都判,工作樹模式用 HEAD 的樹認模組;範圍 5、S5、預期值表補工作樹一列 |
| ③範圍矛盾 | 命令裡單獨的 `.` 走哪條規則沒定 | 只去開頭 `./` → 加「`.` 或空字串當專案根」 |
| ④語意 | 模組檢查排在 `_e2e_gate_fps` 之前,而被推送提交 e2e 段的合格檢查在 `_e2e_gate_fps` 裡;設定不合格時 `_e2e_scope_dirs` 會丟 KeyError | 在 `_e2e_gate_body` 裡 fps 之前呼叫 → 在 `_e2e_gate_fps` 裡合格檢查之後、算指紋之前呼叫;S4 與預期值表補一列 |
| ④語意 | 「所有比對驗收設定的地方都經 `_e2e_canon`」不成立:按功能跑寫紀錄前比工作目錄與 HEAD 的 e2e 段是直接比物件 | 原句 → 寫明那一處例外並改走 `_e2e_canon`;範圍 4、預期值表補一列 |
| ④語意 | 讀 `report_only` 的是四處不是三處(漏算 `_lint_new_classify`) | 「三處」→「四處」並列名 |
| ④語意 | 推送前摘要 `_cl_say_lint_ok` 不印 reason | 「不另加輸出點」→ 推送前摘要的小項加一條點名模組;S5 與預期值表補一列 |
| ④語意 | 範本腳本刪三行後 `apps = …` 那行沒人用 | 做法與範圍 6 補上一併刪 |

編排者自己開檔確認過的:直接比物件那一處、推送前摘要不印 reason、工作樹模式經同兩支函式(三處都對得上前掃的說法)。其餘對得上的項目不列。
沒有動到核心裁定(擋或提醒、要不要 non_app_dirs 兩件是使用者 2026-12-14 裁的,前掃沒碰)。

## 收貨(四席全數交回後)

- 四份報告 quote-check 全數錨定;refcheck 只有邊界席一個示意路徑(範例專案的建置檔,不是引用既有檔);seat-check 只觀測。邊界席報告經 report-normalize 搬了 1 處等級行的位置,沒動內容。
- 四席共 30 條(正確性 a1–a7、邊界 b1–b9、整合 c1–c7、架構對齊 d1–d7),其中 major 14 條(a1 a2 a3、b1 b2 b3、c1 c2 c3 c4 c5、d1 d2 d3)。

## 編排者機械重現(佐證通道)

| 發現 | 怎麼查 | 結果 |
|---|---|---|
| a1、c2(指紋含整個 e2e 段雜湊) | 開 `scripts/lumos` 的 `_e2e_fingerprint`,看最後接上的那兩行 | HIT:直接序列化整個 e2e 段接進指紋,不經 `_e2e_canon` |
| a2、c1(工作樹模式走不到) | 開 `_lint_new_wt_verdict`,看 `_lint_wt_allow` 之後被拒的命令去哪 | HIT:被拒的進 `wt_rejected`,到不了 `_lint_new_run_cmds` |
| d3、b7、a6(另寫列樹) | grep `_ls_tree_items` 的簽名 | HIT:已有、帶 `--full-tree`、可給 pathspec |
| c4、d1(牴觸既有 S1) | 讀 `Projects/新增告警閘_計劃` S1 條款 | HIT:沒帶佔位的命令只降級那一條 |
| 編排者自查(席位沒報) | 開 `scripts/hooks/pre-push` 的 `_cl_ok_forward_re` | 結論乾淨的摘要行不含固定字樣、推送放行時整行被吞;原設計「在摘要行加小項」推送時看不到 → 改成另起「提醒:」行 |

其餘各條是對計劃字面的推演(冒號寫法切段、路徑誤認、兩規則打架、同步清單不齊),讀快照即可對上,沒有重現不到的。

## 先查世界

PRIOR-ART:(認模組:a3 a4 b4 b6 b9 c5 d5)查「檔案怎麼歸到建置單位」——Bazel 套件 = 有 BUILD 檔的資料夾含子資料夾、扣掉自己有 BUILD 檔的子資料夾,不靠清單(https://bazel.build/versions/7.0.0/concepts/build-ref);Gradle 模組資料夾可在 settings 檔另外指定,靜態讀 include 會錯(https://docs.gradle.org/current/userguide/multi_project_builds.html 、https://docs.gradle.org/8.2/userguide/fine_tuning_project_layout.html);Dropbox AffectedModuleDetector 拿 Gradle 算好的模組資料夾對改到的檔(https://github.com/dropbox/AffectedModuleDetector/),要跑 Gradle、推送前太慢,不採。採用:就地往上找建置檔,凡有建置檔的資料夾都算模組(含子資料夾的 Gradle 根)。
PRIOR-ART:(從命令字面猜掃哪裡:a5 b1 b2 b3 c3 c4 d1 d6 d7)查「工具沒掃到的東西怎麼回報」——SARIF 把工具自身狀況放 invocation 通知與 executionSuccessful,由讀報告的一方判不完整(https://docs.github.com/en/code-security/reference/code-scanning/sarif-files/sarif-support ;https://gitlab.com/gitlab-org/security-products/analyzers/report/-/merge_requests/52)。沒有查到任何工具從命令列字面反推涵蓋範圍。排除:解析命令字面猜模組(三席各自打穿)。採用:只回報確定的事實(這條命令沒跑、這幾支檔沒被它檢查),結論不動;使用者 2026-12-14 裁「結論不變,摘要講清楚」。
方向:要換 — 規則檢查那一半從「改結論」換成「結論不變加提醒行」(來源同上兩個網址;已攤給使用者裁過)。
PRIOR-ART:(設定鍵與指紋:a1 c2 d2 b8)沒有外部做法可借,屬本工具自己的指紋定義;查的是程式(`_e2e_fingerprint`、`_e2e_scope_hit`)。採用:新鍵不進比對也不進指紋、單元測試目錄跟指紋範圍同一個條件;不沿用 `exclude` 的理由寫進依據來源。
PRIOR-ART:(列樹與成本:a6 b5 b7 d3 d4)沿用專案既有的 `_ls_tree_items`(帶 pathspec 只查候選);git 文件 `ls-tree` 的 pathspec 行為(https://git-scm.com/docs/git-ls-tree)。採用:候選不超過 1000 個只查候選,失敗回 None 由呼叫端決定擋或留空。

## 各發現去向

30 條全部折入,沒有放行、沒有重現不到的。

| 發現 | 去向 | 折在哪 |
|---|---|---|
| a1、c2 | 折入 | 新增 `_e2e_cfg_core`,比對與指紋都拿掉 `non_app_dirs`;S4 與預期值表三列;回退節寫帶鍵回舊版要先拿掉 |
| a2、c1 | 折入 | 範圍 5 與〈不做〉寫明工作樹模式不做與理由 |
| a3、c5、b2 | 折入 | 兩鍵都包住時 `app_dirs` 贏、允許 `non_app_dirs` 的項包住 `app_dirs` 的項;S2、S3 預期值表各補兩列 |
| a4、a5、b1、b3、b4、c3、c4、d1、d6、d7 | 折入(整段換形狀) | 不再從命令字面猜模組;結論不變,推送摘要加一行提醒 |
| a6、b7、d3、d4 | 折入 | 列樹改用 `_ls_tree_items` 只查候選;失敗回 None 的兩種處理寫明 |
| a7、b6、b9 | 折入 | 〈實務隱患〉守衛面誤擋與漏擋四種;預期值表補模組被刪一列 |
| b5 | 折入 | 逐檔過濾每 1000 支查一次截止時間;過濾完才問 git |
| b8 | 折入 | 單元測試目錄排除跟 `_e2e_scope_hit` 同一個條件;預期值表補寫了 `exclude` 鍵的一列 |
| c6 | 折入 | 範圍 7 與〈筆記與說明〉列齊 Issue、端到端驗收計劃四處、兩篇 Systems、兩份 README |
| c7 | 折入 | 擋下訊息寫明放行指令放不掉、出口是補設定或整道略過 |
| d2 | 折入 | 依據來源加一列寫不沿用 `exclude` 的理由 |
| d5 | 折入 | 新開 Systems/gradle模組認法 管共用函式,lands_in 加這一篇 |

新增機制說明:`non_app_dirs` 是使用者裁的逃生門(不加它,擋下之後唯一出口是整道略過);`_e2e_cfg_core` 是因為不加它、補逃生門會讓已驗紀錄全部對不上;`report_only_files`/`report_only_modules` 兩個結果欄是因為不加它、提醒行講不出哪些檔與模組。

## 折入後的鏡像核對(便宜代理,唯讀)

- 上面〈前掃〉表是凍結前的修改紀錄;其中「工作樹模式兩條路都判」「單獨的 `.` 當專案根」「讀 report_only 的四處」「摘要小項點名模組」四列,在第一輪折入時隨「不從命令字面猜模組」一起被取代(a2、c1 折成工作樹模式不做),以〈各發現去向〉為準。
- 核對抓到 5 處計劃內部沒跟上、已修:名詞的指紋定義沒提拿掉 `non_app_dirs`;提醒行「沒被它檢查」的「它」有歧義,改成「沒被這幾條命令檢查」;範圍 3 與 S3 沒寫驗收素材與 `.lumos/` 兩種不看的檔,預期值表補兩列;端到端驗收計劃同步處數是五處不是四處;名詞補「工作樹模式」,預期值表拿掉沒定義的報告佔位。另把「舊版不會因新鍵報錯」加成實作時要實跑確認。
