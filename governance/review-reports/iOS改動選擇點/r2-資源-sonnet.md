severity: minor

## F1 模擬器裡掛住的測試 App 不是子孫,逾時收整棵收不到
severity: minor
blocking: 否(minor:措辭與邊界說明;下一個壞法安裝時會換掉舊 App)
引句:「Xcode 的編譯程序各自另開群組,只收外層的話它們會繼續寫同一個建置資料夾」

- **情境**:迴圈游標的壞法沒被排除,例如 `<` 換 `<=` 後停不下來,目的地是 iOS 模擬器。
- **走到哪**:壞法逾時,`_kill_run(tree=True)` 照 `ps` 的父子關係收 shell、lumos、xcodebuild 和它的子孫。
- **壞在哪**:模擬器裡的 App 由 `launchd_sim` 開出來,不是 xcodebuild 的子孫,會繼續吃滿一顆核心。中途的壞法會被下一次安裝換掉;最後一個會一直轉到模擬器關掉。
- **查證程度**:這一點我沒有實測(不准開模擬器,本機也沒有在跑的 `launchd_sim`),依據是我對模擬器程序結構的既有認識。
- **建議**:在〈實務隱患〉和轉接指令說明寫明這個邊界,二選一:叫使用者跑完後關掉 App 或模擬器,或建議開 Xcode 自己的單支測試時限(`-test-timeouts-enabled YES`)。
- file: `scripts/lumos:35734`(`_kill_freeze_tree` 只沿 ppid 往下列)

## F2 修正關卡也改了建置資料夾位置,但逾時不連子孫收
severity: minor
blocking: 否(minor:只在冷編譯超過單支上限時發生,結果是暫存殘留)
引句:「開隔離工作樹跑測試的兩個地方(殺傷力驗證、修正關卡)用環境變數」

- **情境**:真實 iOS App 跑修正關卡。建置資料夾是隔離樹旁邊全新的,第一支測試要冷編譯,超過單支上限(`LUMOS_TEST_TIMEOUT`,預設 180 秒)。
- **走到哪**:修正關卡經 `_run_bound_tests` 呼叫 `_kill_run`,沒有帶 `tree`。語言表的「逾時要不要連子孫程序一起收」只寫在〈跑壞法那一側〉。
- **壞在哪**:照計劃自己的前提,編譯程序另開群組、不會被收掉,會繼續寫 `lumos-fixcheck-*` 旁邊的建置資料夾。這時 `_isolated_worktree` 用 `rmtree(ignore_errors=True)` 清,可能清不乾淨;留下的幾 GB 要超過一天、下次再跑修正關卡才清。
- **建議**:那個欄位也套到修正關卡這條路(`_run_bound_tests` 簽名不能動,可照語言表列在 `_one` 裡傳 `tree`);不做就在〈實務隱患〉寫明。
- **附帶要留意**:`_run_bound_tests` 沒有 `extra_env` 可傳,修正關卡的環境變數只能設在自己行程的 `os.environ` 或走旁路。實作時要收尾還原。
- file: `scripts/lumos:100071`、`scripts/lumos:35612`

## 這一輪驗過、沒有問題的部分
- **三層收子孫**:用假指令鏈實跑 `_kill_run`(每層都另開群組)。`tree=False` 逾時後第 2、3 層仍活著;`tree=True` 三層全收掉。修法對 lumos → xcodebuild → 編譯程序這個形狀有效,前提是父子關係沒斷。
- **正常結束**:輸出寫進暫存檔,不會卡在管線上;這條路不需要另外收子孫。
- **建置資料夾生命週期**:放在 `wt` 外、暫存上層夾內,不會讓 `_KillTrees` 的乾淨檢查判髒。同平台多個壞法依序共用,各平台各一棵樹各一份,`keep` 時一起保留。分片已強制一份。強殺殘留的清法,計劃寫法與 `sweep_repo` 現況相符。
- **只跑一份**:放在 `_choice_shard_plan` 或它的呼叫處就行,那裡拿得到 `todo`;跟分片排程不衝突。合併快篩與感染觀測只認 Gradle 指令,Swift 不會走到。
- **總時限**:取小後逾時記沒跑、檔案照樣還原,有既有路徑可接;現在非 C# 這條路沒有接期限,實作要補上。冷編譯加壞法一直超過總時限時會一直沒進度,但改動前每次也是冷編譯,計劃也叫使用者調高總時限。

## 附加節點
- **[[Systems/xcodebuild-test轉接指令]]**:不破壞。它的 `RULE:` 說同一建置資料夾不能同時跑兩條 xcodebuild;choice-kill 強制一份、壞法依序跑,符合。修正關卡在 `bound_tests.parallel` 調大時本來就共用預設資料夾,不是這次新增的。
- **[[Systems/swift規則包]]**:資源面不影響。這次是新增另一包規則與型錄,不動回合結束檢查的執行路徑。
- **[[Systems/pitfalls-lint-adapter]]**:不影響。整專案檢查自己的 `tree=True` 呼叫與建置資料夾都沒改。

實驗目錄 `/tmp/lumos-seat-work/iOS改動選擇點/資源-sonnet` 已刪除。

總結:最嚴重等級 minor,blocking 0 條。
