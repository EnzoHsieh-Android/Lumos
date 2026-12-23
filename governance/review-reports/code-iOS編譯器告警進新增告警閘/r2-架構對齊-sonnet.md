severity: clean

沒有發現要列的 finding。架構對齊上,這份改動沿用既有的轉接指令做法,沒有引入第二套,也沒有跨層直呼。下面的行號都是修後版本 ed143ec64。

## 三問

**1. 分層與依賴方向:對齊。**
- `cmd_xcodebuild_sarif`(`scripts/lumos:88583`)跟 `cmd_dotnet_sarif`(`scripts/lumos:88694`)是同一層:獨立的轉接指令,只交報告與涵蓋清單,不載知識圖譜,不回頭呼叫閘。
- 閘(`_lint_project_run_one`,`scripts/lumos:58536`)只多傳一個 `tree=True`。語言專屬的邏輯留在轉接指令裡。
- `_lint_project_collect`(`scripts/lumos:58664`)的新分流只看各命令有沒有交清單,不認語言。
- 共用的報告產生器改名為 `_lint_build_sarif_doc`(`scripts/lumos:88371`),C# 與 Xcode 兩支共用,沒有另抄一份。
- `_kill_run`(`scripts/lumos:34504`)的收子孫功能走既有的 `_kill_proc_group`(`34386`)。標記掛在 `Popen` 物件上(`34544`),寫法跟旁邊的 `_lumos_merge`(`34546`)一樣。
- 轉接指令的程式段插在 `_dotnet_*` 一族中間。這只是擺放位置,不列。

**2. 命名與錯誤處理:對齊。**
- 命名:`cmd_xcodebuild_sarif`、`_xcb_*`、`xcb_*` 參數名,對應鄰居的 `dotnet_*`。
- 錯誤處理:做不到時印「擋下:」並回 2,提醒印「提醒:」到標準錯誤,跑前先刪固定檔名的舊產物。這些都跟 `cmd_dotnet_sarif` 與 `_dotnet_sarif_prepare` 一致。
- 指令說明:`HELP_WHEN` 加 `RawDescriptionHelpFormatter`,跟 `dotnet-sarif` 的註冊寫法相同。
- `_swift_lint_wired`(`scripts/lumos:44620`)用子字串認命令,跟緊鄰的 `_SWIFT_PACK_MARK` 同一種寫法。
- 真工具測試在沒裝 Xcode 時丟 `_SrcOnly`。`scripts/test_lumos.py` 裡缺 ssh-keygen 時也是這樣寫。

**3. 第二種做法:沒有引入。**
- 原子寫檔沿用 `_write_bytes_atomic`,路徑字首沿用 `_lint_tree_prefixes`,檔名合併沿用 `nfc`。
- `_git_foreign_env`:`scripts/lumos` 裡原本沒有清 git 變數的共用函式。`scripts/scenario_probe.py:612` 的 `_git_env` 是另一支獨立腳本,用途是沙盒隔離,還會蓋掉全域設定。那套不適用這裡(這裡要保留連線設定),所以不算第二套。
- `_kill_freeze_tree`:`scripts/lumos` 沒有既有的程序表工具,是延伸既有的收程序函式。
- ⚠ 交編排者知悉,不列為發現:`_xcb_prefixes`(`scripts/lumos:88394`)自己做了一次「拿掉開頭 /private」,`_lint_slashless_forms`(`57215`)已有同一條規則。兩者只差後者多查路徑存在,前者的回傳形狀也不能直接套用後者。我沒有找到會壞的輸入。

(第 4 問只用於設計審,本次是代碼審。)

**不對齊共 0 條,其中 major 0 條。**

## 修補三問

修前是 58baf668d,修後是 ed143ec64,都在我自己的 `--shared` 複本裡跑。「混搭」指修前的 `scripts/lumos` 配修後的測試檔,用 `git checkout ed143ec6… -- scripts/test_lumos.py` 換入,`git status` 那次沒有別的改動輸出。測試載入的是同一棵樹裡的 `scripts/lumos`。

**① 原問題的修復有何行為證據**

