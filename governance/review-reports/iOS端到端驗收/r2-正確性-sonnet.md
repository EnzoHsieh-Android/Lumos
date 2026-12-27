severity: major

### p1

severity: major

blocking: 是,不改的話實作者會擋住本來該放行的舊分支,或在刪掉設定時給錯訊息。

引句:「跟分岔點相同、但主線已經換了平台,就叫人先把主線合進來」

1. 「換平台」沒有定義「那一版沒有 `e2e` 段」時的平台是什麼。〈範圍〉寫「不寫就是 Android」,S23 預期值表寫「分岔點沒寫 `platform`、這個提交寫 `ios` → 擋」。照字面實作就是缺 `e2e` 段也當 `android`。
2. 輸入一:iOS 專案第一次接入,`e2e` 段已合進主線。接入前分出去的分支只改 `README.md` 後推送。提交與分岔點都沒有 `e2e`,算成 `android`;主線是 `ios`。結果擋下「主線已經換了平台」。現行程式刻意讓這種分支回不要求,而且主線從來沒有換過平台。
3. 輸入二:分岔點是 iOS,這個提交刪掉整個 `e2e` 段。提交算成 `android`,跟分岔點不同,印「換了平台」,蓋掉現行的「這個提交拿掉了 e2e 段」。
4. 輸入三:兩條分支都在接入 iOS,一條先合進主線。另一條的分岔點沒有 `e2e`、提交是 `ios`,被判成換平台,叫人關掉整道。關掉之後這條分支的 App 改動完全沒驗。
5. 設計也沒說這一擋排在哪。現行順序是「主線改了設定」那一擋(只在主線範圍內的檔有變時擋)、`_e2e_gate_modules`、`not-required`、`removed`/`merge_main`。「叫人先合主線」那句沒有任何條件,所以主線由 Android 換成 iOS 之後,只改文件的舊 Android 分支也會被擋。這跟「主線改了設定」只在影響到檔案時才擋的規矩不同。
6. S23 兩列沒蓋到上面任何一種。要寫明:任一端沒有 `e2e` 段就不比平台,交給既有的 `removed`、`merge_main`、`not-required`;並寫明這一擋在判定順序裡的位置,以及只改文件時擋不擋。

file: `scripts/lumos:65081`
file: `scripts/lumos:65092`

### p2

severity: major

blocking: 是,不改的話 App 會編進去的本地套件改了,推送不要求驗收。

引句:「寫 `Packages` 不會把 `Packages/Pay`(有自己的 `Package.swift`)一起消音」

1. 輸入:本地套件 `Packages/Pay` 是 git 子模組(〈推送前〉明寫子模組指標要被點名),設定是 `app_dirs: [App]`、`non_app_dirs: [Packages]`。這次只推子模組指標的更新。
2. 改到的路徑只有 `Packages/Pay` 這一行。父 repo 的提交樹裡它是 gitlink,`git ls-tree HEAD -- Packages/Pay/Package.swift` 是空的。我在臨時 repo 實跑確認過:差異清單只有 `Packages/Pay`,樹裡只有 `160000 commit ... Packages/Pay`。
3. 既有歸屬函式 `_gradle_module_of` 只看這支檔的上層資料夾,不含自己,所以只會問 `Packages/Package.swift`。結果是「不屬於任何套件的檔,被哪一項包住就免除」,整個套件被 `Packages` 消音。
4. 這正好違反這句保證和「子模組指標……改到就會被點名」。S15 的子模組案例沒寫 `non_app_dirs`,S18 用的是一般資料夾,兩條測試都會綠。
5. 要寫明:子模組指標本身算一個模組邊界,只有明列它自己(或它底下)才免除,外層資料夾不算;並在 S18 加這個輸入。

file: `scripts/lumos:106642`
file: `scripts/lumos:64803`

### p3

severity: minor

blocking: 否,只影響同一個 repo 另有 Android 效能量測的少數專案。

引句:「同一份設定檔最外層的 `results_dirs`、`stability`、`stability_scenarios` 是 Android 的,`platform` 是 `ios` 時也擋」