| 案例 | 混搭(修前行為) | 修後 | 判定 |
|---|---|---|---|
| 重音與非英文檔名(`-k xcodebuild_sarif`) | name_forms 紅 3 條 | 全組 71 passed、rc0 | 修復有證據 |
| 掛鉤的 git 變數(同組) | S12 紅,`GIT_DIR`、`GIT_INDEX_FILE`、`GIT_WORK_TREE` 傳進了假 xcodebuild | 同上 | 修復有證據 |
| 對不回去的條數(同組) | macro 紅 1 條 | 同上 | 修復有證據 |
| 閘上的 é 檔名(`-k lint_new_xcodebuild_bridge`) | 4 passed、1 failed、rc1,判成 `clean` | 5 passed、rc0 | 修復有證據 |
| 逾時收子孫 | 下面的小腳本:另開群組的子程序逾時後還活著 | `-k kill_run_tree` 7 passed、rc0 | 修復有證據 |
| 寫檔順序(write_order) | 混搭下沒有紅 | 通過 | **未判定**:這支測試分不出修前修後 |

混搭的 `-k xcodebuild_sarif` 是 66 passed、5 failed、rc1。混搭的 `-k kill_run_tree` 兩支是例外紅(修前沒有 `_kill_freeze_tree` 與 `tree` 參數),這兩條紅本身不當行為證據。

**② 正常、錯誤與相鄰路徑是否仍成立**
- 預設呼叫端(不傳 `tree`):我寫了一支小腳本,用 `git show <版本>:scripts/lumos` 取出兩版分別載入,腳本印出載入路徑。兩版結果相同、rc0:逾時為 True,另開群組的子程序仍活著(照舊只收自己那一組),正常命令回 3 與 `hi`、未逾時。
- C# 報告產生器改名:`-k cs_gate_dotnet_build_errors` 在修前原版與修後都是 55 passed。
- 原有轉接指令案例:修前原版(舊測試檔)`-k xcodebuild_sarif` 是 60 passed,修後是 71 passed。
- 只在修後驗過:`-k lint_project_uncovered_other`(3 passed)、`-k swift_lint_unwired_xcodebuild`(12 passed)。兩版對照未判定,因為這兩支不在本次修補範圍,我沒有跑修前。

**③ 新發現的同一案例在兩版各是什麼結果**

沒有新發現,不適用。

**未驗範圍:** 沒跑真的 Xcode(`t_lint_new_xcodebuild_real` 沒選到),沒跑全套,沒讀 r1 開頭的檔。這裡不寫整體無回歸保證。

## 固定席筆記逐條

- **guard-kill**(兩條合約:rc 優先序、`--json` 只印一行):本次沒改判定與輸出。它經過的 `_kill_run` 預設 `tree=False`,行為照舊(見上面的小腳本)。guard kill 的合約測試我沒跑。
- **pitfalls-code-loop**(★RISK★):分級與留痕邏輯沒改。
- **bound-tests-gate**(合約測試紅或懸空要擋):閘邏輯沒改,它用的 `_kill_run` 走預設路徑。合約測試我沒跑。
- **lumos-cli-lifecycle**(re-inject 保留 sentinel 之外內容):沒有碰到。
- **lumos-cli-read**(search 預設排除 superseded):沒有碰到。
- **測試假綠形態**(翻紅釘要配前置斷言):`t_kill_run_tree_kills_other_groups` 有「★前置★」確認孫程序真的跑起來且命令逾時。`name_forms` 有前置確認兩種寫法不同。混搭實跑也看到這些釘會紅。
- **loop-convergence-recording**(★RISK★):沒有碰到。
- **測試執行器**:只新增測試函式,沒改執行器。
- 其餘超出上限、只列名的節點,沒有逐篇讀。
- **殘留問答**:鏡頭說殘留算不出來,我自己查了 871231f4a..ed143ec64。`governance/residual-index.json` 沒有差異,`docs/.governance-log.jsonl` 新增列裡 `residual-ask` 是 0 列。所以沒有「換編號、改字重問」或「第二個代理」要答。

## 實際跑過的指令

- 讀派工詞、固定席清單、`r2-code.patch` 全份、`r2-repair-binding.json`、`r2-cases.json`,並查 `r2-snapshot.patch`、`r2-repair.patch` 的相關段落。
- `grep`、`sed` 對照 `scripts/lumos`、`scripts/test_lumos.py`、`scripts/scenario_probe.py`;`python3.14 scripts/lumos search` 兩次。
- `git diff 871231f4a..ed143ec64` 查殘留索引與治理帳。
- `git clone -q --shared` 到我自己的臨時目錄後,跑上面列的各個 `env -u FORCE_COLOR python3.14 scripts/test_lumos.py -k …`。
- 兩版 `_kill_run` 的小腳本各一次。
- 做完只跑了派工詞指定的那一行 `rm -rf`,清掉自己那一層。`/Users/enzo/harness/lumos-ios-l1` 裡的檔沒有動。