1. 輸入:同一個 repo 有 Android App,已用最外層 `results_dirs` 跑 `lumos macrobench`,沒有 Android 的 `e2e` 段;現在替 iOS App 加 `e2e` 段。
2. 設定檢查直接擋下。唯一解法是拿掉 `results_dirs`,原本的 Android 效能量測因此失效。
3. 〈不做〉只說不支援兩個平台同時做端到端驗收,沒說接了 iOS 驗收就不能再做 Android 效能量測。S3 要求的理由「要實體 iPhone」對這個輸入也講不通。至少要在〈不做〉寫明這個限制,擋下訊息要講出會失去什麼。

file: `scripts/lumos:61687`

### p4

severity: minor

blocking: 否,執行腳本開跑前的設定檢查仍會擋下同一份設定。

引句:「推送前對提交樹的設定檢查走同一支」

1. 現行推送路徑完全不跑最外層檢查。`_e2e_gate_mainline` 與 `_e2e_gate_fps` 只呼叫 `_e2e_cfg_err`,它只收到 `e2e`、`stab`、`has_dirs`、`scen`,拿不到整份設定,`results_dirs: []` 在這裡分辨不出來。
2. 所以要改函式簽名或在兩個呼叫點另外加一次檢查,設計沒講。
3. S1 到 S3 只驗設定檢查指令,沒有任何條款要求推送時擋下「提交裡是 `ios` 卻帶最外層 `stability`」。漏做也不會有測試翻紅,要補一條推送路徑的預期值。

file: `scripts/lumos:65070`
file: `scripts/lumos:61690`

### 逐節結果

- 白話、名詞、需求原話、實測、PRIOR-ART、RETIRE-IF:已讀,無 finding。
- 範圍:見 p1(「不寫就是 Android」)。
- 做法的設定:見 p3、p4。
- 做法的執行腳本:已讀,無 finding。對過共用函式清單,`lock_path` 靠模組常數 `LOCK_DIR` 分開兩邊目錄,照抄比語法樹行得通。iOS 版截圖工具包的鎖檔名我沒有查。
- 做法的判定與紀錄:已讀,無 finding。
- 做法的推送前:見 p1、p2。
  - 扣掉的其他類別,以及刪檔往上找資料夾的規則,照擋下訊息做都有出路。
  - 整個本地套件被刪時會要求列上層 `Packages`,把它寫進 `non_app_dirs` 可解。
- 筆記落點、第一次接入、不做、舊否決比對:已讀,無 finding(「不做」的缺句併在 p3)。
- 驗收條款、預期值表:缺口見 p1、p2、p4。
- 依據來源、回退、審計修正紀錄:已讀,無 finding。

### 實務隱患(風險類)

- 併發:無新洞。模擬器鎖加三份雜湊已涵蓋。
- 效能:無。推送前只看改到的路徑名,提交樹一次查完。
- 資源釋放:無。中斷、收子程序與放鎖沿用 Android,S11 有蓋。
- 回滾:無。回退節寫的解除法走得通。
- 相容:Android 不寫 `platform` 時指紋不變,因為正規化只拿掉 `non_app_dirs`。舊分支的問題見 p1。
- 守衛面:誤擋見 p1,漏擋見 p2。
- 安全:無。`build` 的信任層級跟 Android 相同。
- 外部呼叫:無,不連網。

### 附加圖譜節點

- `Systems/android-e2e-acceptance`:會受影響。「舊分支只改文件不要求」與「刪掉設定時的訊息」照字面實作會被破壞,見 p1。
- `Systems/codex-harness`:只改開場掛鉤的一行字樣,設計已列同步,不影響行為。
- `Systems/lumos-cli-lifecycle`:不影響,設計不碰 CLAUDE.md 重注入的範圍。
- `Systems/design-loop`:不影響,不碰處置閘。
- `Systems/lumos-cli-read`:不影響,不碰 search 的過濾。
- `Systems/check-j-regen-guard`:不影響,不碰重建筆記的守衛。
- `Systems/pitfalls-code-loop`:不影響風險分級。新的執行腳本要進發放清單,設計已列。
- `Systems/cross-family-audit`:不影響,不碰派席與審計。
- 只列名的四篇(探針、可逆性帳、git 路徑去尾、指令索引驗證):內容沒附,我沒有打開。以設計改動範圍看,只有指令索引的字樣會跟著改。

臨時目錄 `/tmp/lumos-seat-work/iOS端到端驗收/正確性-sonnet` 已刪,被審 repo 沒有改任何檔。

最高等級 major,blocking 2 條(p1、p2)。
